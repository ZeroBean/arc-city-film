"""Translate the storyboard and per-plate crop measurements into a Metal shot list."""
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT.parents[1] / 'skills/arc-city-film/scripts/board.py'
OUT = ROOT / 'build'
PLATES = ROOT / 'plates'


def main():
    OUT.mkdir(exist_ok=True)
    subprocess.run([sys.executable, BOARD, 'build', ROOT/'plan.csv', OUT,
                    '--seconds', '20', '--fps', '25'], check=True)
    timeline = json.loads((OUT/'时间线.json').read_text(encoding='utf-8'))
    with (ROOT/'crops.csv').open(encoding='utf-8-sig', newline='') as f:
        crops = list(csv.DictReader(f))
    shots = timeline['shots']
    if len(crops) != 38 or len(shots) != 38 or timeline['frames'] != 500:
        raise ValueError('The Guangzhou shader and mix expect 38 shots and 500 frames.')

    header = []
    for i, (shot, crop) in enumerate(zip(shots, crops), start=1):
        name = crop['plate']
        if int(crop['shot']) != i or not re.fullmatch('[A-Za-z0-9_-]+', name):
            raise ValueError(f'Invalid crop row {i}')
        top, bottom, crest = (int(crop[k]) for k in ('top', 'bottom', 'crest'))
        span, steam = (float(crop[k]) for k in ('span', 'steam'))
        with Image.open(PLATES / f'{name}.png') as image:
            if not (0 <= top < crest < bottom <= image.height and
                    0 < span <= 1 and 0 <= steam <= 1):
                raise ValueError(f'Invalid crop or steam value for shot {i}')
        title = json.dumps(shot['题字'], ensure_ascii=False)
        dark = int(shot['字色'] == '墨色')
        fields = [shot['入帧'], title, f'"{name}.png"', top, bottom, crest,
                  span, dark, steam]
        header.append('{' + ', '.join(map(str, fields)) + '},')
    header.append('{500, "", "", 0, 0, 0, 0, 0, 0}')
    (OUT/'film.h').write_text('\n'.join(header)+'\n', encoding='utf-8')
    times = [str(s['起秒']) for s in shots]
    (OUT/'keyframes.txt').write_text(','.join(times)+'\n', encoding='ascii')
    with Image.open(PLATES/'brush.png') as lettering:
        lettering.verify()


if __name__ == '__main__':
    main()
