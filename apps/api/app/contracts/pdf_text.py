"""Text layer with per-character boxes from a PDF. Boxes are normalized to the page, top-left origin."""
from __future__ import annotations

from dataclasses import dataclass, field

import pypdfium2 as pdfium

Box = tuple[float, float, float, float]


@dataclass
class PageText:
    page_no: int  # 1-based
    text: str
    char_boxes: list[Box] = field(default_factory=list)

    def bbox_for(self, start: int, end: int) -> Box:
        boxes = self.char_boxes[start:end]
        if not boxes:
            return (0.0, 0.0, 0.0, 0.0)
        return (
            min(b[0] for b in boxes),
            min(b[1] for b in boxes),
            max(b[2] for b in boxes),
            max(b[3] for b in boxes),
        )


def extract_pages(pdf_bytes: bytes) -> list[PageText]:
    pdf = pdfium.PdfDocument(pdf_bytes)
    pages: list[PageText] = []
    try:
        for index in range(len(pdf)):
            page = pdf[index]
            width, height = page.get_width(), page.get_height()
            textpage = page.get_textpage()
            count = textpage.count_chars()
            text = textpage.get_text_range(0, count) if count else ""
            if len(text) != count:
                text = "".join(textpage.get_text_range(c, 1) for c in range(count))
            boxes: list[Box] = []
            for c in range(count):
                left, bottom, right, top = textpage.get_charbox(c)
                boxes.append((left / width, (height - top) / height, right / width, (height - bottom) / height))
            pages.append(PageText(page_no=index + 1, text=text, char_boxes=boxes))
            textpage.close()
            page.close()
    finally:
        pdf.close()
    return pages


def render_page_png(pdf_bytes: bytes, page_no: int, scale: float = 1.6) -> bytes:
    import io

    pdf = pdfium.PdfDocument(pdf_bytes)
    try:
        image = pdf[page_no - 1].render(scale=scale).to_pil()
        buf = io.BytesIO()
        image.save(buf, format="PNG")
        return buf.getvalue()
    finally:
        pdf.close()
