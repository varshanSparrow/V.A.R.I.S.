from functools import partial
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QFrame, QGridLayout, QPushButton, QVBoxLayout

from shortcuts import SHORTCUTS
from theme import CARD_STYLE, MUTED, SECONDARY_BUTTON, make_label

COLUMNS = 3


def open_target(target, _checked=False):
    """Open a web address in the browser, or a folder/file in File Explorer."""
    if target.startswith(("http://", "https://")):
        QDesktopServices.openUrl(QUrl(target))
    elif Path(target).exists():
        QDesktopServices.openUrl(QUrl.fromLocalFile(target))
    else:
        print("Shortcut not found:", target)


class ShortcutsPanel(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        self.setStyleSheet(CARD_STYLE)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(10)
        layout.addWidget(make_label("QUICK ACCESS", 8, MUTED, spacing=2))

        grid = QGridLayout()
        grid.setSpacing(8)
        for column in range(COLUMNS):
            grid.setColumnStretch(column, 1)

        for index, (name, target) in enumerate(SHORTCUTS):
            button = QPushButton(name)
            button.setToolTip(target)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setStyleSheet(SECONDARY_BUTTON)
            button.clicked.connect(partial(open_target, target))
            grid.addWidget(button, index // COLUMNS, index % COLUMNS)

        layout.addLayout(grid)
        layout.addStretch()