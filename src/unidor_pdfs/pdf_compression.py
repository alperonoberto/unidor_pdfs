_IMAGE_COMPRESSION_SETTINGS = {
    "baja": (220, 180, 80),
    "medio": (160, 120, 65),
    "alta": (150, 100, 45),
}


def optimize_pdf_images(document, compression_level: str) -> None:
    if compression_level == "ninguna":
        return

    try:
        dpi_threshold, dpi_target, quality = _IMAGE_COMPRESSION_SETTINGS[
            compression_level
        ]
    except KeyError as error:
        raise ValueError(
            f"Nivel de compresión desconocido: {compression_level}"
        ) from error

    document.rewrite_images(
        dpi_threshold=dpi_threshold,
        dpi_target=dpi_target,
        quality=quality,
    )
