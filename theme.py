from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush, QColor, QFont, QLinearGradient, QPainter, QPen, QPolygonF, QRadialGradient,
)
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout

# ---- choose the theme here, then restart: "obsidian", "crystal" or "light" ----
THEME = "obsidian"

PALETTES = {
    "light": {
        "text": "#1F1E1D",
        "muted": "#7A7870",
        "accent": "#2F6FEB",
        "warn": "#B3261E",
        "card_bg": "#FFFFFF",
        "border": "#E8E5DA",
        "border_strong": "#CFCBBE",
        "track": "#EFEDE4",
        "input_bg": "#FAF9F5",
        "input_border": "#E8E5DA",
        "hover": "rgba(0, 0, 0, 14)",
        "button_bg": "#2F6FEB",
        "button_hover": "#2459C7",
        "radius": 16,
        "display_font": "Georgia",
        "clock_face": (251, 250, 246, 255),
        "clock_rim": (232, 229, 218, 255),
        "clock_ring": (239, 237, 228, 255),
        "clock_tick": (211, 208, 196, 255),
        "page": "#FAF9F5",
    },
    "crystal": {
        "text": "#14233B",
        "muted": "#5B6F8A",
        "accent": "#3A8DEB",
        "warn": "#C62F4B",
        "card_bg": (
            "qlineargradient(x1:0, y1:0, x2:0, y2:1,"
            " stop:0 rgba(255, 255, 255, 200), stop:1 rgba(255, 255, 255, 120))"
        ),
        "border": "rgba(255, 255, 255, 235)",
        "border_strong": "rgba(70, 105, 150, 130)",
        "track": "rgba(90, 120, 160, 45)",
        "input_bg": "rgba(255, 255, 255, 170)",
        "input_border": "rgba(110, 140, 185, 90)",
        "hover": "rgba(60, 110, 180, 28)",
        "button_bg": (
            "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2F88E0, stop:1 #6A5AE8)"
        ),
        "button_hover": (
            "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2674C4, stop:1 #5748D0)"
        ),
        "radius": 22,
        "display_font": "Segoe UI Light",
        "clock_face": (255, 255, 255, 150),
        "clock_rim": (255, 255, 255, 235),
        "clock_ring": (140, 175, 220, 70),
        "clock_tick": (110, 140, 185, 130),
        "page": "#E3F1FF",
    },
    "obsidian": {
        "text": "#EAF0FA",
        "muted": "#8F9BB0",
        "accent": "#5AA9FF",
        "warn": "#E0705F",
        "card_bg": (
            "qlineargradient(x1:0, y1:0, x2:0, y2:1,"
            " stop:0 rgba(255, 255, 255, 18), stop:1 rgba(255, 255, 255, 7))"
        ),
        "border": "rgba(90, 169, 255, 70)",
        "border_strong": "rgba(90, 169, 255, 160)",
        "track": "rgba(255, 255, 255, 24)",
        "input_bg": "rgba(255, 255, 255, 14)",
        "input_border": "rgba(90, 169, 255, 70)",
        "hover": "rgba(90, 169, 255, 30)",
        "button_bg": (
            "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2F7BEA, stop:1 #1F4FBF)"
        ),
        "button_hover": (
            "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4189F0, stop:1 #2A5FD0)"
        ),
        "radius": 18,
        "display_font": "Georgia",
        "clock_face": (14, 18, 28, 255),
        "clock_rim": (90, 169, 255, 210),
        "clock_ring": (90, 169, 255, 45),
        "clock_tick": (90, 169, 255, 95),
        "page": "#0F131C",
    },
}

P = PALETTES[THEME]

TEXT = P["text"]
MUTED = P["muted"]
ACCENT = P["accent"]
WARN = P["warn"]
BORDER_STRONG = P["border_strong"]
TRACK = P["track"]
INPUT_BG = P["input_bg"]
INPUT_BORDER = P["input_border"]
HOVER = P["hover"]
BUTTON_BG = P["button_bg"]
BUTTON_HOVER = P["button_hover"]
DISPLAY = P["display_font"]
PAGE = P["page"]
SANS = "Segoe UI"

CLOCK_FACE = P["clock_face"]
CLOCK_RIM = P["clock_rim"]
CLOCK_RING = P["clock_ring"]
CLOCK_TICK = P["clock_tick"]

CARD_STYLE = (
    f"QFrame#card {{ background: {P['card_bg']}; border: 1px solid {P['border']};"
    f" border-radius: {P['radius']}px; }}"
)

SECONDARY_BUTTON = (
    f"QPushButton {{ color: {TEXT}; background: {INPUT_BG}; border: 1px solid {INPUT_BORDER};"
    " border-radius: 10px; padding: 8px 10px; }"
    f"QPushButton:hover {{ border: 1px solid {ACCENT}; }}"
    f"QPushButton:disabled {{ color: {MUTED}; }}"
)

# ---- backgrounds: glows are (x, y, radius) as fractions of the window, then (r, g, b, alpha) ----
CRYSTAL_GLOWS = [
    (0.12, 0.10, 0.55, (90, 190, 245, 120)),
    (0.95, 0.30, 0.50, (160, 140, 255, 100)),
    (0.55, 1.00, 0.55, (110, 225, 205, 90)),
]
OBSIDIAN_GLOWS = [
    (0.15, 0.05, 0.70, (60, 130, 255, 42)),
    (0.95, 0.95, 0.80, (110, 90, 230, 40)),
]
# crystal facets: three corner points (fractions of the window) and a fill alpha
FACETS = [
    ((0.00, 0.00), (0.38, 0.00), (0.12, 0.52), 36),
    ((0.38, 0.00), (0.75, 0.00), (0.12, 0.52), 22),
    ((0.75, 0.00), (1.00, 0.00), (1.00, 0.48), 40),
    ((0.00, 1.00), (0.30, 1.00), (0.00, 0.55), 30),
    ((1.00, 1.00), (0.62, 1.00), (1.00, 0.60), 34),
    ((0.62, 1.00), (0.30, 1.00), (0.72, 0.70), 18),
]


def draw_glows(painter, area, width, height, glows):
    for fx, fy, radius, color in glows:
        glow = QRadialGradient(fx * width, fy * height, radius * max(width, height))
        glow.setColorAt(0.0, QColor(*color))
        glow.setColorAt(1.0, QColor(color[0], color[1], color[2], 0))
        painter.fillRect(area, QBrush(glow))


def paint_background(painter, width, height):
    """Draw the window background for the chosen theme."""
    area = QRectF(0, 0, width, height)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    if THEME == "light":
        painter.fillRect(area, QBrush(QColor(PAGE)))

    elif THEME == "obsidian":
        base = QLinearGradient(0, 0, 0, height)
        base.setColorAt(0.0, QColor("#090C13"))
        base.setColorAt(1.0, QColor("#141B28"))
        painter.fillRect(area, QBrush(base))
        draw_glows(painter, area, width, height, OBSIDIAN_GLOWS)

        # fine concentric rings in a corner, like the engraving on a watch dial
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(90, 169, 255, 18), 1))
        center = QPointF(0.92 * width, 0.06 * height)
        for i in range(1, 9):
            radius = i * 0.11 * width
            painter.drawEllipse(center, radius, radius)

    else:  # crystal
        base = QLinearGradient(0, 0, width, height)
        base.setColorAt(0.0, QColor("#DCEEFF"))
        base.setColorAt(0.5, QColor("#ECE6FF"))
        base.setColorAt(1.0, QColor("#D5F5F0"))
        painter.fillRect(area, QBrush(base))
        draw_glows(painter, area, width, height, CRYSTAL_GLOWS)

        painter.setPen(QPen(QColor(255, 255, 255, 90), 1))
        for p1, p2, p3, alpha in FACETS:
            points = QPolygonF([QPointF(x * width, y * height) for x, y in (p1, p2, p3)])
            painter.setBrush(QColor(255, 255, 255, alpha))
            painter.drawPolygon(points)


def make_label(text, size, color, spacing=0, family=SANS, bold=False):
    label = QLabel(text)
    font = QFont(family, size)
    font.setBold(bold)
    font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
    label.setFont(font)
    label.setStyleSheet(f"color: {color};")
    return label


def make_pill(html):
    """A small rounded tag, like the 'Online' status."""
    label = QLabel(html)
    label.setFont(QFont(SANS, 9))
    label.setStyleSheet(
        f"color: {MUTED}; background: {TRACK}; border-radius: 12px; padding: 5px 14px;"
    )
    return label


def make_card():
    card = QFrame()
    card.setObjectName("card")
    card.setStyleSheet(CARD_STYLE)
    layout = QVBoxLayout(card)
    layout.setContentsMargins(20, 16, 20, 16)
    layout.setSpacing(4)
    return card, layout