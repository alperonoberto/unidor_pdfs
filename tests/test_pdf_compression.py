import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from PIL import Image
import pymupdf

from unidor_pdfs.pdf_compression import optimize_pdf_images


class OptimizePdfImagesTests(unittest.TestCase):
    def test_compression_levels_reduce_image_pdf_size_in_order(self):
        with tempfile.TemporaryDirectory() as directory:
            pdf_path = Path(directory) / "escaneado.pdf"
            image_bytes = io.BytesIO()
            Image.effect_noise((1700, 2400), 100).convert("RGB").save(
                image_bytes, format="JPEG", quality=94
            )

            document = pymupdf.open()
            page = document.new_page(width=612, height=792)
            page.insert_image(page.rect, stream=image_bytes.getvalue())
            page.insert_text((40, 40), "Texto que se conserva", fontsize=12)
            document.save(pdf_path)
            document.close()

            compressed_sizes = {}
            for level in ("baja", "medio", "alta"):
                document = pymupdf.open(pdf_path)
                optimize_pdf_images(document, level)
                compressed_sizes[level] = len(
                    document.tobytes(
                        garbage=4,
                        deflate=True,
                        deflate_images=True,
                        deflate_fonts=True,
                        use_objstms=True,
                    )
                )
                self.assertIn("Texto que se conserva", document[0].get_text())
                document.close()

            original_size = pdf_path.stat().st_size
            self.assertLess(compressed_sizes["baja"], original_size)
            self.assertLess(compressed_sizes["medio"], compressed_sizes["baja"])
            self.assertLess(compressed_sizes["alta"], compressed_sizes["medio"])

    def test_no_compression_leaves_images_unchanged(self):
        document = Mock()

        optimize_pdf_images(document, "ninguna")

        document.rewrite_images.assert_not_called()

    def test_rejects_unknown_compression_level(self):
        document = pymupdf.open()
        document.new_page()
        try:
            with self.assertRaisesRegex(ValueError, "desconocido"):
                optimize_pdf_images(document, "extrema")
        finally:
            document.close()


if __name__ == "__main__":
    unittest.main()
