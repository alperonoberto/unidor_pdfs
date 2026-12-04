import os
import statistics
import tempfile
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import pymupdf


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


def _heading_level(
    font_size: float, is_bold: bool, body_font_size: float
) -> int | None:
    if body_font_size <= 0:
        return None

    ratio = font_size / body_font_size
    if ratio >= 1.35:
        return 2 if ratio >= 1.8 else 3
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


def convert_pdfs_to_markdown(
    pdf_paths: Iterable[str | Path], output_path: str | Path
) -> Path:
    """Convert PDF text and embedded images into one Markdown document."""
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
                pages = [page.get_text("dict") for page in document]
                font_sizes = []
                for page in pages:
                    for block in page.get("blocks", []):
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

                for page_number, page in enumerate(pages, start=1):
                    page_content = []
                    for block in page.get("blocks", []):
                        if block.get("type") == 0:
                            paragraph = []
                            for line in block.get("lines", []):
                                text, font_size, is_bold = _line_text_and_style(
                                    line
                                )
                                if not text:
                                    continue
                                heading_level = _heading_level(
                                    font_size, is_bold, body_font_size
                                )
                                if heading_level is not None:
                                    if paragraph:
                                        page_content.append(
                                            " ".join(paragraph)
                                        )
                                        paragraph = []
                                    page_content.append(
                                        f"{'#' * heading_level} {text}"
                                    )
                                else:
                                    paragraph.append(text)
                            if paragraph:
                                page_content.append(" ".join(paragraph))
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
                            (temporary_image_files / filename).write_bytes(
                                block["image"]
                            )
                            page_content.append(
                                f"![Imagen, página {page_number}]"
                                f"({images_directory.name}/{filename})"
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
