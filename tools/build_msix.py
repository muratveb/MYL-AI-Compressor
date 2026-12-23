"""Build a Microsoft Store MSIX with the reserved Partner Center identity."""
import argparse
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image
from myl_compressor import VERSION

NS = "http://schemas.microsoft.com/appx/manifest/foundation/windows10"
UAP = "http://schemas.microsoft.com/appx/manifest/uap/windows10"
RESCAP = "http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
DISPLAY = "MYL AI Compressor"
EXE = f"{DISPLAY}.exe"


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
        ("DisplayName", DISPLAY), ("PublisherDisplayName", args.publisher_display_name),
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
        "DisplayName": DISPLAY, "Description": "Offline PDF and image compression and conversion",
        "BackgroundColor": "#101828", "Square44x44Logo": "Assets\\Square44x44Logo.png",
        "Square150x150Logo": "Assets\\Square150x150Logo.png",
    }, UAP)
    capabilities = node(appx, "Capabilities")
    node(capabilities, "Capability", {"Name": "runFullTrust"}, RESCAP)
    ET.indent(appx)
    ET.ElementTree(appx).write(path, encoding="utf-8", xml_declaration=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="PyInstaller Windows onedir output.")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--makeappx", type=Path, required=True)
    parser.add_argument("--identity", required=True, help="Partner Center Package/Identity/Name")
    parser.add_argument("--publisher", required=True, help="Partner Center Package/Identity/Publisher")
    parser.add_argument("--publisher-display-name", required=True)
    parser.add_argument("--version", default=f"{VERSION}.0")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9.-]{3,50}", args.identity):
        parser.error("Invalid package identity name.")
    if not re.fullmatch(r"[1-9]\d*\.\d+\.\d+\.0|0\.[1-9]\d*\.\d+\.0|0\.0\.[1-9]\d*\.0", args.version):
        parser.error("Use a non-zero four-part Store version ending in .0.")
    if not (args.source / EXE).is_file() or not (args.source / "_internal").is_dir():
        parser.error("Source must contain the Windows executable and its _internal runtime.")
    if args.output.exists():
        parser.error("Choose a new output path for the MSIX.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="myl-msix-") as folder:
        stage = Path(folder) / "app"
        shutil.copytree(args.source, stage)
        assets = stage / "Assets"
        assets.mkdir()
        icon = Path(__file__).resolve().parents[1] / "myl_compressor" / "app-icon.png"
        with Image.open(icon) as image:
            for name, size in (("StoreLogo", 50), ("Square44x44Logo", 44), ("Square150x150Logo", 150)):
                image.resize((size, size), Image.Resampling.LANCZOS).save(assets / f"{name}.png")
        create_manifest(args, stage / "AppxManifest.xml")
        subprocess.run([str(args.makeappx), "pack", "/d", str(stage), "/p", str(args.output.resolve())], check=True)


if __name__ == "__main__":
    main()
