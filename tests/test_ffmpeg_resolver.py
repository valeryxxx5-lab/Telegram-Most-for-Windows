"""
Unit tests for FFmpegResolver.
"""

import os
import sys
import shutil
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.utils.ffmpeg_resolver import FFmpegResolver

class TestFFmpegResolver(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_candidate_paths(self):
        candidates = FFmpegResolver.get_candidate_paths()
        self.assertIsInstance(candidates, list)
        self.assertGreater(len(candidates), 0)

    def test_validate_nonexistent_binary(self):
        fake_path = Path(self.test_dir) / "nonexistent_ffmpeg.exe"
        self.assertFalse(FFmpegResolver.validate_binary(fake_path))

    def test_validate_dummy_script(self):
        if sys.platform == "win32":
            dummy_bin = Path(self.test_dir) / "dummy_ffmpeg.bat"
            with open(dummy_bin, "w") as f:
                f.write("@echo off\necho ffmpeg version 6.0-static\nexit /b 0\n")
        else:
            dummy_bin = Path(self.test_dir) / "dummy_ffmpeg"
            with open(dummy_bin, "w") as f:
                f.write("#!/bin/sh\necho 'ffmpeg version 6.0-static'\nexit 0\n")
            dummy_bin.chmod(0o755)

        self.assertTrue(FFmpegResolver.validate_binary(dummy_bin))

if __name__ == "__main__":
    unittest.main()