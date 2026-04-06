from __future__ import annotations

import sys

from app.bootstrap import ensure_database_initialized
from app.services import AuthService, RequestService, UserService
from PySide6.QtWidgets import QDialog


def run() -> int:
    try:
        from PySide6.QtWidgets import QApplication
    except ImportError:
        print('PySide6 не установлен. Установите зависимости: pip install -r requirements.txt')
        return 1

    from app.ui.login_dialog import LoginDialog
    from app.ui.main_window import MainWindow

    ensure_database_initialized()

    app = QApplication(sys.argv)
    app.setApplicationName('Сервисный центр — учёт заявок')

    auth_service = AuthService()
    request_service = RequestService()
    user_service = UserService()

    login_dialog = LoginDialog(auth_service)
    if login_dialog.exec() != QDialog.DialogCode.Accepted or login_dialog.user is None:
        return 0

    window = MainWindow(
        current_user=login_dialog.user,
        request_service=request_service,
        user_service=user_service,
    )
    window.show()
    return app.exec()
