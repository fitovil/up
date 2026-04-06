
# Запуск

### 1. Установить зависимости
```bash
py -m venv .venv 
```

```bash
.venv\Scripts\activate
```

```bash
pip install -r requirements.txt
```

### 2. Инициализировать БД

Если БД уже есть, команда просто проверит её готовность:

```bash
python -m app.init_db
```

Если нужно заново пересоздать БД из CSV:

```bash
python -m app.init_db --reset
```

### 3. Запустить приложение

```bash
python main.py
```

или

```bash
python run.py
```

## Тестовые учётные записи из CSV

### Менеджер по качеству
- `login1 / pass1`

### Специалисты
- `login2 / pass2`
- `login3 / pass3`

### Операторы
- `login4 / pass4`
- `login5 / pass5`

### Заказчики
- `login7 / pass7`
- `login8 / pass8`
- `login9 / pass9`
- `login10 / pass10`

