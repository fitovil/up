import csv
from pathlib import Path
from typing import Iterable

from app.config import COMMENTS_CSV, REQUESTS_CSV, STATUS_MAPPING, USERS_CSV
from app.database import get_connection


NULL_LIKE = {'', 'null', 'none', 'None', 'NULL'}


def _normalize_value(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    if value in NULL_LIKE:
        return None
    return value


def _read_csv(path: Path) -> Iterable[dict[str, str]]:
    with path.open('r', encoding='utf-8', newline='') as file:
        reader = csv.DictReader(file, delimiter=';')
        yield from reader


def import_users() -> None:
    rows = []
    for row in _read_csv(USERS_CSV):
        rows.append(
            (
                int(row['userID']),
                row['fio'].strip(),
                row['phone'].strip(),
                row['login'].strip(),
                row['password'].strip(),
                row['type'].strip(),
            )
        )

    with get_connection() as conn:
        conn.executemany(
            '''
            INSERT INTO users(user_id, fio, phone, login, password, type)
            VALUES (?, ?, ?, ?, ?, ?)
            ''',
            rows,
        )


def import_requests() -> None:
    rows = []
    for row in _read_csv(REQUESTS_CSV):
        raw_status = row['requestStatus'].strip()
        normalized_status = STATUS_MAPPING.get(raw_status, raw_status)
        rows.append(
            (
                int(row['requestID']),
                row['startDate'].strip(),
                row['climateTechType'].strip(),
                row['climateTechModel'].strip(),
                row['problemDescryption'].strip(),
                normalized_status,
                _normalize_value(row.get('completionDate')),
                _normalize_value(row.get('repairParts')),
                int(row['masterID']) if _normalize_value(row.get('masterID')) else None,
                int(row['clientID']),
            )
        )

    with get_connection() as conn:
        conn.executemany(
            '''
            INSERT INTO requests(
                request_id, start_date, equipment_type, equipment_model,
                problem_description, request_status, completion_date,
                repair_parts, master_id, client_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''',
            rows,
        )


def import_comments() -> None:
    rows = []
    for row in _read_csv(COMMENTS_CSV):
        rows.append(
            (
                int(row['commentID']),
                row['message'].strip(),
                int(row['masterID']),
                int(row['requestID']),
            )
        )

    with get_connection() as conn:
        conn.executemany(
            '''
            INSERT INTO comments(comment_id, message, master_id, request_id)
            VALUES (?, ?, ?, ?)
            ''',
            rows,
        )


def import_all() -> None:
    import_users()
    import_requests()
    import_comments()
