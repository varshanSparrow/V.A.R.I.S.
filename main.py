import math
import sys
import threading
import time
from pathlib import Path

# When started at login (pythonw) there is no console, so save messages to a log file.
if sys.stdout is None:
    log_file = open(Path(__file__).parent / "varis.log", "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stderr = log_file

from PySide6.QtCore import (
    QDateTime, QDir, QLockFile, QObject, QPointF, QRectF, Qt, QTimer, QUrl, Signal,
)
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QProgressBar, QPushButton, QVBoxLayout, QWidget,
)

import db
from briefing import INTROS, build_details, current_intro
from tasks_panel import TasksPanel
from theme import ACCENT, BG_BOTTOM, BG_TOP, MUTED, TEXT, make_card, make_label
from voice import get_cached_speech, make_speech
from weather import get_weather

# ---- settings ----
GREET_ON_START = True          # speak the briefing when the app opens
WEATHER_REFRESH_MINUTES = 30


def retry(action, name, tries=3, delay=3):
    """Run action(). If it fails, wait and try again. Returns None if all tries fail."""
    for attempt in range(1, tries + 1):
        try:
            return action()
        except Exception as error:
            print(f"{name} error (try {attempt} of {tries}):", error)
            if attempt < tries:
                time.sleep(delay)
    return None


class Signals(QObject):
    """Lets background threads send results back to the window safely."""
    weather_ready = Signal(object)
    speech_ready = Signal(str)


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

        painter.setPen(QPen(QColor(255, 255, 255, 70), 2))
        painter.setBrush(QColor("#14161a"))
        painter.drawEllipse(QPointF(0, 0), 180, 180)

        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(255, 255, 255, 18), 1))
        painter.drawEllipse(QPointF(0, 0), 148, 148)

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

        t = QDateTime.currentDateTime().time()
        hour_angle = ((t.hour() % 12) + t.minute() / 60) * 30
        minute_angle = (t.minute() + t.second() / 60) * 6
        second_angle = t.second() * 6
        self.draw_hand(painter, hour_angle, 80, 6, TEXT)
        self.draw_hand(painter, minute_angle, 104, 3, TEXT)
        self.draw_hand(painter, second_angle, 142, 1.5, ACCENT)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(ACCENT))
        painter.drawEllipse(QPointF(0, 0), 5, 5)


class VarisWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("V.A.R.I.S.")
        self.resize(1100, 720)

        self.weather = None
        self.briefing_busy = False
        self.queue = []            # audio files waiting to be played, in order
        self.is_playing = False
        self.signals = Signals()
        self.signals.weather_ready.connect(self.on_weather)
        self.signals.speech_ready.connect(self.on_speech)

        # audio player
        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.audio.setVolume(0.9)
        self.player.setAudioOutput(self.audio)
        self.player.mediaStatusChanged.connect(self.on_media_status)
        self.player.errorOccurred.connect(self.on_player_error)

        self.analog = AnalogClock()
        self.tasks_panel = TasksPanel()

        header = QHBoxLayout()
        header.addWidget(make_label("V.A.R.I.S.", 13, MUTED, spacing=6))
        header.addStretch()
        header.addWidget(make_label("● ONLINE", 9, ACCENT, spacing=3))

        self.greeting = make_label("", 11, MUTED, spacing=5)
        self.clock = make_label("", 40, TEXT, family="Segoe UI Light")
        self.date = make_label("", 13, MUTED)

        # weather card
        weather_card, weather_layout = make_card()
        self.weather_title = make_label("WEATHER", 9, MUTED, spacing=3)
        self.weather_main = make_label("Loading...", 15, TEXT)
        self.weather_sub = make_label("", 11, MUTED)
        weather_layout.addWidget(self.weather_title)
        weather_layout.addWidget(self.weather_main)
        weather_layout.addWidget(self.weather_sub)

        # day progress card
        progress_card, progress_layout = make_card()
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
        progress_layout.addWidget(self.progress_label)
        progress_layout.addWidget(self.progress)

        # brief button
        self.brief_button = QPushButton("BRIEF ME")
        button_font = QFont("Segoe UI", 10)
        button_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 4)
        self.brief_button.setFont(button_font)
        self.brief_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.brief_button.setStyleSheet(
            f"QPushButton {{ color: {ACCENT}; background: transparent;"
            f" border: 1px solid {ACCENT}; border-radius: 10px; padding: 10px; }}"
            "QPushButton:hover { background: rgba(127, 214, 230, 30); }"
        )
        self.brief_button.clicked.connect(self.start_greeting)

        # left column: analog clock, weather, day progress
        left = QVBoxLayout()
        left.setSpacing(12)
        left.addWidget(self.analog, 1)
        left.addWidget(weather_card)
        left.addWidget(progress_card)

        # right column: header, digital clock, tasks, brief button
        right = QVBoxLayout()
        right.addLayout(header)
        right.addSpacing(10)
        right.addWidget(self.greeting)
        right.addWidget(self.clock)
        right.addWidget(self.date)
        right.addSpacing(14)
        right.addWidget(self.tasks_panel, 1)
        right.addSpacing(8)
        right.addWidget(self.brief_button)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(40)
        layout.addLayout(left, 4)
        layout.addLayout(right, 5)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_time)
        self.timer.start(1000)
        self.update_time()

        # refresh the weather every 30 minutes
        self.weather_timer = QTimer(self)
        self.weather_timer.timeout.connect(self.refresh_weather)
        self.weather_timer.start(WEATHER_REFRESH_MINUTES * 60 * 1000)

        # start shortly after the window appears
        if GREET_ON_START:
            QTimer.singleShot(200, self.start_greeting)
        else:
            QTimer.singleShot(200, self.refresh_weather)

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

    # ---- weather ----
    def refresh_weather(self):
        def work():
            data = retry(get_weather, "Weather", tries=2, delay=2)
            self.signals.weather_ready.emit(data)

        threading.Thread(target=work, daemon=True).start()

    def on_weather(self, data):
        if data:
            self.weather = data
            self.weather_title.setText(f"WEATHER  ·  {data['city'].upper()}")
            self.weather_main.setText(f"{data['temp']}°C  ·  {data['condition']}")
            self.weather_sub.setText(f"High {data['high']}°   Low {data['low']}°")
        elif self.weather is None:
            self.weather_main.setText("Weather unavailable")

    # ---- the briefing: intro plays instantly, the rest is prepared in parallel ----
    def start_greeting(self):
        if self.briefing_busy:
            return
        self.briefing_busy = True

        def work():
            started = time.perf_counter()
            try:
                # 1) intro: a saved audio file, so no internet is needed
                key, line = current_intro()
                path = retry(lambda: get_cached_speech(key, line), "Intro")
                if path:
                    self.signals.speech_ready.emit(path)
                print(f"Intro queued after {time.perf_counter() - started:.1f}s")

                # 2) weather (this also updates the screen)
                weather = retry(get_weather, "Weather", tries=2, delay=2)
                self.signals.weather_ready.emit(weather)

                # 3) date, time, weather and tasks, spoken after the intro
                details = build_details(weather, db.pending_tasks())
                path = retry(lambda: make_speech(details), "Voice")
                if path:
                    self.signals.speech_ready.emit(path)
                print(f"Details queued after {time.perf_counter() - started:.1f}s")

                # 4) save the other intro lines now, so they are instant next time
                for other_key, other_line in INTROS.items():
                    retry(lambda: get_cached_speech(other_key, other_line), "Cache", tries=1)
            finally:
                self.briefing_busy = False

        threading.Thread(target=work, daemon=True).start()

    # ---- playing audio one file after another ----
    def on_speech(self, path):
        self.queue.append(path)
        self.play_next()

    def play_next(self):
        if self.is_playing or not self.queue:
            return
        self.is_playing = True
        path = self.queue.pop(0)
        print("Playing:", path)
        self.player.setSource(QUrl.fromLocalFile(path))
        self.player.play()

    def on_media_status(self, status):
        if (status == QMediaPlayer.MediaStatus.LoadedMedia
                and self.player.playbackState() != QMediaPlayer.PlaybackState.PlayingState):
            self.player.play()
        elif status in (QMediaPlayer.MediaStatus.EndOfMedia,
                        QMediaPlayer.MediaStatus.InvalidMedia):
            self.is_playing = False
            self.play_next()

    def on_player_error(self, error, message):
        print("Player error:", message)
        self.is_playing = False
        self.play_next()


db.init_db()

# only one V.A.R.I.S. at a time (stops a second copy from speaking over the first)
lock = QLockFile(QDir.temp().filePath("varis.lock"))
if not lock.tryLock(100):
    print("V.A.R.I.S. is already running.")
    sys.exit(0)

app = QApplication(sys.argv)
window = VarisWindow()
window.show()
sys.exit(app.exec())