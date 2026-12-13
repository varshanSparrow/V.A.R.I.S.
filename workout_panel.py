from datetime import date, timedelta
from functools import partial

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QPushButton,
    QVBoxLayout,
)

import db
from theme import (
    ACCENT, BUTTON_BG, BUTTON_HOVER, CARD_STYLE, DISPLAY, INPUT_BG, INPUT_BORDER,
    MUTED, PAGE, SECONDARY_BUTTON, TEXT, make_label,
)

LETTERS = ["M", "T", "W", "T", "F", "S", "S"]
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

PRIMARY_BUTTON = (
    f"QPushButton {{ color: white; background: {BUTTON_BG}; border: none;"
    " border-radius: 10px; padding: 10px; font-weight: bold; }"
    f"QPushButton:hover {{ background: {BUTTON_HOVER}; }}"
)


def day_style(is_rest, is_done, is_selected, is_today):
    """Style of one day circle in the week strip."""
    if is_done:
        color, background = "white", BUTTON_BG
    elif is_rest:
        color, background = MUTED, "transparent"
    else:
        color, background = TEXT, INPUT_BG
    border = f"2px solid {ACCENT}" if is_selected else f"1px solid {INPUT_BORDER}"
    weight = "bold" if is_today else "normal"
    return (
        f"QPushButton {{ color: {color}; background: {background}; border: {border};"
        f" border-radius: 18px; font-weight: {weight}; }}"
    )


class EditDialog(QDialog):
    """A small pop-up window to edit the title and exercises of one day."""

    def __init__(self, day_name, title, exercises, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Edit {day_name}")
        self.setMinimumWidth(400)
        self.setStyleSheet(
            f"QDialog {{ background: {PAGE}; }}"
            f"QLabel {{ color: {MUTED}; font-size: 12px; }}"
            f"QLineEdit, QPlainTextEdit {{ color: {TEXT}; background: {INPUT_BG};"
            f" border: 1px solid {INPUT_BORDER}; border-radius: 10px;"
            " padding: 8px 10px; font-size: 13px; }"
            f"QLineEdit:focus, QPlainTextEdit:focus {{ border: 1px solid {ACCENT}; }}"
        )

        self.title_input = QLineEdit(title)
        self.exercises_input = QPlainTextEdit(exercises)
        self.exercises_input.setPlaceholderText(
            "One exercise per line. Leave empty for a rest day."
        )

        cancel = QPushButton("Cancel")
        cancel.setStyleSheet(SECONDARY_BUTTON)
        cancel.clicked.connect(self.reject)
        save = QPushButton("Save")
        save.setStyleSheet(PRIMARY_BUTTON)
        save.clicked.connect(self.accept)

        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(cancel)
        buttons.addWidget(save)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(8)
        layout.addWidget(QLabel("Title"))
        layout.addWidget(self.title_input)
        layout.addWidget(QLabel("Exercises"))
        layout.addWidget(self.exercises_input, 1)
        layout.addLayout(buttons)

    def values(self):
        title = self.title_input.text().strip() or "Workout"
        return title, self.exercises_input.toPlainText().strip()


class WorkoutPanel(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        self.setStyleSheet(CARD_STYLE)
        self.setMinimumHeight(240)
        self.selected = date.today().weekday()   # 0 = Monday

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(10)

        # top row: title and edit button
        top = QHBoxLayout()
        self.title = make_label("WORKOUT", 8, MUTED, spacing=2)
        edit_button = QPushButton("Edit")
        edit_button.setCursor(Qt.CursorShape.PointingHandCursor)
        edit_button.setStyleSheet(SECONDARY_BUTTON)
        edit_button.clicked.connect(self.edit_plan)
        top.addWidget(self.title)
        top.addStretch()
        top.addWidget(edit_button)
        layout.addLayout(top)

        # week strip: one circle per day
        strip = QHBoxLayout()
        strip.setSpacing(6)
        self.day_buttons = []
        for index, letter in enumerate(LETTERS):
            button = QPushButton(letter)
            button.setFixedSize(36, 36)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(partial(self.select_day, index))
            strip.addWidget(button)
            self.day_buttons.append(button)
        strip.addStretch()
        layout.addLayout(strip)

        # the selected day
        self.plan_title = make_label("", 20, TEXT, family=DISPLAY)
        self.plan_sub = make_label("", 10, MUTED)
        layout.addWidget(self.plan_title)
        layout.addWidget(self.plan_sub)

        self.exercises = QPlainTextEdit()
        self.exercises.setReadOnly(True)
        self.exercises.setFrameShape(QFrame.Shape.NoFrame)
        self.exercises.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        self.exercises.setStyleSheet(
            f"QPlainTextEdit {{ background: transparent; border: none; color: {TEXT};"
            " font-size: 13px; }"
        )
        layout.addWidget(self.exercises, 1)

        self.done_button = QPushButton()
        self.done_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.done_button.clicked.connect(self.toggle_done)
        layout.addWidget(self.done_button)

        self.refresh()

    # ---- helpers ----
    def week_dates(self):
        today = date.today()
        monday = today - timedelta(days=today.weekday())
        return [monday + timedelta(days=i) for i in range(7)]

    def refresh(self):
        today = date.today()
        week = self.week_dates()
        done_days = db.logged_days(week[0].isoformat(), week[6].isoformat())
        routine = db.get_routine()

        planned = 0
        finished = 0
        for index, button in enumerate(self.day_buttons):
            is_rest = not routine[index]["exercises"].strip()
            is_done = week[index].isoformat() in done_days
            if not is_rest:
                planned += 1
                if is_done:
                    finished += 1
            button.setStyleSheet(
                day_style(is_rest, is_done, index == self.selected, week[index] == today)
            )
        self.title.setText(f"WORKOUT  ·  {finished} OF {planned} DONE THIS WEEK")

        # details of the selected day
        plan = routine[self.selected]
        selected_date = week[self.selected]
        is_rest = not plan["exercises"].strip()
        lines = [line.strip() for line in plan["exercises"].splitlines() if line.strip()]

        self.plan_title.setText("Rest day" if is_rest else plan["title"])
        suffix = "  ·  Today" if selected_date == today else ""
        self.plan_sub.setText(f"{DAY_NAMES[self.selected]}{suffix}")
        self.exercises.setPlainText(
            "Recovery day. Nothing planned." if is_rest else "\n".join("•  " + line for line in lines)
        )

        # the done button
        if is_rest:
            self.done_button.setEnabled(False)
            self.done_button.setText("Rest day")
            self.done_button.setStyleSheet(SECONDARY_BUTTON)
        elif selected_date > today:
            self.done_button.setEnabled(False)
            self.done_button.setText("Not yet")
            self.done_button.setStyleSheet(SECONDARY_BUTTON)
        elif selected_date.isoformat() in done_days:
            self.done_button.setEnabled(True)
            self.done_button.setText("Done ✓   (click to undo)")
            self.done_button.setStyleSheet(SECONDARY_BUTTON)
        else:
            self.done_button.setEnabled(True)
            self.done_button.setText("Mark as done")
            self.done_button.setStyleSheet(PRIMARY_BUTTON)

    # ---- user actions ----
    def select_day(self, index, _checked=False):
        self.selected = index
        self.refresh()

    def toggle_done(self):
        day = self.week_dates()[self.selected].isoformat()
        plan = db.get_day_plan(self.selected)
        db.set_workout_done(day, plan["title"], not db.is_workout_done(day))
        self.refresh()

    def edit_plan(self):
        plan = db.get_day_plan(self.selected)
        dialog = EditDialog(DAY_NAMES[self.selected], plan["title"], plan["exercises"], self)
        if dialog.exec():
            title, exercises = dialog.values()
            db.save_day_plan(self.selected, title, exercises)
            self.refresh()