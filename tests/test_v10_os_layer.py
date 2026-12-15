"""
Tests for OS Layer abstractions (src/os_layer).
Verifies secret storage, autostart, and single-instance providers.
"""

import sys
import unittest
from unittest.mock import patch, MagicMock

from src.os_layer import (
    get_secret_storage_provider,
    get_autostart_provider,
    get_single_instance_provider,
    SecretStorageProvider,
    AutostartProvider,
    SingleInstanceProvider,
)
from src.os_layer.generic import (
    GenericSecretStorageProvider,
    GenericAutostartProvider,
    GenericSingleInstanceProvider,
)


class TestOSLayer(unittest.TestCase):
    """Test suite for OS Layer factories and providers."""

    def test_factory_returns_provider_instances(self):
        """OS layer factory returns appropriate instances."""
        sec_prov = get_secret_storage_provider()
        self.assertIsInstance(sec_prov, SecretStorageProvider)

        auto_prov = get_autostart_provider()
        self.assertIsInstance(auto_prov, AutostartProvider)

        single_prov = get_single_instance_provider()
        self.assertIsInstance(single_prov, SingleInstanceProvider)

    def test_generic_secret_storage_roundtrip(self):
        """Generic secret storage encodes and decodes secrets cleanly."""
        prov = GenericSecretStorageProvider()
        secret = "secret_token_1234567890!@#$%^"
        protected = prov.protect_secret(secret)
        self.assertTrue(protected.startswith("b64:"))
        unprotected = prov.unprotect_secret(protected)
        self.assertEqual(unprotected, secret)

    def test_generic_autostart_lifecycle(self):
        """Generic autostart creates and deletes desktop entry."""
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as td:
            prov = GenericAutostartProvider(app_name="TestApp")
            prov.autostart_dir = Path(td)
            prov.desktop_file = prov.autostart_dir / "TestApp.desktop"

            self.assertFalse(prov.is_enabled())
            self.assertTrue(prov.enable())
            self.assertTrue(prov.is_enabled())
            self.assertTrue(prov.desktop_file.exists())
            self.assertTrue(prov.disable())
            self.assertFalse(prov.is_enabled())

    @unittest.skipIf(sys.platform != "win32", "Windows DPAPI roundtrip")
    def test_windows_dpapi_roundtrip(self):
        """Windows DPAPI protects and unprotects secrets."""
        from src.os_layer.windows import WindowsSecretStorageProvider
        prov = WindowsSecretStorageProvider()
        test_secret = "dpapi_super_secret_test_value"
        encrypted = prov.protect_secret(test_secret)
        self.assertNotEqual(encrypted, test_secret)
        decrypted = prov.unprotect_secret(encrypted)
        self.assertEqual(decrypted, test_secret)


if __name__ == "__main__":
    unittest.main()
