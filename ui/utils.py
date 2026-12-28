from __future__ import annotations
from datetime import datetime
from pathlib import Path
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtCore import Qt, QDate, QDateTime
from PySide6.QtGui import QPixmap, QPainter
from PySide6.QtWidgets import QMessageBox


def cls(w, name):
    w.setProperty("class", name)
    w.style().unpolish(w)
    w.style().polish(w)
    w.update()


def money(v):
    return f"{float(v):,.2f} ₺".replace(",", "X").replace(".", ",").replace("X", ".")


def info(parent, title, text, icon=QMessageBox.Information):
    m = QMessageBox(icon, title, text, parent=parent)
    m.exec()


def pc_now_text():
    return QDateTime.currentDateTime().toString("dd.MM.yyyy  HH:mm:ss")


def pc_today():
    return QDate.currentDate()


def display_db_dt(value):
    try:
        return datetime.fromisoformat(str(value)).strftime("%d.%m.%Y  %H:%M:%S")
    except Exception:
        return str(value)


def build_logo_pixmap(size: int = 58) -> QPixmap:
    """SVG işaretini istenen boyutta çizer; tema metninden bağımsızdır."""
    path = Path(__file__).resolve().parents[1] / "assets" / "ulas_mark.svg"
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    renderer = QSvgRenderer(str(path))
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return pixmap
