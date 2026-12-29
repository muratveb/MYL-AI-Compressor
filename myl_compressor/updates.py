"""User-initiated GitHub installs for the standalone Apple Silicon and Windows builds."""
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

from . import APP_NAME, REPO, VERSION

API = f"https://api.github.com/repos/{REPO}/releases/latest"
ASSET = "MYL-AI-Compressor-macos-arm64.zip"
WINDOWS_ASSET = "MYL-AI-Compressor-Setup.exe"
WINDOWS_API = f"https://api.github.com/repos/{REPO}/releases?per_page=20"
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


def build_number(app):
    if app.suffix.lower() == ".exe":
        return int(app.with_name("github-build.txt").read_text(encoding="ascii").strip())
    return int(bundle_info(app)["CFBundleVersion"])


def standalone():
    if sys.platform == "win32" and getattr(sys, "frozen", False):
        # Only the NSIS installer writes this marker. MSIX and loose builds omit it.
        exe = Path(sys.executable).resolve()
        try:
            if (exe.name == APP_NAME + ".exe" and exe.with_name("Uninstall.exe").is_file()
                    and build_number(exe) > 0):
                return exe
        except (ValueError, OSError):
            pass
        return None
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


def select(data, current, package=ASSET):
    tag = data["tag_name"]
    match = TAG.fullmatch(tag)
    if data.get("draft") or data.get("prerelease") or not match:
        raise ValueError("Invalid published release")
    if tuple(map(int, match.groups())) <= current:
        return None
    url = f"https://github.com/{REPO}/releases/download/{tag}/{package}"
    for asset in data["assets"]:
        if asset["name"] == package:
            digest = asset.get("digest") or ""
            if (asset["browser_download_url"] != url or asset["state"] != "uploaded"
                    or not re.fullmatch(r"sha256:[a-f0-9]{64}", digest)
                    or not 0 < asset["size"] <= 512*1024**2):
                raise ValueError("Invalid release asset")
            return Release(tag, url, asset["size"], digest[7:])
    raise ValueError("Platform package pending")


def fetch(url, size, seconds, output=None):
    # Use the OS certificate store, without reading user curl config or credentials.
    windows = sys.platform == "win32"
    curl = str(Path(os.environ["SystemRoot"]) / "System32" / "curl.exe") if windows else "/usr/bin/curl"
    args = [curl, "-q", "-fsSL", "--proto", "=https", "--proto-redir", "=https",
            "--max-redirs", "4", "--connect-timeout", "6", "--max-time", str(seconds),
            "--max-filesize", str(size), "--user-agent", "MYL-AI-Compressor/" + VERSION]
    if output:
        args.extend(["-o", str(output)])
    return subprocess.run(args + [url], capture_output=True, check=True, timeout=seconds+5,
                          creationflags=subprocess.CREATE_NO_WINDOW if windows else 0).stdout


def latest(app):
    build = build_number(app)
    current = (*map(int, VERSION.split(".")), build)
    if app.suffix.lower() == ".exe":
        return select_windows(json.loads(fetch(WINDOWS_API, 2*1024**2, 15)), current)
    return select(json.loads(fetch(API, 1024**2, 12)), current)


def select_windows(releases, current):
    # The newest release may be for a different OS.
    candidates = []
    for data in releases:
        match = TAG.fullmatch(data["tag_name"])
        if (match and not data.get("draft") and not data.get("prerelease")
                and any(a["name"] == WINDOWS_ASSET for a in data["assets"])):
            candidates.append((tuple(map(int, match.groups())), data))
    if candidates:
        return select(max(candidates, key=lambda pair: pair[0])[1], current, WINDOWS_ASSET)
    raise ValueError("No Windows release found")


def validate_download(path, release):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if path.stat().st_size != release.size or digest != release.digest:
        raise ValueError("Download integrity failure")


def validate_archive(path, release):
    validate_download(path, release)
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


def windows_setup_path(release):
    folder = Path(os.environ["LOCALAPPDATA"]) / APP_NAME / "Updates" / release.tag
    return folder / WINDOWS_ASSET


def stage_windows(release):
    target = windows_setup_path(release)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as folder:
        temp = Path(folder) / WINDOWS_ASSET
        fetch(release.url, release.size, 600, temp)
        validate_download(temp, release)
        os.replace(temp, target)
    return target


def launch_setup(app, path, release):
    if app != standalone() or path != windows_setup_path(release):
        raise ValueError("Unexpected installation")
    validate_download(path, release)
    # NSIS waits for the parent to exit. /D must be last, without quotes even for spaces.
    command = subprocess.list2cmdline([str(path), f"/UPDATEPID={os.getpid()}"])
    subprocess.Popen(command + " /D=" + str(app.parent), executable=str(path), cwd=path.parent)


def install(app, release):
    if latest(app) != release:
        raise ValueError("Release changed")
    if app.suffix.lower() == ".exe":
        return stage_windows(release)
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
