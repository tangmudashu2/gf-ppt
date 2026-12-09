"""Inventory editable source content in presentation order, including notes."""
import argparse
import json
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE


def inventory(shapes):
    for shape in shapes:
        item = {"name": shape.name, "type": str(shape.shape_type)}
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            item['children'] = list(inventory(shape.shapes))
        elif shape.has_table:
            item['rows'] = [[cell.text for cell in row.cells] for row in shape.table.rows]
        elif shape.has_text_frame and shape.text.strip():
            item['text'] = shape.text
        else:
            item['review_visually'] = True
        yield item


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    slides = []
    for number, slide in enumerate(Presentation(args.input).slides, 1):
        notes = slide.notes_slide.notes_text_frame if slide.has_notes_slide else None
        slides.append({'page': number, 'objects': list(inventory(slide.shapes)),
                       'notes': notes.text if notes is not None else ''})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(slides, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
