import math
import sys
import threading
import time
from datetime import date, datetime
from functools import partial
from pathlib import Path

START = time.perf_counter()

# When started at login (pythonw) there is no console, so save messages to a log file.
if sys.stdout is None:
    log_file = open(Path(__file__).parent / "varis.log", "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stderr = log_file

print(time.strftime("%H:%M:%S"), "process started")

from PySide6.QtCore import (
    QDateTime, QDir, QLockFile, QObject, QPointF, Qt, QTimer, QUrl, Signal,
)
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QMenu, QProgressBar, QPushButton, QStackedWidget,
    QSystemTrayIcon, QVBoxLayout, QWidget,
)

import db
from briefing import INTROS, build_details, current_intro
from shortcuts_panel import ShortcutsPanel
from tasks_panel import TasksPanel
from theme import (
    ACCENT, BUTTON_BG, BUTTON_HOVER, CLOCK_FACE, CLOCK_RIM, CLOCK_RING, CLOCK_TICK,
    DISPLAY, INPUT_BORDER, MUTED, SANS, TEXT, TRACK, make_card, make_label,
    make_pill, paint_background,
)
from voice import get_cached_speech, make_speech
from weather import get_weather
from workout_panel import WorkoutPanel

# ---- settings ----
GREET_ON_START = True          # speak the briefing when the app opens
START_HIDDEN = False           # True = start only in the tray, without showing the window
STAY_ON_TOP = False            # True = the window floats above other windows
WEATHER_REFRESH_MINUTES = 30
WORKOUT_REMINDER_HOUR = 18     # remind about an unfinished workout from 6 PM
QUIET_START_HOUR = 22          # no automatic voice or reminders from 10 PM ...
QUIET_END_HOUR = 7             # ... until 7 AM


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


def in_quiet_hours(hour):
    # the quiet period crosses midnight (22 -> 7), so it is "late OR early"
    return hour >= QUIET_START_HOUR or hour < QUIET_END_HOUR


def make_app_icon():
    """Draw the V.A.R.I.S. icon: a rounded accent square with a white V."""
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(ACCENT))
    painter.drawRoundedRect(4, 4, 56, 56, 16, 16)
    painter.setPen(QColor("white"))
    painter.setFont(QFont(SANS, 28, QFont.Weight.Bold))
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "V")
    painter.end()
    return QIcon(pixmap)


def tab_style(active):
    if active:
        return (
            f"QPushButton {{ color: white; background: {BUTTON_BG}; border: none;"
            " border-radius: 14px; padding: 7px 18px; }"
        )
    return (
        f"QPushButton {{ color: {MUTED}; background: transparent;"
        f" border: 1px solid {INPUT_BORDER}; border-radius: 14px; padding: 7px 18px; }}"
        f"QPushButton:hover {{ color: {TEXT}; }}"
    )


class Signals(QObject):
    """Lets background threads send results back to the window safely."""
    weather_ready = Signal(object)
    speech_ready = Signal(str)


class AnalogClock(QWidget):
    """A small analog watch. Everything is drawn in a 400 x 400 space and scaled."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(124, 124)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(1000)

    def draw_hand(self, painter, angle, length, width, color):
        painter.save()
        painter.rotate(angle)
        painter.setPen(QPen(QColor(color), width,
                            Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(QPointF(0, 18), QPointF(0, -length))
        painter.restore()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        side = min(self.width(), self.height())
        painter.translate(self.width() / 2, self.height() / 2)
        painter.scale(side / 400, side / 400)
        px = 400 / side   # the size of one screen pixel, in drawing units

        # watch face and rim
        painter.setPen(QPen(QColor(*CLOCK_RIM), 1.5 * px))
        painter.setBrush(QColor(*CLOCK_FACE))
        painter.drawEllipse(QPointF(0, 0), 190, 190)

        # faint inner ring
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(*CLOCK_RING), 1 * px))
        painter.drawEllipse(QPointF(0, 0), 150, 150)

        # 60 ticks: bold every 5th
        for i in range(60):
            painter.save()
            painter.rotate(i * 6)
            if i % 5 == 0:
                painter.setPen(QPen(QColor(TEXT), 2 * px))
                painter.drawLine(QPointF(0, -176), QPointF(0, -154))
            else:
                painter.setPen(QPen(QColor(*CLOCK_TICK), 1 * px))
                painter.drawLine(QPointF(0, -176), QPointF(0, -168))
            painter.restore()

        # numbers only when the watch is big enough to read them
        if side >= 220:
            painter.setFont(QFont(SANS, 15))
            painter.setPen(QColor(MUTED))
            for n in range(1, 13):
                angle = math.radians(n * 30)
                x = 126 * math.sin(angle)
                y = -126 * math.cos(angle)
                painter.drawText(
                    QPointF(x - 10, y + 7), str(n)
                )

        # hands (widths are in real pixels, so they stay visible on a small watch)
        t = QDateTime.currentDateTime().time()
        hour_angle = ((t.hour() % 12) + t.minute() / 60) * 30
        minute_angle = (t.minute() + t.second() / 60) * 6
        second_angle = t.second() * 6
        self.draw_hand(painter, hour_angle, 92, 3.2 * px, TEXT)
        self.draw_hand(painter, minute_angle, 132, 2.2 * px, TEXT)
        self.draw_hand(painter, second_angle, 152, 1.1 * px, ACCENT)

        # centre cap
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(ACCENT))
        painter.drawEllipse(QPointF(0, 0), 4.5 * px, 4.5 * px)
        painter.setBrush(QColor(*CLOCK_FACE))
        painter.drawEllipse(QPointF(0, 0), 1.8 * px, 1.8 * px)


class VarisWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.background = None     # the pre-drawn background picture (see resizeEvent)
        self.setWindowTitle("V.A.R.I.S.")
        self.resize(470, 660)
        self.setMinimumSize(440, 620)
        if STAY_ON_TOP:
            self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        self.place_window()

        self.weather = None
        self.briefing_busy = False
        self.queue = []            # audio files waiting to be played, in order
        self.is_playing = False
        self.reminded_on = None    # the date a workout reminder was last given
        self.really_quit = False
        self.tray = None
        self.tray_hint_shown = False
        self.tray_available = QSystemTrayIcon.isSystemTrayAvailable()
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
        self.workout_panel = WorkoutPanel()
        self.shortcuts_panel = ShortcutsPanel()

        # ---- header ----
        header = QHBoxLayout()
        header.addWidget(make_label("V.A.R.I.S.", 12, TEXT, spacing=5, bold=True))
        header.addStretch()
        header.addWidget(make_pill(f"<span style='color:{ACCENT}'>●</span>&nbsp; Online"))

        # ---- hero card: small watch + greeting, date, time, weather, day progress ----
        hero, hero_layout = make_card()
        hero_layout.setContentsMargins(18, 16, 18, 16)

        self.greeting = make_label("", 22, TEXT, family=DISPLAY)
        self.date = make_label("", 10, MUTED)
        self.clock = make_label("", 18, TEXT, family="Segoe UI Light")
        self.weather_line = make_label("Loading weather...", 10, MUTED)
        self.progress_label = make_label("", 8, MUTED, spacing=2)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(4)
        self.progress.setStyleSheet(
            f"QProgressBar {{ background: {TRACK}; border: none; border-radius: 2px; }}"
            f"QProgressBar::chunk {{ background: {BUTTON_BG}; border-radius: 2px; }}"
        )

        text_column = QVBoxLayout()
        text_column.setSpacing(2)
        text_column.addStretch()
        text_column.addWidget(self.greeting)
        text_column.addWidget(self.date)
        text_column.addSpacing(6)
        text_column.addWidget(self.clock)
        text_column.addWidget(self.weather_line)
        text_column.addSpacing(8)
        text_column.addWidget(self.progress_label)
        text_column.addWidget(self.progress)
        text_column.addStretch()

        hero_row = QHBoxLayout()
        hero_row.setSpacing(18)
        hero_row.addWidget(self.analog, 0, Qt.AlignmentFlag.AlignVCenter)
        hero_row.addLayout(text_column, 1)
        hero_layout.addLayout(hero_row)

        # ---- tabs: Tasks | Workout | Links ----
        self.stack = QStackedWidget()
        self.stack.addWidget(self.tasks_panel)
        self.stack.addWidget(self.workout_panel)
        self.stack.addWidget(self.shortcuts_panel)
        tabs = QHBoxLayout()
        tabs.setSpacing(6)
        self.tab_buttons = []
        for index, name in enumerate(["Tasks", "Workout", "Links"]):
            button = QPushButton(name)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(partial(self.show_tab, index))
            tabs.addWidget(button)
            self.tab_buttons.append(button)
        tabs.addStretch()
        self.show_tab(0)

        # ---- brief button ----
        self.brief_button = QPushButton("Brief me")
        button_font = QFont(SANS, 10)
        button_font.setBold(True)
        self.brief_button.setFont(button_font)
        self.brief_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.brief_button.setStyleSheet(
            f"QPushButton {{ color: white; background: {BUTTON_BG}; border: none;"
            " border-radius: 12px; padding: 12px; }"
            f"QPushButton:hover {{ background: {BUTTON_HOVER}; }}"
        )
        self.brief_button.clicked.connect(self.start_greeting)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 18)
        layout.setSpacing(0)
        layout.addLayout(header)
        layout.addSpacing(12)
        layout.addWidget(hero)
        layout.addSpacing(12)
        layout.addLayout(tabs)
        layout.addSpacing(8)
        layout.addWidget(self.stack, 1)
        layout.addSpacing(12)
        layout.addWidget(self.brief_button)

        if self.tray_available:
            self.setup_tray()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_time)
        self.timer.start(1000)
        self.update_time()

        # refresh the weather every 30 minutes
        self.weather_timer = QTimer(self)
        self.weather_timer.timeout.connect(self.refresh_weather)
        self.weather_timer.start(WEATHER_REFRESH_MINUTES * 60 * 1000)

        # check once a minute whether a workout reminder is due
        self.reminder_timer = QTimer(self)
        self.reminder_timer.timeout.connect(self.check_reminders)
        self.reminder_timer.start(60 * 1000)

        # start shortly after the window appears
        QTimer.singleShot(200, self.auto_greet if GREET_ON_START else self.refresh_weather)

    # ---- window position: top-right corner of the screen, like a pop-up widget ----
    def place_window(self):
        area = QApplication.primaryScreen().availableGeometry()
        self.move(area.right() - self.width() - 24, area.top() + 24)

    # ---- tabs ----
    def show_tab(self, index, _checked=False):
        self.stack.setCurrentIndex(index)
        for position, button in enumerate(self.tab_buttons):
            button.setStyleSheet(tab_style(position == index))
        if index == 1:
            self.workout_panel.refresh()

    # ---- system tray ----
    def setup_tray(self):
        icon = make_app_icon()
        self.setWindowIcon(icon)
        self.tray = QSystemTrayIcon(icon, self)
        self.tray.setToolTip("V.A.R.I.S.")

        self.tray_menu = QMenu()
        self.tray_menu.addAction("Show V.A.R.I.S.").triggered.connect(self.show_window)
        self.tray_menu.addAction("Brief me").triggered.connect(self.start_greeting)
        self.tray_menu.addSeparator()
        self.tray_menu.addAction("Quit").triggered.connect(self.quit_app)
        self.tray.setContextMenu(self.tray_menu)
        self.tray.activated.connect(self.on_tray_clicked)
        self.tray.show()

    def on_tray_clicked(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.Trigger,
                      QSystemTrayIcon.ActivationReason.DoubleClick):
            self.show_window()

    def show_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def quit_app(self):
        self.really_quit = True
        if self.tray is not None:
            self.tray.hide()
        QApplication.quit()

    def closeEvent(self, event):
        # the X button hides the window to the tray; only "Quit" really exits
        if self.really_quit or self.tray is None:
            event.accept()
            return
        event.ignore()
        self.hide()
        if not self.tray_hint_shown:
            self.tray_hint_shown = True
            self.tray.showMessage(
                "V.A.R.I.S.",
                "Still running in the tray. Right-click the icon to quit.",
                QSystemTrayIcon.MessageIcon.Information,
                4000,
            )

    # ---- background: drawn once per window size, then just copied to the screen ----
    def resizeEvent(self, event):
        ratio = self.devicePixelRatioF()
        self.background = QPixmap(int(self.width() * ratio), int(self.height() * ratio))
        self.background.setDevicePixelRatio(ratio)
        painter = QPainter(self.background)
        paint_background(painter, self.width(), self.height())
        painter.end()
        super().resizeEvent(event)

    def paintEvent(self, event):
        if self.background is not None:
            painter = QPainter(self)
            painter.drawPixmap(0, 0, self.background)

    def update_time(self):
        now = QDateTime.currentDateTime()
        t = now.time()
        self.clock.setText(now.toString("hh:mm:ss AP"))
        self.date.setText(now.toString("dddd, d MMMM yyyy"))

        if t.hour() < 12:
            self.greeting.setText("Good morning")
        elif t.hour() < 17:
            self.greeting.setText("Good afternoon")
        else:
            self.greeting.setText("Good evening")

        seconds_today = t.hour() * 3600 + t.minute() * 60 + t.second()
        percent = int(seconds_today / 86400 * 100)
        self.progress.setValue(percent)
        self.progress_label.setText(f"DAY  {percent}%")

    # ---- weather ----
    def refresh_weather(self):
        def work():
            data = retry(get_weather, "Weather", tries=2, delay=2)
            self.signals.weather_ready.emit(data)

        threading.Thread(target=work, daemon=True).start()

    def on_weather(self, data):
        if data:
            self.weather = data
            self.weather_line.setText(
                f"{data['temp']}°C  ·  {data['condition'].capitalize()}"
                f"  ·  H {data['high']}° L {data['low']}°"
            )
            self.weather_line.setToolTip(data["city"])
        elif self.weather is None:
            self.weather_line.setText("Weather unavailable")

    # ---- the briefing: intro plays instantly, the rest is prepared in parallel ----
    def auto_greet(self):
        if in_quiet_hours(datetime.now().hour):
            print("Quiet hours: no automatic greeting")
            self.refresh_weather()
            return
        self.start_greeting()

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

                # 3) date, time, weather, workout and tasks, spoken after the intro
                plan = db.get_day_plan(date.today().weekday())
                workout_done = db.is_workout_done(db.today())
                details = build_details(weather, db.pending_tasks(), plan, workout_done)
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

    def speak(self, text):
        """Say any sentence (used for reminders)."""
        def work():
            path = retry(lambda: make_speech(text), "Voice")
            if path:
                self.signals.speech_ready.emit(path)

        threading.Thread(target=work, daemon=True).start()

    # ---- workout reminder: once per day, from 6 PM, never in quiet hours ----
    def check_reminders(self):
        now = datetime.now()
        today = now.date().isoformat()
        if self.reminded_on == today or now.hour < WORKOUT_REMINDER_HOUR:
            return
        if in_quiet_hours(now.hour):
            return

        self.reminded_on = today
        plan = db.get_day_plan(now.weekday())
        if not plan["exercises"].strip() or db.is_workout_done(today):
            return   # rest day, or already done: nothing to remind about

        text = f"Reminder: today's workout is {plan['title']}. It is not marked as done yet."
        print("Workout reminder:", text)
        if self.tray is not None:
            self.tray.showMessage(
                "Workout reminder", text, QSystemTrayIcon.MessageIcon.Information, 8000
            )
        self.speak(text)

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
# with a tray icon, hiding the window must not end the program
app.setQuitOnLastWindowClosed(not QSystemTrayIcon.isSystemTrayAvailable())
window = VarisWindow()
if START_HIDDEN and window.tray_available:
    print("Started hidden in the tray")
else:
    window.show()
    print(f"{time.strftime('%H:%M:%S')} window shown after {time.perf_counter() - START:.1f}s")
sys.exit(app.exec())