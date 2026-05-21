# Organization Structure API

FastAPI-сервис для управления организационной структурой: подразделения, сотрудники, дерево подразделений, перемещение веток и удаление в режимах `cascade` и `reassign`.

## Стек

- FastAPI
- SQLAlchemy ORM
- PostgreSQL
- Alembic
- pytest
- uv
- Docker Compose

## Запуск

```bash
docker-compose up --build
```

API будет доступен на `http://localhost:8000`.

- OpenAPI: `http://localhost:8000/docs`
- Healthcheck: `http://localhost:8000/health`

При старте контейнера API автоматически выполняет команды через `uv run`:

```bash
uv run --no-dev alembic upgrade head
uv run --no-dev uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Локальный запуск без Docker

Нужен Python 3.11+, PostgreSQL и `uv`. Установите зависимости:

```bash
uv sync
```

Задайте `DATABASE_URL`, например:

```bash
set DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/org_structure
```

Выполните миграции и запустите приложение:

```bash
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

## Тесты

```bash
uv run pytest
```

Тесты используют изолированную SQLite in-memory БД с включенными foreign keys. Основное приложение и миграции настроены на PostgreSQL.

## Основные эндпоинты

- `POST /departments/` - создать подразделение
- `POST /departments/{id}/employees/` - создать сотрудника в подразделении
- `GET /departments/{id}?depth=1&include_employees=true` - получить подразделение, сотрудников и поддерево
- `PATCH /departments/{id}` - изменить название или родителя
- `DELETE /departments/{id}?mode=cascade` - удалить подразделение каскадом
- `DELETE /departments/{id}?mode=reassign&reassign_to_department_id=2` - удалить подразделение и перевести сотрудников удаляемого поддерева

## Бизнес-правила

- Нельзя создать сотрудника в несуществующем подразделении.
- Названия подразделений триммятся и уникальны в рамках одного родителя.
- `name`, `full_name`, `position` не могут быть пустыми и ограничены 200 символами.
- Нельзя сделать подразделение родителем самого себя.
- Нельзя переместить подразделение внутрь собственного поддерева.
- `depth` для дерева ограничен диапазоном `0..5`.
- В режиме `cascade` удаление сотрудников и дочерних подразделений настроено через ORM/DB cascade.
