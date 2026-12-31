#!/usr/bin/env python3
"""
Enterprise PDF generator for CargoMind RAG Knowledge Documents.

Converts all Markdown SOP and Reference documents under documents/sop/ and
documents/reference/ into professionally styled PDFs under documents/pdf/
using ReportLab.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    HRFlowable,
    ListFlowable,
    ListItem,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

BASE_DIR = Path(__file__).resolve().parent.parent
PDF_DIR = BASE_DIR / "documents" / "pdf"
RAG_MANIFEST = BASE_DIR / "rag_manifest.json"

# Enterprise palette: Deep Navy, Steel Blue, Teal Accent, Soft Slate
NAVY = colors.HexColor("#0F2942")
TEAL = colors.HexColor("#0E7C7B")
SLATE = colors.HexColor("#334155")
MUTED = colors.HexColor("#64748B")
BORDER = colors.HexColor("#CBD5E1")
ROW_ALT = colors.HexColor("#F1F5F9")
CALLOUT_BG = colors.HexColor("#EBF5F5")
BANNER_SUB = colors.HexColor("#CFE4E4")


class NumberedDocCanvas(canvas.Canvas):
    """Canvas adding crisp running header, footer, and Page X of Y numbering."""

    def __init__(self, *args: Any, doc_meta: dict[str, Any] | None = None, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict[str, Any]] = []
        self.doc_meta = doc_meta or {}

    def showPage(self) -> None:
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self) -> None:
        total_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_chrome(total_pages)
            super().showPage()
        super().save()

    def _draw_chrome(self, total_pages: int) -> None:
        width, height = letter
        page_num = self._pageNumber
        doc_id = self.doc_meta.get("document_id", "")
        version = self.doc_meta.get("version", "")
        title = self.doc_meta.get("title", "")

        self.saveState()

        # Subtle header on pages > 1
        if page_num > 1:
            self.setStrokeColor(BORDER)
            self.setLineWidth(0.6)
            self.line(0.65 * inch, height - 0.52 * inch, width - 0.65 * inch, height - 0.52 * inch)
            self.setFont("Helvetica-Bold", 8)
            self.setFillColor(NAVY)
            self.drawString(0.65 * inch, height - 0.44 * inch, "CARGOMIND LOGISTICS OPERATIONS")
            self.setFont("Helvetica", 8)
            self.setFillColor(MUTED)
            self.drawRightString(width - 0.65 * inch, height - 0.44 * inch, f"{doc_id}  |  {title}  (v{version})")

        # Footer on all pages
        self.setStrokeColor(BORDER)
        self.setLineWidth(0.6)
        self.line(0.65 * inch, 0.56 * inch, width - 0.65 * inch, 0.56 * inch)
        self.setFont("Helvetica", 7.5)
        self.setFillColor(MUTED)
        self.drawString(
            0.65 * inch,
            0.38 * inch,
            "Synthetic Prototype Document — Independent Demo (Not a Damco Policy)  |  INTERNAL",
        )
        self.drawRightString(width - 0.65 * inch, 0.38 * inch, f"Page {page_num} of {total_pages}")
        self.restoreState()


def normalize_glyphs(text: str) -> str:
    """Replace Unicode symbols unsupported by standard Helvetica with clean ASCII equivalents."""
    replacements = {
        "→": "->",
        "←": "<-",
        "↔": "<->",
        "–": "-",
        "—": "--",
        "“": '"',
        "”": '"',
        "‘": "'",
        "’": "'",
        "•": "-",
        "×": "x",
        "≤": "<=",
        "≥": ">=",
        "≠": "!=",
        "°": " deg ",
        "®": "(R)",
        "₂": "2",
        "\\$": "$",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text


def md_inline_to_xml(text: str, on_dark: bool = False) -> str:
    """Convert inline Markdown (**bold**, *italic*, `code`) into ReportLab XML."""
    text = normalize_glyphs(text.strip())
    code_color = "#CFE4E4" if on_dark else "#0E7C7B"
    # Replace backtick code spans with safe placeholders first
    code_tokens: list[str] = []

    def _stash_code(match: re.Match[str]) -> str:
        inner = escape(match.group(1))
        idx = len(code_tokens)
        code_tokens.append(f'<font name="Courier" size="8.3" color="{code_color}">{inner}</font>')
        return f"\x00CODE{idx}\x00"

    work = re.sub(r"`([^`]+)`", _stash_code, text)
    work = escape(work)
    # Apply bold **...** and italic *...* cleanly even when wrapping code placeholders
    work = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", work)
    work = re.sub(r"(?<!\*)\*([^*\n]+?)\*(?!\*)", r"<i>\1</i>", work)
    for idx, tok in enumerate(code_tokens):
        work = work.replace(f"\x00CODE{idx}\x00", tok)
    return work


def build_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "banner_kicker": ParagraphStyle(
            "banner_kicker",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.5,
            leading=11,
            textColor=BANNER_SUB,
            spaceAfter=4,
        ),
        "banner_title": ParagraphStyle(
            "banner_title",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=19,
            leading=23,
            textColor=colors.white,
            alignment=TA_LEFT,
            spaceAfter=4,
        ),
        "banner_sub": ParagraphStyle(
            "banner_sub",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=BANNER_SUB,
        ),
        "h2": ParagraphStyle(
            "h2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12.5,
            leading=16,
            textColor=NAVY,
            spaceBefore=13,
            spaceAfter=5,
            keepWithNext=True,
        ),
        "h3": ParagraphStyle(
            "h3",
            parent=base["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=10.5,
            leading=13.5,
            textColor=TEAL,
            spaceBefore=9,
            spaceAfter=4,
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "body",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.2,
            leading=13.2,
            textColor=SLATE,
            spaceAfter=5,
        ),
        "bullet": ParagraphStyle(
            "bullet",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.0,
            leading=12.8,
            textColor=SLATE,
            leftIndent=14,
            firstLineIndent=-8,
            spaceAfter=3,
        ),
        "callout": ParagraphStyle(
            "callout",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.6,
            leading=12.2,
            textColor=NAVY,
        ),
        "th": ParagraphStyle(
            "th",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.0,
            leading=10.2,
            textColor=colors.white,
            alignment=TA_LEFT,
        ),
        "td": ParagraphStyle(
            "td",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.9,
            leading=10.2,
            textColor=SLATE,
            alignment=TA_LEFT,
        ),
        "meta_k": ParagraphStyle(
            "meta_k",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.2,
            leading=10.5,
            textColor=NAVY,
        ),
        "meta_v": ParagraphStyle(
            "meta_v",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.2,
            leading=10.5,
            textColor=SLATE,
        ),
    }


def make_banner(meta: dict[str, Any], styles: dict[str, ParagraphStyle], content_width: float) -> Table:
    doc_type = "STANDARD OPERATING PROCEDURE" if meta["source_type"] == "sop" else (
        "ENTERPRISE POLICY" if meta["source_type"] == "policy" else "OPERATIONAL REFERENCE GUIDE"
    )
    kicker = f"CARGOMIND LOGISTICS OPERATIONS  |  {doc_type}"
    sub = f"Document ID: {meta['document_id']}   •   Version: {meta['version']}   •   Effective: {meta['effective_date']}   •   Category: {meta['category']}"
    inner = [
        [Paragraph(escape(kicker), styles["banner_kicker"])],
        [Paragraph(escape(normalize_glyphs(meta["title"])), styles["banner_title"])],
        [Paragraph(escape(normalize_glyphs(sub)), styles["banner_sub"])],
    ]
    tbl = Table(inner, colWidths=[content_width])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("LINEBELOW", (0, -1), (-1, -1), 3.5, TEAL),
        ("LEFTPADDING", (0, 0), (-1, -1), 16),
        ("RIGHTPADDING", (0, 0), (-1, -1), 16),
        ("TOPPADDING", (0, 0), (0, 0), 14),
        ("BOTTOMPADDING", (0, -1), (0, -1), 13),
        ("TOPPADDING", (0, 1), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -2), 2),
    ]))
    return tbl


def parse_md_table(lines: list[str]) -> tuple[list[str], list[list[str]]]:
    def split_row(ln: str) -> list[str]:
        s = ln.strip()
        if s.startswith("|"):
            s = s[1:]
        if s.endswith("|"):
            s = s[:-1]
        return [c.strip() for c in s.split("|")]

    header = split_row(lines[0])
    rows = []
    for ln in lines[1:]:
        cells = split_row(ln)
        if all(re.match(r"^:?-+:?$", c.strip()) for c in cells if c.strip()):
            continue
        # Pad/trim to header length
        while len(cells) < len(header):
            cells.append("")
        rows.append(cells[: len(header)])
    return header, rows


def build_styled_table(
    header: list[str],
    rows: list[list[str]],
    styles: dict[str, ParagraphStyle],
    content_width: float,
    is_meta_table: bool = False,
) -> Table:
    ncols = len(header)
    if is_meta_table and ncols == 2:
        col_widths = [content_width * 0.28, content_width * 0.72]
        data = [[Paragraph("Field", styles["th"]), Paragraph("Control Value", styles["th"])]]
        for r in rows:
            data.append([Paragraph(md_inline_to_xml(r[0]), styles["meta_k"]), Paragraph(md_inline_to_xml(r[1]), styles["meta_v"])])
    else:
        # Proportional widths weighted by max content length (clamped)
        raw_lens = []
        for ci in range(ncols):
            max_len = max([len(header[ci])] + [len(r[ci]) for r in rows] + [8])
            raw_lens.append(min(max(max_len, 10), 48))
        total = sum(raw_lens)
        col_widths = [content_width * (l / total) for l in raw_lens]
        data = [[Paragraph(md_inline_to_xml(h, on_dark=True), styles["th"]) for h in header]]
        for r in rows:
            data.append([Paragraph(md_inline_to_xml(c), styles["td"]) for c in r])

    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), TEAL if is_meta_table else NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
    ]
    for ri in range(1, len(data)):
        if ri % 2 == 0:
            style_cmds.append(("BACKGROUND", (0, ri), (-1, ri), ROW_ALT))
    tbl.setStyle(TableStyle(style_cmds))
    return tbl


def make_callout(text: str, styles: dict[str, ParagraphStyle], content_width: float) -> Table:
    tbl = Table([[Paragraph(md_inline_to_xml(text), styles["callout"])]], colWidths=[content_width])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CALLOUT_BG),
        ("LINEBEFORE", (0, 0), (0, -1), 3.0, TEAL),
        ("BOX", (0, 0), (-1, -1), 0.4, BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return tbl


def render_markdown_to_pdf(md_path: Path, pdf_path: Path, meta: dict[str, Any]) -> None:
    content_width = letter[0] - 1.3 * inch
    styles = build_styles()
    story: list[Any] = [make_banner(meta, styles, content_width), Spacer(1, 10)]

    lines = md_path.read_text(encoding="utf-8").splitlines()
    i = 0
    seen_first_h1 = False
    first_table_seen = False

    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()

        if not stripped:
            i += 1
            continue

        # Skip initial H1 because it's already rendered in the Navy Banner
        if stripped.startswith("# ") and not seen_first_h1:
            seen_first_h1 = True
            i += 1
            continue

        if stripped == "---":
            story.append(Spacer(1, 4))
            story.append(HRFlowable(width="100%", thickness=0.6, color=BORDER, spaceBefore=2, spaceAfter=6))
            i += 1
            continue

        if stripped.startswith("## "):
            hdr_tbl = Table(
                [[Paragraph(md_inline_to_xml(stripped[3:]), styles["h2"])]],
                colWidths=[content_width],
            )
            hdr_tbl.setStyle(TableStyle([
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("LINEBELOW", (0, 0), (-1, -1), 0.9, TEAL),
            ]))
            hdr_tbl.keepWithNext = True
            story.append(hdr_tbl)
            i += 1
            continue

        if stripped.startswith("### "):
            story.append(Paragraph(md_inline_to_xml(stripped[4:]), styles["h3"]))
            i += 1
            continue

        # Blockquote -> styled callout box
        if stripped.startswith(">"):
            q_lines = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                q_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            story.append(Spacer(1, 3))
            story.append(make_callout(" ".join(q_lines), styles, content_width))
            story.append(Spacer(1, 6))
            continue

        # Markdown table
        if stripped.startswith("|") and "|" in stripped[1:]:
            t_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                t_lines.append(lines[i])
                i += 1
            header, rows = parse_md_table(t_lines)
            if rows:
                is_meta = (not first_table_seen and len(header) == 2 and header[0].lower() == "field")
                first_table_seen = True
                story.append(Spacer(1, 3))
                story.append(build_styled_table(header, rows, styles, content_width, is_meta_table=is_meta))
                story.append(Spacer(1, 7))
            continue

        # Bulleted or checklist item
        if re.match(r"^-\s+\[[ xX]\]\s+", stripped):
            checked = "[x]" in stripped.lower()
            prefix = "[X] " if checked else "[ ] "
            text = re.sub(r"^-\s+\[[ xX]\]\s+", "", stripped)
            story.append(Paragraph(f'<font name="Courier" color="#0E7C7B"><b>{prefix}</b></font>' + md_inline_to_xml(text), styles["bullet"]))
            i += 1
            continue

        if re.match(r"^[-*]\s+", stripped):
            text = re.sub(r"^[-*]\s+", "", stripped)
            story.append(Paragraph("• " + md_inline_to_xml(text), styles["bullet"]))
            i += 1
            continue

        # Numbered item
        num_m = re.match(r"^(\d+)\.\s+(.*)$", stripped)
        if num_m:
            story.append(Paragraph(f"<b>{num_m.group(1)}.</b> " + md_inline_to_xml(num_m.group(2)), styles["bullet"]))
            i += 1
            continue

        # Regular paragraph (merge consecutive plain lines)
        p_lines = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if not nxt or nxt.startswith(("#", ">", "|", "-", "---")) or re.match(r"^\d+\.\s+", nxt):
                break
            p_lines.append(nxt)
            i += 1
        story.append(Paragraph(md_inline_to_xml(" ".join(p_lines)), styles["body"]))

    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.72 * inch,
        bottomMargin=0.74 * inch,
        title=meta["title"],
        author="CargoMind Logistics Operations (Synthetic Prototype)",
        subject=f"{meta['document_id']} - {meta['category']}",
    )
    doc.build(
        story,
        canvasmaker=lambda *args, **kwargs: NumberedDocCanvas(*args, doc_meta=meta, **kwargs),
    )


def main() -> None:
    manifest = json.loads(RAG_MANIFEST.read_text(encoding="utf-8"))
    count = 0
    for entry in manifest["documents"]:
        md_path = BASE_DIR / entry["filename"]
        pdf_path = BASE_DIR / entry["pdf_filename"]
        render_markdown_to_pdf(md_path, pdf_path, entry)
        count += 1
    print(f"Generated {count} formatted PDF documents in {PDF_DIR}")


if __name__ == "__main__":
    main()
