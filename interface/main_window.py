import sys

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QLabel,
    QPushButton
)

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from usb_manager.usb_window import USBWindow
from intro.intro_window import IntroWindow
from settings.settings_window import SettingsWindow
from playlists.playlist_window import PlaylistWindow
from music_library.library_window import MusicLibraryWindow
from pathlib import Path

def get_app_version():
    if getattr(sys, "frozen", False):
        app_root = Path(sys.executable).parent / "_internal"
    else:
        app_root = Path(__file__).resolve().parent.parent

    version_file = app_root / "VERSION"

    if version_file.exists():
        return version_file.read_text(encoding="utf-8").strip()

    return "Unknown"

class CarMusicWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.playlist_window = None
        self.library_window = None
        self.usb_window = None
        self.intro_window = None
        self.settings_window = None

        self.setWindowTitle("CAR MUSIC OS")
        self.resize(850, 600)

        self.options = [
            "Gestion des playlists",
            "Bibliothèque musicale",
            "Personnaliser l'intro",
            "Préparation de la clé USB",
            "Paramètres",
            "Quitter"
        ]

        self.current_index = 0
        self.buttons = []

        central = QWidget()
        self.setCentralWidget(central)

        layout = QVBoxLayout(central)
        layout.setContentsMargins(70, 45, 70, 45)
        layout.setSpacing(12)

        title = QLabel("CAR MUSIC OS")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setFont(QFont("Consolas", 30, QFont.Weight.Bold))
        title.setStyleSheet("color: #C58AFF;")

        layout.addWidget(title)

        subtitle = QLabel("PERSONAL AUDIO MANAGEMENT SYSTEM")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setFont(QFont("Consolas", 10))
        subtitle.setStyleSheet("color: #79549A;")

        layout.addWidget(subtitle)
        layout.addSpacing(25)

        for option in self.options:
            button = QPushButton(">  " + option)

            button.setFont(QFont("Consolas", 13))
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.setCursor(Qt.CursorShape.ArrowCursor)

            button.setStyleSheet("""
                QPushButton {
                    color: #B98AE8;
                    background-color: transparent;
                    border: 1px solid transparent;
                    padding: 12px;
                    text-align: left;
                }

                QPushButton:disabled {
                    color: #B98AE8;
                    background-color: transparent;
                }
            """)

            button.setEnabled(False)

            layout.addWidget(button)
            self.buttons.append(button)

        layout.addStretch()

        status = QLabel(f"SYSTEM READY — CAR MUSIC OS {get_app_version()}")
        status.setFont(QFont("Consolas", 9))
        status.setStyleSheet("color: #79549A;")

        layout.addWidget(status)

        self.setStyleSheet("""
            QMainWindow {
                background-color: #050508;
            }
        """)

        self.update_selection()

    def update_selection(self):

        for index, button in enumerate(self.buttons):

            if index == self.current_index:
                button.setStyleSheet("""
                    QPushButton {
                        color: white;
                        background-color: #35145B;
                        border: 1px solid #B66BFF;
                        padding: 12px;
                        text-align: left;
                    }
                """)

            else:
                button.setStyleSheet("""
                    QPushButton {
                        color: #B98AE8;
                        background-color: transparent;
                        border: 1px solid transparent;
                        padding: 12px;
                        text-align: left;
                    }
                """)

    def keyPressEvent(self, event):

        if event.key() == Qt.Key.Key_Up:
            self.current_index = (
                self.current_index - 1
            ) % len(self.options)

            self.update_selection()

        elif event.key() == Qt.Key.Key_Down:
            self.current_index = (
                self.current_index + 1
            ) % len(self.options)

            self.update_selection()

        elif event.key() in (
            Qt.Key.Key_Return,
            Qt.Key.Key_Enter
        ):
            self.select_option()

        elif event.key() == Qt.Key.Key_Escape:
            self.close()

        else:
            super().keyPressEvent(event)

    def select_option(self):
        selected = self.options[self.current_index]

        if selected == "Quitter":
            self.close()

        elif selected == "Gestion des playlists":
            if self.playlist_window is None:
                self.playlist_window = PlaylistWindow()

            self.playlist_window.show()
            self.playlist_window.raise_()
            self.playlist_window.activateWindow()

        elif selected == "Bibliothèque musicale":
            if self.library_window is None:
                self.library_window = MusicLibraryWindow()

            self.library_window.show()
            self.library_window.raise_()
            self.library_window.activateWindow()

        elif selected == "Préparation de la clé USB":
            if self.usb_window is None:
                self.usb_window = USBWindow(self.get_intro_window())

            self.usb_window.show()
            self.usb_window.raise_()
            self.usb_window.activateWindow()

        elif selected == "Personnaliser l'intro":
            intro_window = self.get_intro_window()

            intro_window.show()
            intro_window.raise_()
            intro_window.activateWindow()

        elif selected == "Paramètres":
            if self.settings_window is None:
                self.settings_window = SettingsWindow()

            self.settings_window.show()
            self.settings_window.raise_()
            self.settings_window.activateWindow()

        else:
            print("Option sélectionnée :", selected)

    def get_intro_window(self):
        if self.intro_window is None:
            self.intro_window = IntroWindow()

        return self.intro_window


if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = CarMusicWindow()
    window.show()

    sys.exit(app.exec())