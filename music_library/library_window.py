import sys

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QFileDialog,
    QHeaderView,
    QMessageBox,
    QLineEdit,
    QDialog,
    QFormLayout,
    QDialogButtonBox,
)

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from pathlib import Path
from mutagen import File as MutagenFile


class NumericTableWidgetItem(QTableWidgetItem):
    def __lt__(self, other):
        left = self.data(Qt.ItemDataRole.UserRole)
        right = other.data(Qt.ItemDataRole.UserRole)

        if left is not None and right is not None:
            return int(left) < int(right)

        return super().__lt__(other)


class TrackEditorDialog(QDialog):

    def __init__(self, file_path, parent=None):
        super().__init__(parent)

        self.file_path = Path(file_path)

        self.setWindowTitle("EDIT TRACK")
        self.setFixedSize(450, 300)

        self.setStyleSheet("""
            QDialog {
                background-color: #09080E;
                color: #E4D8F0;
            }

            QLabel {
                color: #C58AFF;
            }

            QLineEdit {
                background-color: #100D16;
                color: white;
                border: 1px solid #49305C;
                padding: 8px;
            }

            QPushButton {
                background-color: #21152D;
                color: #C58AFF;
                border: 1px solid #7135B5;
                padding: 8px 15px;
            }

            QPushButton:hover {
                background-color: #35145B;
            }
        """)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        audio = MutagenFile(file_path, easy=True)

        if audio is None:
            QMessageBox.warning(
                self, "Error",
                "This audio format cannot be edited."
            )
            self.reject()
            return

        tags = audio.tags or {}

        self.title_input = QLineEdit(
            tags.get("title", [""])[0]
        )

        self.artist_input = QLineEdit(
            tags.get("artist", [""])[0]
        )

        self.album_input = QLineEdit(
            tags.get("album", [""])[0]
        )

        form.addRow("Title:", self.title_input)
        form.addRow("Artist:", self.artist_input)
        form.addRow("Album:", self.album_input)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )

        buttons.accepted.connect(self.save_tags)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

    def save_tags(self):
        try:
            audio = MutagenFile(self.file_path, easy=True)

            if audio is None:
                raise ValueError("Unsupported audio format")

            if audio.tags is None:
                audio.add_tags()

            audio.tags["title"] = [self.title_input.text().strip()]
            audio.tags["artist"] = [self.artist_input.text().strip()]
            audio.tags["album"] = [self.album_input.text().strip()]

            audio.save()

            # Rename file using metadata
            title = self.title_input.text().strip()
            artist = self.artist_input.text().strip()
            album = self.album_input.text().strip()

            new_name = f"{title} - {artist} - {album}"

            # Remove characters that are not allowed in filenames
            for char in '<>:"/\\|?*':
                new_name = new_name.replace(char, "")

            new_path = self.file_path.with_name(
                new_name + self.file_path.suffix
            )

            # Avoid overwriting an existing file
            counter = 1
            while new_path.exists() and new_path != self.file_path:
                new_path = self.file_path.with_name(
                    f"{new_name} ({counter}){self.file_path.suffix}"
                )
                counter += 1

            self.file_path.rename(new_path)
            self.file_path = new_path

            self.accept()

        except Exception as error:
            QMessageBox.warning(
                self,
                "Save error",
                f"Unable to save metadata:\n{error}"
            )


class MusicLibraryWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("CAR MUSIC OS - MUSIC LIBRARY")
        self.resize(1050, 650)

        if getattr(sys, "frozen", False):
            app_root = Path(sys.executable).resolve().parent
        else:
            app_root = Path(__file__).resolve().parents[1]

        self.music_folder = app_root / "Music"
        self.music_folder.mkdir(parents=True, exist_ok=True)

        central = QWidget()
        self.setCentralWidget(central)

        layout = QVBoxLayout(central)
        layout.setContentsMargins(35, 30, 35, 30)
        layout.setSpacing(15)

        # Titre
        title = QLabel("MUSIC LIBRARY")
        title.setFont(QFont("Consolas", 24, QFont.Weight.Bold))
        title.setStyleSheet("color: #C58AFF;")

        layout.addWidget(title)

        # Sous-titre avec lien
        subtitle = QLabel(
            'Manage your music collection · '
            '<a href="open_folder">Open library folder</a>'
        )

        subtitle.setFont(QFont("Consolas", 9))
        subtitle.setStyleSheet("""
            QLabel {
                color: #9875B5;
            }
            QLabel a {
                color: #B98AE8;
                text-decoration: underline;
            }
        """)

        subtitle.setOpenExternalLinks(False)
        subtitle.linkActivated.connect(self.open_library_folder)

        layout.addWidget(subtitle)

        # Barre de recherche
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("Search by title or artist...")
        self.search_bar.setStyleSheet("""
            QLineEdit {
                background-color: #100D16;
                color: #E4D8F0;
                border: 1px solid #49305C;
                padding: 10px;
                selection-background-color: #35145B;
            }
        """)

        self.search_bar.textChanged.connect(self.filter_tracks)

        layout.addWidget(self.search_bar)

        # En-tête de la liste
        header = QHBoxLayout()

        section_title = QLabel("ALL TRACKS")
        section_title.setFont(QFont("Consolas", 13, QFont.Weight.Bold))
        section_title.setStyleSheet("color: white;")

        self.track_count = QLabel("0 TRACKS")
        self.track_count.setStyleSheet("color: #9B7AB9;")

        header.addWidget(section_title)
        header.addStretch()
        header.addWidget(self.track_count)

        layout.addLayout(header)

        # Tableau musical
        self.table = QTableWidget(0, 6)
        self.table.setSortingEnabled(True)
        self.table.horizontalHeader().setSortIndicatorShown(True)
        self.table.setHorizontalHeaderLabels([
            "#", "Title", "Artist", "Album", "Duration", "Format"
        ])

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.table.setStyleSheet("""
            QTableWidget {
                background-color: #100D16;
                color: #E4D8F0;
                gridline-color: #352343;
                border: 1px solid #49305C;
                selection-background-color: #35145B;
            }

            QHeaderView::section {
                background-color: #21152D;
                color: #C58AFF;
                padding: 10px;
                border: none;
            }

            QTableCornerButton::section {
                background-color: #21152D;
                border: none;
            }

            QScrollBar:vertical {
                background-color: #100D16;
                width: 10px;
                margin: 0;
                border: none;
            }

            QScrollBar::handle:vertical {
                background-color: #49305C;
                min-height: 20px;
                border-radius: 4px;
            }

            QScrollBar::handle:vertical:hover {
                background-color: #8755B5;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0;
            }

            QScrollBar:horizontal {
                background-color: #100D16;
                height: 10px;
                border: none;
            }

            QScrollBar::handle:horizontal {
                background-color: #49305C;
                min-width: 20px;
                border-radius: 4px;
            }

            QScrollBar::add-line:horizontal,
            QScrollBar::sub-line:horizontal {
                width: 0;
            }
        """)

        self.table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        self.table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection
        )

        self.table.cellDoubleClicked.connect(
            self.edit_music
        )

        layout.addWidget(self.table)

        # Commandes
        controls = QHBoxLayout()

        self.add_button = QPushButton("ADD MUSIC")
        self.remove_button = QPushButton("REMOVE")
        self.refresh_button = QPushButton("REFRESH")
        self.edit_button = QPushButton("EDIT TRACK")

        for button in (
            self.add_button,
            self.edit_button,
            self.remove_button,
            self.refresh_button
        ):
            button.setFont(QFont("Consolas", 10))
            button.setStyleSheet("""
                QPushButton {
                    color: #C58AFF;
                    background-color: #21152D;
                    border: 1px solid #7135B5;
                    padding: 10px 20px;
                }

                QPushButton:hover {
                    background-color: #35145B;
                    color: white;
                }
            """)

            controls.addWidget(button)

        controls.addStretch()
        layout.addLayout(controls)

        self.add_button.clicked.connect(self.add_music)
        self.edit_button.clicked.connect(self.edit_music)
        self.remove_button.clicked.connect(self.remove_music)

        # Fond
        self.setStyleSheet("""
            QMainWindow {
                background-color: #09080E;
            }
        """)

        self.refresh_library()

    def open_library_folder(self, link):
        from pathlib import Path
        import os

        self.music_folder.mkdir(parents=True, exist_ok=True)

        os.startfile(str(self.music_folder))

    def add_music(self):
        from pathlib import Path
        import shutil

        self.music_folder.mkdir(parents=True, exist_ok=True)

        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select music files",
            "",
            "Audio files (*.mp3 *.wav *.flac *.m4a)"
        )

        for file in files:
            source = Path(file)
            destination = self.music_folder / source.name

            if destination.exists():
                continue

            shutil.copy2(source, destination)

        self.refresh_library()

        for file in files:
            destination = self.music_folder / Path(file).name

            if destination.exists():
                answer = QMessageBox.question(
                    self,
                    "Edit metadata",
                    f"Do you want to edit the metadata of '{destination.name}'?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.Yes
                )

                if answer == QMessageBox.StandardButton.Yes:
                    editor = TrackEditorDialog(destination, self)
                    if editor.exec() == QDialog.DialogCode.Accepted:
                        self.refresh_library()

    def refresh_library(self):
        from pathlib import Path

        unreadable_files = []

        def move_unreadable_file(file):
            quarantine_folder = self.music_folder / "Unreadable_Audio"
            quarantine_folder.mkdir(parents=True, exist_ok=True)

            destination = quarantine_folder / file.name
            counter = 1

            while destination.exists():
                destination = quarantine_folder / f"{file.stem}_{counter}{file.suffix}"
                counter += 1

            try:
                file.replace(destination)
            except OSError:
                pass

        self.music_folder.mkdir(parents=True, exist_ok=True)
        self.table.setRowCount(0)

        supported_formats = (".mp3", ".wav", ".flac", ".m4a")

        files = sorted(
            file for file in self.music_folder.iterdir()
            if file.is_file() and file.suffix.lower() in supported_formats
        )

        self.table.setSortingEnabled(False)

        for file in files:
            try:
                audio = MutagenFile(file)

                if audio is None:
                    unreadable_files.append(file.name)
                    move_unreadable_file(file)
                    continue

            except Exception:
                unreadable_files.append(file.name)
                move_unreadable_file(file)
                continue

            title = file.stem
            artist = "Unknown"
            album = "Unknown"
            duration = "--:--"

            if audio is not None:
                tags = audio.tags

                if tags:
                    title_tag = tags.get("TIT2") or tags.get("\xa9nam")
                    artist_tag = tags.get("TPE1") or tags.get("©ART")
                    album_tag = tags.get("TALB") or tags.get("\xa9alb")

                    if title_tag:
                        title = str(title_tag[0] if isinstance(title_tag, list) else title_tag)

                    if artist_tag:
                        artist = str(artist_tag[0] if isinstance(artist_tag, list) else artist_tag)

                    if album_tag:
                        album = str(
                            album_tag[0] if isinstance(album_tag, list) else album_tag
                        )

                if audio.info:
                    seconds = int(audio.info.length)
                    minutes, seconds = divmod(seconds, 60)
                    duration = f"{minutes:02}:{seconds:02}"

            row = self.table.rowCount()
            self.table.insertRow(row)

            values = [
                str(row + 1),
                title,
                artist,
                album,
                duration,
                file.suffix.upper().replace(".", "")
            ]

            for column, value in enumerate(values):
                if column == 0:
                    item = NumericTableWidgetItem(value)
                    item.setData(Qt.ItemDataRole.UserRole, row + 1)
                else:
                    item = QTableWidgetItem(value)

                if column == 1:
                    item.setData(Qt.ItemDataRole.UserRole, str(file))

                self.table.setItem(row, column, item)

        self.track_count.setText(f"{self.table.rowCount()} TRACKS")
        self.table.setSortingEnabled(True)

        if unreadable_files:
            QMessageBox.warning(
                self,
                "Unreadable audio files",
                "The following audio files could not be read:\n\n"
                + "\n".join(unreadable_files)
            )

    def edit_music(self):
        row = self.table.currentRow()

        if row < 0:
            QMessageBox.information(
                self,
                "No selection",
                "Please select a track first."
            )
            return

        item = self.table.item(row, 1)
        file_path = item.data(Qt.ItemDataRole.UserRole)

        if not file_path:
            return

        editor = TrackEditorDialog(file_path, self)

        if editor.exec() == QDialog.DialogCode.Accepted:
            self.refresh_library()

    def remove_music(self):
        row = self.table.currentRow()

        if row < 0:
            QMessageBox.information(
                self,
                "No selection",
                "Please select a track first."
            )
            return

        item = self.table.item(row, 1)
        file_path = item.data(Qt.ItemDataRole.UserRole)

        if not file_path:
            return

        answer = QMessageBox.question(
            self,
            "Remove track",
            f"Do you really want to remove '{item.text()}' from your library?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        from pathlib import Path

        try:
            Path(file_path).unlink()
            self.refresh_library()

        except OSError as error:
            QMessageBox.warning(
                self,
                "Removal error",
                f"Unable to remove this track:\n{error}"
            )

    def filter_tracks(self, search_text):
        search_text = search_text.lower().strip()

        for row in range(self.table.rowCount()):
            title = self.table.item(row, 1).text().lower()
            artist = self.table.item(row, 2).text().lower()
            album = self.table.item(row, 3).text().lower()

            matches = (
                search_text in title or
                search_text in artist or
                search_text in album
            )

            self.table.setRowHidden(row, not matches)


if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = MusicLibraryWindow()
    window.show()

    sys.exit(app.exec())