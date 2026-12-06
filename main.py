import sys
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import QTimer, Qt, QDateTime


class VarisWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("V.A.R.I.S.")
        self.resize(900, 560)
        self.setStyleSheet("background-color: #0b0f1a;")

        self.title = QLabel("V.A.R.I.S.")
        self.title.setStyleSheet(
            "color: #00e5ff; font-size: 28px; font-weight: bold; letter-spacing: 6px;"
        )

        self.clock = QLabel()
        self.clock.setAlignment(Qt.AlignCenter)
        self.clock.setStyleSheet("color: white; font-size: 72px;")

        self.date = QLabel()
        self.date.setAlignment(Qt.AlignCenter)
        self.date.setStyleSheet("color: #8899aa; font-size: 20px;")

        layout = QVBoxLayout(self)
        layout.addWidget(self.title)
        layout.addStretch()
        layout.addWidget(self.clock)
        layout.addWidget(self.date)
        layout.addStretch()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_time)
        self.timer.start(1000)
        self.update_time()

    def update_time(self):
        now = QDateTime.currentDateTime()
        self.clock.setText(now.toString("hh:mm:ss"))
        self.date.setText(now.toString("dddd, d MMMM yyyy"))


app = QApplication(sys.argv)
window = VarisWindow()
window.show()
sys.exit(app.exec())