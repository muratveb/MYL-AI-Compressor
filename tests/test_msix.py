import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from tools import build_msix


ROOT = Path(__file__).resolve().parents[1]


class MsixBuilderTests(unittest.TestCase):
    def test_store_version_validation(self):
        for valid in ("1.0.0.0", "1.2.3.0", "65535.65535.65535.0"):
            with self.subTest(valid=valid):
                self.assertEqual(build_msix.validate_store_version(valid), valid)

        for invalid in ("0.3.4.0", "1.0.0.1", "65536.0.0.0", "01.0.0.0", "1.0.0", "1.0.-1.0"):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    build_msix.validate_store_version(invalid)

    def test_identity_and_publisher_validation(self):
        for valid in ("MyApp", "MuratYalcin.MYL-AI-Compressor", "123.App"):
            with self.subTest(valid_identity=valid):
                self.assertEqual(build_msix.validate_identity(valid), valid)

        for invalid in ("ab", ".leading", "trailing.", "two..dots", "bad space", "a" * 51):
            with self.subTest(invalid_identity=invalid):
                with self.assertRaises(ValueError):
                    build_msix.validate_identity(invalid)

        self.assertEqual(
            build_msix.validate_publisher("CN=12345678-1234-1234-1234-1234567890AB"),
            "CN=12345678-1234-1234-1234-1234567890AB",
        )
        for invalid in ("O=Example", "CN=", "CN=  ", "CN=Test\nEvil"):
            with self.subTest(invalid_publisher=invalid):
                with self.assertRaises(ValueError):
                    build_msix.validate_publisher(invalid)

    def test_find_makeappx_selects_newest_x64_sdk(self):
        with tempfile.TemporaryDirectory() as tmp:
            bin_root = Path(tmp) / "Windows Kits" / "10" / "bin"
            paths = [
                bin_root / "10.0.19041.0" / "x64" / "makeappx.exe",
                bin_root / "10.0.26100.0" / "x64" / "makeappx.exe",
                bin_root / "x64" / "makeappx.exe",
                bin_root / "10.0.26100.0" / "x86" / "makeappx.exe",
            ]
            for path in paths:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"")

            with patch("tools.build_msix.shutil.which", return_value=None):
                selected = build_msix.find_makeappx(kits_roots=[bin_root])
            self.assertEqual(selected, bin_root / "10.0.26100.0" / "x64" / "makeappx.exe")

    def test_main_stages_manifest_and_assets_and_invokes_makeappx(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "MYL AI Compressor"
            (source / "_internal" / "codecs").mkdir(parents=True)
            (source / build_msix.EXE).write_bytes(b"exe")
            (source / "_internal" / "codecs" / "myl-heic-decoder.exe").write_bytes(b"codec")
            fake_makeappx = root / "makeappx.exe"
            fake_makeappx.write_bytes(b"")
            output = root / "out" / "MYL-AI-Compressor.msix"
            captured = {}

            def fake_run(cmd, check):
                self.assertTrue(check)
                captured["cmd"] = cmd
                stage = Path(cmd[cmd.index("/d") + 1])
                manifest = ET.parse(stage / "AppxManifest.xml").getroot()
                ns = {
                    "m": build_msix.NS,
                    "uap": build_msix.UAP,
                    "rescap": build_msix.RESCAP,
                }
                identity = manifest.find("m:Identity", ns)
                self.assertEqual(identity.attrib["Name"], "MuratYalcin.MYLAICompressor")
                self.assertEqual(identity.attrib["Publisher"], "CN=00000000-0000-0000-0000-000000000000")
                self.assertEqual(identity.attrib["Version"], "1.0.0.0")
                self.assertEqual(identity.attrib["ProcessorArchitecture"], "x64")
                self.assertEqual(manifest.find("m:Properties/m:DisplayName", ns).text, "MYL Compressor Reserved")
                self.assertEqual(
                    manifest.find("m:Applications/m:Application/uap:VisualElements", ns).attrib["DisplayName"],
                    "MYL Compressor Reserved",
                )
                self.assertEqual(
                    manifest.find("m:Capabilities/rescap:Capability", ns).attrib["Name"],
                    "runFullTrust",
                )
                expected_sizes = {
                    "StoreLogo.png": (50, 50),
                    "Square44x44Logo.png": (44, 44),
                    "Square150x150Logo.png": (150, 150),
                }
                for filename, expected_size in expected_sizes.items():
                    asset = stage / "Assets" / filename
                    self.assertTrue(asset.is_file())
                    with Image.open(asset) as img:
                        self.assertEqual(img.size, expected_size)

            with patch("tools.build_msix.subprocess.run", side_effect=fake_run):
                build_msix.main([
                    "--source", str(source),
                    "--output", str(output),
                    "--makeappx", str(fake_makeappx),
                    "--identity", "MuratYalcin.MYLAICompressor",
                    "--publisher", "CN=00000000-0000-0000-0000-000000000000",
                    "--publisher-display-name", "Murat Yalçın",
                    "--display-name", "MYL Compressor Reserved",
                    "--overwrite",
                ])

            self.assertEqual(captured["cmd"][:3], [str(fake_makeappx), "pack", "/o"])
            self.assertEqual(captured["cmd"][-2:], ["/p", str(output.resolve())])

            result = subprocess.run(
                [sys.executable, "tools/build_msix.py", "--help"],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertNotIn("ModuleNotFoundError", result.stderr)


if __name__ == "__main__":
    unittest.main()
