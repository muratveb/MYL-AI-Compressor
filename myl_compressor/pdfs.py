from io import BytesIO
from pathlib import Path

import pikepdf
import pypdfium2 as pdfium
from PIL import Image, UnidentifiedImageError
from pikepdf import Dictionary, Name, ObjectStreamMode, Pdf, PdfImage

PDF_IMAGE_STAGES = ((1, 91), (1, 78), (.75, 82), (.55, 75), (.36, 70), (.23, 63))
PDF_RASTER_STAGES = ((180, 84), (144, 81), (120, 78), (96, 74), (80, 69), (66, 63))
SAVE_OPTIONS = {"object_stream_mode": ObjectStreamMode.generate, "recompress_flate": True}


def compress_pdf(source: Path, candidate: Path, already_fits: bool, allow_raster: bool,
                 check, consider) -> str:
    with Pdf.open(source) as pdf:
        if not pdf.pages:
            raise ValueError("PDF sayfa içermiyor.")
        if already_fits:
            return ""
        if pdf.is_encrypted:
            return "Parola korumalı PDF'nin güvenlik ayarları korunuyor."
        if pdf.Root.get("/Perms") is not None or any(
            isinstance(obj, Dictionary) and (
                obj.get("/ByteRange") is not None or obj.get("/Type") == Name.Sig
            )
            for obj in pdf.objects
        ):
            return "Dijital imzalı PDF'nin imzasını korumak için özgün dosya gerekiyor."

        check()
        pdf.save(candidate, **SAVE_OPTIONS)
        if consider("Kayıpsız PDF"):
            return ""
        has_simple_images = any(is_rewritable_image(obj) for obj in pdf.objects)
        has_annotations = any(page.obj.get("/Annots") or page.obj.get("/AF") for page in pdf.pages)
        names = pdf.Root.get("/Names")
        has_special_content = (
            pdf.Root.get("/AcroForm") is not None
            or pdf.Root.get("/AF") is not None
            or pdf.Root.get("/Collection") is not None
            or (names is not None and names.get("/EmbeddedFiles") is not None)
            or has_annotations
        )

    if has_simple_images:
        for ratio, quality in PDF_IMAGE_STAGES:
            check()
            with Pdf.open(source) as pdf:
                for obj in pdf.objects:
                    check()
                    if is_rewritable_image(obj):
                        recompress_image(obj, ratio, quality)
                pdf.save(candidate, **SAVE_OPTIONS)
            if consider("PDF görselleri · metin korunur"):
                return ""
    if has_special_content:
        return "Form, ek veya açıklama içeren PDF'nin etkileşimli öğeleri korunuyor."
    if not allow_raster:
        return "PDF 1 MB altına inmedi. Sayfaları görsele dönüştürme seçeneği kapalı."
    try:
        with pdfium.PdfDocument(source) as document:
            for dpi, quality in PDF_RASTER_STAGES:
                check()
                rasterize(document, candidate, dpi, quality, check)
                if consider(f"İleri PDF · {dpi} dpi"):
                    return ""
    except pdfium.PdfiumError as exc:
        return f"PDF sayfaları işlenemedi. {exc}"
    return "PDF, okunabilirlik için belirlenen en düşük çözünürlükte 1 MB altına inmedi."


def is_rewritable_image(obj) -> bool:
    # Simple color spaces only. Masks and custom decode arrays can change the
    # meaning or dimensions of the sample data and must be kept as-is.
    return (
        isinstance(obj, pikepdf.Stream)
        and obj.get("/Subtype") == Name.Image
        and obj.get("/ColorSpace") in (Name.DeviceRGB, Name.DeviceGray)
        and obj.get("/BitsPerComponent") == 8
        and obj.get("/Filter") in (Name.DCTDecode, Name.FlateDecode)
        and int(obj.get("/Width", 0)) * int(obj.get("/Height", 0)) >= 100_000
        and not any(key in obj for key in (
            "/Mask", "/SMask", "/SMaskInData", "/Decode", "/ImageMask", "/Alternates",
        ))
    )


def jpeg_bytes(image, quality: int) -> bytes:
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=quality, optimize=quality < 82,
               subsampling=0 if quality >= 82 else 2)
    return buffer.getvalue()


def recompress_image(obj, ratio: float, quality: int) -> None:
    length = int(obj.get("/Length", 0))
    if length < 8_000:
        return
    try:
        image = PdfImage(obj).as_pil_image()
        expected_mode = "RGB" if obj["/ColorSpace"] == Name.DeviceRGB else "L"
        if image.mode != expected_mode:
            return
        if ratio < 1:
            # Keep small scan details at a reasonable resolution when possible.
            scale = max(ratio, min(1, 450 / max(image.size)))
            image = image.resize(
                (max(1, round(image.width * scale)), max(1, round(image.height * scale))),
                resample=Image.Resampling.LANCZOS,
            )
        payload = jpeg_bytes(image, quality)
    except (pikepdf.PdfError, pikepdf.UnsupportedImageTypeError, UnidentifiedImageError, OSError):
        return
    if len(payload) < length:
        obj.write(payload, filter=Name.DCTDecode, decode_parms=None)
        obj["/Width"], obj["/Height"] = image.size


def rasterize(document, candidate: Path, dpi: int, quality: int, check) -> None:
    with Pdf.new() as output:
        for index in range(len(document)):
            check()
            page = document[index]
            try:
                width, height = page.get_size()
                scale = min(dpi / 72, 5_000 / max(width, height))
                bitmap = page.render(scale=scale, draw_annots=True)
                try:
                    image = bitmap.to_pil().convert("RGB")
                    encoded = jpeg_bytes(image, quality)
                finally:
                    bitmap.close()
            finally:
                page.close()
            target = output.add_blank_page(page_size=(width, height))
            stream = output.make_stream(encoded)
            stream["/Type"] = Name.XObject
            stream["/Subtype"] = Name.Image
            stream["/Filter"] = Name.DCTDecode
            stream["/Width"], stream["/Height"] = image.size
            stream["/ColorSpace"] = Name.DeviceRGB
            stream["/BitsPerComponent"] = 8
            target.obj["/Resources"] = Dictionary(XObject=Dictionary(Im0=stream))
            target.obj["/Contents"] = output.make_stream(
                f"q {width:.6f} 0 0 {height:.6f} 0 0 cm /Im0 Do Q\n".encode("ascii")
            )
        output.save(candidate, object_stream_mode=ObjectStreamMode.generate)
