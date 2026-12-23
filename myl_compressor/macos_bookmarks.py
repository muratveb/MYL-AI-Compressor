"""Keep access to a user-selected output folder across sandboxed launches."""
import os
from ctypes import CDLL, POINTER, byref, c_bool, c_char_p, c_long, c_ulong, c_void_p, create_string_buffer, string_at
from pathlib import Path

from .macos_heic import bind

cf = CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
release = bind(cf, "CFRelease", None, c_void_p)
create_url = bind(cf, "CFURLCreateFromFileSystemRepresentation", c_void_p,
                  c_void_p, c_char_p, c_long, c_bool)
create_data = bind(cf, "CFDataCreate", c_void_p, c_void_p, c_char_p, c_long)
data_bytes = bind(cf, "CFDataGetBytePtr", c_void_p, c_void_p)
data_length = bind(cf, "CFDataGetLength", c_long, c_void_p)
create_bookmark_data = bind(cf, "CFURLCreateBookmarkData", c_void_p, c_void_p, c_void_p,
                            c_ulong, c_void_p, c_void_p, c_void_p)
resolve_bookmark_data = bind(cf, "CFURLCreateByResolvingBookmarkData", c_void_p, c_void_p,
                             c_void_p, c_ulong, c_void_p, c_void_p, POINTER(c_bool), c_void_p)
get_path = bind(cf, "CFURLGetFileSystemRepresentation", c_bool, c_void_p, c_bool, c_void_p, c_long)
start_access = bind(cf, "CFURLStartAccessingSecurityScopedResource", c_bool, c_void_p)
stop_access = bind(cf, "CFURLStopAccessingSecurityScopedResource", None, c_void_p)

CREATE_WITH_SECURITY_SCOPE = 1 << 11
RESOLVE_WITH_SECURITY_SCOPE = (1 << 8) | (1 << 9) | (1 << 10)  # No UI or volume mounting.


def bookmark_data(url):
    data = create_bookmark_data(None, url, CREATE_WITH_SECURITY_SCOPE, None, None, None)
    if not data:
        raise OSError("Çıktı klasörü izni saklanamadı.")
    try:
        return string_at(data_bytes(data), data_length(data))
    finally:
        release(data)


def create_bookmark(folder):
    path = os.fsencode(folder)
    url = create_url(None, path, len(path), True)
    if not url:
        raise OSError("Çıktı klasörü izni saklanamadı.")
    try:
        return bookmark_data(url)
    finally:
        release(url)


class FolderAccess:
    def __init__(self, bookmark):
        data = create_data(None, bookmark, len(bookmark))
        if not data:
            raise OSError("Çıktı klasörüne erişilemiyor.")
        stale = c_bool()
        try:
            url = resolve_bookmark_data(None, data, RESOLVE_WITH_SECURITY_SCOPE, None, None, byref(stale), None)
        finally:
            release(data)
        if not url:
            raise OSError("Çıktı klasörüne erişilemiyor.")
        if not start_access(url):
            release(url)
            raise OSError("Çıktı klasörüne erişilemiyor.")
        self.url = url
        try:
            buffer = create_string_buffer(1024)  # Darwin PATH_MAX.
            if not get_path(url, True, buffer, len(buffer)):
                raise OSError("Çıktı klasörüne erişilemiyor.")
            self.path = Path(os.fsdecode(buffer.value))
            self.bookmark = bookmark_data(url) if stale.value else bookmark
        except OSError:
            self.close()
            raise

    def close(self):
        if self.url:
            stop_access(self.url)
            release(self.url)
            self.url = None
