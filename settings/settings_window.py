from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QLabel,
)
from PySide6.QtGui import QFont
from PySide6.QtCore import Qt


class SettingsWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("CAR MUSIC OS - SETTINGS")
        self.resize(500, 400)

        central = QWidget()
        self.setCentralWidget(central)

        layout = QVBoxLayout(central)
        layout.setContentsMargins(35, 30, 35, 30)
        layout.setSpacing(15)

        self.setStyleSheet("""
            QMainWindow {
                background-color: #050508;
            }
            QLabel {
                color: #C58AFF;
            }
        """)

        title = QLabel("SYSTEM SETTINGS")
        title.setFont(QFont("Consolas", 22, QFont.Weight.Bold))
        layout.addWidget(title)

        subtitle = QLabel("VEHICLE CONFIGURATION")
        subtitle.setFont(QFont("Consolas", 10))
        subtitle.setStyleSheet("color: #9875B5;")
        layout.addWidget(subtitle)

        separator = QLabel("=" * 45)
        separator.setStyleSheet("color: #49305C;")
        layout.addWidget(separator)

        self.vehicle_name = QLabel("RADIO : Pioneer MVH-S100UB")
        self.vehicle_name.setFont(QFont("Consolas", 12))
        layout.addWidget(self.vehicle_name)

        self.usb_profile = QLabel("USB PROFILE: DEFAULT")
        self.usb_profile.setFont(QFont("Consolas", 10))
        self.usb_profile.setStyleSheet("color: #9875B5;")
        layout.addWidget(self.usb_profile)

        self.status = QLabel("STATUS: SELECTED")
        self.status.setFont(QFont("Consolas", 10))
        self.status.setStyleSheet("color: #9875B5;")
        layout.addWidget(self.status)

        layout.addStretch()
