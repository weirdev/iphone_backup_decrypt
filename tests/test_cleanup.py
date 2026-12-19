import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from iphone_backup_decrypt.iphone_backup import EncryptedBackup


class CleanupTests(unittest.TestCase):
    def _backup_with_temp_state(self):
        backup = EncryptedBackup.__new__(EncryptedBackup)
        backup._temporary_folder = tempfile.mkdtemp()
        backup._temp_decrypted_manifest_db_path = os.path.join(backup._temporary_folder, "Manifest.db")
        backup._temp_manifest_db_conn = MagicMock()
        return backup

    def test_close_is_idempotent(self):
        backup = self._backup_with_temp_state()
        folder = backup._temporary_folder
        conn = backup._temp_manifest_db_conn
        backup.close()
        self.assertFalse(os.path.exists(folder))
        conn.close.assert_called_once()
        # A second close, and the eventual __del__, must not raise:
        backup.close()
        backup.__del__()

    def test_context_manager_closes(self):
        backup = self._backup_with_temp_state()
        folder = backup._temporary_folder
        with backup as b:
            self.assertIs(b, backup)
        self.assertFalse(os.path.exists(folder))

    def test_plaintext_removed_even_if_connection_close_fails(self):
        backup = self._backup_with_temp_state()
        folder = backup._temporary_folder
        backup._temp_manifest_db_conn.close.side_effect = RuntimeError("boom")
        with self.assertRaises(RuntimeError):
            backup.close()
        self.assertFalse(os.path.exists(folder))
        # State was reset, so later cleanups (and __del__) are clean no-ops:
        backup.close()
        backup.__del__()

    def test_failed_folder_removal_can_be_retried(self):
        backup = self._backup_with_temp_state()
        folder = backup._temporary_folder
        with patch("shutil.rmtree", side_effect=OSError("busy")):
            with self.assertRaises(OSError):
                backup.close()
        self.assertTrue(os.path.exists(folder))
        backup.close()
        self.assertFalse(os.path.exists(folder))

    def test_close_with_exception_in_with_block_still_cleans_up(self):
        backup = self._backup_with_temp_state()
        folder = backup._temporary_folder
        with self.assertRaises(KeyError):
            with backup:
                raise KeyError("inside block")
        self.assertFalse(os.path.exists(folder))

    def test_partially_initialised_object_is_safe(self):
        backup = EncryptedBackup.__new__(EncryptedBackup)
        backup.close()
        backup.__del__()


if __name__ == "__main__":
    unittest.main()
