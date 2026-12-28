"""Bugün, bu ay gibi rapor seçeneklerini başlangıç/bitiş tarihine çevirir."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class ReportPeriod:
    key: str
    label: str
    start: date
    end: date

    @property
    def sql_start(self) -> str:
        return self.start.isoformat()

    @property
    def sql_end(self) -> str:
        return self.end.isoformat()

    @property
    def display_range(self) -> str:
        if self.start == self.end:
            return self.start.strftime("%d.%m.%Y")
        return f"{self.start:%d.%m.%Y} - {self.end:%d.%m.%Y}"


def period_for(key: str, today: date | None = None) -> ReportPeriod:
    today = today or date.today()
    key = key.upper().strip()

    if key == "TODAY":
        return ReportPeriod(key, "Bugün", today, today)

    if key == "YESTERDAY":
        day = today - timedelta(days=1)
        return ReportPeriod(key, "Dün", day, day)

    if key == "THIS_WEEK":
        start = today - timedelta(days=today.weekday())
        return ReportPeriod(key, "Bu Hafta", start, today)

    if key == "THIS_MONTH":
        start = today.replace(day=1)
        return ReportPeriod(key, "Bu Ay", start, today)

    if key == "LAST_MONTH":
        this_month = today.replace(day=1)
        end = this_month - timedelta(days=1)
        start = end.replace(day=1)
        return ReportPeriod(key, "Geçen Ay", start, end)

    raise ValueError(f"Bilinmeyen rapor dönemi: {key}")


def custom_period(start: date, end: date) -> ReportPeriod:
    if start > end:
        raise ValueError("Başlangıç tarihi bitiş tarihinden sonra olamaz.")
    return ReportPeriod("CUSTOM", "Özel Tarih", start, end)
