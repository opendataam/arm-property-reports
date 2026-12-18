import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("make"), "make is required")
class MakefileTests(unittest.TestCase):
    def dry_run(self, *arguments):
        result = subprocess.run(
            ["make", "-n", "MAKE=true", *arguments],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout

    def test_windows_lab_uses_venv_python_modules(self):
        output = self.dry_run("OS=Windows_NT", "VENV=.venv-test", "lab")
        self.assertIn('".venv-test/Scripts/python.exe" -m nbformat.sign', output)
        self.assertIn('".venv-test/Scripts/python.exe" scripts/run_lab.py', output)
        self.assertNotIn("jupyter.exe", output)

    def test_posix_lab_uses_venv_python_modules(self):
        output = self.dry_run("OS=", "VENV=.venv-test", "lab")
        self.assertIn('".venv-test/bin/python" -m nbformat.sign', output)
        self.assertIn('".venv-test/bin/python" scripts/run_lab.py', output)

    def test_install_recreates_virtual_environment(self):
        output = self.dry_run("OS=Windows_NT", "VENV=.venv-test", "UV=uv", "install")
        self.assertIn('rm -rf ".venv-test"', output)
        self.assertIn('venv --python 3.12 ".venv-test"', output)


if __name__ == "__main__":
    unittest.main()
