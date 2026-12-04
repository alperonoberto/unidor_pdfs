import tempfile
import unittest
from pathlib import Path

import pymupdf
from PIL import Image

from unidor_pdfs.markdown_converter import convert_pdfs_to_markdown


class ConvertPdfsToMarkdownTests(unittest.TestCase):
    def test_converts_headings_text_and_images(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            pdf_path = directory / "informe.pdf"
            output_path = directory / "informe.md"
            (directory / "informe_images").mkdir()

            image_path = directory / "imagen.png"
            Image.new("RGB", (4, 4), "red").save(image_path)
            image_bytes = image_path.read_bytes()

            document = pymupdf.open()
            page = document.new_page()
            page.insert_text((72, 72), "Titulo principal", fontsize=24)
            page.insert_text(
                (72, 110), "Subtitulo", fontsize=16, fontname="hebo"
            )
            for line_number in range(5):
                page.insert_text(
                    (72, 150 + line_number * 16),
                    f"Texto normal {line_number}",
                    fontsize=11,
                )
            page.insert_image(
                pymupdf.Rect(72, 250, 120, 298), stream=image_bytes
            )
            document.save(pdf_path)
            document.close()

            convert_pdfs_to_markdown([pdf_path], output_path)

            markdown = output_path.read_text(encoding="utf-8")
            self.assertIn("# informe", markdown)
            self.assertIn("## Titulo principal", markdown)
            self.assertIn("### Subtitulo", markdown)
            self.assertIn("Texto normal 0", markdown)

            image_links = [
                line for line in markdown.splitlines() if line.startswith("![")
            ]
            self.assertEqual(len(image_links), 1)
            image_path = directory / image_links[0].split("](", 1)[1][:-1]
            self.assertTrue(image_path.is_file())
            self.assertTrue(
                image_path.is_relative_to(directory / "informe_images_2")
            )

    def test_combines_multiple_pdfs_and_avoids_existing_image_folder(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            pdf_paths = []
            for name, text in (("primero", "Texto uno"), ("segundo", "Texto dos")):
                pdf_path = directory / f"{name}.pdf"
                document = pymupdf.open()
                document.new_page().insert_text((72, 72), text)
                document.save(pdf_path)
                document.close()
                pdf_paths.append(pdf_path)

            (directory / "resultado_images").mkdir()
            output_path = directory / "resultado.md"

            convert_pdfs_to_markdown(pdf_paths, output_path)

            markdown = output_path.read_text(encoding="utf-8")
            self.assertLess(
                markdown.index("# primero"), markdown.index("# segundo")
            )
            self.assertIn("Texto uno", markdown)
            self.assertIn("Texto dos", markdown)


if __name__ == "__main__":
    unittest.main()
