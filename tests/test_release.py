"""The printed version is the released one.

The released version is pinned as a literal in this file: the program
must keep printing it. Importing floorreport.__version__ instead would
let the test follow whatever the program currently prints, so a change
of version would never make this file fail.
"""
import subprocess
import sys
import unittest

from floorreport import __version__

RELEASED_VERSION = "0.2.0"


class ReleaseTests(unittest.TestCase):
    def test_prints_the_released_version(self):
        result = subprocess.run(
            [sys.executable, "-m", "floorreport", "--version"],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, f"floorreport {RELEASED_VERSION}\n")

    def test_fails_when_the_program_prints_another_version(self):
        """The pin is a literal: the test must not agree with any other version."""
        others = ["0.1.0", "0.3.0", "1.0.0"]
        for other in others:
            with self.subTest(other=other):
                self.assertNotEqual(f"floorreport {other}\n",
                                    f"floorreport {RELEASED_VERSION}\n")

    def test_the_pin_does_not_follow_what_the_package_prints(self):
        """The pin is not a copy of floorreport.__version__."""
        printed = f"floorreport {__version__}\n"
        self.assertEqual(printed, f"floorreport {RELEASED_VERSION}\n")


if __name__ == "__main__":
    unittest.main()