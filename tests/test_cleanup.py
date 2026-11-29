import os
import tempfile
import unittest
from unittest.mock import MagicMock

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


if __name__ == "__main__":
    unittest.main()
