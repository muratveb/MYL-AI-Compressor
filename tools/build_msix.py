"""Build a Microsoft Store MSIX with the reserved Partner Center identity."""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from myl_compressor import APP_NAME, VERSION

NS = "http://schemas.microsoft.com/appx/manifest/foundation/windows10"
UAP = "http://schemas.microsoft.com/appx/manifest/uap/windows10"
RESCAP = "http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
DISPLAY = APP_NAME
EXE = f"{DISPLAY}.exe"

_IDENTITY_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9.-]{1,48}[A-Za-z0-9]")
_PART_RE = re.compile(r"0|[1-9]\d*")
_ARCH_PRIORITY = {"x64": 3, "arm64": 2, "x86": 1}


def validate_identity(value: str) -> str:
    cleaned = value.strip()
    if not _IDENTITY_RE.fullmatch(cleaned) or ".." in cleaned:
        raise ValueError("Invalid package identity name. Use 3-50 characters (letters, digits, '.', '-') without '..'.")
    return cleaned


def validate_publisher(value: str) -> str:
    cleaned = value.strip()
    if "\r" in cleaned or "\n" in cleaned or not cleaned.startswith("CN=") or not cleaned[3:].strip():
        raise ValueError("Invalid package publisher. Expected a single-line distinguished name starting with 'CN='.")
    return cleaned


def validate_display_name(value: str, label: str = "Display name") -> str:
    cleaned = value.strip()
    if not cleaned or len(cleaned) > 256 or "\r" in cleaned or "\n" in cleaned:
        raise ValueError(f"Invalid {label}. Must be a single non-empty line up to 256 characters.")
    return cleaned


def validate_store_version(value: str) -> str:
    cleaned = value.strip()
    parts = cleaned.split(".")
    if len(parts) != 4 or any(not _PART_RE.fullmatch(part) for part in parts):
        raise ValueError("Use a four-part Store version (Major.Minor.Build.Revision) with no leading zeros.")
    major, minor, build, revision = (int(part) for part in parts)
    if not (1 <= major <= 65535):
        raise ValueError("Store MSIX major version must be between 1 and 65535.")
    if not (0 <= minor <= 65535 and 0 <= build <= 65535):
        raise ValueError("Store MSIX minor and build versions must be between 0 and 65535.")
    if revision != 0:
        raise ValueError("Store MSIX revision (fourth part) must be 0.")
    return cleaned


def _sdk_sort_key(path: Path) -> tuple[int, int, tuple[int, ...], str]:
    arch = path.parent.name.lower()
    arch_rank = _ARCH_PRIORITY.get(arch, 0)
    version_dir = path.parent.parent.name
    version_parts = version_dir.split(".")
    if version_parts and all(part.isdigit() for part in version_parts):
        return (arch_rank, 1, tuple(int(part) for part in version_parts), str(path))
    return (arch_rank, 0, (), str(path))


def find_makeappx(explicit: Path | None = None, *, kits_roots: list[Path] | None = None) -> Path:
    if explicit is not None:
        if not explicit.is_file():
            raise FileNotFoundError(f"makeappx.exe not found at: {explicit}")
        return explicit

    for name in ("makeappx.exe", "makeappx"):
        found = shutil.which(name)
        if found:
            return Path(found)

    if kits_roots is None:
        kits_roots = [
            Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Windows Kits" / "10" / "bin",
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Windows Kits" / "10" / "bin",
        ]

    candidates: list[Path] = []
    for root in kits_roots:
        if not root.is_dir():
            continue
        for pattern in ("*/x64/makeappx.exe", "x64/makeappx.exe", "*/arm64/makeappx.exe", "*/x86/makeappx.exe"):
            candidates.extend(path for path in root.glob(pattern) if path.is_file())

    if candidates:
        return max(candidates, key=_sdk_sort_key)

    raise FileNotFoundError("makeappx.exe not found. Install the Windows 10/11 SDK or pass --makeappx.")


def create_manifest(args, path):
    ET.register_namespace("", NS)
    ET.register_namespace("uap", UAP)
    ET.register_namespace("rescap", RESCAP)
    appx = ET.Element(f"{{{NS}}}Package", {"IgnorableNamespaces": "uap rescap"})

    def node(parent, tag, attrs=None, namespace=NS, value=None):
        item = ET.SubElement(parent, f"{{{namespace}}}{tag}", attrs or {})
        item.text = value
        return item

    node(appx, "Identity", {
        "Name": args.identity, "Publisher": args.publisher, "Version": args.version,
        "ProcessorArchitecture": "x64",
    })
    properties = node(appx, "Properties")
    for name, value in (
        ("DisplayName", args.display_name), ("PublisherDisplayName", args.publisher_display_name),
        ("Description", "Offline PDF and image compression and conversion"),
        ("Logo", "Assets\\StoreLogo.png"),
    ):
        node(properties, name, value=value)
    dependencies = node(appx, "Dependencies")
    node(dependencies, "TargetDeviceFamily", {
        "Name": "Windows.Desktop", "MinVersion": "10.0.17763.0", "MaxVersionTested": "10.0.26100.0",
    })
    resources = node(appx, "Resources")
    for language in ("tr-TR", "en-US"):
        node(resources, "Resource", {"Language": language})
    apps = node(appx, "Applications")
    app = node(apps, "Application", {"Id": "MYLCompressor", "Executable": EXE,
                                     "EntryPoint": "Windows.FullTrustApplication"})
    node(app, "VisualElements", {
        "DisplayName": args.display_name, "Description": "Offline PDF and image compression and conversion",
        "BackgroundColor": "#101828", "Square44x44Logo": "Assets\\Square44x44Logo.png",
        "Square150x150Logo": "Assets\\Square150x150Logo.png",
    }, UAP)
    capabilities = node(appx, "Capabilities")
    node(capabilities, "Capability", {"Name": "runFullTrust"}, RESCAP)
    ET.indent(appx)
    ET.ElementTree(appx).write(path, encoding="utf-8", xml_declaration=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="PyInstaller Windows onedir output.")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--makeappx", type=Path, default=None, help="Path to Windows SDK makeappx.exe.")
    parser.add_argument("--identity", required=True, help="Partner Center Package/Identity/Name")
    parser.add_argument("--publisher", required=True, help="Partner Center Package/Identity/Publisher")
    parser.add_argument("--publisher-display-name", required=True)
    parser.add_argument("--display-name", default=APP_NAME, help="Reserved Microsoft Store display name.")
    parser.add_argument("--version", default=f"{VERSION}.0")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite an existing output MSIX.")
    args = parser.parse_args(argv)
    try:
        args.identity = validate_identity(args.identity)
        args.publisher = validate_publisher(args.publisher)
        args.publisher_display_name = validate_display_name(args.publisher_display_name, "Publisher display name")
        args.display_name = validate_display_name(args.display_name, "Display name")
        args.version = validate_store_version(args.version)
        makeappx = find_makeappx(args.makeappx)
    except (ValueError, FileNotFoundError) as exc:
        parser.error(str(exc))
    if not (args.source / EXE).is_file() or not (args.source / "_internal").is_dir():
        parser.error("Source must contain the Windows executable and its _internal runtime.")
    if args.output.exists() and not args.overwrite:
        parser.error("Choose a new output path for the MSIX or pass --overwrite.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="myl-msix-") as folder:
        stage = Path(folder) / "app"
        shutil.copytree(args.source, stage)
        assets = stage / "Assets"
        assets.mkdir()
        icon = ROOT / "myl_compressor" / "app-icon.png"
        with Image.open(icon) as image:
            rgba = image.convert("RGBA")
            for name, size in (("StoreLogo", 50), ("Square44x44Logo", 44), ("Square150x150Logo", 150)):
                rgba.resize((size, size), Image.Resampling.LANCZOS).save(assets / f"{name}.png")
        create_manifest(args, stage / "AppxManifest.xml")
        command = [str(makeappx), "pack"]
        if args.overwrite:
            command.append("/o")
        command.extend(["/d", str(stage), "/p", str(args.output.resolve())])
        subprocess.run(command, check=True)


if __name__ == "__main__":
    main()
