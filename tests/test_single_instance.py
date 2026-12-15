"""
Unit tests for SingleInstance.
"""

import sys
import shutil
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.utils.single_instance import SingleInstance

class TestSingleInstance(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_first_instance_acquires_successfully(self):
        inst1 = SingleInstance(lock_dir=self.test_dir, mutex_name="TestMutex_1")
        self.assertTrue(inst1.acquire())
        self.assertTrue(inst1.is_primary)
        inst1.release()
        self.assertFalse(inst1.is_primary)

    def test_second_instance_fails(self):
        inst1 = SingleInstance(lock_dir=self.test_dir, mutex_name="TestMutex_2")
        self.assertTrue(inst1.acquire())

        inst2 = SingleInstance(lock_dir=self.test_dir, mutex_name="TestMutex_2")
        self.assertFalse(inst2.acquire())
        self.assertFalse(inst2.is_primary)

        # Release first instance, second should now acquire
        inst1.release()
        self.assertTrue(inst2.acquire())
        inst2.release()

    def test_context_manager(self):
        with SingleInstance(lock_dir=self.test_dir, mutex_name="TestMutex_3") as inst:
            self.assertTrue(inst.is_primary)

if __name__ == "__main__":
    unittest.main()