import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from interface.main_window import CarMusicWindow

from PySide6.QtWidgets import QApplication


app = QApplication(sys.argv)

window = CarMusicWindow()
window.show()

sys.exit(app.exec())