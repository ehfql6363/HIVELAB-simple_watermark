# -*- coding: utf-8 -*-
from __future__ import annotations

from controller import AppController
from ui.main_window import MainWindow
from PySide6.QtWidgets import QApplication
from security.license_gate import ensure_activated
import sys


APP_VERSION = "2.7.1"

def _license_gate_or_exit() -> bool:
    from security.license_gate import ensure_activated
    return bool(ensure_activated(current_version=APP_VERSION.lstrip("v")))

def main():

    license = QApplication(sys.argv)

    if not ensure_activated(license, current_version=APP_VERSION):
        return 0

    controller = AppController()
    app = MainWindow(controller=controller)
    app.mainloop()

if __name__ == "__main__":
    main()
