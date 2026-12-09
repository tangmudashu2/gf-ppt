"""Generate lesson-specific themed paper, plaques, ink wash, seals, and an optional looping ambient intro video."""
import argparse
import math
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps


# theme_name: (paper_rgb, stage_ink_rgb, accent_rgb, gold_rgb)
THEMES = {
    'emerald':   ((218, 221, 192), (27, 63, 45),   (36, 82, 41),   (232, 200, 122)),
    'dunhuang':  ((239, 224, 190), (42, 20, 16),   (126, 35, 24),  (234, 184, 94)),
    'ink':       ((227, 226, 218), (36, 48, 56),   (56, 74, 86),   (212, 192, 148)),
    'vermilion': ((238, 224, 199), (97, 43, 40),   (142, 46, 36),  (234, 192, 114)),
    'indigo':    ((219, 228, 226), (31, 62, 82),   (42, 88, 112),  (220, 196, 136)),
}


def texture(width, height, color, rng):
    grain = rng.normal(0, 1.8, (height, width))
    coarse = cv2.resize(rng.normal(0, 3.2, (15, 28)), (width, height), interpolation=cv2.INTER_CUBIC)
    return Image.fromarray(np.uint8(np.clip(np.array(color) + (grain + coarse)[:, :, None], 0, 255)))


def ambient_video(background, target, seconds, style, accent_rgb, gold_rgb, rng):
    base = np.asarray(background.resize((960, 540)), dtype=np.uint8)
    frames = max(1, round(seconds * 30))
    command = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pixel_format', 'rgb24',
               '-video_size', '960x540', '-framerate', '30', '-i', '-', '-an', '-c:v', 'libx264',
               '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(target)]

    if style == 'rain':
        drops = rng.integers([0, 0], [960, 540], (220, 2))
    elif style == 'embers':
        motes = np.column_stack([
            rng.uniform(0, 960, 140),
            rng.uniform(0, 540, 140),
            rng.uniform(1.6, 5.2, 140),
            rng.uniform(0.6, 1.8, 140),
            rng.uniform(0, 2 * math.pi, 140),
        ])
        yy, xx = np.mgrid[0:540, 0:960]
        glow_mask = np.exp(-((xx - 480) ** 2 / (2 * 420 ** 2) + (yy - 360) ** 2 / (2 * 230 ** 2)))
    elif style == 'snow':
        flakes = np.column_stack([
            rng.uniform(0, 960, 160),
            rng.uniform(0, 540, 160),
            rng.uniform(1.5, 4.0, 160),
            rng.uniform(0, 2 * math.pi, 160),
        ])
    else:  # mist
        yy, xx = np.mgrid[0:540, 0:960]
        mist_a = np.sin(xx / 110.0) * np.cos(yy / 85.0)

    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        try:
            for step in range(frames):
                t = step / max(1, frames)
                if style == 'rain':
                    layer = base.copy()
                    for x, origin in drops:
                        y = int((origin + 540 * t) % 540)
                        cv2.line(layer, (int(x), y), (int(x) - 2, y + 10), (176, 191, 168), 1, cv2.LINE_AA)
                    frame = cv2.addWeighted(layer, 0.24, base, 0.76, 0)
                elif style == 'embers':
                    # Warm crimson-gold cloud glow + rising luminous golden dust motes
                    pulse = 0.22 + 0.08 * math.sin(2 * math.pi * t)
                    frame = base.astype(np.float32)
                    gold_arr = np.array(gold_rgb, dtype=np.float32)
                    acc_arr = np.array(accent_rgb, dtype=np.float32)
                    frame = frame + glow_mask[:, :, None] * (acc_arr * 0.45 + gold_arr * pulse)
                    frame = np.clip(frame, 0, 255).astype(np.uint8)
                    glow = np.zeros_like(frame)
                    for mx, my, rad, spd, ph in motes:
                        px = int((mx + 42 * math.sin(2 * math.pi * t + ph)) % 960)
                        py = int((my - 260 * spd * t) % 540)
                        twinkle = 0.55 + 0.45 * math.sin(4 * math.pi * t + ph)
                        col = tuple(int(min(255, c * twinkle)) for c in gold_rgb)
                        cv2.circle(glow, (px, py), max(1, int(rad)), col, -1, cv2.LINE_AA)
                    glow_blur = cv2.GaussianBlur(glow, (0, 0), 3.2)
                    frame = cv2.addWeighted(frame, 1.0, glow_blur, 0.85, 0)
                    frame = cv2.addWeighted(frame, 1.0, glow, 0.75, 0)
                elif style == 'snow':
                    layer = base.copy()
                    for fx, fy, rad, ph in flakes:
                        px = int((fx + 35 * math.sin(2 * math.pi * t + ph)) % 960)
                        py = int((fy + 320 * t) % 540)
                        cv2.circle(layer, (px, py), max(1, int(rad)), (242, 245, 248), -1, cv2.LINE_AA)
                    frame = cv2.addWeighted(layer, 0.42, base, 0.58, 0)
                else:  # mist
                    shift = int(960 * t)
                    wave = np.roll(mist_a, shift, axis=1)
                    alpha = np.clip((wave + 1.0) * 0.14, 0, 0.28)[:, :, None]
                    tint = np.array([235, 232, 220], dtype=np.float32)
                    frame = np.clip(base * (1 - alpha) + tint * alpha, 0, 255).astype(np.uint8)
                encoder.stdin.write(frame.tobytes())
        finally:
            encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError(f'ffmpeg failed to encode the {style} ambient plate.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--theme', choices=THEMES, default='emerald')
    parser.add_argument('--landscape', type=Path)
    parser.add_argument('--font', type=Path, help='Chinese font file for optional four-character seals')
    parser.add_argument('--seals', default='', help='Four characters per seal, comma-separated')
    parser.add_argument('--ambient', choices=['rain', 'embers', 'snow', 'mist'], default='rain',
                        help='Ambient intro video style tailored to the lesson theme')
    parser.add_argument('--ambient-seconds', '--rain-seconds', dest='ambient_seconds', type=float, default=0)
    args = parser.parse_args()
    seals = [s.strip() for s in args.seals.split(',') if s.strip()]
    if seals and (not args.font or any(len(s) != 4 for s in seals)):
        parser.error('Seals require --font and four characters each.')
    if args.ambient_seconds < 0:
        parser.error('Ambient duration must be non-negative.')
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(42)
    paper, ink, accent, gold = THEMES[args.theme]
    texture(1920, 1080, paper, rng).save(out / 'paper.png')
    stage = texture(1280, 720, ink, rng)
    stage.save(out / 'stage.png')
    plaque = texture(360, 960, paper, rng).convert('RGBA')
    mask = Image.new('L', plaque.size, 0)
    border = ImageDraw.Draw(mask)
    border.rounded_rectangle((15, 56, 345, 904), 40, fill=255)
    border.rounded_rectangle((56, 16, 304, 944), 36, fill=255)
    plaque.putalpha(mask)
    ImageDraw.Draw(plaque).rounded_rectangle((31, 72, 329, 888), 29, outline=accent, width=4)
    ImageDraw.Draw(plaque).rounded_rectangle((40, 81, 320, 879), 23, outline=gold, width=2)
    plaque.save(out / 'plaque.png')
    window = ImageOps.fit(Image.open(args.landscape).convert('RGB'), stage.size) if args.landscape else stage.copy()
    y, x = np.ogrid[-1:1:720j, -1:1:1280j]
    noise = cv2.resize(rng.normal(0, 0.065, (22, 33)), stage.size, interpolation=cv2.INTER_CUBIC)
    opacity = np.clip((0.87 - np.hypot(x, y) + noise) * 8, 0, 1)
    window.putalpha(Image.fromarray(np.uint8(255 * opacity)))
    window.save(out / 'ink_window.png')
    for index, text in enumerate(seals, 1):
        image = Image.new('RGBA', (220, 220))
        draw = ImageDraw.Draw(image)
        red = '#A6372C'
        draw.rounded_rectangle((9, 9, 211, 211), radius=12, outline=red, width=8)
        font = ImageFont.truetype(str(args.font), 75)
        for ch, pos in zip(text, [(155, 65), (155, 155), (65, 65), (65, 155)]):
            draw.text(pos, ch, font=font, anchor='mm', fill=red)
        image.save(out / f'seal_{index}.png')
    if args.ambient_seconds:
        fname = 'ambient_rain.mp4' if args.ambient == 'rain' else f'ambient_{args.ambient}.mp4'
        ambient_video(stage, out / fname, args.ambient_seconds, args.ambient, accent, gold, rng)


if __name__ == '__main__':
    main()
