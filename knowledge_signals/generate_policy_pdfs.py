#!/usr/bin/env python3
"""Pure-Python (stdlib-only) PDF 1.4 generator for AuraRetail unstructured policy PDFs.

Generates real, valid, text-extractable PDF documents (`refund_policy.pdf` and
`vip_tier_sla_handbook.pdf`) from our Markdown knowledge signals with ZERO third-party
dependencies so Knowledge Studio Enrichment Tasks and BigQuery Object Tables + Gemini
can crawl and parse them directly from Cloud Storage.
"""

from __future__ import annotations

import argparse
import textwrap
from pathlib import Path


def _pdf_escape(text: str) -> str:
    clean = (
        text.replace("—", "-")
        .replace("–", "-")
        .replace("’", "'")
        .replace("“", '"')
        .replace("”", '"')
        .replace("`", "")
        .replace("**", "")
    )
    clean = "".join(ch if 32 <= ord(ch) <= 126 else " " for ch in clean)
    return clean.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def write_simple_pdf(title: str, lines: list[str], output_path: Path) -> None:
    '''Writes a valid single- or multi-page PDF 1.4 document using Helvetica.'''
    wrapped: list[str] = [title, "=" * min(len(title), 72), ""]
    for raw in lines:
        stripped = raw.strip()
        if not stripped:
            wrapped.append("")
        else:
            wrapped.extend(textwrap.wrap(stripped, width=82))

    lines_per_page = 48
    pages_lines = [
        wrapped[i : i + lines_per_page]
        for i in range(0, max(1, len(wrapped)), lines_per_page)
    ]

    # Object 1: Catalog, Object 2: Pages, Object 3: Font
    # For each page i: Page obj = 4 + 2*i, Content stream obj = 5 + 2*i
    objects: list[bytes] = []
    page_obj_ids = [4 + 2 * i for i in range(len(pages_lines))]

    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    kids = " ".join(f"{pid} 0 R" for pid in page_obj_ids).encode("ascii")
    objects.append(
        b"<< /Type /Pages /Kids [ " + kids + f" ] /Count {len(page_obj_ids)} >>".encode("ascii")
    )
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    for i, p_lines in enumerate(pages_lines):
        content_id = 5 + 2 * i
        stream_cmds = ["BT", "/F1 10 Tf", "50 750 Td", "14 TL"]
        for line in p_lines:
            stream_cmds.append(f"({_pdf_escape(line)}) Tj T*")
        stream_cmds.append("ET")
        stream_bytes = ("\n".join(stream_cmds) + "\n").encode("latin-1")

        page_dict = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >>"
        ).encode("ascii")
        content_obj = (
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"endstream"
        )
        objects.append(page_dict)
        objects.append(content_obj)

    buf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for obj_num, body in enumerate(objects, start=1):
        offsets.append(len(buf))
        buf.extend(f"{obj_num} 0 obj\n".encode("ascii"))
        buf.extend(body)
        buf.extend(b"\nendobj\n")

    xref_pos = len(buf)
    buf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    buf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    buf.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(bytes(buf))


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate AuraRetail unstructured policy PDFs.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "generated_pdfs",
        help="Output folder for generated PDF files",
    )
    args = parser.parse_args()
    src_dir = Path(__file__).resolve().parent

    targets = [
        ("refund_policy.md", "refund_policy.pdf", "AuraRetail Global Refund & VIP Exception Policy (FY2026)"),
        ("vip_tier_and_channel_dictionary.md", "vip_tier_sla_handbook.pdf", "AuraRetail Legacy Schema & VIP SLA Handbook"),
    ]
    for md_name, pdf_name, title in targets:
        lines = (src_dir / md_name).read_text(encoding="utf-8").splitlines()
        out_path = args.output_dir / pdf_name
        write_simple_pdf(title, lines, out_path)
        print(f"Generated valid PDF: {out_path} ({out_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
