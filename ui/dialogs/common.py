from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)
from ui.utils import cls


class ReceiptPreviewDialog(QDialog):
    def __init__(self, html, parent=None, title="Fiş Önizleme"):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(600, 780)
        root = QVBoxLayout(self)
        head = QHBoxLayout()
        lab = QLabel(title.upper())
        cls(lab, "title")
        head.addWidget(lab)
        head.addStretch()
        close = QPushButton("KAPAT")
        head.addWidget(close)
        root.addLayout(head)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        host = QWidget()
        host.setStyleSheet("background:#1d2632;")
        hv = QVBoxLayout(host)
        hv.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
        hv.setContentsMargins(30, 30, 30, 30)
        paper = QTextBrowser()
        paper.setReadOnly(True)
        paper.setOpenExternalLinks(False)
        paper.setFixedWidth(430)
        paper.setStyleSheet("QTextBrowser{background:white;color:#111;border:0;padding:18px;}")
        paper.setHtml(html)
        hv.addWidget(paper)
        scroll.setWidget(host)
        root.addWidget(scroll, 1)
        close.clicked.connect(self.accept)
