"""Reproduce decorative calendar art in a fresh repository using Git fast-import."""
from datetime import date, datetime, timedelta
from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parent
PATTERN = ['...###...................###.....###..', '..#####.................#####...#####.', '.######................#..#..#.#..#..#', '.####......#...#...#...#..#..#.#..#..#', '.######................#######.#######', '..#####................#######.#######', '...###.................#.#.#.#.#.#.#.#']
START = date(2026, 1, 4)


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT).decode().strip()


def build():
    if (ROOT / '.git').exists():
        raise SystemExit('Use a fresh directory: existing history will not be changed.')
    assert START.weekday() == 6 and all(len(row) == 38 for row in PATTERN)
    pixels = []
    for col in range(38):
        for row in range(7):
            if PATTERN[row][col] == '#':
                day = START + timedelta(days=col * 7 + row)
                count = 48 if col < 8 else 32
                pixels.append({'date': day.isoformat(), 'commits': count})
    (ROOT / 'pixels.json').write_text(json.dumps(pixels, indent=2) + '\n')
    git('init', '-b', 'main')
    name, email = git('config', 'user.name'), git('config', 'user.email')
    assert not any(c in name + email for c in '\r\n<>')
    identity = f'{name} <{email}>'
    stream = bytearray()
    def add(text):
        stream.extend(text.encode())
    def data(content):
        add(f'data {len(content)}\n')
        stream.extend(content)
        add('\n')
    serial = 0
    for pixel in pixels:
        for n in range(pixel['commits']):
            serial += 1
            stamp = int(datetime.fromisoformat(f"{pixel['date']}T12:{n:02d}:00+05:30").timestamp())
            add(f'commit refs/heads/main\nauthor {identity} {stamp} +0530\ncommitter {identity} {stamp} +0530\n')
            data(f"Draw Pac-Man pixel {pixel['date']} ({n + 1}/{pixel['commits']})\n".encode())
            if serial == 1:
                for filename in ['README.md', 'pacman.svg', 'build_art.py', 'pixels.json']:
                    add(f'M 100644 inline {filename}\n')
                    data((ROOT / filename).read_bytes())
            add('M 100644 inline stroke.txt\n')
            data(f"Decorative Pac-Man pixel {pixel['date']}, stroke {n + 1}; total {serial}\n".encode())
            add('\n')
    add('done\n')
    subprocess.run(['git', 'fast-import', '--quiet', '--done'], cwd=ROOT, input=stream, check=True)
    git('reset', '--hard', 'main')
    assert int(git('rev-list', '--count', 'HEAD')) == sum(p['commits'] for p in pixels)
    assert not git('status', '--porcelain')
    print(f'Built {len(pixels)} pixels, {serial} decorative commits.')


if __name__ == '__main__':
    build()
