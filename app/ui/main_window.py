from __future__ import annotations

from PySide6.QtWidgets import (
    QLabel,
    QMainWindow,
    QMessageBox,
    QStatusBar,
    QTabWidget,
    QToolBar,
)

from app.services import RequestService, UserService
from app.ui.create_request_page import CreateRequestPage
from app.ui.helpers import can_create_requests, can_view_statistics, display_role
from app.ui.request_dialog import RequestDialog
from app.ui.requests_page import RequestsPage
from app.ui.stats_page import StatisticsPage


class MainWindow(QMainWindow):
    def __init__(self, current_user: dict, request_service: RequestService, user_service: UserService) -> None:
        super().__init__()
        self.current_user = current_user
        self.request_service = request_service
        self.user_service = user_service

        self.setWindowTitle('Сервисный центр — учёт заявок')
        self.resize(1280, 840)

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.requests_page = RequestsPage(request_service, current_user)
        self.requests_page.request_open_requested.connect(self.open_request_dialog)
        self.tabs.addTab(self.requests_page, 'Заявки')

        self.create_request_page: CreateRequestPage | None = None
        if can_create_requests(current_user):
            self.create_request_page = CreateRequestPage(request_service, user_service)
            self.create_request_page.request_created.connect(self._on_request_created)
            self.tabs.addTab(self.create_request_page, 'Создать заявку')

        self.statistics_page: StatisticsPage | None = None
        if can_view_statistics(current_user):
            self.statistics_page = StatisticsPage(request_service, current_user)
            self.tabs.addTab(self.statistics_page, 'Статистика')

        self._build_toolbar()
        self._build_statusbar()

    def _build_toolbar(self) -> None:
        toolbar = QToolBar('Основные действия')
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        refresh_action = toolbar.addAction('Обновить данные')
        refresh_action.triggered.connect(self.refresh_all)

        open_action = toolbar.addAction('Открыть выбранную заявку')
        open_action.triggered.connect(self.requests_page._emit_selected_request)


    def _build_statusbar(self) -> None:
        statusbar = QStatusBar()
        self.setStatusBar(statusbar)
        statusbar.addPermanentWidget(
            QLabel(f"Пользователь: {self.current_user['fio']} | Роль: {display_role(self.current_user['type'])}")
        )

    def refresh_all(self) -> None:
        self.requests_page.reload()
        if self.create_request_page is not None:
            self.create_request_page.reload_clients()
        if self.statistics_page is not None:
            self.statistics_page.reload()
        self.statusBar().showMessage('Данные обновлены', 3000)

    def _on_request_created(self, request_id: int) -> None:
        self.refresh_all()
        self.tabs.setCurrentWidget(self.requests_page)
        self.open_request_dialog(request_id)

    def open_request_dialog(self, request_id: int) -> None:
        dialog = RequestDialog(
            request_id=request_id,
            request_service=self.request_service,
            user_service=self.user_service,
            current_user=self.current_user,
            parent=self,
        )
        dialog.request_updated.connect(self.refresh_all)
        dialog.exec()
        self.refresh_all()
