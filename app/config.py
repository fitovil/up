from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / 'data'
STORAGE_DIR = BASE_DIR / 'storage'
DB_PATH = STORAGE_DIR / 'service_center.db'

REQUESTS_CSV = DATA_DIR / 'inputDataRequests.csv'
USERS_CSV = DATA_DIR / 'inputDataUsers.csv'
COMMENTS_CSV = DATA_DIR / 'inputDataComments.csv'

ALLOWED_STATUSES = {
    'Открыта заявка',
    'В процессе ремонта',
    'Ожидание комплектующих',
    'Завершена',
}


STATUS_MAPPING = {
    'Новая заявка': 'Открыта заявка',
    'В процессе ремонта': 'В процессе ремонта',
    'Готова к выдаче': 'Завершена',
    'Завершена': 'Завершена',
    'Ожидание комплектующих': 'Ожидание комплектующих',
    'Открыта заявка': 'Открыта заявка',
}
