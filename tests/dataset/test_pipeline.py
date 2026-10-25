import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "dataset"))
import common
import unittest

class TestPipeline(unittest.TestCase):
    def test_normalize_text(self):
        self.assertEqual(common.normalize_text("  a   b \n\n\n c  "), "a b \n\n c")
    def test_normalize_label(self):
        self.assertEqual(common.normalize_label("Positive"), "positive")
        self.assertIsNone(common.normalize_label("foo"))
    def test_group_key_same_text(self):
        g1 = common.group_key("t", "hello world", "src", "2020")
        g2 = common.group_key("t", "hello world", "src", "2021")
        self.assertEqual(g1, g2)
    def test_sha(self):
        self.assertEqual(len(common.sha256_text("x")), 64)

if __name__ == "__main__":
    unittest.main()
