import psutil
import os
import ctypes
import shutil
import hashlib
import sys

from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QListWidget,
    QMessageBox,
)
from PySide6.QtGui import QFont
from PySide6.QtCore import QTimer

from pathlib import Path
from datetime import datetime


class USBWindow(QMainWindow):
    def __init__(self, intro_window=None):
        super().__init__()

        self.intro_window = intro_window
        self.selected_usb = None

        self.setWindowTitle("CAR MUSIC OS - USB MANAGER")
        self.resize(1000, 650)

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

        title = QLabel("USB MANAGER")
        title.setFont(QFont("Consolas", 24, QFont.Weight.Bold))
        layout.addWidget(title)

        subtitle = QLabel("USB PREPARATION SYSTEM")
        subtitle.setFont(QFont("Consolas", 10))
        subtitle.setStyleSheet("color: #9875B5;")
        layout.addWidget(subtitle)

        separator = QLabel("=" * 65)
        separator.setStyleSheet("color: #49305C;")
        layout.addWidget(separator)

        status = QLabel("CONNECTED USB DEVICES")
        status.setFont(QFont("Consolas", 12, QFont.Weight.Bold))
        layout.addWidget(status)

        self.usb_list = QListWidget()
        self.usb_list.setFont(QFont("Consolas", 10))
        self.usb_list.setStyleSheet("""
            QListWidget {
                color: #C58AFF;
                background-color: #0A080E;
                border: 1px solid #49305C;
                padding: 8px;
            }

            QListWidget::item {
                padding: 10px;
                border-bottom: 1px solid #241A30;
            }

            QListWidget::item:selected {
                background-color: #49305C;
                color: white;
            }
        """)
        self.usb_list.currentRowChanged.connect(self.select_usb)

        layout.addWidget(self.usb_list)
        self.usb_details = QLabel("NO USB SELECTED")
        self.usb_details.setFont(QFont("Consolas", 10))
        self.usb_details.setStyleSheet("color: #9875B5;")
        self.usb_details.setWordWrap(True)

        layout.addWidget(self.usb_details)

        self.refresh_button = QPushButton("REFRESH USB")
        self.refresh_button.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        self.refresh_button.setStyleSheet("""
            QPushButton {
                color: #C58AFF;
                background-color: #100D16;
                border: 1px solid #49305C;
                padding: 10px;
            }
            QPushButton:pressed {
                background-color: #49305C;
            }
        """)

        self.refresh_button.clicked.connect(self.scan_usb_devices)
        layout.addWidget(self.refresh_button)

        self.prepare_button = QPushButton("PREPARE SELECTED USB")
        self.prepare_button.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        self.prepare_button.setStyleSheet("""
            QPushButton {
                color: #C58AFF;
                background-color: #100D16;
                border: 1px solid #49305C;
                padding: 10px;
            }

            QPushButton:pressed {
                background-color: #49305C;
            }

            QPushButton:disabled {
                color: #51465C;
                border: 1px solid #29202F;
            }
        """)

        self.prepare_button.setEnabled(False)
        self.prepare_button.clicked.connect(self.prepare_usb)

        layout.addWidget(self.prepare_button)

        self.reset_button = QPushButton("RESET USB STATUS")
        self.reset_button.clicked.connect(self.reset_usb_status)
        layout.addWidget(self.reset_button)

        self.detected_drives = set()
        self.scan_usb_devices()

        self.usb_timer = QTimer(self)
        self.usb_timer.timeout.connect(self.check_usb_connection)
        self.usb_timer.start(2000)

        layout.addStretch()

    
    def scan_usb_devices(self):
        self.usb_list.clear()
        self.selected_usb = None
        self.usb_details.setText("NO USB SELECTED")
        self.prepare_button.setEnabled(False)

        current_drives = set()

        for partition in psutil.disk_partitions(all=False):
            try:
                usage = psutil.disk_usage(partition.mountpoint)

                removable = "removable" in partition.opts.lower()

                if removable:
                    current_drives.add(partition.device)

                    total = usage.total / (1024 ** 3)
                    free = usage.free / (1024 ** 3)
                    used = (usage.total - usage.free) / (1024 ** 3)

                    volume_name = self.get_volume_name(partition.mountpoint)

                    device_info = (
                        f"{volume_name} | {partition.device} | "
                        f"{partition.fstype} | "
                        f"{total:.2f} GB TOTAL | "
                        f"{free:.2f} GB FREE"
                    )

                    self.usb_list.addItem(device_info)

            except (PermissionError, OSError):
                continue

        if self.usb_list.count() == 0:
            self.usb_list.addItem("NO USB DEVICE DETECTED")

        self.detected_drives = current_drives

    def select_usb(self, index):
        if index < 0:
            return

        item = self.usb_list.item(index)
        selected_text = item.text()

        if selected_text in (
            "NO USB DEVICE DETECTED",
            "USB DEVICE DISCONNECTED"
        ):
            return

        if " | " not in selected_text:
            return

        drive = selected_text.split(" | ")[1]
        usage = psutil.disk_usage(drive)

        self.selected_usb = {
            "name": selected_text.split(" | ")[0],
            "drive": drive,
            "filesystem": selected_text.split(" | ")[2],
            "total": usage.total / (1024 ** 3),
            "free": usage.free / (1024 ** 3)
        }

        usb_path = Path(self.selected_usb["drive"])

        files = [
            item for item in usb_path.rglob("*")
            if "System Volume Information" not in item.parts
        ]

        self.selected_usb["file_count"] = sum(
            1 for item in files if item.is_file()
        )

        audio_extensions = {
            ".mp3",
            ".wav",
            ".flac",
            ".m4a",
            ".aac",
            ".ogg",
            ".wma"
        }

        self.selected_usb["audio_count"] = sum(
            1 for item in files
            if item.is_file()
            and item.suffix.lower() in audio_extensions
        )

        self.selected_usb["audio_size"] = sum(
            item.stat().st_size
            for item in files
            if item.is_file()
            and item.suffix.lower() in audio_extensions
        ) / (1024 ** 2)

        self.selected_usb["ready"] = (
            self.selected_usb["filesystem"].upper() == "FAT32"
            and self.selected_usb["total"] >= 1
            and self.selected_usb["free"] > 0
        )

        self.selected_usb["folder_count"] = sum(
            1 for item in files
            if item.is_dir()
            and item.name != "System Volume Information"
            )

        filesystem = self.selected_usb["filesystem"]

        if self.selected_usb["ready"]:
            compatibility = "COMPATIBILITY: OK"
        else:
            compatibility = "COMPATIBILITY: NOT SUPPORTED"

        if self.selected_usb["ready"]:
            readiness = "USB STATUS: READY"
        else:
            readiness = "USB STATUS: NOT READY"

        self.usb_details.setText(
            f"SELECTED DEVICE: {self.selected_usb['name']}\n"
            f"DRIVE: {self.selected_usb['drive']}\n"
            f"FILESYSTEM: {filesystem}\n"
            f"TOTAL: {self.selected_usb['total']:.2f} GB\n"
            f"FREE: {self.selected_usb['free']:.2f} GB\n"
            f"FILES: {self.selected_usb['file_count']}\n"
            f"AUDIO FILES: {self.selected_usb['audio_count']}\n"
            f"AUDIO SIZE: {self.selected_usb['audio_size']:.2f} MB\n"
            f"FOLDERS: {self.selected_usb['folder_count']}\n"
            f"{compatibility}\n"
            f"{readiness}"
        )

        print("USB SELECTED:", self.selected_usb)

        self.prepare_button.setEnabled(self.selected_usb["ready"])

    def get_volume_name(self, drive):
        volume_name = ctypes.create_unicode_buffer(261)

        result = ctypes.windll.kernel32.GetVolumeInformationW(
            drive,
            volume_name,
            261,
            None,
            None,
            None,
            None,
            0
        )

        if result and volume_name.value:
            return volume_name.value

        return "USB DRIVE"

    def is_usb_connected(self):
        if not self.selected_usb:
            return False

        drive = self.selected_usb["drive"]

        return os.path.exists(drive)

    def calculate_file_hash(self, file_path):
        sha256 = hashlib.sha256()

        with open(file_path, "rb") as file:
            for chunk in iter(lambda: file.read(4096), b""):
                sha256.update(chunk)

        return sha256.hexdigest()

    def check_usb_connection(self):
        current_drives = set()

        for partition in psutil.disk_partitions(all=False):
            removable = "removable" in partition.opts.lower()

            if removable:
                current_drives.add(partition.device)

        if current_drives != self.detected_drives:
            self.scan_usb_devices()

    def reset_usb_status(self):
        if not self.selected_usb:
            return

        self.usb_details.setText("USB SELECTED\nSTATUS: READY FOR PREPARATION")
        self.prepare_button.setEnabled(self.selected_usb["ready"])

    def prepare_usb(self):
        if self.intro_window is not None and self.intro_window.intro_file is None:
            self.intro_window.load_intro_metadata()

        if self.intro_window is not None:
            self.intro_window.get_current_settings()

        if not self.selected_usb:
            return

        if not self.is_usb_connected():
            self.usb_details.setText("ERROR: USB DEVICE DISCONNECTED")
            self.prepare_button.setEnabled(False)
            self.selected_usb = None
            return

        drive = self.selected_usb["drive"]
        usage = psutil.disk_usage(drive)

        self.selected_usb["free"] = usage.free / (1024 ** 3)

        self.selected_usb["ready"] = (
            self.selected_usb["filesystem"].upper() == "FAT32"
            and self.selected_usb["total"] >= 1
            and self.selected_usb["free"] > 0
        )

        if not self.selected_usb["ready"]:
            self.usb_details.setText("ERROR: USB NO LONGER READY")
            self.prepare_button.setEnabled(False)
            return

        if not self.selected_usb["ready"]:
            self.usb_details.setText("ERROR: USB NOT READY")
            self.prepare_button.setEnabled(False)
            return

        self.usb_details.setText(
            f"USB READY FOR PREPARATION\n\n"
            f"DEVICE: {self.selected_usb['name']}\n"
            f"DRIVE: {self.selected_usb['drive']}\n"
            f"FILESYSTEM: {self.selected_usb['filesystem']}\n"
            f"FREE SPACE: {self.selected_usb['free']:.2f} GB\n\n"
            f"STATUS: PREPARATION CHECK COMPLETE"
        )

        self.prepare_button.setEnabled(False)

        print("PREPARING USB:", self.selected_usb["drive"])
        
        preparation_date = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

        if getattr(sys, "frozen", False):
            app_root = Path(sys.executable).resolve().parent
        else:
            app_root = Path(__file__).resolve().parents[1]

        history_file = app_root / "usb_manager" / "data" / "usb_history.txt"
        history_file.parent.mkdir(parents=True, exist_ok=True)

        with open(history_file, "a", encoding="utf-8") as file:
            file.write(
                f"{preparation_date} | "
                f"{self.selected_usb['name']} | "
                f"{self.selected_usb['drive']}\n"
            )

        with open(history_file, "r", encoding="utf-8") as file:
            preparation_count = sum(
                1 for line in file if line.strip()
            )

        usb_path = Path(self.selected_usb["drive"])

        music_folder = usb_path / "MUSIC"

        if music_folder.exists():
            try:
                for item in music_folder.iterdir():
                    if item.is_dir():
                        shutil.rmtree(item)
                    else:
                        item.unlink()

            except OSError as error:
                print("MUSIC CLEANUP ERROR:", error)
                QMessageBox.critical(
                    self,
                    "USB ERROR",
                    f"Impossible de vider le dossier MUSIC.\n\n{error}"
                )
                return
        else:
            music_folder.mkdir(parents=True, exist_ok=True)

        music_folder.mkdir(exist_ok=True)

        system_folder = music_folder / "SYSTEM"
        system_folder.mkdir(exist_ok=True)

        intro_source = (
            app_root
            / "intro"
            / "audio"
            / "startup_intro.mp3"
        )

        intro_destination = system_folder / "startup_intro.mp3"
        intro_copied = False

        if not intro_source.is_file():
            QMessageBox.warning(
                self,
                "INTRO AUDIO MISSING",
                "Please select an intro audio file in INTRO CUSTOMIZATION first."
            )
            return

        if intro_source.is_file():
            try:
                shutil.copy2(intro_source, intro_destination)
                intro_copied = True
                print("INTRO COPIED:", intro_destination)
            except OSError as error:
                print("INTRO COPY ERROR:", error)
        else:
            print("INTRO SOURCE NOT FOUND")

        print("SYSTEM FOLDER READY:", system_folder)

        if self.intro_window is not None and intro_destination.is_file():
            self.intro_window.restore_intro_metadata(intro_destination)

        playlist_tracks = []

        for playlist_file in (app_root / "playlists" / "data").glob("*.txt"):
            try:
                with open(playlist_file, "r", encoding="utf-8") as file:
                    tracks = [
                        line.strip()
                        for line in file
                        if line.strip()
                    ]

            except (OSError, UnicodeError) as error:
                print(f"PLAYLIST READ ERROR: {playlist_file} | {error}")
                continue

            playlist_tracks.append({
                "name": playlist_file.stem,
                "tracks": tracks
            })

        audio_extensions = {
            ".mp3",
            ".wav",
            ".wma",
            ".flac"
        }

        copied_count = 0
        skipped_count = 0
        missing_count = 0
        unsupported_count = 0
        verified_count = 0
        error_count = 0
        insufficient_space_count = 0

        playlist_count = len(playlist_tracks)

        for playlist in playlist_tracks:
            destination_folder = music_folder / playlist["name"]
            destination_folder.mkdir(parents=True, exist_ok=True)

            for track_path in playlist["tracks"]:
                source = Path(track_path)

                if not source.is_file():
                    missing_count += 1
                    skipped_count += 1
                    continue

                if source.suffix.lower() not in audio_extensions:
                    unsupported_count += 1
                    skipped_count += 1
                    continue

                destination = destination_folder / source.name

                if destination.exists() and not destination.is_file():
                    print(f"INVALID DESTINATION: {destination}")
                    skipped_count += 1
                    continue

                if destination.exists():
                    if (
                        self.calculate_file_hash(source)
                        == self.calculate_file_hash(destination)
                    ):
                        skipped_count += 1
                        verified_count += 1
                        continue

                    destination = destination_folder / f"{source.stem}_NEW{source.suffix}"

                    counter = 2

                    while destination.exists():
                        destination = destination_folder / (
                            f"{source.stem}_NEW_{counter}{source.suffix}"
                        )
                        counter += 1

                try:
                    required_space = source.stat().st_size
                    free_space = psutil.disk_usage(drive).free

                    if required_space > free_space:
                        print(f"NOT ENOUGH SPACE: {source}")
                        skipped_count += 1
                        insufficient_space_count += 1
                        continue

                    shutil.copy2(source, destination)

                    if (
                        destination.exists()
                        and self.calculate_file_hash(source)
                        == self.calculate_file_hash(destination)
                    ):
                        copied_count += 1
                        verified_count += 1
                    else:
                        skipped_count += 1
                        error_count += 1

                except (OSError, PermissionError) as error:
                    skipped_count += 1
                    print(f"COPY ERROR: {source} | {error}")

        print("COPIED TRACKS:", copied_count)
        print("SKIPPED TRACKS:", skipped_count)

        self.usb_details.setText(
            f"USB PREPARATION COMPLETE\n\n"
            f"DEVICE: {self.selected_usb['name']}\n"
            f"PREPARATION DATE: {preparation_date}\n"
            f"TOTAL PREPARATIONS: {preparation_count}\n"
            f"INTRO COPIED: {'YES' if intro_copied else 'NO'}\n"
            f"PLAYLISTS: {playlist_count}\n"
            f"COPIED TRACKS: {copied_count}\n"
            f"VERIFIED TRACKS: {verified_count}\n"
            f"SKIPPED TRACKS: {skipped_count}\n"
            f"MISSING FILES: {missing_count}\n"
            f"UNSUPPORTED FORMATS: {unsupported_count}\n"
            f"COPY ERRORS: {error_count}\n"
            f"INSUFFICIENT SPACE: {insufficient_space_count}\n"
            f"DESTINATION: {music_folder}"
        )

        self.prepare_button.setEnabled(False)

        for playlist_file in (Path(__file__).resolve().parents[1] / "playlists" / "data").glob("*.txt"):
            invalid_chars = '<>:"/\\|?*'

            playlist_name = "".join(
                "_" if char in invalid_chars else char
                for char in playlist_file.stem
            ).strip()
            if not playlist_name:
                playlist_name = "UNNAMED_PLAYLIST"
            playlist_folder = music_folder / playlist_name
            playlist_folder.mkdir(exist_ok=True)

            print("PLAYLIST FOLDER READY:", playlist_folder)

        print("MUSIC FOLDER READY:", music_folder)