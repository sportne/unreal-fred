"""Prepare the local Windows/Python 3.12 detector. Run once with python detect_setup.py.

The bench runs separately with Saved/regional-rollout/Vision/detector/environment/Scripts/python.exe
tools/regional/buildings/vision/detect.py. Only setup needs the network.
"""

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.request


ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "Saved" / "regional-rollout" / "Vision" / "detector"
ENV = OUT / "environment"
DINO = "IDEA-Research/grounding-dino-tiny"
DINO_REV = "a2bb814dd30d776dcf7e30523b00659f4f141c71"
DINO_SHA = "1a2412ef99bd74bcd3c2a246fa1e48581f8889a1300c9051974741314fc042f3"
SIGLIP = "google/siglip-base-patch16-224"
SIGLIP_REV = "7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed"
SIGLIP_SHA = "2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8"


def retrieve(folder, name, revision, sha256):
    """Pin source, file list and weight digest. Never fetch serialized Python objects."""
    folder.mkdir(exist_ok=True, parents=True)
    base = f"https://huggingface.co/{name}/resolve/{revision}/"
    extras = ("vocab.txt", "added_tokens.json") if name == DINO else ()
    for filename in ("README.md", "config.json", "preprocessor_config.json", *extras,
                     "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json",
                     "model.safetensors"):
        dest = folder / filename
        if not dest.is_file():
            part = dest.with_suffix(".part")
            with urllib.request.urlopen(base + filename, timeout=180) as source, part.open("wb") as sink:
                shutil.copyfileobj(source, sink)
            part.replace(dest)
        if filename == "model.safetensors":
            with dest.open("rb") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != sha256:
                    raise ValueError(f"Weight checksum mismatch. Check or remove {dest} and retry.")


def prepare():
    OUT.mkdir(parents=True, exist_ok=True)
    python = str(ENV / "Scripts" / "python.exe")
    pip = [python, "-m", "pip", "install", "--disable-pip-version-check",
           "--no-cache-dir", "--only-binary=:all:"]
    commands = {
        "venv": [sys.executable, "-m", "venv", str(ENV)],
        "pytorch": pip + ["--index-url", "https://download.pytorch.org/whl/cpu", "--no-deps",
                          "torch==2.8.0+cpu", "torchvision==0.23.0+cpu"],
        "python": pip + ["transformers==4.57.6", "scipy==1.16.3", "pillow==12.0.0",
                         "numpy==2.3.5", "sympy==1.14.0", "networkx==3.5", "jinja2==3.1.6",
                         "setuptools==80.9.0"],
    }
    seconds = {}
    for step, cmd in commands.items():
        start = time.perf_counter()
        subprocess.run(cmd, check=True)
        seconds[step] = time.perf_counter() - start
    subprocess.run([python, "-m", "pip", "check"], check=True)
    with (OUT / "requirements.txt").open("w") as freeze:
        subprocess.run([python, "-m", "pip", "freeze"], stdout=freeze, check=True)

    start = time.perf_counter()
    retrieve(OUT / "model", DINO, DINO_REV, DINO_SHA)
    seconds["retrieval"] = time.perf_counter() - start
    start = time.perf_counter()
    retrieve(OUT / "siglip", SIGLIP, SIGLIP_REV, SIGLIP_SHA)
    seconds["siglip_retrieval"] = time.perf_counter() - start
    (OUT / "setup.json").write_text(json.dumps(seconds, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    prepare()
