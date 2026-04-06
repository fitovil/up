from __future__ import annotations

ROLE_TITLES = {
    'Менеджер': 'Менеджер по качеству',
    'Специалист': 'Специалист',
    'Оператор': 'Оператор',
    'Заказчик': 'Заказчик',
}


def display_role(raw_role: str) -> str:
    return ROLE_TITLES.get(raw_role, raw_role)


def can_create_requests(user: dict) -> bool:
    return user['type'] in {'Оператор', 'Менеджер'}


def can_view_statistics(user: dict) -> bool:
    return user['type'] in {'Оператор', 'Менеджер', 'Специалист'}


def can_manage_assignment(user: dict) -> bool:
    return user['type'] in {'Оператор', 'Менеджер'}


def can_edit_problem_description(user: dict) -> bool:
    return user['type'] in {'Оператор', 'Менеджер'}


def can_change_status(user: dict, request_data: dict) -> bool:
    if user['type'] in {'Оператор', 'Менеджер'}:
        return True
    if user['type'] == 'Специалист':
        return request_data.get('master_id') == user['user_id']
    return False


def can_edit_parts(user: dict, request_data: dict) -> bool:
    if user['type'] == 'Менеджер':
        return True
    if user['type'] == 'Специалист':
        return request_data.get('master_id') == user['user_id']
    return False


def can_comment(user: dict, request_data: dict) -> bool:
    if user['type'] == 'Менеджер':
        return True
    if user['type'] == 'Специалист':
        return request_data.get('master_id') == user['user_id']
    return False
