# Network Atlas

Self-hosted документирование IT-инфраструктуры.

## Установка
Нужны Docker и Docker Compose.

    cp .env.example .env      # задайте свои пароли и SECRET_KEY (openssl rand -hex 32)
    docker compose up -d --build

Откройте http://адрес-сервера:8080 и войдите с ADMIN_LOGIN / ADMIN_PASSWORD.
Администратор создаётся только при первом запуске; изменение .env позже пароль не меняет.
Для доступа не только из доверенной сети поставьте перед приложением HTTPS-прокси.

## Резервная копия и восстановление
    docker compose exec -T db pg_dump -U atlas --clean --if-exists atlas > backup.sql
    docker compose exec -T db psql -U atlas atlas < backup.sql

## Архитектура
- backend/app: FastAPI, SQLAlchemy; миграции в backend/migrations (применяются при старте).
- frontend/src: React + TypeScript, раздаётся nginx, он же проксирует /api.
- db: PostgreSQL 16, том pgdata.

## Сканирование
Контейнер scanner работает только на Linux-хосте и видит сегменты, подключённые к нему напрямую (L2).
Добавьте подсеть (от /16 до /30), оставьте сканер local и нажмите «Сканировать сеть».
Собственный адрес сервера не регистрируется, добавьте его вручную.
Для удалённого сегмента запустите там `python -m app.scanner` с другим SCANNER_NAME и DB_HOST/DB_PORT/DB_PASSWORD;
доступ к БД открывайте только через VPN или SSH-туннель.

## Имена из MikroTik
RouterOS 7: включите сервис www-ssl (нужен сертификат), создайте пользователя с правами только read и rest-api,
ограничьте его адресом сервера и заполните MIKROTIK_* в .env. Для самоподписанного сертификата: MIKROTIK_VERIFY_TLS=false.
Затем «Подсети и сканирование» → «Получить имена из MikroTik» (после сканирования).
