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
