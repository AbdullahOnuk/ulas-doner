import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ui.layout_helpers import responsive_columns

assert responsive_columns(860) == 3
assert responsive_columns(930) == 4
assert responsive_columns(650) == 2
assert responsive_columns(430) == 1
print("layout helper tests: OK")
