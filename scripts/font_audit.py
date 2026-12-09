"""Render actual lesson words for visual inspection of installed Chinese fonts."""
import argparse
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font', action='append', type=Path, help='TTF/OTF/TTC file, repeatable')
    parser.add_argument('--text', default='诫子书　目录　诵读　题解　宁静致远　武乡侯印')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    candidates = args.font
    if not candidates:
        roots = [Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts',
                 Path(os.environ.get('LOCALAPPDATA', '.')) / 'Microsoft/Windows/Fonts']
        names = ['msyh.ttc', 'simkai.ttf', 'simsun.ttc', '思源宋体 CN Medium.otf', '苏新诗柳楷简.ttf']
        candidates = [root / name for root in roots for name in names if (root / name).is_file()]
    if not candidates:
        parser.error('Supply a Chinese font file with --font.')
    fonts = [(path, ImageFont.truetype(str(path), 44)) for path in candidates]
    width = max(int(max(font.getlength(args.text), font.font_variant(size=21).getlength(path.name)))
                for path, font in fonts) + 60
    sheet = Image.new('RGB', (width, 112 * len(fonts)), '#f6f3e4')
    draw = ImageDraw.Draw(sheet)
    for i, (path, font) in enumerate(fonts):
        draw.text((24, i * 112 + 5), path.name, font=font.font_variant(size=21), fill='#82463c')
        draw.text((24, i * 112 + 37), args.text, font=font, fill='#173e2e')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.output)


if __name__ == '__main__':
    main()
