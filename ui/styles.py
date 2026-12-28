"""Uygulamanın renkleri, yazı boyutları ve düğme stilleri."""

APP_STYLE = """
QWidget{font-family:'Segoe UI';font-size:10.5pt;color:#e8eef6;}
QMainWindow,QDialog{background:#0a1018;}
QLabel.title{font-size:24px;font-weight:900;}
QLabel.subtitle{color:#8fa0b5;}
QFrame.panel{background:#111a25;border:1px solid #223247;border-radius:16px;}
QFrame.card{background:#141f2c;border:1px solid #29405a;border-radius:14px;}
QPushButton{background:#172434;border:1px solid #2e4259;border-radius:10px;padding:10px 13px;font-weight:700;}
QPushButton:hover{background:#21344a;}
QPushButton:pressed{background:#122131;}
QPushButton.primary{background:#1976e8;border-color:#1976e8;}
QPushButton.success{background:#168b4b;border-color:#168b4b;}
QPushButton.warning{background:#b97812;border-color:#b97812;}
QPushButton.purple{background:#6843bb;border-color:#6843bb;}
QPushButton.danger{background:#a63a42;border-color:#a63a42;}
QPushButton.ghost{background:#101a27;border-color:#25384e;}
QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox,QDateEdit,QPlainTextEdit{background:#0d1620;border:1px solid #2c4057;border-radius:9px;padding:9px;min-height:18px;}
QLineEdit:focus,QComboBox:focus,QSpinBox:focus,QDoubleSpinBox:focus,QDateEdit:focus,QPlainTextEdit:focus{border-color:#2685f2;}
QTableWidget,QListWidget,QTextBrowser{background:#0d1620;border:1px solid #25384e;gridline-color:#1d2d40;}
QHeaderView::section{background:#172434;padding:9px;border:0;font-weight:800;}
QTabWidget::pane{border:1px solid #213247;border-radius:12px;background:#0d151f;}
QTabBar::tab{background:#142131;padding:11px 22px;border-radius:8px;margin:4px;}
QTabBar::tab:selected{background:#1976e8;font-weight:800;}
QScrollArea{border:0;background:transparent;}
QToolTip{background:#182536;color:white;border:1px solid #40536a;padding:6px;}
QCheckBox{spacing:8px;}
QMessageBox{background:#111a25;}
"""
