from PySide6.QtGui import QFont
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout

BG_TOP = "#0f1013"
BG_BOTTOM = "#1b1d22"
TEXT = "#e8eaed"
MUTED = "#8b919a"
ACCENT = "#7fd6e6"
WARN = "#e0a96d"

CARD_STYLE = (
    "QFrame#card { background: rgba(255, 255, 255, 10);"
    " border: 1px solid rgba(255, 255, 255, 30); border-radius: 12px; }"
)


def make_label(text, size, color, spacing=0, family="Segoe UI"):
    label = QLabel(text)
    font = QFont(family, size)
    font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
    label.setFont(font)
    label.setStyleSheet(f"color: {color};")
    return label


def make_card():
    card = QFrame()
    card.setObjectName("card")
    card.setStyleSheet(CARD_STYLE)
    layout = QVBoxLayout(card)
    layout.setContentsMargins(20, 16, 20, 16)
    layout.setSpacing(6)
    return card, layout