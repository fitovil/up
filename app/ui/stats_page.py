from __future__ import annotations

from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.services import RequestService


class StatisticsPage(QWidget):
    def __init__(self, request_service: RequestService, current_user: dict, parent=None) -> None:
        super().__init__(parent)
        self.request_service = request_service
        self.current_user = current_user

        title = QLabel('Статистика работы отдела обслуживания')
        title.setStyleSheet('font-size: 18px; font-weight: 600;')

        self.completed_label = QLabel('Выполнено заявок: —')
        self.avg_label = QLabel('Среднее время выполнения: —')

        summary_box = QGroupBox('Основные показатели')
        summary_layout = QVBoxLayout(summary_box)
        summary_layout.addWidget(self.completed_label)
        summary_layout.addWidget(self.avg_label)

        self.problem_table = QTableWidget(0, 2)
        self.problem_table.setHorizontalHeaderLabels(['Тип неисправности', 'Количество'])
        self.problem_table.horizontalHeader().setStretchLastSection(True)
        self.problem_table.verticalHeader().setVisible(False)
        self.problem_table.setEditTriggers(QTableWidget.NoEditTriggers)

        problem_box = QGroupBox('Статистика по типам неисправностей')
        problem_layout = QVBoxLayout(problem_box)
        problem_layout.addWidget(self.problem_table)

        self.status_table = QTableWidget(0, 2)
        self.status_table.setHorizontalHeaderLabels(['Статус', 'Количество'])
        self.status_table.horizontalHeader().setStretchLastSection(True)
        self.status_table.verticalHeader().setVisible(False)
        self.status_table.setEditTriggers(QTableWidget.NoEditTriggers)

        status_box = QGroupBox('Распределение по статусам')
        status_layout = QVBoxLayout(status_box)
        status_layout.addWidget(self.status_table)

        refresh_button = QPushButton('Обновить статистику')
        refresh_button.clicked.connect(self.reload)

        top_actions = QHBoxLayout()
        top_actions.addStretch(1)
        top_actions.addWidget(refresh_button)

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addLayout(top_actions)
        layout.addWidget(summary_box)
        layout.addWidget(problem_box)
        layout.addWidget(status_box)

        self.reload()

    def reload(self) -> None:
        stats = self.request_service.get_statistics(current_user=self.current_user)
        self.completed_label.setText(f"Выполнено заявок: {stats['completed_requests_count']}")
        avg_days = stats['average_completion_days']
        avg_text = 'нет завершённых заявок' if avg_days is None else f'{avg_days} дн.'
        self.avg_label.setText(f'Среднее время выполнения: {avg_text}')

        self._fill_table(self.problem_table, stats['problem_statistics'], 'problem_description')
        self._fill_table(self.status_table, stats['status_statistics'], 'request_status')

    @staticmethod
    def _fill_table(table: QTableWidget, rows: list[dict], first_key: str) -> None:
        table.setRowCount(len(rows))
        for index, row in enumerate(rows):
            table.setItem(index, 0, QTableWidgetItem(str(row[first_key])))
            table.setItem(index, 1, QTableWidgetItem(str(row['total'])))
        table.resizeColumnsToContents()
        if table.columnWidth(0) < 380:
            table.setColumnWidth(0, 380)
