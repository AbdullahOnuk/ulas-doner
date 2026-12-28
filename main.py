import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon
from ui.styles import APP_STYLE
from ui.main_window import Main

if __name__ == "__main__":
    app = QApplication(sys.argv)
    icon_path = Path(__file__).resolve().parent / "assets" / "ulas_mark.svg"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))
    app.setStyleSheet(APP_STYLE)
    window = Main()
    window.show()
    raise SystemExit(app.exec())
