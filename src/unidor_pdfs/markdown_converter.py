import os
import re
import statistics
import tempfile
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import pymupdf


_LIST_MARKER = re.compile(
    r"^\s*(?P<marker>[-*+•·‣◦▪‒–]|\d+[.)]|[A-Za-z][.)])\s+(?P<text>.+)$"
)


def _line_text_and_style(
    line: dict[str, Any],
) -> tuple[str, float, bool]:
    spans = line.get("spans", [])
    text = " ".join(
        "".join(span.get("text", "") for span in spans).split()
    )
    if not text:
        return "", 0, False

    font_size = max(span.get("size", 0) for span in spans)
    is_bold = any(
        span.get("flags", 0) & 16
        or "bold" in span.get("font", "").casefold()
        for span in spans
    )
    return text, font_size, is_bold


def _render_line(
    line: dict[str, Any], links: list[tuple[str, str]]
) -> tuple[str, float, bool]:
    rendered_spans = []
    previous_span = None
    for span in line.get("spans", []):
        raw_text = " ".join(span.get("text", "").split())
        text = raw_text
        if not text:
            continue
        flags = span.get("flags", 0)
        if flags & 8 or "mono" in span.get("font", "").casefold():
            text = f"`{text.replace('`', chr(92) + '`')}`"
        else:
            if flags & 2 or "italic" in span.get("font", "").casefold():
                text = f"*{text}*"
            if flags & 16 or "bold" in span.get("font", "").casefold():
                text = f"**{text}**"
        if previous_span is not None:
            previous_bbox = previous_span.get("bbox")
            current_bbox = span.get("bbox")
            gap = (
                current_bbox[0] - previous_bbox[2]
                if previous_bbox and current_bbox
                else 0
            )
            separator = " " if gap > max(1, span.get("size", 0) * 0.12) else ""
            rendered_spans.append(separator)
        rendered_spans.append(text)
        previous_span = span

    text, font_size, is_bold = _line_text_and_style(line)
    rendered = "".join(rendered_spans)
    rendered = re.sub(r"\s+", " ", rendered).strip() or text
    for linked_text, uri in links:
        if linked_text in rendered:
            rendered = rendered.replace(
                linked_text, f"[{linked_text}](<{uri}>)", 1
            )
    return rendered, font_size, is_bold


def _heading_level(
    font_size: float, is_bold: bool, body_font_size: float
) -> int | None:
    if body_font_size <= 0:
        return None

    ratio = font_size / body_font_size
    if ratio >= 1.8:
        return 2
    if ratio >= 1.35:
        return 3
    if is_bold and ratio >= 1.15:
        return 4
    return None


def _available_images_directory(output_path: Path) -> Path:
    base = output_path.with_name(f"{output_path.stem}_images")
    candidate = base
    suffix = 2
    while candidate.exists():
        candidate = base.with_name(f"{base.name}_{suffix}")
        suffix += 1
    return candidate


def _render_table(rows: list[list[Any]]) -> str | None:
    rows = [
        ["" if cell is None else " ".join(str(cell).split()) for cell in row]
        for row in rows
    ]
    rows = [row for row in rows if any(cell for cell in row)]
    if not rows:
        return None

    column_count = max(map(len, rows))
    if column_count < 2:
        return None

    normalized_rows = [
        [cell.replace("|", r"\|") for cell in row]
        + [""] * (column_count - len(row))
        for row in rows
    ]
    header = normalized_rows[0]
    separator = ["---"] * column_count
    body = normalized_rows[1:]
    return "\n".join(
        ["| " + " | ".join(header) + " |",
         "| " + " | ".join(separator) + " |"]
        + ["| " + " | ".join(row) + " |" for row in body]
    )


def _render_text_block(
    block: dict[str, Any],
    body_font_size: float,
    links: list[tuple[tuple, str, str]],
) -> list[str]:
    output = []
    paragraph = []
    list_items = []
    list_indent = None

    def flush_paragraph():
        if paragraph:
            output.append(" ".join(paragraph))
            paragraph.clear()

    def flush_list():
        nonlocal list_indent
        if list_items:
            output.append("\n".join(list_items))
            list_items.clear()
        list_indent = None

    for line in block.get("lines", []):
        line_bbox = tuple(line.get("bbox", (0, 0, 0, 0)))
        line_links = [
            (linked_text, uri)
            for bbox, linked_text, uri in links
            if _rect_intersection_area(line_bbox, bbox) > 0
        ]
        text, font_size, is_bold = _render_line(line, line_links)
        if not text:
            continue

        heading_level = _heading_level(font_size, is_bold, body_font_size)
        if heading_level is not None:
            flush_paragraph()
            flush_list()
            output.append(f"{'#' * heading_level} {text}")
            continue

        list_match = _LIST_MARKER.match(text)
        if list_match:
            flush_paragraph()
            marker = list_match.group("marker")
            item_text = list_match.group("text")
            if list_indent is None:
                list_indent = line_bbox[0]
            indentation = max(
                0, round((line_bbox[0] - list_indent) / 12)
            )
            if marker[0].isdigit():
                list_items.append(f"{'  ' * indentation}{marker} {item_text}")
            elif marker[0].isalpha():
                number = ord(marker[0].casefold()) - ord("a") + 1
                list_items.append(
                    f"{'  ' * indentation}{number}. {item_text}"
                )
            else:
                list_items.append(f"{'  ' * indentation}- {item_text}")
            continue

        if list_items:
            if line_bbox[0] > list_indent + 3:
                list_items[-1] += "  \n  " + text
                continue
            flush_list()
        paragraph.append(text)

    flush_paragraph()
    flush_list()
    return output


def _rect_intersection_area(first: tuple, second: tuple) -> float:
    width = max(0, min(first[2], second[2]) - max(first[0], second[0]))
    height = max(0, min(first[3], second[3]) - max(first[1], second[1]))
    return width * height


def _page_tables(page):
    if not hasattr(page, "find_tables"):
        return []
    return [
        (tuple(table.bbox), table.extract())
        for table in page.find_tables().tables
    ]


def _page_links(page):
    links = []
    for link in page.get_links():
        uri = link.get("uri", "")
        if not uri.casefold().startswith(("http://", "https://", "mailto:")):
            continue
        rect = tuple(link["from"])
        words = [
            word
            for word in page.get_text("words", clip=link["from"], sort=True)
            if _rect_intersection_area(tuple(word[:4]), rect)
            >= (word[2] - word[0]) * (word[3] - word[1]) * 0.5
        ]
        linked_text = " ".join(word[4] for word in words)
        if linked_text:
            links.append((rect, linked_text, uri))
    return links


def _page_elements(
    page,
    page_data,
    body_font_size,
    document_index,
    page_number,
    image_directory_name,
    image_directory,
    image_count,
):
    elements = []
    tables = _page_tables(page)
    links = _page_links(page)
    for bbox, rows in tables:
        rendered = _render_table(rows)
        if rendered:
            elements.append((bbox, "text", rendered))

    for block in page_data.get("blocks", []):
        bbox = tuple(block.get("bbox", (0, 0, 0, 0)))
        if block.get("type") == 0:
            block_area = max(
                1, (bbox[2] - bbox[0]) * (bbox[3] - bbox[1])
            )
            if any(
                _rect_intersection_area(bbox, table_bbox) / block_area > 0.5
                for table_bbox, _ in tables
            ):
                continue
            elements.extend(
                (bbox, "text", text)
                for text in _render_text_block(block, body_font_size, links)
            )
        elif block.get("type") == 1 and block.get("image"):
            image_count += 1
            extension = block.get("ext", "png").casefold()
            if not extension.isalnum():
                extension = "png"
            filename = (
                f"document_{document_index:03d}_"
                f"page_{page_number:04d}_"
                f"image_{image_count:04d}.{extension}"
            )
            (image_directory / filename).write_bytes(block["image"])
            elements.append(
                (
                    bbox,
                    "text",
                    f"![Imagen, página {page_number}]"
                    f"({image_directory_name}/{filename})",
                )
            )

    elements.sort(key=lambda element: (element[0][1], element[0][0]))
    return [element[2] for element in elements], image_count


def convert_pdfs_to_markdown(
    pdf_paths: Iterable[str | Path], output_path: str | Path
) -> Path:
    """Convert PDF text, tables, lists, and embedded images into Markdown."""
    output_path = Path(output_path).expanduser().resolve()
    if not output_path.parent.is_dir():
        raise NotADirectoryError(
            f"No existe la carpeta de destino: {output_path.parent}"
        )

    paths = [Path(path).expanduser().resolve() for path in pdf_paths]
    images_directory = _available_images_directory(output_path)
    markdown = []
    image_count = 0
    with tempfile.TemporaryDirectory(
        prefix=".markdown-images-", dir=output_path.parent
    ) as temporary_images:
        temporary_images = Path(temporary_images)
        temporary_image_files = temporary_images / "images"
        temporary_image_files.mkdir()

        for document_index, pdf_path in enumerate(paths, start=1):
            document = pymupdf.open(pdf_path)
            try:
                pages = [
                    (page, page.get_text("dict")) for page in document
                ]
                font_sizes = []
                for _, page_data in pages:
                    for block in page_data.get("blocks", []):
                        if block.get("type") != 0:
                            continue
                        for line in block.get("lines", []):
                            _, font_size, _ = _line_text_and_style(line)
                            if font_size > 0:
                                font_sizes.append(font_size)
                body_font_size = (
                    statistics.median(font_sizes) if font_sizes else 0
                )
                if markdown:
                    markdown.append("---")
                markdown.extend((f"# {pdf_path.stem}", ""))

                for page_number, (page, page_data) in enumerate(pages, start=1):
                    page_content, image_count = _page_elements(
                        page,
                        page_data,
                        body_font_size,
                        document_index,
                        page_number,
                        images_directory.name,
                        temporary_image_files,
                        image_count,
                    )
                    if page_content:
                        if page_number > 1:
                            markdown.extend(("", "---", ""))
                        markdown.extend(("\n\n".join(page_content), ""))
            finally:
                document.close()

        temporary_output = temporary_images / output_path.name
        temporary_output.write_text(
            "\n".join(markdown).rstrip() + "\n",
            encoding="utf-8",
            newline="\n",
        )

        if image_count:
            temporary_image_files.rename(images_directory)
        os.replace(temporary_output, output_path)

    return output_path
