"""User-initiated GitHub installs for the standalone Apple Silicon build."""
import hashlib
import json
import os
import platform
import plistlib
import re
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path

from . import APP_NAME, VERSION

REPO = "muratveb/MYL-AI-Compressor"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
ASSET = "MYL-AI-Compressor-macos-arm64.zip"
BUNDLE_ID = "tr.com.muratyalcin.myl-ai-compressor"
TAG = re.compile(r"v(\d+)\.(\d+)\.(\d+)-build\.(\d+)")


@dataclass(frozen=True)
class Release:
    tag: str
    url: str
    size: int
    digest: str


def bundle_info(app):
    return plistlib.loads((app / "Contents/Info.plist").read_bytes())


def standalone():
    if (sys.platform != "darwin" or platform.machine() != "arm64"
            or not getattr(sys, "frozen", False) or os.getenv("APP_SANDBOX_CONTAINER_ID")):
        return None
    app = Path(sys.executable).resolve().parents[2]
    if app.name != APP_NAME + ".app" or (app / "Contents/_MASReceipt").exists():
        return None
    info = bundle_info(app)
    if info.get("CFBundleIdentifier") == BUNDLE_ID and info.get("MYLGitHubUpdates"):
        return app
    return None


def select(data, current):
    tag = data["tag_name"]
    match = TAG.fullmatch(tag)
    if data.get("draft") or data.get("prerelease") or not match:
        raise ValueError("Invalid published release")
    if tuple(map(int, match.groups())) <= current:
        return None
    url = f"https://github.com/{REPO}/releases/download/{tag}/{ASSET}"
    for asset in data["assets"]:
        if asset["name"] == ASSET:
            digest = asset.get("digest") or ""
            if (asset["browser_download_url"] != url or asset["state"] != "uploaded"
                    or not re.fullmatch(r"sha256:[a-f0-9]{64}", digest)
                    or not 0 < asset["size"] <= 512*1024**2):
                raise ValueError("Invalid release asset")
            return Release(tag, url, asset["size"], digest[7:])
    raise ValueError("Apple Silicon package pending")


def fetch(url, size, seconds, output=None):
    # Use the OS certificate store, without reading user curl config or credentials.
    args = ["/usr/bin/curl", "-q", "-fsSL", "--proto", "=https", "--proto-redir", "=https",
            "--max-redirs", "4", "--connect-timeout", "6", "--max-time", str(seconds),
            "--max-filesize", str(size), "--user-agent", "MYL-AI-Compressor/" + VERSION]
    if output:
        args.extend(["-o", str(output)])
    return subprocess.run(args + [url], capture_output=True, check=True, timeout=seconds+5).stdout


def latest(app):
    build = int(bundle_info(app)["CFBundleVersion"])
    current = (*map(int, VERSION.split(".")), build)
    return select(json.loads(fetch(API, 1024**2, 12)), current)


def validate_archive(path, release):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if path.stat().st_size != release.size or digest != release.digest:
        raise ValueError("Download integrity failure")
    with zipfile.ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist()) > 2*1024**3:
            raise ValueError("Archive too large")
        for entry in z.infolist():
            name = Path(entry.filename)
            if name.is_absolute() or ".." in name.parts:
                raise ValueError("Unsafe entry")
            if (entry.external_attr >> 16) & 0o170000 == 0o120000:
                dest = Path(z.read(entry).decode())
                resolved = Path(os.path.normpath(name.parent / dest))
                if dest.is_absolute() or not resolved.is_relative_to(APP_NAME + ".app"):
                    raise ValueError("Unsafe symlink")


def verify_bundle(candidate, release):
    info = bundle_info(candidate)
    tag = f"v{info['CFBundleShortVersionString']}-build.{info['CFBundleVersion']}"
    exe = candidate / "Contents/MacOS" / APP_NAME
    if (tag != release.tag or info.get("CFBundleIdentifier") != BUNDLE_ID
            or info.get("CFBundleExecutable") != APP_NAME or not info.get("MYLGitHubUpdates")
            or candidate.is_symlink() or exe.is_symlink() or not os.access(exe, os.X_OK)):
        raise ValueError("Unexpected bundle")
    for command in (["/usr/bin/lipo", str(exe), "-verify_arch", "arm64"],
                    ["/usr/bin/codesign", "--verify", "--deep", "--strict", str(candidate)]):
        subprocess.run(command, capture_output=True, timeout=90, check=True)


def install(app, release):
    if latest(app) != release:
        raise ValueError("Release changed")
    # Never overwrite an unrelated installation or write into a translocated DMG.
    target = app
    if app.parent not in (Path("/Applications"), Path.home() / "Applications"):
        target = Path.home() / "Applications" / app.name
        target.parent.mkdir(exist_ok=True)
        if os.path.lexists(target):
            raise FileExistsError(target)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".myl-update-") as folder:
        root = Path(folder)
        archive = root / "release.zip"
        fetch(release.url, release.size, 600, archive)
        validate_archive(archive, release)
        unpack = root / "unpack"
        subprocess.run(["/usr/bin/ditto", "-x", "-k", str(archive), str(unpack)],
                       capture_output=True, timeout=120, check=True)
        candidate = unpack / app.name
        verify_bundle(candidate, release)
        # Use atomic rename on the same volume. Keep the previous app for rollback.
        import ctypes
        rename = ctypes.CDLL(None, use_errno=True).renamex_np
        if app == target:
            backup = Path(tempfile.mkdtemp(dir=target.parent, prefix=".myl-previous-"))
            staged = backup / app.name
            candidate.rename(staged)
            if rename(os.fsencode(app), os.fsencode(staged), 2):  # RENAME_SWAP
                error = ctypes.get_errno()
                staged.rename(candidate)
                backup.rmdir()
                raise OSError(error, "Cannot swap app bundles")
        elif rename(os.fsencode(candidate), os.fsencode(target), 4):  # RENAME_EXCL
            raise OSError(ctypes.get_errno(), "Cannot install app")
        return target
