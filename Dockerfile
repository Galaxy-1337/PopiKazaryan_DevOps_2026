# ---------------------------------------------------------------------
# Образ приложения «Конференция».
# Базовый образ закреплён точной версией и digest: сборка воспроизводима.
# Зависимости ставятся отдельным слоем (кэшируется отдельно от кода),
# контейнер запускается от непривилегированного пользователя appuser.
# Дополнительные пакеты не устанавливаются: healthcheck выполняется
# стандартной библиотекой Python.
# ---------------------------------------------------------------------
FROM python:3.12.16-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2 AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# --- Непривилегированный пользователь --------------------------------
RUN useradd --create-home --uid 1001 appuser

# --- Слой зависимостей (кэшируется отдельно от кода) ------------------
COPY requirements.txt ./
# Версия pip зафиксирована базовым образом (pip 25.0.1), обновление не выполняется.
RUN python -m pip install --no-cache-dir --requirement requirements.txt

# --- Код приложения, миграции и конфигурация Alembic ------------------
COPY --chown=appuser:appuser app ./app
COPY --chown=appuser:appuser scripts ./scripts
COPY --chown=appuser:appuser alembic.ini ./
COPY --chown=appuser:appuser migrations ./migrations
RUN mkdir -p /app/data && chown -R appuser:appuser /app

USER appuser

# Значения по умолчанию — для автономного запуска (SQLite). Для PostgreSQL
# и паролей используются переменные окружения из docker-compose.yml.
ENV APP_HOST=0.0.0.0 \
    APP_PORT=8000 \
    DATABASE_URL=sqlite+pysqlite:///./data/conference.db

EXPOSE 8000

# Healthcheck без shell и без дополнительных пакетов: python из образа.
HEALTHCHECK --interval=20s --timeout=5s --start-period=20s --retries=5 \
    CMD ["python", "-c", "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/internal/health', timeout=3).getcode() == 200 else 1)"]

# Команда в exec-форме: SIGTERM доставляется uvicorn, завершение корректное.
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
