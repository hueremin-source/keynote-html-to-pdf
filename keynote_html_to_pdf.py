#!/usr/bin/env python3
"""Build a PDF with clickable links from a Keynote HTML export folder."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import fitz


def keynote_rect_to_fitz_rect(
    rect: dict,
    page_width: float,
    page_height: float,
    slide_width: float,
    slide_height: float,
) -> fitz.Rect:
    """Convert Keynote top-left coords to a fitz rectangle."""
    scale_x = page_width / slide_width
    scale_y = page_height / slide_height

    x0 = float(rect["x"]) * scale_x
    y0 = float(rect["y"]) * scale_y
    x1 = (float(rect["x"]) + float(rect["width"])) * scale_x
    y1 = (float(rect["y"]) + float(rect["height"])) * scale_y
    return fitz.Rect(x0, y0, x1, y1)


def load_header(export_dir: Path) -> dict:
    header_path = export_dir / "assets" / "header.json"
    if not header_path.exists():
        raise FileNotFoundError(f"Not a Keynote HTML export: missing {header_path}")
    with header_path.open(encoding="utf-8") as f:
        return json.load(f)


def hyperlink_target_rect(rect_dict: dict) -> fitz.Rect:
    return fitz.Rect(
        rect_dict["x"],
        rect_dict["y"],
        rect_dict["x"] + rect_dict["width"],
        rect_dict["y"] + rect_dict["height"],
    )


def hyperlink_works_on_page(page: fitz.Page, link: dict) -> bool:
    text = page.get_textbox(hyperlink_target_rect(link["targetRectangle"])).strip()
    if len(text) < 4:
        return False

    url = link["url"].lower()
    host = url.split("/")[2] if "/" in url else url
    host_key = host.removeprefix("www.").split(".")[0]
    if host_key and host_key in text.lower():
        return True

    return len(text) >= 8


def hyperlink_page_score(page: fitz.Page, hyperlinks: list[dict]) -> int:
    """Count hyperlinks whose rectangles overlap visible text on this PDF page."""
    score = 0
    for link in hyperlinks:
        if not hyperlink_works_on_page(page, link):
            continue

        url = link["url"].lower()
        host = url.split("/")[2] if "/" in url else url
        host_key = host.removeprefix("www.").split(".")[0]
        text = page.get_textbox(hyperlink_target_rect(link["targetRectangle"])).strip().lower()
        if host_key and host_key in text:
            score += 2
        else:
            score += 1
    return score


def filter_working_hyperlinks(page: fitz.Page, hyperlinks: list[dict]) -> list[dict]:
    return [link for link in hyperlinks if hyperlink_works_on_page(page, link)]


def page_text_length(page: fitz.Page) -> int:
    return len(page.get_text())


def page_visual_signature(page: fitz.Page) -> str:
    pix = page.get_pixmap(matrix=fitz.Matrix(0.2, 0.2))
    return hashlib.md5(pix.tobytes()).hexdigest()


def select_pdf_page(
    slide_doc: fitz.Document,
    hyperlinks: list[dict],
    *,
    is_first_slide: bool = False,
    previous_slide_doc: fitz.Document | None = None,
) -> int:
    """Pick the PDF page that contains this slide's real content."""
    if slide_doc.page_count == 1 or is_first_slide:
        return 0

    if hyperlinks:
        scores = [
            hyperlink_page_score(slide_doc[page_index], hyperlinks)
            for page_index in range(slide_doc.page_count)
        ]
        best_score = max(scores)
        if best_score > 0:
            return scores.index(best_score)

    last_page = slide_doc.page_count - 1
    if (
        previous_slide_doc
        and slide_doc.page_count > 1
        and page_visual_signature(slide_doc[0])
        == page_visual_signature(previous_slide_doc[previous_slide_doc.page_count - 1])
        and page_text_length(slide_doc[last_page]) > 0
    ):
        return last_page

    if page_text_length(slide_doc[last_page]) > 0:
        return last_page

    return 0


def append_pdf_page(
    output_doc: fitz.Document,
    slide_doc: fitz.Document,
    page_index: int,
) -> fitz.Page:
    output_doc.insert_pdf(slide_doc, from_page=page_index, to_page=page_index)
    return output_doc[-1]


def add_links_to_page(
    page: fitz.Page,
    hyperlinks: list[dict],
    *,
    slide_width: float,
    slide_height: float,
) -> int:
    page_width = page.rect.width
    page_height = page.rect.height
    added = 0

    for link in hyperlinks:
        rect = keynote_rect_to_fitz_rect(
            link["targetRectangle"],
            page_width,
            page_height,
            slide_width,
            slide_height,
        )
        page.insert_link(
            {
                "kind": fitz.LINK_URI,
                "from": rect,
                "uri": link["url"],
            }
        )
        added += 1

    return added


def slide_hyperlinks(slide_json_path: Path) -> list[dict]:
    with slide_json_path.open(encoding="utf-8") as f:
        data = json.load(f)

    links: list[dict] = []
    for event in data.get("events", []):
        for link in event.get("hyperlinks", []):
            url = link.get("url")
            rect = link.get("targetRectangle")
            if url and rect:
                links.append({"url": url, "targetRectangle": rect})
    return links


def output_name(header: dict, export_dir: Path) -> str:
    title = header.get("title") or header.get("filename") or export_dir.name
    title = re.sub(r"\.key$", "", title, flags=re.IGNORECASE)
    return f"{title}.pdf"


def build_pdf(export_dir: Path, output_path: Path | None = None) -> Path:
    export_dir = export_dir.resolve()
    header = load_header(export_dir)

    slide_width = float(header.get("slideWidth", 1024))
    slide_height = float(header.get("slideHeight", 768))
    slide_list = header.get("slideList", [])
    if not slide_list:
        raise ValueError("No slides found in header.json")

    if output_path is None:
        output_path = export_dir / output_name(header, export_dir)
    else:
        output_path = output_path.resolve()

    output_doc = fitz.open()
    total_links = 0
    skipped_slides = 0
    merged_link_slides = 0
    previous_signature: str | None = None

    for slide_index, slide_id in enumerate(slide_list):
        slide_dir = export_dir / "assets" / slide_id
        pdf_path = slide_dir / "assets" / f"{slide_id}.pdf"
        json_path = slide_dir / f"{slide_id}.json"

        if not pdf_path.exists():
            raise FileNotFoundError(f"Missing slide PDF: {pdf_path}")
        if not json_path.exists():
            raise FileNotFoundError(f"Missing slide JSON: {json_path}")

        hyperlinks = slide_hyperlinks(json_path)
        previous_slide_doc = None
        if slide_index > 0:
            previous_slide_id = slide_list[slide_index - 1]
            previous_pdf_path = (
                export_dir / "assets" / previous_slide_id / "assets" / f"{previous_slide_id}.pdf"
            )
            previous_slide_doc = fitz.open(previous_pdf_path)

        slide_doc = fitz.open(pdf_path)
        page_index = select_pdf_page(
            slide_doc,
            hyperlinks,
            is_first_slide=slide_index == 0,
            previous_slide_doc=previous_slide_doc,
        )
        if previous_slide_doc is not None:
            previous_slide_doc.close()

        source_page = slide_doc[page_index]
        signature = page_visual_signature(source_page)
        working_links = filter_working_hyperlinks(source_page, hyperlinks)

        if (
            previous_signature
            and signature == previous_signature
            and output_doc.page_count > 0
        ):
            if working_links:
                total_links += add_links_to_page(
                    output_doc[-1],
                    working_links,
                    slide_width=slide_width,
                    slide_height=slide_height,
                )
                merged_link_slides += 1

            added_trailing_page = False
            trailing_page = slide_doc.page_count - 1
            if (
                trailing_page != page_index
                and page_text_length(slide_doc[trailing_page]) > 0
            ):
                trailing_signature = page_visual_signature(slide_doc[trailing_page])
                if trailing_signature != previous_signature:
                    append_pdf_page(output_doc, slide_doc, trailing_page)
                    previous_signature = trailing_signature
                    added_trailing_page = True

            if not working_links and not added_trailing_page:
                skipped_slides += 1

            slide_doc.close()
            continue

        out_page = append_pdf_page(output_doc, slide_doc, page_index)
        slide_doc.close()

        previous_signature = signature
        total_links += add_links_to_page(
            out_page,
            working_links,
            slide_width=slide_width,
            slide_height=slide_height,
        )

    page_count = output_doc.page_count
    output_doc.save(output_path, garbage=4, deflate=True)
    output_doc.close()

    print(f"Created: {output_path}")
    print(
        f"Slides: {page_count} "
        f"(from {len(slide_list)}, skipped {skipped_slides}, "
        f"merged links {merged_link_slides}), links: {total_links}"
    )
    return output_path


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(
            "Usage: keynote_html_to_pdf.py <keynote_html_folder> [output.pdf]",
            file=sys.stderr,
        )
        return 1

    export_dir = Path(argv[1])
    if not export_dir.is_dir():
        print(f"Error: not a directory: {export_dir}", file=sys.stderr)
        return 1

    output_path = Path(argv[2]) if len(argv) > 2 else None
    try:
        build_pdf(export_dir, output_path)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))