from __future__ import annotations

from PySide6.QtCore import QDate, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.services import RequestService, UserService


class CreateRequestPage(QWidget):
    request_created = Signal(int)

    def __init__(self, request_service: RequestService, user_service: UserService, parent=None) -> None:
        super().__init__(parent)
        self.request_service = request_service
        self.user_service = user_service

        title = QLabel('Создание новой заявки')
        title.setStyleSheet('font-size: 18px; font-weight: 600;')

        form_box = QGroupBox('Данные заявки')
        form = QFormLayout(form_box)

        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.setDisplayFormat('yyyy-MM-dd')

        self.equipment_type_edit = QLineEdit()
        self.equipment_type_edit.setPlaceholderText('Например: Кондиционер')
        self.model_edit = QLineEdit()
        self.model_edit.setPlaceholderText('Модель устройства')
        self.problem_edit = QTextEdit()
        self.problem_edit.setPlaceholderText('Опишите неисправность')
        self.problem_edit.setMinimumHeight(100)

        self.use_new_client_checkbox = QCheckBox('Создать нового заказчика')
        self.use_new_client_checkbox.toggled.connect(self._toggle_client_mode)

        self.client_combo = QComboBox()
        self.client_combo.currentIndexChanged.connect(self._fill_client_preview)

        self.client_fio_edit = QLineEdit()
        self.client_fio_edit.setPlaceholderText('ФИО заказчика')
        self.client_phone_edit = QLineEdit()
        self.client_phone_edit.setPlaceholderText('Номер телефона')

        self.client_preview = QLabel('')
        self.client_preview.setWordWrap(True)
        self.client_preview.setStyleSheet('color: #555;')

        form.addRow('Дата добавления:', self.date_edit)
        form.addRow('Тип оборудования:', self.equipment_type_edit)
        form.addRow('Модель устройства:', self.model_edit)
        form.addRow('Описание проблемы:', self.problem_edit)
        form.addRow(self.use_new_client_checkbox)
        form.addRow('Существующий заказчик:', self.client_combo)
        form.addRow('Информация по заказчику:', self.client_preview)
        form.addRow('ФИО нового заказчика:', self.client_fio_edit)
        form.addRow('Телефон нового заказчика:', self.client_phone_edit)

        create_button = QPushButton('Создать заявку')
        create_button.clicked.connect(self._create_request)
        reset_button = QPushButton('Очистить форму')
        reset_button.clicked.connect(self._reset_form)

        actions = QHBoxLayout()
        actions.addStretch(1)
        actions.addWidget(reset_button)
        actions.addWidget(create_button)

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addWidget(form_box)
        layout.addLayout(actions)
        layout.addStretch(1)

        self._load_clients()
        self._toggle_client_mode(False)

    def reload_clients(self) -> None:
        self._load_clients()

    def _load_clients(self) -> None:
        clients = self.user_service.list_clients()
        current_id = self.client_combo.currentData()
        self.client_combo.blockSignals(True)
        self.client_combo.clear()
        for client in clients:
            text = f"{client['fio']} ({client['phone']})"
            self.client_combo.addItem(text, client['user_id'])
        self.client_combo.blockSignals(False)

        if current_id is not None:
            for index in range(self.client_combo.count()):
                if self.client_combo.itemData(index) == current_id:
                    self.client_combo.setCurrentIndex(index)
                    break
        self._fill_client_preview()

    def _fill_client_preview(self) -> None:
        if self.client_combo.currentIndex() < 0:
            self.client_preview.setText('')
            return
        self.client_preview.setText(self.client_combo.currentText())

    def _toggle_client_mode(self, checked: bool) -> None:
        self.client_combo.setEnabled(not checked)
        self.client_fio_edit.setEnabled(checked)
        self.client_phone_edit.setEnabled(checked)

    def _create_request(self) -> None:
        equipment_type = self.equipment_type_edit.text().strip()
        equipment_model = self.model_edit.text().strip()
        problem_description = self.problem_edit.toPlainText().strip()

        if not equipment_type or not equipment_model or not problem_description:
            QMessageBox.warning(self, 'Недостаточно данных', 'Заполните тип оборудования, модель и описание проблемы.')
            return

        try:
            if self.use_new_client_checkbox.isChecked():
                client_id = self.user_service.create_customer(
                    self.client_fio_edit.text(),
                    self.client_phone_edit.text(),
                )
                self._load_clients()
            else:
                client_id = self.client_combo.currentData()
                if client_id is None:
                    raise ValueError('Не выбран заказчик')

            request_id = self.request_service.add_request(
                start_date=self.date_edit.date().toString('yyyy-MM-dd'),
                equipment_type=equipment_type,
                equipment_model=equipment_model,
                problem_description=problem_description,
                client_id=int(client_id),
            )
        except ValueError as exc:
            QMessageBox.warning(self, 'Ошибка', str(exc))
            return

        QMessageBox.information(self, 'Готово', f'Заявка №{request_id} успешно создана.')
        self._reset_form()
        self.request_created.emit(request_id)

    def _reset_form(self) -> None:
        self.date_edit.setDate(QDate.currentDate())
        self.equipment_type_edit.clear()
        self.model_edit.clear()
        self.problem_edit.clear()
        self.use_new_client_checkbox.setChecked(False)
        self.client_fio_edit.clear()
        self.client_phone_edit.clear()
        if self.client_combo.count() > 0:
            self.client_combo.setCurrentIndex(0)
        self._fill_client_preview()
