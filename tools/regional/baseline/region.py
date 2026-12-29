"""Read-only R1 → R8i preflight and installed-content audit.

Run with desktop Python -B and the editor closed. "plan" checks the original
checkout. "check" requires exactly R8i under Content. Only region.ps1 writes.
Both modes deliberately reject extra packages, including ignored review work.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

if __package__:
    from ..approaches import stage
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from approaches import stage


ROOT = stage.REPO
ROLLOUT = ROOT / "Saved/regional-rollout"
REFERENCE = ROLLOUT / "R8i"
RECOVERY = ROOT / "Saved/R8i-promotion"
R1_CONTENT = "7045d1929583e039e5d70b465e3aacedd2524a97907fb68667a169fbe94f5554"
R8I_SOURCE = "1cb896f19b5c9e0bde1c7e39ddfdf23ea6b21888a0dd78676770f5361bebdfb1"
R8I_PACKAGE = "323d2031c3d3b3c24fb51fedef58273df02120440d0e68a5eae9bc1188326a52"


def content(files):
    return {k: v for k, v in files.items() if k.startswith("Content/")}


def compare(label, expected, actual):
    if actual != expected:
        changed = sorted(k for k in actual.keys() | expected.keys()
                         if expected.get(k) != actual.get(k))
        raise ValueError(f"{label} mismatch in {len(changed)} files, including {changed[:5]}")


def delta(old, new):
    retired = {k: v for k, v in old.items() if new.get(k) != v}
    incoming = {k: v for k, v in new.items() if old.get(k) != v}
    for k in retired.keys() | incoming.keys():
        if k.startswith("Content/MarketSquare/") or not k.endswith((".umap", ".uasset")):
            raise ValueError(f"Protected asset {k}")
    return retired, incoming


def audit(mode):
    if not __debug__:
        raise RuntimeError("Run without Python optimization to enable inventory safeguards")
    old = content(stage.read(ROLLOUT / "R1/manifest.json")["files"])
    source = stage.read(REFERENCE / "packaged.json")
    game = stage.read(REFERENCE / "package_files.json")
    for files, pin in ((old, R1_CONTENT), (source, R8I_SOURCE), (game, R8I_PACKAGE)):
        if stage.digest(files) != pin:
            raise ValueError(f"Manifest does not match {pin}")

    if mode == "plan":
        # Also reject staged changes and missing tracked files recreated locally.
        subprocess.run(["git", "diff", "--cached", "--quiet", "HEAD", "--", "Content"],
                       cwd=ROOT, check=True)
        tracked = subprocess.check_output(["git", "ls-files", "-z", "--", "Content"], cwd=ROOT)
        if set(tracked.decode().split("\0")[:-1]) != old.keys():
            raise ValueError("Expected exactly the tracked R1 Content paths")
    compare("R8i source", source, stage.inventory(REFERENCE / "region"))
    compare("R8i game", game, stage.inventory(REFERENCE / "package/Windows", True))
    return transfer(mode, old, content(source), RECOVERY, REFERENCE / "region",
                    source=len(source), game=len(game))


def transfer(mode, old, new, recovery, project, **details):
    """Check exact contents and recovery state for a single promotion step."""
    retired, incoming = delta(old, new)
    actual = stage.inventory(ROOT)
    compare("Checkout", old if mode in ("plan", "restored") else new, content(actual))
    if mode == "plan":
        if os.path.lexists(recovery) or recovery.parent.resolve(strict=True) != recovery.parent:
            raise ValueError(f"Need an unused recovery path under Saved: {recovery}")
    if mode in ("restore", "installed"):
        compare("Displaced files", retired, stage.inventory(recovery / "original", True))
    if mode == "restored":
        compare("Withdrawn files", incoming, stage.inventory(recovery / "withdrawn", True))
    if mode == "restore":
        if os.path.lexists(recovery / "withdrawn"):
            raise ValueError("Existing recovery attempt. Inspect the saved files first.")
        retired, incoming = incoming, retired

    size = sum((project / k).stat().st_size for k in new if old.get(k) != new[k])
    if mode == "plan" and shutil.disk_usage(ROOT).free < size + 100_000_000:
        raise OSError("Insufficient space to install the content delta")
    protected = {k: v for k, v in actual.items() if k not in old and k not in new}
    summary = dict(mode=mode, **details, installed=len(content(actual)),
                   added=len(new.keys() - old.keys()), replaced=len(retired.keys() & incoming.keys()),
                   removed=len(old.keys() - new.keys()), bytes=size, settings=stage.digest(protected))
    return dict(summary=summary, retired=retired, incoming=incoming)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("plan", "check", "installed", "restore", "restored"))
    parser.add_argument("--actions", action="store_true", help="Include hashes for region.ps1")
    args = parser.parse_args()
    result = audit(args.mode)
    print(json.dumps(result if args.actions else result["summary"]))
