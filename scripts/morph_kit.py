"""Build native object-Morph slides from ordered scenes. Coordinates are in inches."""
import argparse
import json
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt


def transition(slide, duration, hold, first):
    ns = {'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
          'mc': 'http://schemas.openxmlformats.org/markup-compatibility/2006',
          'p159': 'http://schemas.microsoft.com/office/powerpoint/2015/09/main',
          'p14': 'http://schemas.microsoft.com/office/powerpoint/2010/main'}
    attrs = {'advClick': '1'}
    if hold is not None:
        attrs['advTm'] = str(int(hold))
    if first:
        root = etree.Element(qn('p:transition'), attrib=attrs, nsmap=ns)
    else:
        root = etree.Element('{%s}AlternateContent' % ns['mc'], nsmap=ns)
        choice = etree.SubElement(root, '{%s}Choice' % ns['mc'], Requires='p159')
        trans = etree.SubElement(choice, qn('p:transition'), attrib=attrs)
        trans.set('{%s}dur' % ns['p14'], str(int(duration)))
        etree.SubElement(trans, '{%s}morph' % ns['p159'], option='byObject')
        fallback = etree.SubElement(root, '{%s}Fallback' % ns['mc'])
        etree.SubElement(etree.SubElement(fallback, qn('p:transition'), attrib=attrs), qn('p:fade'))
    slide._element.insert_element_before(root, 'p:timing', 'p:extLst')


def place(slide, obj, base, size, edge=None):
    x, y, w, h = obj['box']
    if edge == 'left':
        x = -w - 0.2
    elif edge == 'right':
        x = size[0] + 0.2
    elif edge == 'top':
        y = -h - 0.2
    elif edge == 'bottom':
        y = size[1] + 0.2
    elif edge is not None:
        raise ValueError(f'Unknown edge {edge}')
    box = tuple(Inches(v) for v in (x, y, w, h))
    if 'image' in obj:
        shape = slide.shapes.add_picture(str(base / obj['image']), *box)
    else:
        shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, *box)
        shape.line.fill.background()
        if obj.get('fill'):
            shape.fill.solid()
            shape.fill.fore_color.rgb = RGBColor.from_string(obj['fill'])
        else:
            shape.fill.background()
        frame = shape.text_frame
        frame.word_wrap = True
        frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        if obj.get('vertical'):
            frame._txBody.bodyPr.set('vert', 'eaVert')
        frame.text = obj.get('text', '')
        for p in frame.paragraphs:
            p.alignment = PP_ALIGN.LEFT if obj.get('vertical') else PP_ALIGN.CENTER
            for run in p.runs:
                run.font.name = obj.get('font', '微软雅黑')
                run.font.size = Pt(obj.get('pt', 26))
                run.font.color.rgb = RGBColor.from_string(obj.get('color', 'FFF9E8'))
                etree.SubElement(run._r.get_or_add_rPr(), qn('a:ea'), typeface=run.font.name)
    shape.name = '!!' + obj['id']


def build(config, base, output):
    size = config.get('size', [13.33333, 7.5])
    prs = Presentation()
    prs.slide_width, prs.slide_height = map(Inches, size)
    scenes = config['scenes']
    if not scenes:
        raise ValueError('At least one scene is required.')
    states = []
    for scene in scenes:
        objects = scene.get('objects', [])
        state = {obj['id']: obj for obj in objects}
        if len(state) != len(objects):
            raise ValueError('Duplicate object id in a scene.')
        states.append(state)
    for i, scene in enumerate(scenes):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        fill = slide.background.fill
        fill.solid()
        fill.fore_color.rgb = RGBColor.from_string(scene.get('bg', config.get('bg', '16382D')))
        prev = states[i - 1] if i else {}
        following = states[i + 1] if i + 1 < len(states) else {}
        # Missing on this slide but present on either neighbor: one offstage counterpart.
        for key in dict.fromkeys([*prev, *following]):
            if key not in states[i]:
                obj = following[key] if key in following else prev[key]
                edge = obj.get('enter', 'left') if key in following else obj.get('exit', 'right')
                place(slide, obj, base, size, edge)
        for obj in states[i].values():
            place(slide, obj, base, size)
        transition(slide, scene.get('duration_ms', 1050), scene.get('hold_ms'), i == 0)
    output.parent.mkdir(parents=True, exist_ok=True)
    prs.save(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('storyboard', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    build(json.loads(args.storyboard.read_text(encoding='utf-8-sig')), args.storyboard.parent, args.output)


if __name__ == '__main__':
    main()
