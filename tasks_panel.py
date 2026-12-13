from functools import partial

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox, QFrame, QHBoxLayout, QLineEdit, QPushButton, QScrollArea,
    QSizePolicy, QVBoxLayout, QWidget,
)

import db
from theme import (
    ACCENT, BORDER_STRONG, BUTTON_BG, BUTTON_HOVER, CARD_STYLE, HOVER, INPUT_BG,
    INPUT_BORDER, MUTED, SANS, TEXT, WARN, make_label,
)


def make_icon_button(text, tooltip):
    button = QPushButton(text)
    button.setToolTip(tooltip)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setFixedSize(28, 28)
    button.setStyleSheet(
        f"QPushButton {{ color: {MUTED}; background: transparent; border: none;"
        " border-radius: 8px; }"
        f"QPushButton:hover {{ background: {HOVER}; color: {TEXT}; }}"
    )
    return button


class TasksPanel(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        self.setStyleSheet(CARD_STYLE)
        self.setMinimumHeight(240)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(12)

        self.title = make_label("TASKS", 8, MUTED, spacing=2)
        layout.addWidget(self.title)

        # input row: text box + add button
        input_row = QHBoxLayout()
        input_row.setSpacing(8)
        self.input = QLineEdit()
        self.input.setPlaceholderText("Add a task and press Enter")
        self.input.setStyleSheet(
            f"QLineEdit {{ color: {TEXT}; background: {INPUT_BG};"
            f" border: 1px solid {INPUT_BORDER};"
            " border-radius: 10px; padding: 9px 12px; font-size: 13px; }"
            f"QLineEdit:focus {{ border: 1px solid {ACCENT}; }}"
        )
        self.input.returnPressed.connect(self.add_task)

        add_button = QPushButton("+")
        add_button.setCursor(Qt.CursorShape.PointingHandCursor)
        add_button.setFixedSize(38, 38)
        add_button.setStyleSheet(
            f"QPushButton {{ color: white; background: {BUTTON_BG}; border: none;"
            " border-radius: 10px; font-size: 18px; }"
            f"QPushButton:hover {{ background: {BUTTON_HOVER}; }}"
        )
        add_button.clicked.connect(self.add_task)

        input_row.addWidget(self.input)
        input_row.addWidget(add_button)
        layout.addLayout(input_row)

        # scrolling list of task rows
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            "QScrollArea > QWidget > QWidget { background: transparent; }"
            "QScrollBar:vertical { background: transparent; width: 6px; }"
            "QScrollBar::handle:vertical { background: rgba(150, 150, 150, 80);"
            " border-radius: 3px; min-height: 20px; }"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }"
        )
        container = QWidget()
        self.rows_layout = QVBoxLayout(container)
        self.rows_layout.setContentsMargins(0, 0, 0, 0)
        self.rows_layout.setSpacing(4)
        scroll.setWidget(container)
        layout.addWidget(scroll, 1)

        self.refresh()

    # ---- building the list ----
    def make_row(self, task, today):
        done = bool(task["done"])
        row = QWidget()
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(4)

        check = QCheckBox(task["title"])
        check.setChecked(done)
        font = QFont(SANS, 11)
        font.setStrikeOut(done)
        check.setFont(font)
        check.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        check.setStyleSheet(
            f"QCheckBox {{ color: {MUTED if done else TEXT}; spacing: 10px; }}"
            "QCheckBox::indicator { width: 16px; height: 16px; border-radius: 5px;"
            f" border: 1px solid {BORDER_STRONG}; background: transparent; }}"
            f"QCheckBox::indicator:checked {{ background: {ACCENT};"
            f" border: 1px solid {ACCENT}; }}"
        )
        check.toggled.connect(partial(self.on_toggle, task["id"]))
        row_layout.addWidget(check, 1)

        if not done and task["due_date"] < today:
            row_layout.addWidget(make_label("OVERDUE", 8, WARN, spacing=2))

        if not done:
            postpone = make_icon_button("→", "Postpone to tomorrow")
            postpone.clicked.connect(partial(self.on_postpone, task["id"]))
            row_layout.addWidget(postpone)

        delete = make_icon_button("✕", "Delete")
        delete.clicked.connect(partial(self.on_delete, task["id"]))
        row_layout.addWidget(delete)
        return row

    def refresh(self):
        # remove the old rows
        while self.rows_layout.count():
            item = self.rows_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        tasks = db.get_visible_tasks()
        today = db.today()
        for task in tasks:
            self.rows_layout.addWidget(self.make_row(task, today))

        if not tasks:
            self.rows_layout.addWidget(
                make_label("Nothing planned. Add your first task above.", 11, MUTED)
            )
        self.rows_layout.addStretch()

        pending = sum(1 for task in tasks if not task["done"])
        later = db.count_later()
        title = f"TASKS  ·  {pending} PENDING"
        if later:
            title += f"  ·  {later} LATER"
        self.title.setText(title)

    # ---- user actions ----
    def add_task(self):
        title = self.input.text().strip()
        if not title:
            return
        db.add_task(title)
        self.input.clear()
        self.refresh()

    def on_toggle(self, task_id, checked):
        db.set_done(task_id, checked)
        self.refresh()

    def on_postpone(self, task_id, _checked=False):
        db.postpone_task(task_id)
        self.refresh()

    def on_delete(self, task_id, _checked=False):
        db.delete_task(task_id)
        self.refresh()