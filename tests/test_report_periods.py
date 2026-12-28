import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from report_service import custom_period, period_for

today = date(2026, 9, 9)

assert period_for("TODAY", today).display_range == "09.09.2026"
assert period_for("YESTERDAY", today).sql_start == "2026-09-08"
assert period_for("THIS_WEEK", today).sql_start == "2026-09-07"
assert period_for("THIS_MONTH", today).sql_start == "2026-09-01"
assert period_for("LAST_MONTH", today).sql_start == "2026-08-01"
assert period_for("LAST_MONTH", today).sql_end == "2026-08-31"
assert custom_period(date(2026, 1, 1), date(2026, 1, 31)).display_range == "01.01.2026 - 31.01.2026"

try:
    custom_period(date(2026, 2, 1), date(2026, 1, 1))
    raise AssertionError("invalid custom period should fail")
except ValueError:
    pass

print("report period tests: OK")
