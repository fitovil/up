from __future__ import annotations

import argparse

from app.bootstrap import ensure_database_initialized
from app.importer import import_all
from app.schema import create_schema


def initialize_database(reset: bool = False) -> None:
    if reset:
        create_schema()
        import_all()
    else:
        ensure_database_initialized()


def main() -> None:
    parser = argparse.ArgumentParser(description='Инициализация локальной базы данных сервисного центра')
    parser.add_argument('--reset', action='store_true', help='Пересоздать базу и заново импортировать CSV')
    args = parser.parse_args()

    initialize_database(reset=args.reset)
    if args.reset:
        print('База данных пересоздана и заполнена исходными данными.')
    else:
        print('База данных готова к работе.')


if __name__ == '__main__':
    main()
