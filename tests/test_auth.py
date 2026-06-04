import os
import tempfile
from pathlib import Path

from cryptography.fernet import Fernet

from auth.garmin import encrypt_password, decrypt_password


class TestPasswordEncryption:
    def test_encrypt_decrypt_roundtrip(self):
        original = "MySecretP@ssw0rd!"
        encrypted = encrypt_password(original)
        assert encrypted != original
        decrypted = decrypt_password(encrypted)
        assert decrypted == original

    def test_encryption_produces_different_outputs(self):
        pwd = "test_password"
        encrypted1 = encrypt_password(pwd)
        encrypted2 = encrypt_password(pwd)
        assert encrypted1 != encrypted2  # Fernet is non-deterministic

    def test_decrypt_wrong_key_fails(self):
        from auth.garmin import ENCRYPTION_KEY_FILE
        from auth.garmin import _get_cipher

        original = "secret123"
        encrypted = encrypt_password(original)

        old_key = ENCRYPTION_KEY_FILE.read_bytes()
        try:
            fake_key = Fernet.generate_key()
            ENCRYPTION_KEY_FILE.write_bytes(fake_key)
            new_cipher = _get_cipher()
            import pytest
            with pytest.raises(Exception):
                new_cipher.decrypt(encrypted.encode()).decode()
        finally:
            ENCRYPTION_KEY_FILE.write_bytes(old_key)

    def test_empty_password(self):
        encrypted = encrypt_password("")
        decrypted = decrypt_password(encrypted)
        assert decrypted == ""

    def test_special_characters(self):
        pwd = "P@ss!$%^&*()_+-=[]{}|;':\",./<>?`~"
        encrypted = encrypt_password(pwd)
        decrypted = decrypt_password(encrypted)
        assert decrypted == pwd

    def test_long_password(self):
        pwd = "a" * 500
        encrypted = encrypt_password(pwd)
        decrypted = decrypt_password(encrypted)
        assert decrypted == pwd
