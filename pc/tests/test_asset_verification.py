import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pc.aubar_control.services.asset_verification import verified_asset


class AssetVerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/'model.bin'
        self.path.write_bytes(b'original model')
        self.size = self.path.stat().st_size
        self.digest = hashlib.sha256(self.path.read_bytes()).hexdigest()
        self.cache = Path(self.temp.name)/'cache.json'

    def verify(self, digest=None):
        return verified_asset(self.path, self.size, digest or self.digest, cache_path=self.cache)

    def test_first_check_hashes_but_unchanged_asset_reuses_verified_result(self):
        with patch('pc.aubar_control.services.asset_verification.hashlib.file_digest',
                   wraps=hashlib.file_digest) as digest:
            self.assertTrue(self.verify())
            self.assertTrue(self.verify())
        self.assertEqual(digest.call_count, 1)

    def test_same_size_replacement_is_rechecked_and_rejected(self):
        self.assertTrue(self.verify())
        before = self.path.stat()
        self.path.write_bytes(b'modified model')
        os.utime(self.path, ns=(before.st_atime_ns, before.st_mtime_ns+1_000_000))
        self.assertFalse(self.verify())
        self.assertFalse(self.verify())

    def test_new_expected_checksum_does_not_reuse_old_verification(self):
        self.assertTrue(self.verify())
        self.assertFalse(self.verify(hashlib.sha256(b'other model').hexdigest()))

    def test_corrupt_cache_falls_back_to_full_verification(self):
        self.cache.write_text('not JSON', encoding='utf-8')
        with patch('pc.aubar_control.services.asset_verification.hashlib.file_digest',
                   wraps=hashlib.file_digest) as digest:
            self.assertTrue(self.verify())
        digest.assert_called_once()

    def test_missing_and_wrong_size_files_are_not_verified(self):
        self.path.unlink()
        self.assertFalse(self.verify())
        self.path.write_bytes(b'x')
        self.assertFalse(self.verify())

    def test_cache_write_failure_does_not_reject_a_correct_model(self):
        with patch('pc.aubar_control.services.asset_verification.os.replace', side_effect=OSError):
            self.assertTrue(self.verify())
        self.assertFalse(self.cache.exists())

    def test_asset_changed_during_hash_is_not_cached(self):
        result = hashlib.sha256(self.path.read_bytes())

        def replace_during_hash(*_):
            before = self.path.stat()
            self.path.write_bytes(b'modified model')
            os.utime(self.path, ns=(before.st_atime_ns, before.st_mtime_ns+1_000_000))
            return result

        with patch('pc.aubar_control.services.asset_verification.hashlib.file_digest',
                   side_effect=replace_during_hash):
            self.assertFalse(self.verify())
        self.assertFalse(self.cache.exists())
