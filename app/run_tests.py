"""Run all groups in isolated Python processes."""
from pathlib import Path
import subprocess
import sys

if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    jobs = [["test_io.py"], ["test_validator.py"], ["check_gui.py"],
            ["-m", "unittest", "discover", "-s", "tests", "-v"]]
    if "--no-gui" in sys.argv:
        jobs.remove(["check_gui.py"])
    for args in jobs:
        print("python", *args, flush=True)
        subprocess.run([sys.executable, "-X", "utf8", *args], cwd=root, check=True)
    print("Все выбранные группы прошли проверку.")
