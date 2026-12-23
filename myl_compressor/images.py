from pathlib import Path

from PIL import Image, ImageOps, ImageSequence

HEIF_EXTENSIONS = frozenset({".heic", ".heif"})

IMAGE_FORMATS = {
    ".jpg": "JPEG", ".jpeg": "JPEG", ".jpe": "JPEG", ".jfif": "JPEG",
    ".png": "PNG", ".webp": "WEBP", ".avif": "AVIF",
    ".tif": "TIFF", ".tiff": "TIFF", ".bmp": "BMP", ".gif": "GIF",
}

LOSSY_STAGES = (
    (1, 94), (1, 87), (1, 76), (1, 63),
    (.85, 82), (.70, 80), (.55, 77), (.40, 76),
    (.30, 72), (.20, 67), (.12, 60), (.07, 52), (.035, 45),
)
RESIZE_STAGES = (.85, .70, .55, .40, .30, .20, .12, .07, .035)


def resized(image: Image.Image, ratio: float) -> Image.Image:
    if ratio == 1:
        return image
    if image.mode == "P":
        image = image.convert("RGBA" if image.has_transparency_data else "RGB")
    if image.mode == "1":
        image = image.convert("L")
    return image.resize(
        (max(1, round(image.width * ratio)), max(1, round(image.height * ratio))),
        Image.Resampling.LANCZOS,
    )


def compress_image(source: Path, candidate: Path, already_fits: bool, check, consider) -> str:
    fmt = IMAGE_FORMATS[source.suffix.lower()]
    with Image.open(source) as opened:
        if opened.format != fmt:
            raise ValueError("Dosya içeriği uzantısıyla eşleşmiyor.")
        if already_fits:
            for _ in ImageSequence.Iterator(opened):
                check()
                opened.load()
            return ""

        if getattr(opened, "n_frames", 1) > 1:
            if fmt == "TIFF":
                return compress_tiff(opened, candidate, check, consider)
            for _ in ImageSequence.Iterator(opened):
                check()
                opened.load()
            return "Bu çok kareli görsel, kareleri korunarak 1 MB altına indirilemedi."

        opened.load()
        image = ImageOps.exif_transpose(opened)
        icc = opened.info.get("icc_profile")
        dpi = opened.info.get("dpi")
        # Avoid carrying a stale EXIF orientation into a transformed image.
        image.info.pop("exif", None)

        def save(frame, description, **options):
            check()
            if icc and frame.mode == image.mode and fmt in {"JPEG", "PNG", "WEBP", "TIFF", "AVIF"}:
                options["icc_profile"] = icc
            if dpi and fmt in {"JPEG", "PNG", "TIFF", "BMP"}:
                options["dpi"] = dpi
            frame.save(candidate, format=fmt, **options)
            return consider(description)

        lossless = {
            "PNG": {"optimize": True}, "WEBP": {"lossless": True, "method": 5, "exact": True},
            "TIFF": {"compression": "tiff_adobe_deflate"}, "GIF": {"optimize": True},
            "BMP": {},
        }
        # A lossy WebP can grow substantially if a lossless version is attempted.
        if fmt in lossless and save(image, "Kayıpsız", **lossless[fmt]):
            return ""
        if fmt in {"JPEG", "WEBP", "AVIF"}:
            for ratio, quality in LOSSY_STAGES:
                frame = resized(image, ratio)
                options = {"quality": quality}
                if fmt == "JPEG":
                    options.update(optimize=quality < 87, subsampling=0 if quality >= 87 else 2)
                elif fmt == "WEBP":
                    options.update(method=4, exact=True)
                if save(frame, "Görsel sıkıştırma" if ratio == 1 else "Görsel küçültme", **options):
                    return ""
        else:
            for ratio in RESIZE_STAGES:
                frame = resized(image, ratio)
                if save(frame, "Görsel küçültme", **lossless[fmt]):
                    return ""
        return ""


def compress_tiff(opened, candidate, check, consider) -> str:
    for ratio in (1, *RESIZE_STAGES):
        frames = []
        total_pixels = 0
        for page in ImageSequence.Iterator(opened):
            check()
            frame = resized(ImageOps.exif_transpose(page), ratio)
            total_pixels += frame.width * frame.height
            if total_pixels > 65_000_000:
                break
            frames.append(frame)
        else:
            frames[0].save(
                candidate, format="TIFF", save_all=True, append_images=frames[1:],
                compression="tiff_adobe_deflate",
            )
            if consider("Kayıpsız TIFF" if ratio == 1 else "TIFF küçültme"):
                return ""
    return ""
