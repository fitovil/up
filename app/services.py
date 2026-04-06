from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from secrets import token_hex
from typing import Any

from app.config import ALLOWED_STATUSES
from app.database import get_connection

_UNSET = object()


@dataclass(slots=True)
class Notification:
    request_id: int
    old_status: str
    new_status: str
    message: str


class NotificationManager:
    """Простая заглушка для уведомлений.

    Для локального проекта уведомления возвращаются из методов сервиса и могут
    быть отправлены в UI, лог-файл или другой локальный канал.
    """

    @staticmethod
    def build_status_notification(request_id: int, old_status: str, new_status: str) -> Notification:
        return Notification(
            request_id=request_id,
            old_status=old_status,
            new_status=new_status,
            message=f'Заявка #{request_id}: статус изменён "{old_status}" -> "{new_status}"',
        )


class AuthService:
    def authenticate(self, login: str, password: str) -> dict[str, Any] | None:
        with get_connection() as conn:
            row = conn.execute(
                '''
                SELECT user_id, fio, phone, login, type
                FROM users
                WHERE login = ? AND password = ?
                ''',
                (login.strip(), password),
            ).fetchone()
        return dict(row) if row else None


class UserService:
    def list_specialists(self) -> list[dict[str, Any]]:
        return self._list_users_by_type('Специалист')

    def list_clients(self) -> list[dict[str, Any]]:
        return self._list_users_by_type('Заказчик')

    def list_managers(self) -> list[dict[str, Any]]:
        return self._list_users_by_type('Менеджер')

    def get_user(self, user_id: int) -> dict[str, Any] | None:
        with get_connection() as conn:
            row = conn.execute(
                '''
                SELECT user_id, fio, phone, login, type
                FROM users
                WHERE user_id = ?
                ''',
                (user_id,),
            ).fetchone()
        return dict(row) if row else None

    def create_customer(self, fio: str, phone: str) -> int:
        fio = fio.strip()
        phone = phone.strip()
        if not fio:
            raise ValueError('ФИО заказчика не может быть пустым')
        if not phone:
            raise ValueError('Номер телефона заказчика не может быть пустым')

        existing_id = self.find_customer_id(fio=fio, phone=phone)
        if existing_id is not None:
            return existing_id

        login = self._generate_customer_login(fio)
        password = token_hex(4)

        with get_connection() as conn:
            cursor = conn.execute(
                '''
                INSERT INTO users(fio, phone, login, password, type)
                VALUES (?, ?, ?, ?, 'Заказчик')
                ''',
                (fio, phone, login, password),
            )
            return int(cursor.lastrowid)

    def find_customer_id(self, fio: str, phone: str) -> int | None:
        with get_connection() as conn:
            row = conn.execute(
                '''
                SELECT user_id
                FROM users
                WHERE type = 'Заказчик' AND fio = ? AND phone = ?
                ''',
                (fio.strip(), phone.strip()),
            ).fetchone()
        return int(row['user_id']) if row else None

    def _list_users_by_type(self, user_type: str) -> list[dict[str, Any]]:
        with get_connection() as conn:
            rows = conn.execute(
                '''
                SELECT user_id, fio, phone, login, type
                FROM users
                WHERE type = ?
                ORDER BY fio
                ''',
                (user_type,),
            ).fetchall()
        return [dict(row) for row in rows]

    def _generate_customer_login(self, fio: str) -> str:
        prefix = ''.join(char.lower() if char.isalnum() else '_' for char in fio).strip('_')
        prefix = prefix[:20] or 'customer'
        while True:
            candidate = f'{prefix}_{token_hex(3)}'
            with get_connection() as conn:
                existing = conn.execute(
                    'SELECT 1 FROM users WHERE login = ?',
                    (candidate,),
                ).fetchone()
            if existing is None:
                return candidate


class RequestService:
    def add_request(
        self,
        start_date: str,
        equipment_type: str,
        equipment_model: str,
        problem_description: str,
        client_id: int,
        request_status: str = 'Открыта заявка',
        master_id: int | None = None,
        repair_parts: str | None = None,
        completion_date: str | None = None,
    ) -> int:
        self._validate_status(request_status)
        self._ensure_client_exists(client_id)
        if master_id is not None:
            self._ensure_specialist_exists(master_id)

        with get_connection() as conn:
            cursor = conn.execute(
                '''
                INSERT INTO requests(
                    start_date, equipment_type, equipment_model,
                    problem_description, request_status, completion_date,
                    repair_parts, master_id, client_id
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''',
                (
                    start_date,
                    equipment_type.strip(),
                    equipment_model.strip(),
                    problem_description.strip(),
                    request_status,
                    completion_date,
                    repair_parts.strip() if repair_parts else None,
                    master_id,
                    client_id,
                ),
            )
            return int(cursor.lastrowid)

    def edit_request(
        self,
        request_id: int,
        *,
        request_status: str | None = None,
        problem_description: str | object = _UNSET,
        master_id: int | None | object = _UNSET,
        repair_parts: str | None | object = _UNSET,
    ) -> Notification | None:
        existing = self.get_request(request_id)
        if not existing:
            raise ValueError(f'Заявка #{request_id} не найдена')

        updates: list[str] = []
        values: list[Any] = []
        notification: Notification | None = None

        if request_status is not None:
            self._validate_status(request_status)
            updates.append('request_status = ?')
            values.append(request_status)
            if existing['request_status'] != request_status:
                notification = NotificationManager.build_status_notification(
                    request_id=request_id,
                    old_status=existing['request_status'],
                    new_status=request_status,
                )

            updates.append('completion_date = ?')
            values.append(date.today().isoformat() if request_status == 'Завершена' else None)

        if problem_description is not _UNSET:
            updates.append('problem_description = ?')
            values.append(problem_description.strip() if isinstance(problem_description, str) else problem_description)

        if master_id is not _UNSET:
            if master_id is not None:
                self._ensure_specialist_exists(master_id)
            updates.append('master_id = ?')
            values.append(master_id)

        if repair_parts is not _UNSET:
            normalized_parts = None
            if isinstance(repair_parts, str):
                normalized_parts = repair_parts.strip() or None
            else:
                normalized_parts = repair_parts
            updates.append('repair_parts = ?')
            values.append(normalized_parts)

        if not updates:
            return None

        values.append(request_id)
        with get_connection() as conn:
            conn.execute(
                f'UPDATE requests SET {", ".join(updates)} WHERE request_id = ?',
                values,
            )
        return notification

    def assign_specialist(self, request_id: int, master_id: int | None) -> None:
        if master_id is not None:
            self._ensure_specialist_exists(master_id)
        with get_connection() as conn:
            conn.execute(
                'UPDATE requests SET master_id = ? WHERE request_id = ?',
                (master_id, request_id),
            )

    def add_comment(self, request_id: int, master_id: int, message: str) -> int:
        self._ensure_request_exists(request_id)
        self._ensure_staff_user_exists(master_id)
        message = message.strip()
        if not message:
            raise ValueError('Комментарий не может быть пустым')

        with get_connection() as conn:
            cursor = conn.execute(
                '''
                INSERT INTO comments(message, master_id, request_id)
                VALUES (?, ?, ?)
                ''',
                (message, master_id, request_id),
            )
            return int(cursor.lastrowid)

    def list_requests(
        self,
        *,
        current_user: dict[str, Any] | None = None,
        request_id: int | None = None,
        status: str | None = None,
        equipment_type: str | None = None,
        client_fio_like: str | None = None,
        search_text: str | None = None,
    ) -> list[dict[str, Any]]:
        query = '''
            SELECT
                r.request_id,
                r.start_date,
                r.equipment_type,
                r.equipment_model,
                r.problem_description,
                r.request_status,
                r.completion_date,
                r.repair_parts,
                r.master_id,
                r.client_id,
                client.fio AS client_fio,
                client.phone AS client_phone,
                master.fio AS master_fio
            FROM requests r
            JOIN users client ON client.user_id = r.client_id
            LEFT JOIN users master ON master.user_id = r.master_id
            WHERE 1 = 1
        '''
        params: list[Any] = []

        if current_user is not None:
            user_type = current_user['type']
            user_id = current_user['user_id']
            if user_type == 'Специалист':
                query += ' AND r.master_id = ?'
                params.append(user_id)
            elif user_type == 'Заказчик':
                query += ' AND r.client_id = ?'
                params.append(user_id)

        if request_id is not None:
            query += ' AND r.request_id = ?'
            params.append(request_id)

        if status:
            self._validate_status(status)
            query += ' AND r.request_status = ?'
            params.append(status)

        if equipment_type:
            query += ' AND r.equipment_type LIKE ?'
            params.append(f'%{equipment_type.strip()}%')

        if client_fio_like:
            query += ' AND client.fio LIKE ?'
            params.append(f'%{client_fio_like.strip()}%')

        if search_text:
            query += '''
                AND (
                    CAST(r.request_id AS TEXT) LIKE ?
                    OR r.equipment_type LIKE ?
                    OR r.equipment_model LIKE ?
                    OR r.problem_description LIKE ?
                    OR client.fio LIKE ?
                    OR client.phone LIKE ?
                    OR COALESCE(master.fio, '') LIKE ?
                )
            '''
            token = f'%{search_text.strip()}%'
            params.extend([token] * 7)

        query += ' ORDER BY r.request_id DESC'

        with get_connection() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def search_requests(
        self,
        *,
        request_id: int | None = None,
        status: str | None = None,
        equipment_type: str | None = None,
        client_fio_like: str | None = None,
    ) -> list[dict[str, Any]]:
        return self.list_requests(
            request_id=request_id,
            status=status,
            equipment_type=equipment_type,
            client_fio_like=client_fio_like,
        )

    def get_request(self, request_id: int) -> dict[str, Any] | None:
        with get_connection() as conn:
            row = conn.execute(
                'SELECT * FROM requests WHERE request_id = ?',
                (request_id,),
            ).fetchone()
        return dict(row) if row else None

    def get_request_full(self, request_id: int) -> dict[str, Any] | None:
        with get_connection() as conn:
            header = conn.execute(
                '''
                SELECT
                    r.request_id,
                    r.start_date,
                    r.equipment_type,
                    r.equipment_model,
                    r.problem_description,
                    r.request_status,
                    r.completion_date,
                    r.repair_parts,
                    r.master_id,
                    r.client_id,
                    client.fio AS client_fio,
                    client.phone AS client_phone,
                    master.fio AS master_fio
                FROM requests r
                JOIN users client ON client.user_id = r.client_id
                LEFT JOIN users master ON master.user_id = r.master_id
                WHERE r.request_id = ?
                ''',
                (request_id,),
            ).fetchone()
            if header is None:
                return None
            comments = conn.execute(
                '''
                SELECT c.comment_id, c.message, c.created_at, u.fio AS master_fio, u.type AS author_role
                FROM comments c
                JOIN users u ON u.user_id = c.master_id
                WHERE c.request_id = ?
                ORDER BY c.created_at, c.comment_id
                ''',
                (request_id,),
            ).fetchall()
        payload = dict(header)
        payload['comments'] = [dict(row) for row in comments]
        return payload

    def get_statistics(self, *, current_user: dict[str, Any] | None = None) -> dict[str, Any]:
        scope_where = ''
        params: list[Any] = []
        if current_user is not None:
            if current_user['type'] == 'Специалист':
                scope_where = ' WHERE master_id = ? '
                params.append(current_user['user_id'])
            elif current_user['type'] == 'Заказчик':
                scope_where = ' WHERE client_id = ? '
                params.append(current_user['user_id'])

        with get_connection() as conn:
            completed_count = conn.execute(
                f'''
                SELECT COUNT(*) AS cnt
                FROM requests
                {scope_where + ('AND' if scope_where else 'WHERE')} request_status = 'Завершена'
                ''',
                params,
            ).fetchone()['cnt']

            avg_days = conn.execute(
                f'''
                SELECT ROUND(AVG(julianday(completion_date) - julianday(start_date)), 2) AS avg_days
                FROM requests
                {scope_where + ('AND' if scope_where else 'WHERE')} completion_date IS NOT NULL
                ''',
                params,
            ).fetchone()['avg_days']

            problem_stats = conn.execute(
                f'''
                SELECT problem_description, COUNT(*) AS total
                FROM requests
                {scope_where}
                GROUP BY problem_description
                ORDER BY total DESC, problem_description
                ''',
                params,
            ).fetchall()

            status_stats = conn.execute(
                f'''
                SELECT request_status, COUNT(*) AS total
                FROM requests
                {scope_where}
                GROUP BY request_status
                ORDER BY total DESC, request_status
                ''',
                params,
            ).fetchall()

        return {
            'completed_requests_count': completed_count,
            'average_completion_days': avg_days,
            'problem_statistics': [dict(row) for row in problem_stats],
            'status_statistics': [dict(row) for row in status_stats],
        }

    @staticmethod
    def _validate_status(status: str) -> None:
        if status not in ALLOWED_STATUSES:
            allowed = ', '.join(sorted(ALLOWED_STATUSES))
            raise ValueError(f'Недопустимый статус: {status}. Разрешено: {allowed}')

    @staticmethod
    def _ensure_specialist_exists(master_id: int) -> None:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT user_id FROM users WHERE user_id = ? AND type = 'Специалист'",
                (master_id,),
            ).fetchone()
        if row is None:
            raise ValueError(f'Пользователь #{master_id} не найден или не является специалистом')

    @staticmethod
    def _ensure_staff_user_exists(user_id: int) -> None:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT user_id FROM users WHERE user_id = ? AND type IN ('Специалист', 'Менеджер', 'Оператор')",
                (user_id,),
            ).fetchone()
        if row is None:
            raise ValueError(f'Пользователь #{user_id} не найден или не является сотрудником')

    @staticmethod
    def _ensure_client_exists(client_id: int) -> None:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT user_id FROM users WHERE user_id = ? AND type = 'Заказчик'",
                (client_id,),
            ).fetchone()
        if row is None:
            raise ValueError(f'Заказчик #{client_id} не найден')

    @staticmethod
    def _ensure_request_exists(request_id: int) -> None:
        with get_connection() as conn:
            row = conn.execute(
                'SELECT request_id FROM requests WHERE request_id = ?',
                (request_id,),
            ).fetchone()
        if row is None:
            raise ValueError(f'Заявка #{request_id} не найдена')
