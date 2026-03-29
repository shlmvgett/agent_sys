# Secret diff scanner

REST-сервис проверки **diff** (например, вывода `git diff`) на типичные захардкоженные секреты. Подходит для **pre-commit** / **pre-push** хуков и **CI/CD** (передаёте diff из job в `POST /api/v1/diff/scan`).

**Стек:** Python 3.12, FastAPI, SQLAlchemy 2 (async), PostgreSQL, Docker Compose.

## Запуск

```bash
docker compose up --build -d
```

- API: [http://127.0.0.1:8000](http://127.0.0.1:8000)
- Swagger: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

Переменные окружения (см. `.env.example`):

- `DATABASE_URL` — строка подключения SQLAlchemy с драйвером `asyncpg`
- `PERSIST_SCANS` — сохранять ли результаты сканирований в БД (`true` / `false`)

## Pre-commit hook

Скрипт в корне репозитория: `pre-commit-secret-scan.sh`.

```bash
cp pre-commit-secret-scan.sh .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
```

По умолчанию запросы идут на `http://127.0.0.1:8000`. Другой URL:

```bash
export SECRET_SCANNER_URL=https://scanner.internal.example.com
```

## Правила обнаружения

Эвристики по regexp (AWS AKIA-ключи, блоки PEM private key, GitHub/Slack-подобные токены, присваивания `api_key` / `secret`, JWT-подобные строки). Возможны ложные срабатывания — список находок нужно ревьюить.

## Тестовые curl-запросы

### `GET /` — информация о сервисе

```bash
curl -sS http://127.0.0.1:8000/
```

### `GET /health` — готовность и проверка БД

```bash
curl -sS http://127.0.0.1:8000/health
```

### `POST /api/v1/diff/scan` — проверка diff (основной сценарий)

Чистый diff (без секретов), с сохранением в БД:

```bash
curl -sS -X POST http://127.0.0.1:8000/api/v1/diff/scan \
  -H "Content-Type: application/json" \
  -d '{"diff":"diff --git a/README.md b/README.md\n+++ new line\n","repository_id":"my-app","commit_sha":"abc1234"}'
```

Diff с возможным секретом (ожидается `"passed": false`):

```bash
curl -sS -X POST http://127.0.0.1:8000/api/v1/diff/scan \
  -H "Content-Type: application/json" \
  -d '{"diff":"+api_key = \"***\"\n"}'
```

Без записи в БД для этого запроса:

```bash
curl -sS -X POST http://127.0.0.1:8000/api/v1/diff/scan \
  -H "Content-Type: application/json" \
  -d '{"diff":"+no secrets here\n","persist":false}'
```

### `GET /api/v1/scans` — последние сохранённые сканы

```bash
curl -sS "http://127.0.0.1:8000/api/v1/scans?limit=10&offset=0"
```

### `GET /api/v1/scans/{scan_id}` — скан по id

Подставьте `id` из ответа `POST /api/v1/diff/scan` (поле `scan_id`) или из списка:

```bash
curl -sS http://127.0.0.1:8000/api/v1/scans/1
```

## Локальный запуск без Docker (опционально)

Нужен PostgreSQL и переменная `DATABASE_URL`. Затем:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
