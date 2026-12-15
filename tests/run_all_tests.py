"""
Master Test Suite Runner for Telegram Most for Windows.
Discovers and executes all unit tests, verifies 100% PASS rate.
"""

import sys
import unittest
import asyncio
from pathlib import Path

# Event loop safeguard for Python 3.12+
try:
    asyncio.get_event_loop()
except RuntimeError:
    asyncio.set_event_loop(asyncio.new_event_loop())

def run():
    tests_dir = Path(__file__).resolve().parent
    suite = unittest.defaultTestLoader.discover(str(tests_dir), pattern="test_*.py")

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    print("\n" + "=" * 60)
    print(f"Total Tests Run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print("=" * 60)

    if result.wasSuccessful():
        print(">>> 100% TESTS PASSED SUCCESSFULLY! (0 failures, 0 errors) <<<")
        return 0
    else:
        print(">>> TEST SUITE FAILED! <<<")
        return 1

if __name__ == "__main__":
    sys.exit(run())