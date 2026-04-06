from pprint import pprint

from app.init_db import initialize_database
from app.services import RequestService


def run_demo() -> None:
    initialize_database(reset=True)
    service = RequestService()

    print('\n=== Все заявки ===')
    pprint(service.list_requests())

    print('\n=== Поиск: все кондиционеры ===')
    pprint(service.search_requests(equipment_type='Кондиционер'))

    print('\n=== Назначаем специалиста на заявку #4 ===')
    service.assign_specialist(request_id=4, master_id=2)
    pprint(service.get_request_full(4))

    print('\n=== Меняем статус заявки #1 на ожидание комплектующих ===')
    note = service.edit_request(request_id=1, request_status='Ожидание комплектующих')
    pprint(note)

    print('\n=== Добавляем комментарий по заявке #1 ===')
    service.add_comment(request_id=1, master_id=2, message='Заказали новый компрессор.')
    pprint(service.get_request_full(1))

    print('\n=== Статистика ===')
    pprint(service.get_statistics())


if __name__ == '__main__':
    run_demo()
