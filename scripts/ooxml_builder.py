#!/usr/bin/env python3
"""
Reusable, zero-external-OOXML-dependency builder for .docx and .pptx files.

Implements all formatting and compatibility rules from references/docx_SKILL.md:
- Explicit A4 page size (11906 x 16838 DXA) with configurable DXA margins
- Dual table widths (w:tblGrid + per-cell w:tcW in DXA, fixed layout)
- ShadingType CLEAR (w:val="clear"), never SOLID
- Proper numbering.xml bullets and numbered lists (no literal bullet chars)
- Separate <w:p> paragraphs (no '\\n' inside <w:t>)
- Explicitly styled Title, Subtitle, Heading1, Heading2, Heading3 (font, spacing, keepNext, outlineLvl)
- Page breaks inside <w:p>, horizontal rules via paragraph bottom border
- Aspect-ratio-preserving PNG embedding via PIL
- Clean ZIP output with zero directory entries
- Widescreen 16:9 PPTX builder with shapes, tables, images, and clickable relative hyperlinks
"""

from __future__ import annotations

import os
import zipfile
from dataclasses import dataclass, field
from typing import Iterable, List, Optional, Sequence, Tuple, Union
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

from PIL import Image

EMU_PER_INCH = 914400
DXA_PER_INCH = 1440
EMU_PER_DXA = EMU_PER_INCH // DXA_PER_INCH  # 635


def xml_escape(text: str) -> str:
    return escape(text, {'"': "&quot;", "'": "&apos;"})


# ============================================================================
# DOCX BUILDER
# ============================================================================

@dataclass
class TextRunSpec:
    text: str
    bold: bool = False
    italic: bool = False
    underline: bool = False
    code: bool = False
    color: Optional[str] = None
    size_half_pt: Optional[int] = None
    font: Optional[str] = None
    superscript: bool = False
    subscript: bool = False


RunInput = Union[str, TextRunSpec, Sequence[Union[str, TextRunSpec]]]


def _normalize_runs(content: RunInput) -> List[TextRunSpec]:
    if isinstance(content, str):
        return [TextRunSpec(text=content)]
    if isinstance(content, TextRunSpec):
        return [content]
    out: List[TextRunSpec] = []
    for item in content:
        if isinstance(item, str):
            out.append(TextRunSpec(text=item))
        else:
            out.append(item)
    return out


class DocxBuilder:
    """Constructs a clean, Word/LibreOffice/Google-Docs compatible .docx archive."""

    def __init__(
        self,
        title: str = "Case Study 73 Report",
        author: str = "DSA-II Case Study 73 Team",
        header_text: str = "Case Study No. 73: Longest Palindromic Substring Investigation",
        footer_left: str = "DSA-II | B.Tech CSE (Sem III, Sprint II)",
        page_width_dxa: int = 11906,   # A4 width
        page_height_dxa: int = 16838,  # A4 height
        margin_top_dxa: int = 1152,    # 0.8 in
        margin_bottom_dxa: int = 1152, # 0.8 in
        margin_left_dxa: int = 1152,   # 0.8 in
        margin_right_dxa: int = 1152,  # 0.8 in
        body_font: str = "Georgia",
        heading_font: str = "Georgia",
        sans_font: str = "Calibri",
        code_font: str = "Menlo",
        accent_hex: str = "800000",
    ) -> None:
        self.title = title
        self.author = author
        self.header_text = header_text
        self.footer_left = footer_left
        self.page_width_dxa = page_width_dxa
        self.page_height_dxa = page_height_dxa
        self.margin_top_dxa = margin_top_dxa
        self.margin_bottom_dxa = margin_bottom_dxa
        self.margin_left_dxa = margin_left_dxa
        self.margin_right_dxa = margin_right_dxa
        self.body_font = body_font
        self.heading_font = heading_font
        self.sans_font = sans_font
        self.code_font = code_font
        self.accent_hex = accent_hex

        self.body_xml: List[str] = []
        self.media_files: List[Tuple[str, bytes]] = []  # (zip_rel_path e.g. media/image1.png, bytes)
        self._next_docpr_id = 1
        self._next_rid = 6  # rId1..5 reserved for styles, numbering, settings, header, footer

    @property
    def content_width_dxa(self) -> int:
        return self.page_width_dxa - self.margin_left_dxa - self.margin_right_dxa

    def _render_runs(self, runs: Sequence[TextRunSpec], default_font: Optional[str] = None,
                     default_size_half_pt: Optional[int] = None, default_color: Optional[str] = None) -> str:
        parts: List[str] = []
        for r in runs:
            # Strip accidental newlines by turning them into spaces (callers should use separate paragraphs)
            txt = r.text.replace("\r\n", " ").replace("\n", " ")
            rpr_bits: List[str] = []
            font = r.font or (self.code_font if r.code else default_font)
            if font:
                rpr_bits.append(
                    f'<w:rFonts w:ascii="{xml_escape(font)}" w:hAnsi="{xml_escape(font)}" '
                    f'w:cs="{xml_escape(font)}" w:eastAsia="{xml_escape(font)}"/>'
                )
            if r.bold:
                rpr_bits.append("<w:b/><w:bCs/>")
            if r.italic:
                rpr_bits.append("<w:i/><w:iCs/>")
            if r.underline:
                rpr_bits.append('<w:u w:val="single"/>')
            color = r.color or default_color
            if color:
                rpr_bits.append(f'<w:color w:val="{color}"/>')
            sz = r.size_half_pt or (17 if r.code else default_size_half_pt)
            if sz:
                rpr_bits.append(f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>')
            if r.code:
                rpr_bits.append('<w:shd w:val="clear" w:color="auto" w:fill="F3F4F6"/>')
            if r.superscript:
                rpr_bits.append('<w:vertAlign w:val="superscript"/>')
            elif r.subscript:
                rpr_bits.append('<w:vertAlign w:val="subscript"/>')

            rpr = f"<w:rPr>{''.join(rpr_bits)}</w:rPr>" if rpr_bits else ""
            parts.append(f'<w:r>{rpr}<w:t xml:space="preserve">{xml_escape(txt)}</w:t></w:r>')
        return "".join(parts)

    def _paragraph_xml(
        self,
        content: RunInput,
        style: Optional[str] = None,
        align: Optional[str] = None,
        space_before: Optional[int] = None,
        space_after: Optional[int] = None,
        line_spacing: Optional[int] = None,
        keep_next: bool = False,
        keep_lines: bool = False,
        num_id: Optional[int] = None,
        ilvl: int = 0,
        bottom_border_color: Optional[str] = None,
        bottom_border_sz: int = 12,
        left_border_color: Optional[str] = None,
        shading_fill: Optional[str] = None,
        default_font: Optional[str] = None,
        default_size_half_pt: Optional[int] = None,
        default_color: Optional[str] = None,
        indent_left_dxa: Optional[int] = None,
    ) -> str:
        ppr_bits: List[str] = []
        if style:
            ppr_bits.append(f'<w:pStyle w:val="{xml_escape(style)}"/>')
        if keep_next:
            ppr_bits.append("<w:keepNext/>")
        if keep_lines:
            ppr_bits.append("<w:keepLines/>")
        if num_id is not None:
            ppr_bits.append(f'<w:numPr><w:ilvl w:val="{ilvl}"/><w:numId w:val="{num_id}"/></w:numPr>')
        bdr_bits: List[str] = []
        if bottom_border_color:
            bdr_bits.append(f'<w:bottom w:val="single" w:sz="{bottom_border_sz}" w:space="4" w:color="{bottom_border_color}"/>')
        if left_border_color:
            bdr_bits.append(f'<w:left w:val="single" w:sz="24" w:space="8" w:color="{left_border_color}"/>')
        if bdr_bits:
            ppr_bits.append(f"<w:pBdr>{''.join(bdr_bits)}</w:pBdr>")
        if shading_fill:
            ppr_bits.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{shading_fill}"/>')
        if space_before is not None or space_after is not None or line_spacing is not None:
            sp_attrs: List[str] = []
            if space_before is not None:
                sp_attrs.append(f'w:before="{space_before}"')
            if space_after is not None:
                sp_attrs.append(f'w:after="{space_after}"')
            if line_spacing is not None:
                sp_attrs.append(f'w:line="{line_spacing}" w:lineRule="auto"')
            ppr_bits.append(f"<w:spacing {' '.join(sp_attrs)}/>")
        if indent_left_dxa is not None:
            ppr_bits.append(f'<w:ind w:left="{indent_left_dxa}"/>')
        if align:
            ppr_bits.append(f'<w:jc w:val="{align}"/>')

        ppr = f"<w:pPr>{''.join(ppr_bits)}</w:pPr>" if ppr_bits else ""
        runs = _normalize_runs(content)
        return f"<w:p>{ppr}{self._render_runs(runs, default_font, default_size_half_pt, default_color)}</w:p>"

    def add_title_block(self, kicker: str, title: str, subtitle: str, meta: str) -> None:
        self.body_xml.append(
            self._paragraph_xml(
                TextRunSpec(kicker, bold=True, color=self.accent_hex, size_half_pt=20, font=self.sans_font),
                align="center",
                space_before=0,
                space_after=40,
                keep_next=True,
            )
        )
        self.body_xml.append(
            self._paragraph_xml(
                title,
                style="Title",
                align="center",
                space_before=0,
                space_after=60,
                keep_next=True,
            )
        )
        self.body_xml.append(
            self._paragraph_xml(
                subtitle,
                style="Subtitle",
                align="center",
                space_before=0,
                space_after=80,
                keep_next=True,
            )
        )
        self.body_xml.append(
            self._paragraph_xml(
                TextRunSpec(meta, bold=True, color="374151", size_half_pt=19, font=self.sans_font),
                align="center",
                space_before=0,
                space_after=140,
                bottom_border_color=self.accent_hex,
                bottom_border_sz=14,
            )
        )

    def add_heading(self, level: int, text: str) -> None:
        style_map = {1: "Heading1", 2: "Heading2", 3: "Heading3"}
        style = style_map.get(level, "Heading3")
        bdr = self.accent_hex if level == 1 else None
        self.body_xml.append(
            self._paragraph_xml(text, style=style, bottom_border_color=bdr, bottom_border_sz=8)
        )

    def add_paragraph(
        self,
        content: RunInput,
        align: Optional[str] = None,
        space_before: int = 0,
        space_after: int = 100,
        line_spacing: int = 264,  # ~1.1x
        keep_next: bool = False,
    ) -> None:
        self.body_xml.append(
            self._paragraph_xml(
                content,
                style="Normal",
                align=align,
                space_before=space_before,
                space_after=space_after,
                line_spacing=line_spacing,
                keep_next=keep_next,
            )
        )

    def add_bullet(self, content: RunInput, level: int = 0, space_after: int = 60) -> None:
        self.body_xml.append(
            self._paragraph_xml(
                content,
                style="Normal",
                num_id=1,
                ilvl=level,
                space_before=0,
                space_after=space_after,
                line_spacing=252,
            )
        )

    def add_numbered(self, content: RunInput, level: int = 0, space_after: int = 60) -> None:
        self.body_xml.append(
            self._paragraph_xml(
                content,
                style="Normal",
                num_id=2,
                ilvl=level,
                space_before=0,
                space_after=space_after,
                line_spacing=252,
            )
        )

    def add_horizontal_rule(self, color: Optional[str] = None, size: int = 10) -> None:
        self.body_xml.append(
            self._paragraph_xml(
                "",
                space_before=60,
                space_after=100,
                bottom_border_color=color or self.accent_hex,
                bottom_border_sz=size,
            )
        )

    def add_page_break(self) -> None:
        self.body_xml.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')

    def add_callout(
        self,
        title: str,
        paragraphs: Sequence[RunInput],
        fill_hex: str = "FBF1F3",
        border_hex: Optional[str] = None,
    ) -> None:
        bcol = border_hex or self.accent_hex
        w = self.content_width_dxa
        inner_ps: List[str] = [
            self._paragraph_xml(
                TextRunSpec(title, bold=True, color=bcol, size_half_pt=21, font=self.sans_font),
                space_before=20,
                space_after=60,
                keep_next=True,
            )
        ]
        for idx, p in enumerate(paragraphs):
            is_last = idx == len(paragraphs) - 1
            inner_ps.append(
                self._paragraph_xml(
                    p,
                    style="Normal",
                    space_before=0,
                    space_after=20 if is_last else 60,
                    line_spacing=252,
                    default_size_half_pt=19,
                )
            )
        tbl_xml = (
            f'<w:tbl>'
            f'<w:tblPr>'
            f'<w:tblW w:w="{w}" w:type="dxa"/>'
            f'<w:tblLayout w:type="fixed"/>'
            f'<w:tblCellMar>'
            f'<w:top w:w="100" w:type="dxa"/><w:left w:w="160" w:type="dxa"/>'
            f'<w:bottom w:w="100" w:type="dxa"/><w:right w:w="140" w:type="dxa"/>'
            f'</w:tblCellMar>'
            f'</w:tblPr>'
            f'<w:tblGrid><w:gridCol w:w="{w}"/></w:tblGrid>'
            f'<w:tr><w:trPr><w:cantSplit/></w:trPr>'
            f'<w:tc><w:tcPr>'
            f'<w:tcW w:w="{w}" w:type="dxa"/>'
            f'<w:tcBorders>'
            f'<w:top w:val="single" w:sz="4" w:space="0" w:color="E5C4CB"/>'
            f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{bcol}"/>'
            f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="E5C4CB"/>'
            f'<w:right w:val="single" w:sz="4" w:space="0" w:color="E5C4CB"/>'
            f'</w:tcBorders>'
            f'<w:shd w:val="clear" w:color="auto" w:fill="{fill_hex}"/>'
            f'</w:tcPr>{"".join(inner_ps)}</w:tc></w:tr>'
            f'</w:tbl>'
        )
        self.body_xml.append(tbl_xml)
        self.body_xml.append(self._paragraph_xml("", space_before=0, space_after=60))

    def add_code_block(
        self,
        title: Optional[str],
        lines: Sequence[str],
        start_line: int = 1,
        show_line_numbers: bool = True,
        fill_hex: str = "F8F5F6",
        border_hex: Optional[str] = None,
    ) -> None:
        bcol = border_hex or self.accent_hex
        w = self.content_width_dxa
        inner_ps: List[str] = []
        if title:
            inner_ps.append(
                self._paragraph_xml(
                    TextRunSpec(title, bold=True, color=bcol, size_half_pt=18, font=self.sans_font),
                    space_before=0,
                    space_after=50,
                    keep_next=True,
                )
            )
        width_digits = len(str(start_line + max(len(lines) - 1, 0)))
        for idx, line in enumerate(lines):
            ln = start_line + idx
            prefix = f"{ln:>{width_digits}} | " if show_line_numbers else ""
            inner_ps.append(
                self._paragraph_xml(
                    TextRunSpec(prefix + line, font=self.code_font, size_half_pt=15, color="111827"),
                    space_before=0,
                    space_after=12,
                    line_spacing=216,
                )
            )
        if not inner_ps:
            inner_ps.append(self._paragraph_xml(""))
        tbl_xml = (
            f'<w:tbl>'
            f'<w:tblPr>'
            f'<w:tblW w:w="{w}" w:type="dxa"/>'
            f'<w:tblLayout w:type="fixed"/>'
            f'<w:tblCellMar>'
            f'<w:top w:w="90" w:type="dxa"/><w:left w:w="140" w:type="dxa"/>'
            f'<w:bottom w:w="90" w:type="dxa"/><w:right w:w="120" w:type="dxa"/>'
            f'</w:tblCellMar>'
            f'</w:tblPr>'
            f'<w:tblGrid><w:gridCol w:w="{w}"/></w:tblGrid>'
            f'<w:tr><w:trPr><w:cantSplit/></w:trPr>'
            f'<w:tc><w:tcPr>'
            f'<w:tcW w:w="{w}" w:type="dxa"/>'
            f'<w:tcBorders>'
            f'<w:top w:val="single" w:sz="4" w:space="0" w:color="D1D5DB"/>'
            f'<w:left w:val="single" w:sz="18" w:space="0" w:color="{bcol}"/>'
            f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="D1D5DB"/>'
            f'<w:right w:val="single" w:sz="4" w:space="0" w:color="D1D5DB"/>'
            f'</w:tcBorders>'
            f'<w:shd w:val="clear" w:color="auto" w:fill="{fill_hex}"/>'
            f'</w:tcPr>{"".join(inner_ps)}</w:tc></w:tr>'
            f'</w:tbl>'
        )
        self.body_xml.append(tbl_xml)
        self.body_xml.append(self._paragraph_xml("", space_before=0, space_after=60))

    def add_table(
        self,
        headers: Sequence[str],
        rows: Sequence[Sequence[RunInput]],
        col_widths_dxa: Optional[Sequence[int]] = None,
        header_fill: Optional[str] = None,
        stripe_fill: str = "FBF1F3",
        font_size_half_pt: int = 18,
        alignments: Optional[Sequence[str]] = None,
    ) -> None:
        ncols = len(headers)
        if ncols == 0:
            raise ValueError("Table must have at least 1 column")
        total_w = self.content_width_dxa
        if col_widths_dxa is None:
            base = total_w // ncols
            widths = [base] * ncols
            widths[-1] += total_w - sum(widths)
        else:
            widths = list(col_widths_dxa)
            if len(widths) != ncols:
                raise ValueError("col_widths_dxa length must match headers")
            total_w = sum(widths)

        hfill = header_fill or self.accent_hex
        align_list = list(alignments) if alignments else ["left"] * ncols

        grid_xml = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
        tr_xml_list: List[str] = []

        # Header row
        h_cells: List[str] = []
        for ci, h in enumerate(headers):
            cw = widths[ci]
            p = self._paragraph_xml(
                TextRunSpec(h, bold=True, color="FFFFFF", size_half_pt=font_size_half_pt, font=self.sans_font),
                align=align_list[ci],
                space_before=20,
                space_after=20,
                line_spacing=228,
                keep_next=True,
            )
            h_cells.append(
                f'<w:tc><w:tcPr><w:tcW w:w="{cw}" w:type="dxa"/>'
                f'<w:shd w:val="clear" w:color="auto" w:fill="{hfill}"/>'
                f'<w:vAlign w:val="center"/></w:tcPr>{p}</w:tc>'
            )
        tr_xml_list.append(f'<w:tr><w:trPr><w:tblHeader/><w:cantSplit/></w:trPr>{"".join(h_cells)}</w:tr>')

        # Data rows
        for ri, row in enumerate(rows):
            r_cells: List[str] = []
            fill = stripe_fill if (ri % 2 == 1) else "FFFFFF"
            for ci in range(ncols):
                cw = widths[ci]
                cell_val = row[ci] if ci < len(row) else ""
                p = self._paragraph_xml(
                    cell_val,
                    align=align_list[ci],
                    space_before=20,
                    space_after=20,
                    line_spacing=228,
                    default_font=self.sans_font,
                    default_size_half_pt=font_size_half_pt,
                    default_color="111827",
                )
                r_cells.append(
                    f'<w:tc><w:tcPr><w:tcW w:w="{cw}" w:type="dxa"/>'
                    f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>'
                    f'<w:vAlign w:val="center"/></w:tcPr>{p}</w:tc>'
                )
            tr_xml_list.append(f'<w:tr><w:trPr><w:cantSplit/></w:trPr>{"".join(r_cells)}</w:tr>')

        tbl_xml = (
            f'<w:tbl>'
            f'<w:tblPr>'
            f'<w:tblW w:w="{total_w}" w:type="dxa"/>'
            f'<w:tblLayout w:type="fixed"/>'
            f'<w:tblBorders>'
            f'<w:top w:val="single" w:sz="8" w:space="0" w:color="{hfill}"/>'
            f'<w:left w:val="single" w:sz="4" w:space="0" w:color="D1B3B9"/>'
            f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="{hfill}"/>'
            f'<w:right w:val="single" w:sz="4" w:space="0" w:color="D1B3B9"/>'
            f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="E5CFD4"/>'
            f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="E5CFD4"/>'
            f'</w:tblBorders>'
            f'<w:tblCellMar>'
            f'<w:top w:w="55" w:type="dxa"/><w:left w:w="90" w:type="dxa"/>'
            f'<w:bottom w:w="55" w:type="dxa"/><w:right w:w="90" w:type="dxa"/>'
            f'</w:tblCellMar>'
            f'</w:tblPr>'
            f'<w:tblGrid>{grid_xml}</w:tblGrid>'
            f'{"".join(tr_xml_list)}'
            f'</w:tbl>'
        )
        self.body_xml.append(tbl_xml)
        self.body_xml.append(self._paragraph_xml("", space_before=0, space_after=60))

    def add_figure(
        self,
        image_path: str,
        caption: str,
        max_width_in: float = 6.2,
        max_height_in: float = 4.2,
    ) -> None:
        with Image.open(image_path) as im:
            px_w, px_h = im.size
        if px_w <= 0 or px_h <= 0:
            raise ValueError(f"Invalid image dimensions for {image_path}")

        scale = min(max_width_in / px_w, max_height_in / px_h)
        w_in = px_w * scale
        h_in = px_h * scale
        cx = int(round(w_in * EMU_PER_INCH))
        cy = int(round(h_in * EMU_PER_INCH))

        img_idx = len(self.media_files) + 1
        ext = os.path.splitext(image_path)[1].lower().lstrip(".") or "png"
        if ext == "jpeg":
            ext = "jpg"
        media_rel = f"media/image{img_idx}.{ext}"
        with open(image_path, "rb") as f:
            self.media_files.append((media_rel, f.read()))

        rid = f"rId{self._next_rid}"
        self._next_rid += 1
        docpr_id = self._next_docpr_id
        self._next_docpr_id += 1

        img_name = xml_escape(os.path.basename(image_path))
        drawing_p = (
            f'<w:p><w:pPr><w:keepNext/><w:spacing w:before="80" w:after="40"/><w:jc w:val="center"/></w:pPr>'
            f'<w:r><w:drawing>'
            f'<wp:inline distT="0" distB="0" distL="0" distR="0">'
            f'<wp:extent cx="{cx}" cy="{cy}"/>'
            f'<wp:effectExtent l="0" t="0" r="0" b="0"/>'
            f'<wp:docPr id="{docpr_id}" name="{img_name}"/>'
            f'<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            f'<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            f'<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:nvPicPr><pic:cNvPr id="{docpr_id}" name="{img_name}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
            f'</pic:pic></a:graphicData></a:graphic>'
            f'</wp:inline></w:drawing></w:r></w:p>'
        )
        self.body_xml.append(drawing_p)
        self.body_xml.append(
            self._paragraph_xml(
                TextRunSpec(caption, italic=True, color="4B5563", size_half_pt=18, font=self.sans_font),
                align="center",
                space_before=0,
                space_after=110,
            )
        )

    def _styles_xml(self) -> str:
        return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:docDefaults>
    <w:rPrDefault><w:rPr>
      <w:rFonts w:ascii="{self.body_font}" w:hAnsi="{self.body_font}" w:cs="{self.body_font}" w:eastAsia="{self.body_font}"/>
      <w:color w:val="111827"/>
      <w:sz w:val="21"/><w:szCs w:val="21"/>
    </w:rPr></w:rPrDefault>
    <w:pPrDefault><w:pPr><w:spacing w:before="0" w:after="100" w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault>
  </w:docDefaults>
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
    <w:pPr><w:spacing w:before="0" w:after="100" w:line="264" w:lineRule="auto"/></w:pPr>
    <w:rPr><w:rFonts w:ascii="{self.body_font}" w:hAnsi="{self.body_font}" w:cs="{self.body_font}" w:eastAsia="{self.body_font}"/><w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Title">
    <w:name w:val="Title"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr><w:keepNext/><w:spacing w:before="0" w:after="60"/></w:pPr>
    <w:rPr><w:rFonts w:ascii="{self.heading_font}" w:hAnsi="{self.heading_font}" w:cs="{self.heading_font}" w:eastAsia="{self.heading_font}"/><w:b/><w:bCs/><w:color w:val="{self.accent_hex}"/><w:sz w:val="44"/><w:szCs w:val="44"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Subtitle">
    <w:name w:val="Subtitle"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr><w:keepNext/><w:spacing w:before="0" w:after="80"/></w:pPr>
    <w:rPr><w:rFonts w:ascii="{self.body_font}" w:hAnsi="{self.body_font}" w:cs="{self.body_font}" w:eastAsia="{self.body_font}"/><w:i/><w:iCs/><w:color w:val="4B5563"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:pPr><w:keepNext/><w:spacing w:before="200" w:after="80"/><w:outlineLvl w:val="0"/></w:pPr>
    <w:rPr><w:rFonts w:ascii="{self.heading_font}" w:hAnsi="{self.heading_font}" w:cs="{self.heading_font}" w:eastAsia="{self.heading_font}"/><w:b/><w:bCs/><w:color w:val="{self.accent_hex}"/><w:sz w:val="28"/><w:szCs w:val="28"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:pPr><w:keepNext/><w:spacing w:before="150" w:after="60"/><w:outlineLvl w:val="1"/></w:pPr>
    <w:rPr><w:rFonts w:ascii="{self.heading_font}" w:hAnsi="{self.heading_font}" w:cs="{self.heading_font}" w:eastAsia="{self.heading_font}"/><w:b/><w:bCs/><w:color w:val="1F2937"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading3">
    <w:name w:val="heading 3"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:pPr><w:keepNext/><w:spacing w:before="110" w:after="40"/><w:outlineLvl w:val="2"/></w:pPr>
    <w:rPr><w:rFonts w:ascii="{self.sans_font}" w:hAnsi="{self.sans_font}" w:cs="{self.sans_font}" w:eastAsia="{self.sans_font}"/><w:b/><w:bCs/><w:color w:val="{self.accent_hex}"/><w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr>
  </w:style>
</w:styles>'''

    def _numbering_xml(self) -> str:
        return '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:abstractNum w:abstractNumId="1">
    <w:lvl w:ilvl="0">
      <w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="\u2022"/><w:lvlJc w:val="left"/>
      <w:pPr><w:ind w:left="540" w:hanging="270"/></w:pPr>
      <w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:hint="default"/></w:rPr>
    </w:lvl>
    <w:lvl w:ilvl="1">
      <w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="-"/><w:lvlJc w:val="left"/>
      <w:pPr><w:ind w:left="900" w:hanging="270"/></w:pPr>
      <w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:hint="default"/></w:rPr>
    </w:lvl>
  </w:abstractNum>
  <w:abstractNum w:abstractNumId="2">
    <w:lvl w:ilvl="0">
      <w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/><w:lvlJc w:val="left"/>
      <w:pPr><w:ind w:left="540" w:hanging="270"/></w:pPr>
    </w:lvl>
    <w:lvl w:ilvl="1">
      <w:start w:val="1"/><w:numFmt w:val="lowerLetter"/><w:lvlText w:val="%2)"/><w:lvlJc w:val="left"/>
      <w:pPr><w:ind w:left="900" w:hanging="270"/></w:pPr>
    </w:lvl>
  </w:abstractNum>
  <w:num w:numId="1"><w:abstractNumId w:val="1"/></w:num>
  <w:num w:numId="2"><w:abstractNumId w:val="2"/></w:num>
</w:numbering>'''

    def _header_xml(self) -> str:
        return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:hdr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:p>
    <w:pPr>
      <w:pBdr><w:bottom w:val="single" w:sz="6" w:space="4" w:color="{self.accent_hex}"/></w:pBdr>
      <w:spacing w:before="0" w:after="0"/>
      <w:jc w:val="right"/>
    </w:pPr>
    <w:r><w:rPr><w:rFonts w:ascii="{self.sans_font}" w:hAnsi="{self.sans_font}"/><w:i/><w:color w:val="{self.accent_hex}"/><w:sz w:val="17"/></w:rPr>
      <w:t xml:space="preserve">{xml_escape(self.header_text)}</w:t></w:r>
  </w:p>
</w:hdr>'''

    def _footer_xml(self) -> str:
        return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:p>
    <w:pPr>
      <w:pBdr><w:top w:val="single" w:sz="6" w:space="4" w:color="{self.accent_hex}"/></w:pBdr>
      <w:spacing w:before="0" w:after="0"/>
    </w:pPr>
    <w:r><w:rPr><w:rFonts w:ascii="{self.sans_font}" w:hAnsi="{self.sans_font}"/><w:color w:val="{self.accent_hex}"/><w:sz w:val="17"/></w:rPr>
      <w:t xml:space="preserve">{xml_escape(self.footer_left)}</w:t></w:r>
    <w:r><w:ptab w:alignment="right" w:relativeTo="margin" w:leader="none"/></w:r>
    <w:r><w:rPr><w:rFonts w:ascii="{self.sans_font}" w:hAnsi="{self.sans_font}"/><w:color w:val="{self.accent_hex}"/><w:sz w:val="17"/></w:rPr>
      <w:t xml:space="preserve">Page </w:t></w:r>
    <w:r><w:fldChar w:fldCharType="begin"/></w:r>
    <w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>
    <w:r><w:fldChar w:fldCharType="separate"/></w:r>
    <w:r><w:rPr><w:rFonts w:ascii="{self.sans_font}" w:hAnsi="{self.sans_font}"/><w:color w:val="{self.accent_hex}"/><w:sz w:val="17"/></w:rPr><w:t>1</w:t></w:r>
    <w:r><w:fldChar w:fldCharType="end"/></w:r>
    <w:r><w:rPr><w:rFonts w:ascii="{self.sans_font}" w:hAnsi="{self.sans_font}"/><w:color w:val="{self.accent_hex}"/><w:sz w:val="17"/></w:rPr>
      <w:t xml:space="preserve"> of </w:t></w:r>
    <w:r><w:fldChar w:fldCharType="begin"/></w:r>
    <w:r><w:instrText xml:space="preserve"> NUMPAGES </w:instrText></w:r>
    <w:r><w:fldChar w:fldCharType="separate"/></w:r>
    <w:r><w:rPr><w:rFonts w:ascii="{self.sans_font}" w:hAnsi="{self.sans_font}"/><w:color w:val="{self.accent_hex}"/><w:sz w:val="17"/></w:rPr><w:t>1</w:t></w:r>
    <w:r><w:fldChar w:fldCharType="end"/></w:r>
  </w:p>
</w:ftr>'''

    def save(self, out_path: str) -> None:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        doc_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
            'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">'
            '<w:body>'
            f'{"".join(self.body_xml)}'
            '<w:sectPr>'
            '<w:headerReference w:type="default" r:id="rId4"/>'
            '<w:footerReference w:type="default" r:id="rId5"/>'
            f'<w:pgSz w:w="{self.page_width_dxa}" w:h="{self.page_height_dxa}"/>'
            f'<w:pgMar w:top="{self.margin_top_dxa}" w:right="{self.margin_right_dxa}" '
            f'w:bottom="{self.margin_bottom_dxa}" w:left="{self.margin_left_dxa}" '
            f'w:header="560" w:footer="560" w:gutter="0"/>'
            '</w:sectPr>'
            '</w:body></w:document>'
        )

        rels = [
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>',
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>',
            '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>',
            '<Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/header" Target="header1.xml"/>',
            '<Relationship Id="rId5" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>',
        ]
        for idx, (rel_target, _) in enumerate(self.media_files):
            rid = f"rId{6 + idx}"
            rels.append(
                f'<Relationship Id="{rid}" '
                'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
                f'Target="{rel_target}"/>'
            )

        doc_rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'{"".join(rels)}'
            '</Relationships>'
        )

        root_rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
            '</Relationships>'
        )

        content_types_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Default Extension="png" ContentType="image/png"/>'
            '<Default Extension="jpg" ContentType="image/jpeg"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
            '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>'
            '<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>'
            '<Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/>'
            '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
            '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
            '</Types>'
        )

        settings_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:updateFields w:val="true"/>'
            '</w:settings>'
        )

        core_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/">'
            f'<dc:title>{xml_escape(self.title)}</dc:title>'
            f'<dc:creator>{xml_escape(self.author)}</dc:creator>'
            '</cp:coreProperties>'
        )

        with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", content_types_xml)
            zf.writestr("_rels/.rels", root_rels_xml)
            zf.writestr("docProps/core.xml", core_xml)
            zf.writestr("word/document.xml", doc_xml)
            zf.writestr("word/styles.xml", self._styles_xml())
            zf.writestr("word/numbering.xml", self._numbering_xml())
            zf.writestr("word/settings.xml", settings_xml)
            zf.writestr("word/header1.xml", self._header_xml())
            zf.writestr("word/footer1.xml", self._footer_xml())
            zf.writestr("word/_rels/document.xml.rels", doc_rels_xml)
            for rel_target, data in self.media_files:
                zf.writestr(f"word/{rel_target}", data)


# ============================================================================
# PPTX BUILDER
# ============================================================================

@dataclass
class SlideRunSpec:
    text: str
    bold: bool = False
    italic: bool = False
    font: str = "Calibri"
    size_pt: float = 14.0
    color: str = "1F2937"
    link_target: Optional[str] = None


@dataclass
class SlideParagraphSpec:
    runs: List[SlideRunSpec]
    align: str = "l"  # l, ctr, r
    bullet: bool = False
    space_after_pt: float = 4.0


class PptxSlide:
    def __init__(self, slide_num: int, deck: "PptxBuilder", bg_hex: str = "FFFFFF") -> None:
        self.slide_num = slide_num
        self.deck = deck
        self.bg_hex = bg_hex
        self.shapes_xml: List[str] = []
        self.rels: List[Tuple[str, str, str, bool]] = []  # (rId, type_uri, target, is_external)
        self._next_shape_id = 2
        self._next_rid = 2  # rId1 is slideLayout1

    def _alloc_shape_id(self) -> int:
        sid = self._next_shape_id
        self._next_shape_id += 1
        return sid

    def _add_rel(self, rel_type: str, target: str, external: bool = False) -> str:
        rid = f"rId{self._next_rid}"
        self._next_rid += 1
        self.rels.append((rid, rel_type, target, external))
        return rid

    def add_rect(
        self,
        x_in: float,
        y_in: float,
        w_in: float,
        h_in: float,
        fill_hex: Optional[str] = None,
        line_hex: Optional[str] = None,
        line_pt: float = 1.0,
        rounded: bool = False,
    ) -> None:
        sid = self._alloc_shape_id()
        x = int(round(x_in * EMU_PER_INCH))
        y = int(round(y_in * EMU_PER_INCH))
        cx = int(round(w_in * EMU_PER_INCH))
        cy = int(round(h_in * EMU_PER_INCH))
        prst = "roundRect" if rounded else "rect"
        fill_xml = f'<a:solidFill><a:srgbClr val="{fill_hex}"/></a:solidFill>' if fill_hex else "<a:noFill/>"
        if line_hex:
            line_w = int(round(line_pt * 12700))
            ln_xml = f'<a:ln w="{line_w}"><a:solidFill><a:srgbClr val="{line_hex}"/></a:solidFill></a:ln>'
        else:
            ln_xml = '<a:ln><a:noFill/></a:ln>'

        self.shapes_xml.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="Rect {sid}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            f'<a:prstGeom prst="{prst}"><a:avLst/></a:prstGeom>{fill_xml}{ln_xml}</p:spPr>'
            f'<p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody></p:sp>'
        )

    def add_textbox(
        self,
        x_in: float,
        y_in: float,
        w_in: float,
        h_in: float,
        paragraphs: Sequence[SlideParagraphSpec],
        fill_hex: Optional[str] = None,
        line_hex: Optional[str] = None,
        line_pt: float = 1.0,
        rounded: bool = False,
        valign: str = "t",
        pad_in: Tuple[float, float, float, float] = (0.08, 0.08, 0.05, 0.05),
    ) -> None:
        sid = self._alloc_shape_id()
        x = int(round(x_in * EMU_PER_INCH))
        y = int(round(y_in * EMU_PER_INCH))
        cx = int(round(w_in * EMU_PER_INCH))
        cy = int(round(h_in * EMU_PER_INCH))
        prst = "roundRect" if rounded else "rect"
        fill_xml = f'<a:solidFill><a:srgbClr val="{fill_hex}"/></a:solidFill>' if fill_hex else "<a:noFill/>"
        if line_hex:
            line_w = int(round(line_pt * 12700))
            ln_xml = f'<a:ln w="{line_w}"><a:solidFill><a:srgbClr val="{line_hex}"/></a:solidFill></a:ln>'
        else:
            ln_xml = '<a:ln><a:noFill/></a:ln>'

        l_ins = int(round(pad_in[0] * EMU_PER_INCH))
        r_ins = int(round(pad_in[1] * EMU_PER_INCH))
        t_ins = int(round(pad_in[2] * EMU_PER_INCH))
        b_ins = int(round(pad_in[3] * EMU_PER_INCH))

        p_xmls: List[str] = []
        for p in paragraphs:
            ppr_attrs = [f'algn="{p.align}"']
            if p.bullet:
                ppr_attrs.append('marL="228600" indent="-228600"')
            ppr_inner = [f'<a:spcAft><a:spcPts val="{int(round(p.space_after_pt * 100))}"/></a:spcAft>']
            if p.bullet:
                ppr_inner.append('<a:buChar char="\u2022"/>')
            else:
                ppr_inner.append('<a:buNone/>')
            ppr = f'<a:pPr {" ".join(ppr_attrs)}>{"".join(ppr_inner)}</a:pPr>'

            r_xmls: List[str] = []
            for run in p.runs:
                sz = int(round(run.size_pt * 100))
                b_attr = ' b="1"' if run.bold else ''
                i_attr = ' i="1"' if run.italic else ''
                u_attr = ' u="sng"' if run.link_target else ''
                hlink_xml = ""
                if run.link_target:
                    rid = self._add_rel(
                        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
                        run.link_target,
                        external=True,
                    )
                    hlink_xml = f'<a:hlinkClick r:id="{rid}"/>'
                r_xmls.append(
                    f'<a:r><a:rPr lang="en-US" sz="{sz}"{b_attr}{i_attr}{u_attr} dirty="0">'
                    f'<a:solidFill><a:srgbClr val="{run.color}"/></a:solidFill>'
                    f'<a:latin typeface="{xml_escape(run.font)}"/>'
                    f'{hlink_xml}</a:rPr><a:t>{xml_escape(run.text)}</a:t></a:r>'
                )
            p_xmls.append(f'<a:p>{ppr}{"".join(r_xmls)}</a:p>')

        self.shapes_xml.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="TextBox {sid}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            f'<a:prstGeom prst="{prst}"><a:avLst/></a:prstGeom>{fill_xml}{ln_xml}</p:spPr>'
            f'<p:txBody><a:bodyPr wrap="square" lIns="{l_ins}" rIns="{r_ins}" tIns="{t_ins}" bIns="{b_ins}" anchor="{valign}"/>'
            f'<a:lstStyle/>{"".join(p_xmls)}</p:txBody></p:sp>'
        )

    def add_table(
        self,
        x_in: float,
        y_in: float,
        w_in: float,
        h_in: float,
        headers: Sequence[str],
        rows: Sequence[Sequence[str]],
        col_widths_in: Optional[Sequence[float]] = None,
        header_fill: str = "800000",
        stripe_fill: str = "FBF1F3",
        font_pt: float = 10.0,
    ) -> None:
        sid = self._alloc_shape_id()
        x = int(round(x_in * EMU_PER_INCH))
        y = int(round(y_in * EMU_PER_INCH))
        cx = int(round(w_in * EMU_PER_INCH))
        cy = int(round(h_in * EMU_PER_INCH))
        ncols = len(headers)
        if col_widths_in is None:
            col_emus = [cx // ncols] * ncols
            col_emus[-1] += cx - sum(col_emus)
        else:
            col_emus = [int(round(w * EMU_PER_INCH)) for w in col_widths_in]

        total_rows = 1 + len(rows)
        row_h = max(180000, cy // max(1, total_rows))
        grid_xml = "".join(f'<a:gridCol w="{w}"/>' for w in col_emus)
        sz = int(round(font_pt * 100))

        def make_cell(txt: str, fill: str, color: str, bold: bool) -> str:
            b_attr = ' b="1"' if bold else ''
            return (
                f'<a:tc><a:txBody><a:bodyPr/><a:lstStyle/>'
                f'<a:p><a:pPr algn="l"/>'
                f'<a:r><a:rPr lang="en-US" sz="{sz}"{b_attr} dirty="0">'
                f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
                f'<a:latin typeface="Calibri"/></a:rPr><a:t>{xml_escape(txt)}</a:t></a:r>'
                f'</a:p></a:txBody>'
                f'<a:tcPr marL="68580" marR="68580" marT="36576" marB="36576" anchor="ctr">'
                f'<a:lnL w="6350"><a:solidFill><a:srgbClr val="E5CFD4"/></a:solidFill></a:lnL>'
                f'<a:lnR w="6350"><a:solidFill><a:srgbClr val="E5CFD4"/></a:solidFill></a:lnR>'
                f'<a:lnT w="6350"><a:solidFill><a:srgbClr val="E5CFD4"/></a:solidFill></a:lnT>'
                f'<a:lnB w="6350"><a:solidFill><a:srgbClr val="E5CFD4"/></a:solidFill></a:lnB>'
                f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>'
                f'</a:tcPr></a:tc>'
            )

        tr_xmls = [
            f'<a:tr h="{row_h}">{"".join(make_cell(h, header_fill, "FFFFFF", True) for h in headers)}</a:tr>'
        ]
        for ri, row in enumerate(rows):
            fill = stripe_fill if (ri % 2 == 1) else "FFFFFF"
            cells = [make_cell(row[ci] if ci < len(row) else "", fill, "111827", False) for ci in range(ncols)]
            tr_xmls.append(f'<a:tr h="{row_h}">{"".join(cells)}</a:tr>')

        self.shapes_xml.append(
            f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{sid}" name="Table {sid}"/>'
            f'<p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr>'
            f'<p:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></p:xfrm>'
            f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table">'
            f'<a:tbl><a:tblPr firstRow="1" bandRow="1"/><a:tblGrid>{grid_xml}</a:tblGrid>'
            f'{"".join(tr_xmls)}</a:tbl></a:graphicData></a:graphic></p:graphicFrame>'
        )

    def add_image(self, image_path: str, x_in: float, y_in: float, max_w_in: float, max_h_in: float) -> None:
        with Image.open(image_path) as im:
            px_w, px_h = im.size
        scale = min(max_w_in / px_w, max_h_in / px_h)
        w_in = px_w * scale
        h_in = px_h * scale
        off_x = x_in + (max_w_in - w_in) / 2.0
        off_y = y_in + (max_h_in - h_in) / 2.0

        media_rel = self.deck.register_media(image_path)
        rid = self._add_rel(
            "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image",
            f"../{media_rel}",
            external=False,
        )
        sid = self._alloc_shape_id()
        x = int(round(off_x * EMU_PER_INCH))
        y = int(round(off_y * EMU_PER_INCH))
        cx = int(round(w_in * EMU_PER_INCH))
        cy = int(round(h_in * EMU_PER_INCH))
        name = xml_escape(os.path.basename(image_path))
        self.shapes_xml.append(
            f'<p:pic><p:nvPicPr><p:cNvPr id="{sid}" name="{name}"/><p:cNvPicPr/><p:nvPr/></p:nvPicPr>'
            f'<p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'
        )


class PptxBuilder:
    """Constructs a 16:9 widescreen .pptx archive without external libraries."""

    SLIDE_CX = 12192000  # 13.333 in
    SLIDE_CY = 6858000   # 7.5 in

    def __init__(self, title: str = "Case Study 73 Presentation") -> None:
        self.title = title
        self.slides: List[PptxSlide] = []
        self.media_files: List[Tuple[str, bytes]] = []

    def add_slide(self, bg_hex: str = "FFFFFF") -> PptxSlide:
        slide = PptxSlide(len(self.slides) + 1, self, bg_hex=bg_hex)
        self.slides.append(slide)
        return slide

    def register_media(self, image_path: str) -> str:
        idx = len(self.media_files) + 1
        ext = os.path.splitext(image_path)[1].lower().lstrip(".") or "png"
        if ext == "jpeg":
            ext = "jpg"
        rel = f"media/image{idx}.{ext}"
        with open(image_path, "rb") as f:
            self.media_files.append((rel, f.read()))
        return rel

    def save(self, out_path: str) -> None:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        ns_p = "http://schemas.openxmlformats.org/presentationml/2006/main"
        ns_a = "http://schemas.openxmlformats.org/drawingml/2006/main"
        ns_r = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

        slide_overrides: List[str] = []
        pres_rels: List[str] = [
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>',
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>',
        ]
        sld_ids: List[str] = []

        for idx, s in enumerate(self.slides):
            rid = f"rId{3 + idx}"
            sld_id = 256 + idx
            slide_overrides.append(
                f'<Override PartName="/ppt/slides/slide{s.slide_num}.xml" '
                'ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
            )
            pres_rels.append(
                f'<Relationship Id="{rid}" '
                'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" '
                f'Target="slides/slide{s.slide_num}.xml"/>'
            )
            sld_ids.append(f'<p:sldId id="{sld_id}" r:id="{rid}"/>')

        content_types = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Default Extension="png" ContentType="image/png"/>'
            '<Default Extension="jpg" ContentType="image/jpeg"/>'
            '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
            '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>'
            '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>'
            '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
            f'{"".join(slide_overrides)}'
            '</Types>'
        )

        root_rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>'
            '</Relationships>'
        )

        presentation_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<p:presentation xmlns:p="{ns_p}" xmlns:a="{ns_a}" xmlns:r="{ns_r}">'
            '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
            f'<p:sldIdLst>{"".join(sld_ids)}</p:sldIdLst>'
            f'<p:sldSz cx="{self.SLIDE_CX}" cy="{self.SLIDE_CY}" type="screen16x9"/>'
            f'<p:notesSz cx="{self.SLIDE_CY}" cy="{self.SLIDE_CX}"/>'
            '</p:presentation>'
        )

        pres_rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'{"".join(pres_rels)}'
            '</Relationships>'
        )

        theme_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="DSA-II Maroon">
  <a:themeElements>
    <a:clrScheme name="DSA-II Maroon">
      <a:dk1><a:srgbClr val="1F2937"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>
      <a:dk2><a:srgbClr val="800000"/></a:dk2><a:lt2><a:srgbClr val="FBF1F3"/></a:lt2>
      <a:accent1><a:srgbClr val="800000"/></a:accent1><a:accent2><a:srgbClr val="3B3355"/></a:accent2>
      <a:accent3><a:srgbClr val="059669"/></a:accent3><a:accent4><a:srgbClr val="1D4ED8"/></a:accent4>
      <a:accent5><a:srgbClr val="D97706"/></a:accent5><a:accent6><a:srgbClr val="F0D5DA"/></a:accent6>
      <a:hlink><a:srgbClr val="800000"/></a:hlink><a:folHlink><a:srgbClr val="5B21B6"/></a:folHlink>
    </a:clrScheme>
    <a:fontScheme name="Calibri">
      <a:majorFont><a:latin typeface="Calibri"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>
      <a:minorFont><a:latin typeface="Calibri"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont>
    </a:fontScheme>
    <a:fmtScheme name="Office"><a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>
      <a:lnStyleLst><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>
      <a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>
      <a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst>
    </a:fmtScheme>
  </a:themeElements>
</a:theme>'''

        slide_master_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<p:sldMaster xmlns:p="{ns_p}" xmlns:a="{ns_a}" xmlns:r="{ns_r}">'
            '<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr/></p:spTree></p:cSld>'
            '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" '
            'accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
            '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>'
            '</p:sldMaster>'
        )

        slide_master_rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/>'
            '</Relationships>'
        )

        slide_layout_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<p:sldLayout xmlns:p="{ns_p}" xmlns:a="{ns_a}" xmlns:r="{ns_r}" type="blank" preserve="1">'
            '<p:cSld name="Blank"><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr/></p:spTree></p:cSld></p:sldLayout>'
        )

        slide_layout_rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>'
            '</Relationships>'
        )

        with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", content_types)
            zf.writestr("_rels/.rels", root_rels)
            zf.writestr("ppt/presentation.xml", presentation_xml)
            zf.writestr("ppt/_rels/presentation.xml.rels", pres_rels_xml)
            zf.writestr("ppt/theme/theme1.xml", theme_xml)
            zf.writestr("ppt/slideMasters/slideMaster1.xml", slide_master_xml)
            zf.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", slide_master_rels)
            zf.writestr("ppt/slideLayouts/slideLayout1.xml", slide_layout_xml)
            zf.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", slide_layout_rels)
            for s in self.slides:
                bg_xml = f'<p:bg><p:bgPr><a:solidFill><a:srgbClr val="{s.bg_hex}"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>'
                sld_xml = (
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    f'<p:sld xmlns:p="{ns_p}" xmlns:a="{ns_a}" xmlns:r="{ns_r}">'
                    f'<p:cSld>{bg_xml}<p:spTree>'
                    '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
                    '<p:grpSpPr/>'
                    f'{"".join(s.shapes_xml)}'
                    '</p:spTree></p:cSld></p:sld>'
                )
                rel_items = [
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
                ]
                for rid, rtype, target, ext in s.rels:
                    mode = ' TargetMode="External"' if ext else ""
                    rel_items.append(
                        f'<Relationship Id="{rid}" Type="{rtype}" Target="{xml_escape(target)}"{mode}/>'
                    )
                s_rels_xml = (
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    f'{"".join(rel_items)}'
                    '</Relationships>'
                )
                zf.writestr(f"ppt/slides/slide{s.slide_num}.xml", sld_xml)
                zf.writestr(f"ppt/slides/_rels/slide{s.slide_num}.xml.rels", s_rels_xml)
            for rel, data in self.media_files:
                zf.writestr(f"ppt/{rel}", data)


def validate_ooxml_archive(path: str) -> None:
    """Validates ZIP archive structure (no directory entries, valid XML across all parts)."""
    with zipfile.ZipFile(path, "r") as zf:
        names = zf.namelist()
        dir_entries = [n for n in names if n.endswith("/")]
        if dir_entries:
            raise AssertionError(f"{path} contains directory entries: {dir_entries}")
        if "[Content_Types].xml" not in names or "_rels/.rels" not in names:
            raise AssertionError(f"{path} missing core OOXML files")
        for n in names:
            if n.endswith(".xml") or n.endswith(".rels"):
                ET.fromstring(zf.read(n))


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        img_path = os.path.join(tmp, "sample.png")
        Image.new("RGB", (320, 180), color=(128, 0, 0)).save(img_path)

        docx_path = os.path.join(tmp, "self_test.docx")
        doc = DocxBuilder(title="Self Test")
        doc.add_title_block("DSA-II", "Test Title", "Subtitle", "Author | 2026-12-10")
        doc.add_heading(1, "1. Overview")
        doc.add_paragraph(["Body with ", TextRunSpec("bold", bold=True), " and ", TextRunSpec("code", code=True), "."])
        doc.add_bullet("Bullet item one")
        doc.add_numbered("Numbered item one")
        doc.add_callout("Key Takeaway", ["Sample callout body."])
        doc.add_code_block("Sample C++", ["int x = 1;", "return x;"])
        doc.add_table(["Col A", "Col B"], [["1", "2"], ["3", "4"]])
        doc.add_figure(img_path, "Figure 1: Sample image")
        doc.add_page_break()
        doc.add_heading(2, "2. Next Page")
        doc.save(docx_path)
        validate_ooxml_archive(docx_path)

        pptx_path = os.path.join(tmp, "self_test.pptx")
        deck = PptxBuilder(title="Self Test Deck")
        s1 = deck.add_slide()
        s1.add_rect(0, 0, 13.333, 0.9, fill_hex="800000")
        s1.add_textbox(
            0.5, 0.15, 10.0, 0.6,
            [SlideParagraphSpec([SlideRunSpec("Slide 1", bold=True, size_pt=24, color="FFFFFF")])],
        )
        s1.add_textbox(
            0.5, 1.2, 6.0, 1.0,
            [SlideParagraphSpec([SlideRunSpec("Open Report", bold=True, color="800000", link_target="../report/CASE_STUDY_73_REPORT.pdf")])],
            fill_hex="FBF1F3", line_hex="800000",
        )
        s1.add_table(0.5, 2.5, 6.0, 1.5, ["Alg", "Time"], [["Manacher", "O(n)"]])
        s1.add_image(img_path, 7.0, 1.5, 5.0, 3.0)
        deck.save(pptx_path)
        validate_ooxml_archive(pptx_path)

        print("OOXML self-test PASSED:", docx_path, pptx_path)
