import hashlib
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from myl_compressor import updates as u


class UpdateTests(unittest.TestCase):
    def setUp(self):
        self.tag = 'v1.0.0-build.20'
        self.asset = dict(name=u.ASSET, state='uploaded', digest='sha256:'+'a'*64, size=10,
                          browser_download_url=f'https://github.com/{u.REPO}/releases/download/{self.tag}/{u.ASSET}')
        self.data = dict(tag_name=self.tag, assets=[self.asset])

    def test_numeric_build_and_no_downgrade(self):
        self.assertEqual(u.select(self.data, (1, 0, 0, 9)).tag, self.tag)
        for installed in [(1, 0, 0, 20), (1, 0, 0, 21), (1, 0, 1, 1)]:
            self.assertIsNone(u.select(self.data, installed))

    def test_refuse_unexpected_sources(self):
        for change in [dict(browser_download_url='https://example.org/file.zip'), dict(digest=None),
                       dict(state='pending'), dict(name='macos-x64.zip'), dict(size=-1)]:
            with self.assertRaises(ValueError):
                u.select(dict(self.data, assets=[self.asset | change]), (1, 0, 0, 1))
        for change in [dict(draft=True), dict(prerelease=True), dict(tag_name='v2')]:
            with self.assertRaises(ValueError):
                u.select(self.data | change, (1, 0, 0, 1))

    def test_bad_hash_and_unsafe_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'update.zip'
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr('../outside', b'')
            for checksum in ('0'*64, hashlib.sha256(path.read_bytes()).hexdigest()):
                release = u.Release(self.tag, '', path.stat().st_size, checksum)
                with self.assertRaises(ValueError):
                    u.validate_archive(path, release)

    def test_disabled_for_other_platforms_and_store(self):
        with patch.object(u.sys, 'frozen', True, create=True), patch.object(u, 'bundle_info') as read:
            for system, arch, sandbox in [('win32','arm64',''), ('linux','arm64',''),
                                          ('darwin','x86_64',''), ('darwin','arm64','store')]:
                with patch.object(u.sys, 'platform', system), patch.object(u.platform, 'machine', return_value=arch), \
                        patch.dict(os.environ, APP_SANDBOX_CONTAINER_ID=sandbox):
                    self.assertIsNone(u.standalone())
            read.assert_not_called()

    def test_windows_uses_newest_matching_stable_build(self):
        def data(number):
            tag = f'v1.0.1-build.{number}'
            asset = self.asset | dict(name=u.WINDOWS_ASSET,
                browser_download_url=f'https://github.com/{u.REPO}/releases/download/{tag}/{u.WINDOWS_ASSET}')
            return dict(tag_name=tag, assets=[asset])
        current = (1, 0, 1, 23)
        other = dict(tag_name='v1.0.2-build.29', assets=[self.asset])
        records = [other, data(27) | dict(draft=True), data(26) | dict(prerelease=True), data(23), data(24)]
        self.assertEqual(u.select_windows(records, current).tag, 'v1.0.1-build.24')
        self.assertIsNone(u.select_windows(records[:-1], current))
        records[-1]['assets'][0]['browser_download_url'] = 'https://example.org/setup.exe'
        with self.assertRaises(ValueError):
            u.select_windows(records, current)

    def test_windows_marker_download_and_launch(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, LOCALAPPDATA=folder):
            exe = Path(folder).resolve() / (u.APP_NAME + '.exe')
            exe.touch()
            with patch.object(u.sys, 'platform', 'win32'), patch.object(u.sys, 'executable', str(exe)), \
                    patch.object(u.sys, 'frozen', True, create=True):
                self.assertIsNone(u.standalone())
                exe.with_name('Uninstall.exe').touch()
                exe.with_name('github-build.txt').write_text('23', encoding='ascii')
                self.assertEqual(u.standalone(), exe)
                payload = b'synthetic installer'
                release = u.Release('v1.0.1-build.24', '', len(payload), hashlib.sha256(payload).hexdigest())
                with patch.object(u, 'latest', return_value=release), \
                        patch.object(u, 'fetch', side_effect=lambda *args: args[-1].write_bytes(payload)), \
                        patch.object(u.subprocess, 'Popen') as launch:
                    path = u.install(exe, release)
                    launch.assert_not_called()
                    u.launch_setup(exe, path, release)
                    self.assertTrue(launch.call_args.args[0].endswith(' /D=' + str(exe.parent)))
                    path.write_bytes(b'invalid')
                    with self.assertRaises(ValueError):
                        u.launch_setup(exe, path, release)
                    launch.assert_called_once()
