"""Desktop Python or Unreal. Pin the shared packages for one publication."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'Saved/phase4a1'
PIN = OUT / 'protected.json'
CONTENT = ROOT / 'Content'
OWNED = (CONTENT / 'World/MarketStreets', CONTENT / 'Streetscape')


def snapshot():
    paths = [f for f in CONTENT.rglob('*') if f.is_file() and not any(
        f.is_relative_to(owned) for owned in OWNED)]
    paths.extend((ROOT / 'tools/phase4handoff').glob('*registry.json'))
    paths.extend((ROOT / 'Art/World').rglob('*.json'))
    paths.append(ROOT / 'Config/DefaultEngine.ini')
    return {str(f.relative_to(ROOT)): hashlib.sha256(f.read_bytes()).hexdigest()
            for f in sorted(paths)}


def check():
    OUT.mkdir(exist_ok=True, parents=True)
    live = snapshot()
    if not PIN.exists():
        with PIN.open('x') as f:
            json.dump(live, f, indent=2)
    stored = json.loads(PIN.read_bytes())
    changed = [k for k in stored.keys() | live.keys() if stored.get(k) != live.get(k)]
    if changed:
        raise RuntimeError(f'Shared content changed, review before continuing: {changed}')
    return len(live)


if __name__ == '__main__':
    print('Verified', check(), 'shared files')
