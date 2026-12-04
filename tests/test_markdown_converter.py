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
            self.assertIn("### **Subtitulo**", markdown)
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

    def test_converts_bulleted_numbered_lists_and_tables(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            pdf_path = directory / "elementos.pdf"
            output_path = directory / "elementos.md"

            document = pymupdf.open()
            page = document.new_page()
            page.insert_text((60, 40), "Elementos", fontsize=20)
            page.insert_text((60, 80), "• Elemento uno", fontsize=11)
            page.insert_text((60, 100), "• Elemento dos", fontsize=11)
            page.insert_text((60, 140), "1. Primer paso", fontsize=11)
            page.insert_text((60, 160), "2. Segundo paso", fontsize=11)
            page.insert_text(
                (60, 185), "Texto en negrita", fontsize=11, fontname="hebo"
            )
            page.insert_text((60, 320), "Visitar sitio", fontsize=11)
            link_rect = page.search_for("Visitar sitio")[0]
            page.insert_link(
                {
                    "kind": pymupdf.LINK_URI,
                    "from": link_rect,
                    "uri": "https://example.com",
                }
            )

            shape = page.new_shape()
            for x in (60, 180, 300):
                shape.draw_line((x, 220), (x, 310))
            for y in (220, 250, 280, 310):
                shape.draw_line((60, y), (300, y))
            shape.finish(color=(0, 0, 0), width=1)
            shape.commit()
            page.insert_text((70, 240), "Nombre", fontsize=10)
            page.insert_text((190, 240), "Edad", fontsize=10)
            page.insert_text((70, 270), "Ana", fontsize=10)
            page.insert_text((190, 270), "30", fontsize=10)
            page.insert_text((70, 300), "Luis", fontsize=10)
            page.insert_text((190, 300), "25", fontsize=10)
            document.save(pdf_path)
            document.close()

            convert_pdfs_to_markdown([pdf_path], output_path)

            markdown = output_path.read_text(encoding="utf-8")
            self.assertIn("- Elemento uno", markdown)
            self.assertIn("- Elemento dos", markdown)
            self.assertIn("1. Primer paso", markdown)
            self.assertIn("2. Segundo paso", markdown)
            self.assertIn("**Texto en negrita**", markdown)
            self.assertIn(
                "[Visitar sitio](<https://example.com>)", markdown
            )
            self.assertIn("| Nombre |  | Edad |", markdown)
            self.assertIn("| Ana |  | 30 |", markdown)
            self.assertIn("| Luis |  | 25 |", markdown)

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
