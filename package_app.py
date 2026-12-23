"""Build a native distribution on the current operating system."""
import argparse
import subprocess
import sys
from pathlib import Path

from PyInstaller.__main__ import run

parser = argparse.ArgumentParser()
parser.add_argument("--dist", type=Path, default=Path("dist"))
parser.add_argument("--work", type=Path, default=Path("build"))
args = parser.parse_args()
root = Path(__file__).resolve().parent
args.work.mkdir(parents=True, exist_ok=True)
codec_dist = args.work.resolve() / "codec-dist"
codec_work = args.work.resolve() / "codec-build"
subprocess.run([
    sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile",
    "--name=myl-heic-decoder", f"--distpath={codec_dist}", f"--workpath={codec_work}",
    f"--specpath={args.work.resolve()}", "--collect-all=pillow_heif", "--copy-metadata=pillow-heif",
    str(root / "tools" / "heic_decoder.py"),
], check=True)
codec = codec_dist / ("myl-heic-decoder.exe" if sys.platform == "win32" else "myl-heic-decoder")
icon = root / "myl_compressor" / "app-icon.png"
options = [
    "--noconfirm", "--clean", "--name=MYL AI Compressor",
    f"--distpath={args.dist.resolve()}", f"--workpath={args.work.resolve()}",
    f"--specpath={args.work.resolve()}",
    "--collect-all=pypdfium2_raw", "--copy-metadata=pypdfium2",
    "--copy-metadata=Pillow", "--copy-metadata=pikepdf",
    "--copy-metadata=PySide6-Essentials", "--copy-metadata=shiboken6",
    f"--add-data={root / 'LICENSE.md'}:.",
    f"--add-data={root / 'THIRD_PARTY.md'}:.",
    f"--add-data={root / 'licenses'}:licenses",
    f"--add-data={icon}:myl_compressor",
    f"--add-data={root / 'myl_compressor' / 'locales.tsv'}:myl_compressor",
    f"--add-binary={codec}:codecs",
]
if sys.platform in {"darwin", "win32"}:
    options.append(f"--icon={icon}")
if sys.platform == "darwin":
    options += ["--onedir", "--windowed", "--osx-bundle-identifier=tr.com.muratyalcin.myl-ai-compressor"]
elif sys.platform == "win32":
    options += ["--onedir", "--windowed"]
else:
    options += ["--onefile"]
run([*options, str(root / "run.py")])
