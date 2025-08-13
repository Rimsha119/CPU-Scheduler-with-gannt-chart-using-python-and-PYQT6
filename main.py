# main.py
import sys
from PyQt6.QtWidgets import QApplication
from gui import SchedulerGUI  # Make sure this only defines the class, does NOT instantiate

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SchedulerGUI()
    window.show()
    sys.exit(app.exec())
