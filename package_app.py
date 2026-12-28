"""Build a native distribution on the current operating system."""
import os
import argparse
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

from PyInstaller.__main__ import run
from myl_compressor import VERSION

parser = argparse.ArgumentParser()
parser.add_argument("--dist", type=Path, default=Path("dist"))
parser.add_argument("--work", type=Path, default=Path("build"))
parser.add_argument("--mac-bundle-id", default="tr.com.muratyalcin.myl-ai-compressor")
parser.add_argument("--mac-distribution", help="Apple Distribution identity present in the Mac keychain.")
parser.add_argument("--mac-installer-identity", help="Mac Installer Distribution identity for the Store .pkg.")
parser.add_argument("--mac-profile", type=Path, help="Matching Mac App Store distribution provisioning profile.")
parser.add_argument("--mac-build-number")
args = parser.parse_args()
store_options = (args.mac_distribution, args.mac_installer_identity, args.mac_profile)
if any(store_options) and (sys.platform != "darwin" or not all(store_options)):
    parser.error("Mac App Store packaging requires macOS, both signing identities and a provisioning profile.")
root = Path(__file__).resolve().parent
args.work.mkdir(parents=True, exist_ok=True)
codec_dist = args.work.resolve() / "codec-dist"
codec_work = args.work.resolve() / "codec-build"
icon = root / "myl_compressor" / "app-icon.png"
options = [
    "--noconfirm", "--clean", "--name=MYL AI Compressor",
    f"--distpath={args.dist.resolve()}", f"--workpath={args.work.resolve()}",
    f"--specpath={args.work.resolve()}",
    "--collect-all=pypdfium2_raw", "--copy-metadata=pypdfium2",
    f"--additional-hooks-dir={root / 'tools' / 'hooks'}", "--copy-metadata=python-docx", "--copy-metadata=openpyxl",
    "--copy-metadata=et-xmlfile",
    "--collect-all=av", "--copy-metadata=av",
    "--copy-metadata=Pillow", "--copy-metadata=pikepdf",
    "--copy-metadata=PySide6-Essentials", "--copy-metadata=PySide6-Addons", "--copy-metadata=shiboken6",
    f"--add-data={root / 'LICENSE.md'}:.",
    f"--add-data={root / 'THIRD_PARTY.md'}:.",
    f"--add-data={root / 'licenses'}:licenses",
    f"--add-data={icon}:myl_compressor",
    f"--add-data={root / 'myl_compressor' / 'locales.tsv'}:myl_compressor",
]
if sys.platform != "darwin":
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile",
        "--name=myl-heic-decoder", f"--distpath={codec_dist}", f"--workpath={codec_work}",
        f"--specpath={args.work.resolve()}", "--collect-all=pillow_heif", "--copy-metadata=pillow-heif",
        str(root / "tools" / "heic_decoder.py"),
    ], check=True)
    codec = codec_dist / ("myl-heic-decoder.exe" if sys.platform == "win32" else "myl-heic-decoder")
    options.append(f"--add-binary={codec}:codecs")
if sys.platform in {"darwin", "win32"}:
    options.append(f"--icon={icon}")
if sys.platform == "darwin":
    options += ["--onedir", "--windowed", f"--osx-bundle-identifier={args.mac_bundle_id}"]
    if args.mac_distribution:
        options.extend(["--codesign-identity", args.mac_distribution])
elif sys.platform == "win32":
    options += ["--onedir", "--windowed"]
else:
    options += ["--onefile"]
run([*options, str(root / "run.py")])

if sys.platform == "darwin":
    app = args.dist.resolve() / "MYL AI Compressor.app"
    info_path = app / "Contents" / "Info.plist"
    info = plistlib.loads(info_path.read_bytes())
    info.update({
        "CFBundleShortVersionString": VERSION,
        "CFBundleVersion": args.mac_build_number or "1",
        "LSMinimumSystemVersion": "15.0",
        "LSApplicationCategoryType": "public.app-category.utilities",
    })
    if not args.mac_distribution:
        info["MYLGitHubUpdates"] = True
        info["CFBundleVersion"] = args.mac_build_number or os.environ.get("GITHUB_RUN_NUMBER", "21")
    info_path.write_bytes(plistlib.dumps(info))
    sign = ["codesign", "--force", "--sign", args.mac_distribution or "-"]
    if args.mac_distribution:
        sign.append("--timestamp")
    subprocess.run(["xattr", "-cr", str(app)], check=True)
    # PyInstaller signs individual libraries during collection. Seal the assembled
    # frameworks before the application, including after a failed initial bundle sign.
    frameworks = (app / "Contents" / "Frameworks").rglob("*.framework")
    for framework in sorted(frameworks, key=lambda path: len(path.parts), reverse=True):
        if not framework.is_symlink():
            subprocess.run([*sign, str(framework)], check=True)
    if args.mac_profile:
        profile = plistlib.loads(subprocess.check_output(["security", "cms", "-D", "-i", str(args.mac_profile)]))
        profile_rights = profile["Entitlements"]
        identifier = profile_rights.get("com.apple.application-identifier")
        team = profile_rights.get("com.apple.developer.team-identifier")
        if not team or identifier != f"{team}.{args.mac_bundle_id}":
            raise SystemExit("The Mac App Store profile does not match this team and bundle identifier.")
        shutil.copyfile(args.mac_profile, app / "Contents" / "embedded.provisionprofile")
        entitlements = args.work.resolve() / "mac-store-entitlements.plist"
        entitlements.write_bytes(plistlib.dumps({
            "com.apple.application-identifier": identifier,
            "com.apple.developer.team-identifier": team,
            "com.apple.security.app-sandbox": True,
            "com.apple.security.files.user-selected.read-write": True,
            "com.apple.security.files.bookmarks.app-scope": True,
        }))
        sign.extend(["--entitlements", str(entitlements)])
    subprocess.run([*sign, str(app)], check=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(app)], check=True)
    if args.mac_profile:
        pkg = args.dist.resolve() / "MYL-AI-Compressor-Mac-App-Store.pkg"
        subprocess.run([
            "productbuild", "--sign", args.mac_installer_identity, "--component",
            str(app), "/Applications", str(pkg),
        ], check=True)
        subprocess.run(["pkgutil", "--check-signature", str(pkg)], check=True)
