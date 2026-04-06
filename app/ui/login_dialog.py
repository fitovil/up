from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from app.services import AuthService
from app.ui.helpers import display_role


class LoginDialog(QDialog):
    def __init__(self, auth_service: AuthService, parent=None) -> None:
        super().__init__(parent)
        self.auth_service = auth_service
        self.user: dict | None = None

        self.setWindowTitle('Вход в систему')
        self.setModal(True)
        self.resize(420, 220)

        title = QLabel('Учёт заявок на ремонт климатического оборудования')
        title.setWordWrap(True)
        title.setStyleSheet('font-size: 16px; font-weight: 600;')

        hint = QLabel('Введите логин и пароль сотрудника или заказчика.')
        hint.setWordWrap(True)
        hint.setStyleSheet('color: #555;')

        self.login_edit = QLineEdit()
        self.login_edit.setPlaceholderText('Логин')
        self.password_edit = QLineEdit()
        self.password_edit.setPlaceholderText('Пароль')
        self.password_edit.setEchoMode(QLineEdit.Password)
        self.password_edit.returnPressed.connect(self._on_submit)

        form = QFormLayout()
        form.addRow('Логин:', self.login_edit)
        form.addRow('Пароль:', self.password_edit)

        self.error_label = QLabel('')
        self.error_label.setStyleSheet('color: #B00020;')
        self.error_label.setVisible(False)

        login_button = QPushButton('Войти')
        login_button.clicked.connect(self._on_submit)
        cancel_button = QPushButton('Отмена')
        cancel_button.clicked.connect(self.reject)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(cancel_button)
        buttons.addWidget(login_button)

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addWidget(hint)
        layout.addSpacing(8)
        layout.addLayout(form)
        layout.addWidget(self.error_label)
        layout.addStretch(1)
        layout.addLayout(buttons)

    def _on_submit(self) -> None:
        login = self.login_edit.text().strip()
        password = self.password_edit.text()
        if not login or not password:
            self._show_error('Введите логин и пароль.')
            return

        user = self.auth_service.authenticate(login, password)
        if user is None:
            self._show_error('Неверный логин или пароль.')
            return

        self.user = user
        self.error_label.setVisible(False)
        QMessageBox.information(
            self,
            'Успешный вход',
            f'Вы вошли как: {user["fio"]}\nРоль: {display_role(user["type"])}',
            QMessageBox.Ok,
        )
        self.accept()

    def _show_error(self, message: str) -> None:
        self.error_label.setText(message)
        self.error_label.setVisible(True)
        self.login_edit.setFocus(Qt.OtherFocusReason)
