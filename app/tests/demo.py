"""Run one deliberate fault in an isolated copy and verify its detection."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def demonstrate(path, original, broken, expected):
    with TemporaryDirectory() as temp:
        copy = Path(temp)
        for folder in ("market", "tests"):
            shutil.copytree(ROOT / folder, copy / folder, ignore=shutil.ignore_patterns("__pycache__"))
        for name in ("data_io.py", "data_validator.py"):
            shutil.copy2(ROOT / name, copy / name)
        file = copy / path
        code = file.read_text(encoding="utf8")
        if code.count(original) != 1:
            raise RuntimeError("Не найден единственный фрагмент для замены")
        file.write_text(code.replace(original, broken), encoding="utf8")
        print(path, original, "->", broken, flush=True)
        run = subprocess.run([sys.executable, "-X", "utf8", "-m", "unittest", "discover",
                              "-s", "tests"], cwd=copy, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, encoding="utf8")
        print(run.stdout, end="")
        detected = {line.split()[1] for line in run.stdout.splitlines()
                    if line.startswith(("FAIL: ", "ERROR: "))}
        if run.returncode != 1 or "Ran 117 tests" not in run.stdout or detected != expected:
            raise SystemExit("Диагностика отличается от ожидаемой")
    print("Ожидаемый дефект обнаружен. Временная копия удалена.")
