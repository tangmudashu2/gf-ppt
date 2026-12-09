"""Remove border-connected white, retaining enclosed pale illustration details."""
import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageOps


def cutout(source, threshold, clean_holes, hole_seeds):
    original = Image.open(source).convert('RGBA')
    rgb = np.asarray(original.convert('RGB'))
    white = rgb.min(axis=2) >= threshold
    _, labels, stats, _ = cv2.connectedComponentsWithStats(white.astype('uint8'), connectivity=4)
    border = np.unique(np.concatenate((labels[0], labels[-1], labels[:, 0], labels[:, -1])))
    remove = np.isin(labels, border[border != 0])
    for x, y in hole_seeds:
        if not (0 <= y < labels.shape[0] and 0 <= x < labels.shape[1]) or labels[y, x] == 0:
            raise ValueError(f'Hole seed ({x}, {y}) must be on white background in the original image.')
        remove |= labels == labels[y, x]
    if clean_holes:
        # Small enclosed gaps only. A white flower may also match; inspect before use.
        small = stats[:, cv2.CC_STAT_AREA] <= max(12, int(white.size * 0.0003))
        small[0] = False
        remove |= small[labels] & (rgb.min(axis=2) >= 249)
    inside = (~remove).astype('uint8')
    alpha = cv2.GaussianBlur(inside.astype('float32'), (3, 3), 0.65) * inside
    color = (rgb.astype('float32') - 255 * (1 - alpha[:, :, None])) / np.maximum(alpha[:, :, None], 0.01)
    result = Image.fromarray(np.uint8(np.clip(color, 0, 255)))
    result.putalpha(Image.fromarray(np.uint8(alpha * np.asarray(original.getchannel('A')))))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--dir', type=Path)
    parser.add_argument('--qa-sheet', type=Path)
    parser.add_argument('--trim', action='store_true')
    parser.add_argument('--pine-clean', action='store_true')
    parser.add_argument('--hole', type=int, nargs=2, action='append', default=[], metavar=('X', 'Y'),
                        help='Remove a white enclosed gap containing this original pixel, repeatable')
    parser.add_argument('--threshold', type=int, choices=range(1, 256), metavar='1..255', default=242)
    args = parser.parse_args()
    if args.qa_sheet and args.dir:
        images = sorted(p for p in args.dir.glob('*.png') if p.resolve() != args.qa_sheet.resolve())
        if not images:
            parser.error('No PNG files found for review.')
        sheet = Image.new('RGB', (720, 178 * ((len(images) + 2) // 3)), '#17382c')
        draw = ImageDraw.Draw(sheet)
        for i, path in enumerate(images):
            pic = ImageOps.contain(Image.open(path).convert('RGBA'), (224, 142))
            x, y = i % 3 * 240 + 8, i // 3 * 178 + 6
            sheet.paste(pic, (x, y), pic)
            draw.text((x, y + 145), str(i + 1), fill='white')
            print(i + 1, path.name)
        args.qa_sheet.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(args.qa_sheet)
    elif args.input and args.output:
        result = cutout(args.input, args.threshold, args.pine_clean, args.hole)
        bounds = result.getchannel('A').getbbox()
        if not bounds:
            parser.error('Empty cutout. Check the source and threshold.')
        args.output.parent.mkdir(parents=True, exist_ok=True)
        (result.crop(bounds) if args.trim else result).save(args.output, 'PNG')
    else:
        parser.error('Use --input and --output, or --dir and --qa-sheet.')


if __name__ == '__main__':
    main()
