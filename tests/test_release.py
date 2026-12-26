"""The printed version is the released one."""
import subprocess
import sys
import unittest


class ReleaseTests(unittest.TestCase):
    def test_prints_the_released_version(self):
        result = subprocess.run([sys.executable, "-m", "floorreport", "--version"], capture_output=True, text=True)
        self.assertEqual(result.stdout, "floorreport 0.1.0\n")


if __name__ == "__main__":
    unittest.main()
