"""Read the editable sample only. Every export goes to a fresh comparison, never into a seed."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assembly import WORK, extract, read, require, sha, write_new
from trial import TILES, protected


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('label')
    parser.add_argument('--regroup', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    require(args.label.isalnum(), 'Use letters and numbers for the comparison label')
    dest = WORK/'compare'/f'{args.label}.json'
    require(dest.resolve() == dest and not dest.exists(), dest)
    scenes = [WORK/'edit'/f'T_{tile}.blend' for tile in TILES]
    library = WORK/'edit/Library/Architecture.blend'
    baseline = protected()
    registry = read(WORK/'blender.json')['registry']
    require(all(sha(WORK/'registry'/name) == digest for name,digest in registry.items()),
            'Changed identity registry')
    data = extract(scenes, library, [], args.regroup)
    require(set(data['inputs']) == set(TILES), 'Tile membership changed')
    require(protected() == baseline, 'Protected content changed')
    write_new(dest, data)
    print(f'{dest}  {sha(dest)}')


if __name__ == '__main__':
    main()
