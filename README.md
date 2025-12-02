## Mini CRM backend

Backend-сервис мини-CRM на FastAPI с поддержкой multi-tenant (несколько организаций), ролей и базовой аналитики.

### Архитектура

- `app/app/api/v1` – HTTP-слой (роуты и схемы запросов/ответов).
- `app/app/services` – бизнес-логика (правила ролей, переходы статусов/стадий, проверки org-контекста).
- `app/app/repositories` – доступ к БД (SQLAlchemy 2.0 async).
- `app/app/models` – ORM-модели.
- `app/app/core` – конфигурация, безопасность, зависимости.
- `app/app/db` – базовый класс моделей и сессия БД.

### Запуск

1. Установить зависимости:
   ```bash
   pip install -r requirements.txt
   ```
2. Поднять PostgreSQL и выставить `DATABASE_URL` (по умолчанию `postgresql+psycopg2://postgres:postgres@localhost:5432/mini_crm`).
3. Применить миграции Alembic (скрипты можно сгенерировать из моделей):
   ```bash
   alembic revision --autogenerate -m "init"
   alembic upgrade head
   ```
4. Запустить приложение:
   ```bash
   uvicorn app.app.main:app --reload
   ```

Документация Swagger будет доступна по `/docs`.

### Тесты и качество кода

- Запуск тестов:
  ```bash
  pytest
  ```
- Mypy/ruff настроены в `pyproject.toml`, пример запуска:
  ```bash
  mypy app
  ruff check app
  ```


