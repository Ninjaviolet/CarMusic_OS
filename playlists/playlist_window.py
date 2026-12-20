import sys
from mutagen import File as MutagenFile

from pathlib import Path

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QListWidget,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QInputDialog,
    QMessageBox
)

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont


class PlaylistWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("CAR MUSIC OS - PLAYLIST MANAGER")
        self.resize(1100, 700)

        if getattr(sys, "frozen", False):
            app_root = Path(sys.executable).resolve().parent
        else:
            app_root = Path(__file__).resolve().parents[1]

        self.base_folder = app_root / "playlists"
        self.playlist_folder = self.base_folder / "data"
        self.playlist_folder.mkdir(parents=True, exist_ok=True)

        self.music_folder = app_root / "Music"

        self.setStyleSheet("""
            QMainWindow {
                background-color: #09080E;
            }

            QLabel {
                color: #C58AFF;
            }

            QPushButton {
                color: #C58AFF;
                background-color: #21152D;
                border: 1px solid #7135B5;
                padding: 9px 15px;
            }

            QPushButton:hover {
                background-color: #35145B;
                color: white;
            }

            QListWidget, QTableWidget {
                background-color: #100D16;
                color: #E4D8F0;
                border: 1px solid #49305C;
                selection-background-color: #35145B;
            }

            QHeaderView::section {
                background-color: #21152D;
                color: #C58AFF;
                padding: 9px;
                border: none;
            }
        """)

        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(30, 25, 30, 25)
        main_layout.setSpacing(18)

        # Title
        title = QLabel("PLAYLIST MANAGER")
        title.setFont(QFont("Consolas", 24, QFont.Weight.Bold))
        main_layout.addWidget(title)

        subtitle = QLabel("Manage your playlists and music collections")
        subtitle.setStyleSheet("color: #9875B5;")
        main_layout.addWidget(subtitle)

        # Main content
        content = QHBoxLayout()
        content.setSpacing(20)

        # Playlist list
        left_layout = QVBoxLayout()

        left_title = QLabel("PLAYLISTS")
        left_title.setFont(QFont("Consolas", 13, QFont.Weight.Bold))

        left_layout.addWidget(left_title)

        self.playlist_list = QListWidget()
        left_layout.addWidget(self.playlist_list)

        content.addLayout(left_layout, 1)

        # Track list
        right_layout = QVBoxLayout()

        right_title = QLabel("PLAYLIST CONTENT")

        self.playlist_info = QLabel("0 TRACKS  ·  00:00")
        self.playlist_info.setStyleSheet(
            "color: #9875B5; font-size: 11px;"
        )

        right_layout.addWidget(self.playlist_info)
        right_title.setFont(QFont("Consolas", 13, QFont.Weight.Bold))
        right_layout.addWidget(right_title)

        self.track_table = QTableWidget(0, 3)
        self.track_table.setHorizontalHeaderLabels([
            "Title", "Artist", "Album"
        ])

        self.track_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.track_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        right_layout.addWidget(self.track_table)

        self.track_info = QLabel("Select a track to view its information")

        self.track_info.setStyleSheet("""
            color: #9875B5;
            background-color: #100D16;
            border: 1px solid #49305C;
            padding: 12px;
        """)

        self.track_info.setWordWrap(True)

        right_layout.addWidget(self.track_info)

        content.addLayout(right_layout, 2)

        main_layout.addLayout(content)

        # Commands
        commands = QHBoxLayout()

        self.create_button = QPushButton("CREATE PLAYLIST")
        self.rename_button = QPushButton("RENAME")
        self.delete_button = QPushButton("DELETE")
        self.add_button = QPushButton("ADD TRACKS")
        self.remove_button = QPushButton("REMOVE TRACK")

        for button in (
            self.create_button,
            self.rename_button,
            self.delete_button,
            self.add_button,
            self.remove_button
        ):
            commands.addWidget(button)

        main_layout.addLayout(commands)

        # Connections
        self.create_button.clicked.connect(self.create_playlist)
        self.rename_button.clicked.connect(self.rename_playlist)
        self.delete_button.clicked.connect(self.delete_playlist)
        self.add_button.clicked.connect(self.add_tracks)
        self.remove_button.clicked.connect(self.remove_track)
        self.track_table.itemSelectionChanged.connect(self.show_track_info)
        self.playlist_list.currentTextChanged.connect(self.load_playlist)

        self.load_playlists()

    def load_playlists(self):
        self.playlist_list.clear()

        self.playlist_folder.mkdir(parents=True, exist_ok=True)

        for file in sorted(self.playlist_folder.glob("*.txt")):
            self.playlist_list.addItem(file.stem)

    def load_playlist(self, name):
        self.track_table.setRowCount(0)

        if not name:
            return

        file = self.playlist_folder / f"{name}.txt"

        if not file.exists():
            return


        tracks = file.read_text(encoding="utf-8").splitlines()

        total_duration = 0
        track_count = 0

        for track_path in tracks:
            track = Path(track_path)

            if not track.exists():
                continue

            audio = MutagenFile(track, easy=True)

            if audio is not None and audio.info:
                total_duration += audio.info.length

            track_count += 1

            title = track.stem
            artist = "Unknown"
            album = "Unknown"

            if audio is not None and audio.tags:
                title = audio.tags.get("title", [title])[0]
                artist = audio.tags.get("artist", ["Unknown"])[0]
                album = audio.tags.get("album", ["Unknown"])[0]

            row = self.track_table.rowCount()
            self.track_table.insertRow(row)

            values = [
                str(title),
                str(artist),
                str(album)
            ]

            for column, value in enumerate(values):
                self.track_table.setItem(
                    row, column, QTableWidgetItem(value)
                )

                if column == 0:
                    self.track_table.item(row, column).setData(
                        Qt.ItemDataRole.UserRole,
                        str(track)
                    )

        minutes = int(total_duration // 60)
        seconds = int(total_duration % 60)

        self.playlist_info.setText(
            f"{track_count} TRACKS  ·  {minutes:02d}:{seconds:02d}"
        )


    def create_playlist(self):
        name, ok = QInputDialog.getText(
            self, "Create Playlist", "Playlist name:"
        )

        if not ok or not name.strip():
            return

        name = name.strip()

        if (self.playlist_folder / f"{name}.txt").exists():
            QMessageBox.warning(
                self, "Error", "This playlist already exists."
            )
            return

        (self.playlist_folder / f"{name}.txt").write_text(
            "", encoding="utf-8"
        )

        self.load_playlists()
        self.playlist_list.setCurrentRow(
            self.playlist_list.count() - 1
        )

    def rename_playlist(self):
        current = self.playlist_list.currentItem()

        if current is None:
            return

        old_name = current.text()

        new_name, ok = QInputDialog.getText(
            self, "Rename Playlist", "New name:", text=old_name
        )

        if not ok or not new_name.strip():
            return

        new_name = new_name.strip()

        destination = self.playlist_folder / f"{new_name}.txt"

        if destination.exists():
            QMessageBox.warning(
                self, "Error", "This playlist name already exists."
            )
            return

        source = self.playlist_folder / f"{old_name}.txt"
        source.rename(destination)

        self.load_playlists()

    def delete_playlist(self):
        current = self.playlist_list.currentItem()

        if current is None:
            return

        name = current.text()

        answer = QMessageBox.question(
            self,
            "Delete Playlist",
            f"Delete playlist '{name}'?",
            QMessageBox.StandardButton.Yes |
            QMessageBox.StandardButton.No
        )

        if answer == QMessageBox.StandardButton.Yes:
            file = self.playlist_folder / f"{name}.txt"

            if file.exists():
                file.unlink()

            self.load_playlists()
            self.track_table.setRowCount(0)

    def add_tracks(self):
        current = self.playlist_list.currentItem()

        if current is None:
            QMessageBox.information(
                self, "No Playlist", "Select a playlist first."
            )
            return

        name = current.text()
        file = self.playlist_folder / f"{name}.txt"

        from PySide6.QtWidgets import QFileDialog

        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select tracks",
            str(self.music_folder),
            "Audio files (*.mp3 *.wav *.flac *.m4a)"
        )

        if not files:
            return

        existing = set(
            file.read_text(encoding="utf-8").splitlines()
        )

        for track in files:
            if track not in existing:
                with file.open("a", encoding="utf-8") as output:
                    output.write(track + "\n")

        self.load_playlist(name)

    def remove_track(self):
        current = self.playlist_list.currentItem()
        row = self.track_table.currentRow()

        if current is None or row < 0:
            return

        name = current.text()
        file = self.playlist_folder / f"{name}.txt"

        tracks = file.read_text(encoding="utf-8").splitlines()

        tracks.pop(row)

        file.write_text(
            "\n".join(tracks),
            encoding="utf-8"
        )

        self.load_playlist(name)

    def show_track_info(self):
        row = self.track_table.currentRow()

        if row < 0:
            self.track_info.setText("Select a track to view its information")
            return

        item = self.track_table.item(row, 0)

        if item is None:
            return

        track_path = item.data(Qt.ItemDataRole.UserRole)

        if not track_path:
            return

        track = Path(track_path)

        if not track.exists():
            self.track_info.setText("File not found")
            return

        audio = MutagenFile(track)

        duration = "--:--"

        if audio is not None and audio.info:
            total_seconds = int(audio.info.length)
            duration = f"{total_seconds // 60:02d}:{total_seconds % 60:02d}"

        format_name = track.suffix.lstrip(".").upper() or "UNKNOWN"

        self.track_info.setText(
            f"DURATION: {duration}\n"
            f"FORMAT: {format_name}\n"
            f"LOCATION: {track}"
        )


if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = PlaylistWindow()
    window.show()

    sys.exit(app.exec())