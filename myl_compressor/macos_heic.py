"""Decode HEIC in-process using macOS Image I/O."""
from ctypes import CDLL, POINTER, byref, c_bool, c_char_p, c_int, c_long, c_size_t, c_void_p
from pathlib import Path

from .engine import JobError


def bind(library, name, result, *arguments):
    function = getattr(library, name)
    function.argtypes = arguments
    function.restype = result
    return function


def decode_heic(source: Path, directory: Path):
    cf = CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    io = CDLL("/System/Library/Frameworks/ImageIO.framework/ImageIO")
    create_url = bind(cf, "CFURLCreateFromFileSystemRepresentation", c_void_p,
                      c_void_p, c_char_p, c_long, c_bool)
    string = bind(cf, "CFStringCreateWithCString", c_void_p, c_void_p, c_char_p, c_int)
    release = bind(cf, "CFRelease", None, c_void_p)
    get_value = bind(cf, "CFDictionaryGetValue", c_void_p, c_void_p, c_void_p)
    get_number = bind(cf, "CFNumberGetValue", c_bool, c_void_p, c_long, POINTER(c_long))
    new_source = bind(io, "CGImageSourceCreateWithURL", c_void_p, c_void_p, c_void_p)
    count = bind(io, "CGImageSourceGetCount", c_size_t, c_void_p)
    properties = bind(io, "CGImageSourceCopyPropertiesAtIndex", c_void_p, c_void_p, c_size_t, c_void_p)
    create = bind(io, "CGImageDestinationCreateWithURL", c_void_p, c_void_p, c_void_p, c_size_t, c_void_p)
    add = bind(io, "CGImageDestinationAddImageFromSource", None, c_void_p, c_void_p, c_size_t, c_void_p)
    finish = bind(io, "CGImageDestinationFinalize", c_bool, c_void_p)
    keys = [c_void_p.in_dll(io, f"kCGImagePropertyPixel{axis}") for axis in ("Width", "Height")]

    def url(path):
        value = bytes(path)
        return create_url(None, value, len(value), False)

    def check_size(document, index):
        info = properties(document, index, None)
        if not info:
            raise JobError("HEIC görseli açılamadı.")
        try:
            dims = []
            for key in keys:
                value = get_value(info, key)
                number = c_long()
                if not value or not get_number(value, 10, byref(number)):
                    raise JobError("HEIC görseli açılamadı.")
                dims.append(number.value)
            if dims[0] * dims[1] > 30_000_000:
                raise JobError("The image exceeds the 30 megapixel conversion limit.")
        finally:
            release(info)

    source_url = url(source)
    png_type = string(None, b"public.png", 0x08000100)
    document = new_source(source_url, None) if source_url else None
    try:
        if not document or not png_type:
            raise JobError("HEIC görseli açılamadı.")
        frame_count = count(document)
        if not frame_count:
            raise JobError("HEIC görseli açılamadı.")
        for index in range(frame_count):
            check_size(document, index)
            path = directory / f"{index + 1:08}.png"
            output_url = url(path)
            destination = create(output_url, png_type, 1, None) if output_url else None
            try:
                if not destination:
                    raise JobError("HEIC görseli açılamadı.")
                add(destination, document, index, None)
                if not finish(destination):
                    raise JobError("HEIC görseli açılamadı.")
            finally:
                if destination:
                    release(destination)
                if output_url:
                    release(output_url)
            yield path
    finally:
        for item in (document, source_url, png_type):
            if item:
                release(item)
