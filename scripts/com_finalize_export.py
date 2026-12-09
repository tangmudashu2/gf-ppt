"""Export an editable PowerPoint copy, slide PNGs and a native playback MP4 on Windows."""
import argparse
import time
from pathlib import Path


def add_pins(slide, count):
    shapes = {shape.Name: shape for shape in slide.Shapes}
    for i in range(count):
        for role in ('line', 'dot', 'box', 'txt'):
            name = f'anim_pin_{role}_{i}'
            shape = shapes.get(name) or shapes.get('!!' + name)
            if shape is None:
                raise ValueError(f'Missing named shape {name}')
            line = role == 'line'
            effect = slide.TimeLine.MainSequence.AddEffect(shape, 22 if line else 10, 0, 3 if line and i else 2)
            effect.Timing.Duration = 0.30
            effect.Timing.TriggerDelayTime = 0.1 if line else 0.15
            if line:
                effect.EffectParameters.Direction = 1  # msoAnimDirectionUp


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('input', 'output-pptx', 'output-mp4', 'qa-dir'):
        parser.add_argument('--' + key, required=True, type=Path)
    parser.add_argument('--rain-video', type=Path)
    parser.add_argument('--rain-slide', type=int, default=1)
    parser.add_argument('--grow-pins-slide', type=int)
    parser.add_argument('--grow-pins-count', type=int, default=5)
    parser.add_argument('--timeout', type=float, default=600)
    args = parser.parse_args()
    if args.output_pptx.resolve() == args.input.resolve():
        parser.error('Choose a separate destination from the source.')
    if args.output_pptx.exists() or args.output_mp4.exists() or (args.qa_dir.exists() and any(args.qa_dir.iterdir())):
        parser.error('Use fresh output names and an empty PNG directory.')
    import win32com.client
    args.qa_dir.mkdir(parents=True, exist_ok=True)
    for path in (args.output_pptx, args.output_mp4):
        path.parent.mkdir(parents=True, exist_ok=True)
    app = win32com.client.DispatchEx('PowerPoint.Application')
    prs = None
    try:
        prs = app.Presentations.Open(str(args.input.resolve()), ReadOnly=True, WithWindow=False)
        w, h = prs.PageSetup.SlideWidth, prs.PageSetup.SlideHeight
        if args.rain_video:
            slide = prs.Slides(args.rain_slide)
            video = slide.Shapes.AddMediaObject2(str(args.rain_video.resolve()), False, True, 0, 0, w, h)
            video.ZOrder(1)
            video.MediaFormat.Muted = True
            play = video.AnimationSettings.PlaySettings
            play.PlayOnEntry = True
            play.LoopUntilStopped = True
            for effect in slide.TimeLine.MainSequence:
                if effect.Shape.Id == video.Id:
                    effect.Timing.TriggerType = 2
        if args.grow_pins_slide:
            add_pins(prs.Slides(args.grow_pins_slide), args.grow_pins_count)
        prs.SaveCopyAs(str(args.output_pptx.resolve()), 24)
        for i in range(1, prs.Slides.Count + 1):
            prs.Slides(i).Export(str((args.qa_dir / f'slide_{i:03d}.png').resolve()), 'PNG', round(1080*w/h), 1080)
        prs.CreateVideo(str(args.output_mp4.resolve()), True, 3, 720, 30, 85)
        deadline = time.monotonic() + args.timeout
        while time.monotonic() < deadline:
            status = prs.CreateVideoStatus
            if status == 3 and args.output_mp4.is_file() and args.output_mp4.stat().st_size:
                return
            if status == 4:
                raise RuntimeError('PowerPoint video export failed.')
            time.sleep(1)
        raise TimeoutError('PowerPoint did not finish video export before timeout.')
    finally:
        if prs is not None:
            prs.Saved = True
            prs.Close()
        if app.Presentations.Count == 0:
            app.Quit()


if __name__ == '__main__':
    main()
