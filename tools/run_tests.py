"""Her test dosyasını ayrı süreç ve geçici veri klasörüyle çalıştırır."""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def main():
    tests = sorted((ROOT / "tests").glob("test_*.py"))
    for test in tests:
        with TemporaryDirectory(prefix="ulas_test_") as folder:
            environment = os.environ.copy()
            environment["ULAS_DONER_DATA_DIR"] = folder
            environment["QT_QPA_PLATFORM"] = "offscreen"
            result = subprocess.run(
                [sys.executable, str(test)], cwd=ROOT, env=environment, check=False
            )
            if result.returncode:
                print(f"BAŞARISIZ: {test.name}")
                return result.returncode
    print(f"{len(tests)} test dosyasının tamamı geçti.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
