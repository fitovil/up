from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.config import ALLOWED_STATUSES
from app.qr_utils import QUALITY_FORM_URL, build_qr_png_bytes
from app.services import RequestService, UserService
from app.ui.helpers import (
    can_change_status,
    can_comment,
    can_edit_parts,
    can_edit_problem_description,
    can_manage_assignment,
)


class RequestDialog(QDialog):
    request_updated = Signal()

    def __init__(
        self,
        request_id: int,
        request_service: RequestService,
        user_service: UserService,
        current_user: dict,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.request_id = request_id
        self.request_service = request_service
        self.user_service = user_service
        self.current_user = current_user
        self.request_data: dict | None = None

        self.setWindowTitle(f'Карточка заявки №{request_id}')
        self.resize(980, 760)

        title = QLabel(f'Карточка заявки №{request_id}')
        title.setStyleSheet('font-size: 18px; font-weight: 600;')

        self.summary_label = QLabel('')
        self.summary_label.setWordWrap(True)
        self.summary_label.setStyleSheet('color: #444;')

        header_box = QGroupBox('Основная информация')
        header_form = QFormLayout(header_box)
        self.date_label = QLabel('')
        self.client_label = QLabel('')
        self.phone_label = QLabel('')
        self.equipment_type_label = QLabel('')
        self.model_label = QLabel('')
        header_form.addRow('Дата добавления:', self.date_label)
        header_form.addRow('Заказчик:', self.client_label)
        header_form.addRow('Телефон:', self.phone_label)
        header_form.addRow('Тип оборудования:', self.equipment_type_label)
        header_form.addRow('Модель:', self.model_label)

        edit_box = QGroupBox('Редактирование заявки')
        edit_form = QFormLayout(edit_box)
        self.status_combo = QComboBox()
        for status in sorted(ALLOWED_STATUSES):
            self.status_combo.addItem(status, status)

        self.master_combo = QComboBox()
        self.problem_edit = QTextEdit()
        self.problem_edit.setMinimumHeight(90)
        self.repair_parts_edit = QTextEdit()
        self.repair_parts_edit.setMinimumHeight(90)

        edit_form.addRow('Статус:', self.status_combo)
        edit_form.addRow('Ответственный специалист:', self.master_combo)
        edit_form.addRow('Описание проблемы:', self.problem_edit)
        edit_form.addRow('Комплектующие / заметки:', self.repair_parts_edit)

        save_button = QPushButton('Сохранить изменения')
        save_button.clicked.connect(self._save_changes)
        close_button = QPushButton('Закрыть')
        close_button.clicked.connect(self.accept)

        button_row = QHBoxLayout()
        button_row.addStretch(1)
        button_row.addWidget(save_button)
        button_row.addWidget(close_button)

        comments_box = QGroupBox('Комментарии')
        comments_layout = QVBoxLayout(comments_box)
        self.comments_table = QTableWidget(0, 4)
        self.comments_table.setHorizontalHeaderLabels(['Дата', 'Автор', 'Роль', 'Комментарий'])
        self.comments_table.horizontalHeader().setStretchLastSection(True)
        self.comments_table.verticalHeader().setVisible(False)
        self.comments_table.setEditTriggers(QTableWidget.NoEditTriggers)

        self.comment_input = QTextEdit()
        self.comment_input.setPlaceholderText('Добавьте комментарий к заявке')
        self.comment_input.setMinimumHeight(80)

        comment_buttons = QHBoxLayout()
        add_comment_button = QPushButton('Добавить комментарий')
        add_comment_button.clicked.connect(self._add_comment)
        comment_buttons.addStretch(1)
        comment_buttons.addWidget(add_comment_button)

        comments_layout.addWidget(self.comments_table)
        comments_layout.addWidget(self.comment_input)
        comments_layout.addLayout(comment_buttons)

        self.qr_box = QGroupBox('Оценка качества обслуживания')
        qr_layout = QVBoxLayout(self.qr_box)
        self.qr_label = QLabel()
        self.qr_label.setAlignment(Qt.AlignCenter)
        self.qr_text = QLabel(
            'После завершения ремонта можно показать клиенту QR-код или отправить ссылку:<br>'
            f'<a href="{QUALITY_FORM_URL}">{QUALITY_FORM_URL}</a>'
        )
        self.qr_text.setWordWrap(True)
        self.qr_text.setOpenExternalLinks(True)
        self.qr_text.setTextFormat(Qt.RichText)
        qr_layout.addWidget(self.qr_label)
        qr_layout.addWidget(self.qr_text)

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addWidget(self.summary_label)
        layout.addWidget(header_box)
        layout.addWidget(edit_box)
        layout.addLayout(button_row)
        layout.addWidget(comments_box)
        layout.addWidget(self.qr_box)

        self._load_specialists()
        self.reload_request()

    def reload_request(self) -> None:
        request_data = self.request_service.get_request_full(self.request_id)
        if request_data is None:
            QMessageBox.critical(self, 'Ошибка', f'Заявка #{self.request_id} не найдена.')
            self.reject()
            return

        self.request_data = request_data
        self._populate_form()
        self._populate_comments()
        self._apply_permissions()
        self._toggle_qr_visibility()

    def _populate_form(self) -> None:
        assert self.request_data is not None
        data = self.request_data
        self.summary_label.setText(
            f"Статус: {data['request_status']} • Специалист: {data.get('master_fio') or 'не назначен'}"
        )
        self.date_label.setText(data['start_date'] or '—')
        self.client_label.setText(data['client_fio'] or '—')
        self.phone_label.setText(data['client_phone'] or '—')
        self.equipment_type_label.setText(data['equipment_type'] or '—')
        self.model_label.setText(data['equipment_model'] or '—')
        self.problem_edit.setPlainText(data['problem_description'] or '')
        self.repair_parts_edit.setPlainText(data['repair_parts'] or '')

        status_index = self.status_combo.findData(data['request_status'])
        if status_index >= 0:
            self.status_combo.setCurrentIndex(status_index)

        master_index = self.master_combo.findData(data.get('master_id'))
        if master_index >= 0:
            self.master_combo.setCurrentIndex(master_index)
        else:
            none_index = self.master_combo.findData(None)
            if none_index >= 0:
                self.master_combo.setCurrentIndex(none_index)

    def _populate_comments(self) -> None:
        assert self.request_data is not None
        comments = self.request_data['comments']
        self.comments_table.setRowCount(len(comments))
        for row_index, comment in enumerate(comments):
            values = [
                comment.get('created_at') or '',
                comment.get('master_fio') or '',
                comment.get('author_role') or '',
                comment.get('message') or '',
            ]
            for col_index, value in enumerate(values):
                self.comments_table.setItem(row_index, col_index, QTableWidgetItem(str(value)))
        self.comments_table.resizeColumnsToContents()
        if self.comments_table.columnWidth(3) < 360:
            self.comments_table.setColumnWidth(3, 360)

    def _apply_permissions(self) -> None:
        assert self.request_data is not None
        self.status_combo.setEnabled(can_change_status(self.current_user, self.request_data))
        self.master_combo.setEnabled(can_manage_assignment(self.current_user))
        self.problem_edit.setReadOnly(not can_edit_problem_description(self.current_user))
        self.repair_parts_edit.setReadOnly(not can_edit_parts(self.current_user, self.request_data))
        comments_enabled = can_comment(self.current_user, self.request_data)
        self.comment_input.setReadOnly(not comments_enabled)
        self.comment_input.setPlaceholderText(
            'Добавьте комментарий к заявке' if comments_enabled else 'У вас нет прав на добавление комментариев'
        )

    def _toggle_qr_visibility(self) -> None:
        assert self.request_data is not None
        visible = self.request_data['request_status'] == 'Завершена'
        self.qr_box.setVisible(visible)
        if not visible:
            return

        pixmap = QPixmap()
        pixmap.loadFromData(build_qr_png_bytes())
        self.qr_label.setPixmap(pixmap)

    def _load_specialists(self) -> None:
        self.master_combo.clear()
        self.master_combo.addItem('Не назначен', None)
        for specialist in self.user_service.list_specialists():
            self.master_combo.addItem(specialist['fio'], specialist['user_id'])

    def _save_changes(self) -> None:
        assert self.request_data is not None

        kwargs = {}
        if can_change_status(self.current_user, self.request_data):
            kwargs['request_status'] = self.status_combo.currentData()
        if can_edit_problem_description(self.current_user):
            kwargs['problem_description'] = self.problem_edit.toPlainText()
        if can_manage_assignment(self.current_user):
            kwargs['master_id'] = self.master_combo.currentData()
        if can_edit_parts(self.current_user, self.request_data):
            kwargs['repair_parts'] = self.repair_parts_edit.toPlainText()

        try:
            notification = self.request_service.edit_request(self.request_id, **kwargs)
        except ValueError as exc:
            QMessageBox.warning(self, 'Ошибка', str(exc))
            return

        self.reload_request()
        self.request_updated.emit()

        if notification is not None:
            QMessageBox.information(self, 'Уведомление', notification.message)
        else:
            QMessageBox.information(self, 'Сохранено', 'Изменения по заявке сохранены.')

    def _add_comment(self) -> None:
        assert self.request_data is not None
        if not can_comment(self.current_user, self.request_data):
            QMessageBox.warning(self, 'Недостаточно прав', 'У вас нет прав на добавление комментариев.')
            return

        message = self.comment_input.toPlainText().strip()
        if not message:
            QMessageBox.warning(self, 'Пустой комментарий', 'Введите текст комментария.')
            return

        try:
            self.request_service.add_comment(
                request_id=self.request_id,
                master_id=self.current_user['user_id'],
                message=message,
            )
        except ValueError as exc:
            QMessageBox.warning(self, 'Ошибка', str(exc))
            return

        self.comment_input.clear()
        self.reload_request()
        self.request_updated.emit()
        QMessageBox.information(self, 'Готово', 'Комментарий добавлен.')
