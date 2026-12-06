import math
import sys

from PySide6.QtCore import QDateTime, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QProgressBar, QVBoxLayout, QWidget,
)

# ---- colours: change the look of the whole app here ----
BG_TOP = "#0f1013"
BG_BOTTOM = "#1b1d22"
TEXT = "#e8eaed"
MUTED = "#8b919a"
ACCENT = "#7fd6e6"


def make_label(text, size, color, spacing=0, family="Segoe UI"):
    label = QLabel(text)
    font = QFont(family, size)
    font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
    label.setFont(font)
    label.setStyleSheet(f"color: {color};")
    return label


class AnalogClock(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(340, 340)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(1000)

    def draw_hand(self, painter, angle, length, width, color):
        painter.save()
        painter.rotate(angle)
        painter.setPen(QPen(QColor(color), width,
                            Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(0, 16, 0, -length)
        painter.restore()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        side = min(self.width(), self.height())
        painter.translate(self.width() / 2, self.height() / 2)
        painter.scale(side / 400, side / 400)

        # watch face with a thin outer ring
        painter.setPen(QPen(QColor(255, 255, 255, 70), 2))
        painter.setBrush(QColor("#14161a"))
        painter.drawEllipse(QPointF(0, 0), 180, 180)

        # faint inner ring
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(255, 255, 255, 18), 1))
        painter.drawEllipse(QPointF(0, 0), 148, 148)

        # 60 ticks: bold every 5th, faint for the rest
        for i in range(60):
            painter.save()
            painter.rotate(i * 6)
            if i % 5 == 0:
                painter.setPen(QPen(QColor(TEXT), 3))
                painter.drawLine(0, -168, 0, -150)
            else:
                painter.setPen(QPen(QColor(255, 255, 255, 45), 1))
                painter.drawLine(0, -168, 0, -162)
            painter.restore()

        # numbers 1 to 12
        painter.setFont(QFont("Segoe UI Light", 16))
        painter.setPen(QColor(MUTED))
        for n in range(1, 13):
            angle = math.radians(n * 30)
            x = 126 * math.sin(angle)
            y = -126 * math.cos(angle)
            painter.drawText(
                QRectF(x - 20, y - 14, 40, 28),
                Qt.AlignmentFlag.AlignCenter,
                str(n),
            )

        # hands
        t = QDateTime.currentDateTime().time()
        hour_angle = ((t.hour() % 12) + t.minute() / 60) * 30
        minute_angle = (t.minute() + t.second() / 60) * 6
        second_angle = t.second() * 6
        self.draw_hand(painter, hour_angle, 80, 6, TEXT)
        self.draw_hand(painter, minute_angle, 104, 3, TEXT)
        self.draw_hand(painter, second_angle, 142, 1.5, ACCENT)

        # centre dot
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(ACCENT))
        painter.drawEllipse(QPointF(0, 0), 5, 5)


class VarisWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("V.A.R.I.S.")
        self.resize(1000, 600)

        self.analog = AnalogClock()

        # header: name on the left, status on the right
        header = QHBoxLayout()
        header.addWidget(make_label("V.A.R.I.S.", 13, MUTED, spacing=6))
        header.addStretch()
        header.addWidget(make_label("● ONLINE", 9, ACCENT, spacing=3))

        self.greeting = make_label("", 11, MUTED, spacing=5)
        self.clock = make_label("", 40, TEXT, family="Segoe UI Light")
        self.date = make_label("", 13, MUTED)

        # a simple translucent card holding the day-progress bar
        card = QFrame()
        card.setObjectName("card")
        card.setStyleSheet(
            "QFrame#card { background: rgba(255, 255, 255, 10);"
            " border: 1px solid rgba(255, 255, 255, 30); border-radius: 12px; }"
        )
        self.progress_label = make_label("", 9, MUTED, spacing=3)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(4)
        self.progress.setStyleSheet(
            "QProgressBar { background: rgba(255, 255, 255, 25); border: none;"
            " border-radius: 2px; }"
            f"QProgressBar::chunk {{ background: {ACCENT}; border-radius: 2px; }}"
        )
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 16, 20, 16)
        card_layout.addWidget(self.progress_label)
        card_layout.addWidget(self.progress)

        right = QVBoxLayout()
        right.addLayout(header)
        right.addStretch()
        right.addWidget(self.greeting)
        right.addWidget(self.clock)
        right.addWidget(self.date)
        right.addSpacing(24)
        right.addWidget(card)
        right.addStretch()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(40)
        layout.addWidget(self.analog, 1)
        layout.addLayout(right, 1)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_time)
        self.timer.start(1000)
        self.update_time()

    def paintEvent(self, event):
        painter = QPainter(self)
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0, QColor(BG_TOP))
        gradient.setColorAt(1, QColor(BG_BOTTOM))
        painter.fillRect(self.rect(), gradient)

    def update_time(self):
        now = QDateTime.currentDateTime()
        t = now.time()
        self.clock.setText(now.toString("hh:mm:ss AP"))
        self.date.setText(now.toString("dddd, d MMMM yyyy"))

        if t.hour() < 12:
            self.greeting.setText("GOOD MORNING")
        elif t.hour() < 17:
            self.greeting.setText("GOOD AFTERNOON")
        else:
            self.greeting.setText("GOOD EVENING")

        seconds_today = t.hour() * 3600 + t.minute() * 60 + t.second()
        percent = int(seconds_today / 86400 * 100)
        self.progress.setValue(percent)
        self.progress_label.setText(f"TODAY  {percent}%")


app = QApplication(sys.argv)
window = VarisWindow()
window.show()
sys.exit(app.exec())