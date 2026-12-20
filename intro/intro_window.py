from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QLineEdit,
    QFileDialog,
    QMessageBox
)
from PySide6.QtGui import QFont

from mutagen.id3 import (
    ID3,
    TXXX,
    TIT2,
    TPE1,
    TALB,
    TCON
)
from mutagen.mp3 import MP3
import psutil
from mutagen.id3 import TXXX
import shutil
from pathlib import Path
import sys


class IntroWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("CAR MUSIC OS - INTRO")
        self.setFixedSize(600, 400)

        self.usb_drive = None
        self.intro_file = None
        
        if getattr(sys, "frozen", False):
            app_root = Path(sys.executable).resolve().parent
        else:
            app_root = Path(__file__).resolve().parents[1]

        self.audio_folder = app_root / "intro" / "audio"
        self.audio_folder.mkdir(parents=True, exist_ok=True)
        self.audio_path = self.audio_folder / "startup_intro.mp3"
        self.saved_message = "Welcome back"
        self.saved_name = ""

        self.setStyleSheet("""
            QMainWindow {
                background-color: #050508;
            }

            QLabel {
                color: #C58AFF;
            }

            QPushButton {
                background-color: #171020;
                color: #C58AFF;
                border: 1px solid #7040A0;
                padding: 10px;
            }

            QPushButton:hover {
                background-color: #302040;
            }
        """)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout(central_widget)

        title = QLabel("INTRO CUSTOMIZATION")
        title.setFont(QFont("Consolas", 18))
        title.setStyleSheet("color: #C58AFF;")

        subtitle = QLabel("WELCOME BACK - STARTUP SYSTEM")
        subtitle.setFont(QFont("Consolas", 10))

        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText("Enter your welcome message...")
        self.message_input.setText("Welcome back")
        self.message_input.setFont(QFont("Consolas", 11))
        self.message_input.setStyleSheet("""
            QLineEdit {
                background-color: #171020;
                color: #C58AFF;
                border: 1px solid #7040A0;
                padding: 8px;
            }
        """)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Enter driver name...")
        self.name_input.setText("")
        self.name_input.setFont(QFont("Consolas", 11))
        self.name_input.setStyleSheet("""
            QLineEdit {
                background-color: #171020;
                color: #C58AFF;
                border: 1px solid #7040A0;
                padding: 8px;
            }
        """)

        self.preview_label = QLabel("PREVIEW: Welcome back")
        self.preview_label.setFont(QFont("Consolas", 11))
        self.preview_label.setWordWrap(True)
        self.preview_label.setStyleSheet("""
            QLabel {
                color: #FFFFFF;
                background-color: #171020;
                border: 1px solid #7040A0;
                padding: 12px;
            }
        """)

        self.message_input.textChanged.connect(self.update_preview)
        self.name_input.textChanged.connect(self.update_preview)

        self.preview_button = QPushButton("PREVIEW INTRO")
        self.save_button = QPushButton("SAVE INTRO")
        self.audio_button = QPushButton("CHOOSE INTRO AUDIO")

        self.save_button.clicked.connect(self.save_intro_metadata)
        self.preview_button.clicked.connect(self.update_preview)
        self.audio_button.clicked.connect(self.choose_intro_audio)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(30)
        layout.addWidget(self.message_input)
        layout.addWidget(self.name_input)
        layout.addWidget(self.preview_label)
        layout.addWidget(self.preview_button)
        layout.addWidget(self.save_button)
        layout.addWidget(self.audio_button)
        layout.addStretch()

        self.load_intro_metadata()

    def update_preview(self):
        message = self.message_input.text().strip()
        name = self.name_input.text().strip()

        if not message:
            message = "Welcome back"

        if name:
            preview = f"{message}, {name}"
        else:
            preview = message

        self.preview_label.setText(
            f"CAR MUSIC OS\n"
            f"--------------------------\n"
            f"{preview.upper()}\n"
            f"SYSTEM STARTUP COMPLETE"
        )

    def load_intro_metadata(self):
        self.intro_file = None

        for partition in psutil.disk_partitions(all=False):
            if "removable" not in partition.opts.lower():
                continue

            intro_file = (
                Path(partition.mountpoint)
                / "MUSIC"
                / "SYSTEM"
                / "startup_intro.mp3"
            )

            if intro_file.is_file():
                self.usb_drive = partition.mountpoint
                self.intro_file = intro_file
                break

        if self.intro_file is None:
            print("INTRO FILE NOT FOUND ON USB")
            return

        try:
            audio = MP3(self.intro_file, ID3=ID3)
            tags = audio.tags

            if tags is None:
                print("NO METADATA FOUND")
                return

            message = tags.getall("TXXX:INTRO_MESSAGE")
            name = tags.getall("TXXX:DRIVER_NAME")

            if message:
                self.saved_message = str(message[0].text[0])
                self.message_input.setText(self.saved_message)

            if name:
                self.saved_name = str(name[0].text[0])
                self.name_input.setText(self.saved_name)

            print("INTRO METADATA LOADED:", self.intro_file)
            self.update_preview()

        except Exception as error:
            print("METADATA ERROR:", error)

    
    def save_intro_metadata(self):
        message = self.message_input.text().strip()
        name = self.name_input.text().strip()

        self.saved_message = message
        self.saved_name = name

        self.preview_label.setText(
            "CAR MUSIC OS\n"
            "--------------------------\n"
            "INTRO SETTINGS SAVED\n"
            "READY FOR USB PREPARATION"
        )

        print("INTRO SETTINGS SAVED LOCALLY")

    def restore_intro_metadata(self, file_path):
        try:
            audio = MP3(file_path, ID3=ID3)

            if audio.tags is None:
                audio.add_tags()

            tags = audio.tags

            # Standard MP3 metadata
            tags["TIT2"] = TIT2(
                encoding=3,
                text=self.saved_message
            )

            tags["TPE1"] = TPE1(
                encoding=3,
                text=self.saved_name if self.saved_name else "Driver"
            )

            tags["TALB"] = TALB(
                encoding=3,
                text="CAR MUSIC OS"
            )

            # Custom intro metadata
            tags.delall("TXXX:INTRO_MESSAGE")
            tags.delall("TXXX:DRIVER_NAME")

            tags.add(
                TXXX(
                    encoding=3,
                    desc="INTRO_MESSAGE",
                    text=[self.saved_message]
                )
            )

            tags.add(
                TXXX(
                    encoding=3,
                    desc="DRIVER_NAME",
                    text=[self.saved_name]
                )
            )

            audio.save()

            print("INTRO METADATA RESTORED:", file_path)
            return True

        except Exception as error:
            print("METADATA RESTORE ERROR:", error)
            return False

    def get_current_settings(self):
        self.saved_message = self.message_input.text().strip()
        self.saved_name = self.name_input.text().strip()

    def choose_intro_audio(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Choose Intro Audio",
            "",
            "Audio Files (*.mp3)"
        )

        if not file_path:
            return

        try:
            shutil.copy2(file_path, self.audio_path)
            print("INTRO AUDIO SAVED:", self.audio_path)

            QMessageBox.information(
                self,
                "INTRO AUDIO",
                "Intro audio successfully updated!"
            )

        except Exception as error:
            QMessageBox.critical(
                self,
                "INTRO AUDIO ERROR",
                str(error)
            )