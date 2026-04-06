from app.database import get_connection


SCHEMA_SQL = '''
DROP TABLE IF EXISTS comments;
DROP TABLE IF EXISTS requests;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    user_id      INTEGER PRIMARY KEY,
    fio          TEXT NOT NULL,
    phone        TEXT NOT NULL,
    login        TEXT NOT NULL UNIQUE,
    password     TEXT NOT NULL,
    type         TEXT NOT NULL CHECK (type IN ('Менеджер', 'Специалист', 'Оператор', 'Заказчик'))
);

CREATE TABLE requests (
    request_id           INTEGER PRIMARY KEY,
    start_date           TEXT NOT NULL,
    equipment_type       TEXT NOT NULL,
    equipment_model      TEXT NOT NULL,
    problem_description  TEXT NOT NULL,
    request_status       TEXT NOT NULL CHECK (
        request_status IN (
            'Открыта заявка',
            'В процессе ремонта',
            'Ожидание комплектующих',
            'Завершена'
        )
    ),
    completion_date      TEXT,
    repair_parts         TEXT,
    master_id            INTEGER,
    client_id            INTEGER NOT NULL,
    FOREIGN KEY (master_id) REFERENCES users (user_id) ON UPDATE CASCADE ON DELETE SET NULL,
    FOREIGN KEY (client_id) REFERENCES users (user_id) ON UPDATE CASCADE ON DELETE RESTRICT
);

CREATE TABLE comments (
    comment_id   INTEGER PRIMARY KEY,
    message      TEXT NOT NULL,
    master_id    INTEGER NOT NULL,
    request_id   INTEGER NOT NULL,
    created_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (master_id) REFERENCES users (user_id) ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (request_id) REFERENCES requests (request_id) ON UPDATE CASCADE ON DELETE CASCADE
);

CREATE INDEX idx_requests_status ON requests(request_status);
CREATE INDEX idx_requests_master ON requests(master_id);
CREATE INDEX idx_requests_client ON requests(client_id);
CREATE INDEX idx_comments_request ON comments(request_id);
CREATE INDEX idx_users_type ON users(type);
'''


def create_schema() -> None:
    with get_connection() as conn:
        conn.executescript(SCHEMA_SQL)
