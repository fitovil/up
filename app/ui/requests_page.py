from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.config import ALLOWED_STATUSES
from app.services import RequestService


class RequestsPage(QWidget):
    request_open_requested = Signal(int)

    HEADERS = [
        '№',
        'Дата',
        'Тип оборудования',
        'Модель',
        'Проблема',
        'Статус',
        'Заказчик',
        'Телефон',
        'Специалист',
    ]

    def __init__(self, request_service: RequestService, current_user: dict, parent=None) -> None:
        super().__init__(parent)
        self.request_service = request_service
        self.current_user = current_user
        self.requests_cache: list[dict] = []

        title = QLabel('Список заявок')
        title.setStyleSheet('font-size: 18px; font-weight: 600;')

        filter_box = QGroupBox('Поиск и фильтрация')
        filter_layout = QGridLayout(filter_box)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText('Номер, модель, проблема, ФИО, телефон...')
        self.id_edit = QLineEdit()
        self.id_edit.setPlaceholderText('Например 15')
        self.type_edit = QLineEdit()
        self.type_edit.setPlaceholderText('Кондиционер')
        self.client_edit = QLineEdit()
        self.client_edit.setPlaceholderText('ФИО заказчика')

        self.status_combo = QComboBox()
        self.status_combo.addItem('Все статусы', '')
        for status in sorted(ALLOWED_STATUSES):
            self.status_combo.addItem(status, status)

        search_button = QPushButton('Найти')
        search_button.clicked.connect(self.reload)
        clear_button = QPushButton('Сбросить')
        clear_button.clicked.connect(self._reset_filters)

        filter_layout.addWidget(QLabel('Общий поиск:'), 0, 0)
        filter_layout.addWidget(self.search_edit, 0, 1, 1, 3)
        filter_layout.addWidget(QLabel('№ заявки:'), 1, 0)
        filter_layout.addWidget(self.id_edit, 1, 1)
        filter_layout.addWidget(QLabel('Статус:'), 1, 2)
        filter_layout.addWidget(self.status_combo, 1, 3)
        filter_layout.addWidget(QLabel('Тип:'), 2, 0)
        filter_layout.addWidget(self.type_edit, 2, 1)
        filter_layout.addWidget(QLabel('Заказчик:'), 2, 2)
        filter_layout.addWidget(self.client_edit, 2, 3)
        filter_layout.addWidget(search_button, 3, 2)
        filter_layout.addWidget(clear_button, 3, 3)

        self.table = QTableWidget(0, len(self.HEADERS))
        self.table.setHorizontalHeaderLabels(self.HEADERS)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.cellDoubleClicked.connect(self._emit_selected_request)
        self.table.horizontalHeader().setStretchLastSection(True)

        open_button = QPushButton('Открыть заявку')
        open_button.clicked.connect(self._emit_selected_request)
        refresh_button = QPushButton('Обновить')
        refresh_button.clicked.connect(self.reload)

        actions = QHBoxLayout()
        actions.addWidget(open_button)
        actions.addWidget(refresh_button)
        actions.addStretch(1)

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addWidget(filter_box)
        layout.addLayout(actions)
        layout.addWidget(self.table)

        self.reload()

    def reload(self) -> None:
        request_id = None
        request_id_raw = self.id_edit.text().strip()
        if request_id_raw:
            if not request_id_raw.isdigit():
                QMessageBox.warning(self, 'Некорректный номер', 'Номер заявки должен быть целым числом.')
                return
            request_id = int(request_id_raw)

        self.requests_cache = self.request_service.list_requests(
            current_user=self.current_user,
            request_id=request_id,
            status=self.status_combo.currentData() or None,
            equipment_type=self.type_edit.text().strip() or None,
            client_fio_like=self.client_edit.text().strip() or None,
            search_text=self.search_edit.text().strip() or None,
        )
        self._fill_table()

    def _fill_table(self) -> None:
        self.table.setRowCount(len(self.requests_cache))
        for row_index, request_data in enumerate(self.requests_cache):
            values = [
                str(request_data['request_id']),
                request_data['start_date'] or '',
                request_data['equipment_type'] or '',
                request_data['equipment_model'] or '',
                request_data['problem_description'] or '',
                request_data['request_status'] or '',
                request_data['client_fio'] or '',
                request_data['client_phone'] or '',
                request_data.get('master_fio') or '—',
            ]
            for col_index, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                if col_index == 0:
                    item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(row_index, col_index, item)

        self.table.resizeColumnsToContents()
        if self.table.columnWidth(4) < 280:
            self.table.setColumnWidth(4, 280)
        if self.table.columnWidth(3) < 260:
            self.table.setColumnWidth(3, 260)

    def _emit_selected_request(self, *_args) -> None:
        row = self.table.currentRow()
        if row < 0 or row >= len(self.requests_cache):
            QMessageBox.information(self, 'Заявка не выбрана', 'Сначала выберите строку в таблице.')
            return
        self.request_open_requested.emit(int(self.requests_cache[row]['request_id']))

    def _reset_filters(self) -> None:
        self.search_edit.clear()
        self.id_edit.clear()
        self.type_edit.clear()
        self.client_edit.clear()
        self.status_combo.setCurrentIndex(0)
        self.reload()
