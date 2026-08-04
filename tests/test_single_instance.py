"""Tests for the Windows background-process single-instance guard."""
import unittest
import uuid

from single_instance import SingleInstanceGuard


class SingleInstanceGuardTests(unittest.TestCase):
    def test_only_one_guard_can_hold_the_same_name(self):
        name = rf"Local\HAPCBridgeTest{uuid.uuid4().hex}"
        first = SingleInstanceGuard(name)
        second = SingleInstanceGuard(name)

        try:
            self.assertTrue(first.acquire())
            self.assertFalse(second.acquire())
        finally:
            first.close()
            second.close()

    def test_name_can_be_acquired_after_first_guard_closes(self):
        name = rf"Local\HAPCBridgeTest{uuid.uuid4().hex}"
        first = SingleInstanceGuard(name)
        second = SingleInstanceGuard(name)

        self.assertTrue(first.acquire())
        first.close()
        try:
            self.assertTrue(second.acquire())
        finally:
            second.close()


if __name__ == "__main__":
    unittest.main()
