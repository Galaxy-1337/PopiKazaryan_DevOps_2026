# ЛР8. Наблюдаемость, диагностика и итоговый процесс

## Логи

Приложение пишет структурированные JSON-логи (`LOG_FORMAT=json`). Одна запись содержит:

- `time` — время;
- `level` — уровень;
- `event` — тип события (`request_complete`, `request_error`, `app_start`, ...);
- `path` — адрес/операция;
- `status` — результат;
- `request_id` — идентификатор запроса (он же `X-Request-ID`);
- `duration_ms` — длительность;
- `logger` — источник.

Для ошибок запросов используется `request_error` с тем же `request_id`. Пароли, токены и содержимое запросов не логируются; это проверяется тестом `test_password_never_appears_in_logs`. Uvicorn access-log отключён, чтобы не дублировать записи вне JSON.

## Метрики

`GET /internal/metrics` отдаёт Prometheus-формат без внешних зависимостей:

- `conference_app_up` — состояние приложения;
- `conference_app_info{version,environment,image_tag}` — версия/окружение/образ;
- `conference_database_up` — доступность БД;
- `conference_http_requests_total{method,path,status}` — запросы;
- `conference_http_errors_total{method,path,status}` — ошибки 4xx/5xx;
- `conference_http_request_duration_seconds` — гистограмма времени ответа;
- `conference_conferences_total` — предметная метрика: число конференций.

`/internal/health` остаётся отдельным probe для Docker/CI. `/internal/metrics` публичный только для внутреннего сбора и не требует сессии.

## Observability-стек

Каталог `observability/` содержит конфигурацию для отдельного Compose-проекта:

- `prometheus` — сбор метрик, правила алертов;
- `grafana` — дашборд и datasource, provisioning из репозитория;
- `node-exporter` — CPU, память, диск, сеть хоста;
- `cadvisor` — метрики контейнеров.

Стек разворачивается Ansible-ролью `observability` в `/opt/conference-observability` и подключается к external-сети `conference-cd_cd-net`. Публикуются только `3000` (Grafana) и `9090` (Prometheus); node-exporter/cAdvisor доступны только внутри сети.

## Prometheus и дашборд

Prometheus собирает:

- `conference-app` — `/internal/metrics` приложения;
- `node-exporter` — инфраструктурные метрики;
- `cadvisor` — контейнеры;
- `prometheus` — собственный self-scrape.

Дашборд `Conference observability` (UID `conference-overview`) показывает:

- доступность приложения и БД;
- нагрузку (запросы);
- ошибки;
- p95 времени ответа;
- предметную метрику числа конференций;
- CPU, память, свободное место на диске.

URL: `http://192.168.56.10:3000/d/conference-overview`.

## Алерты

`observability/prometheus/alerts.yml`:

- `ConferenceAppDown` — app scrape недоступен;
- `ConferenceDatabaseDown` — приложение не видит БД;
- `ConferenceHigh5xxRate` — доля 5xx выше 5%;
- `ConferenceHighLatency` — p95 выше 1 секунды;
- `ConferenceDiskSpaceLow` — свободно меньше 15% на `/`.

Алерты отображаются в Prometheus / Grafana; после восстановления автоматически снимаются.

## Pipeline

- CI проверяет приложение, метрики и тесты;
- CD публикует образ и разворачивает preprod;
- Infrastructure применяет Ansible-роли, включая observability, и проверяет health Prometheus/Grafana;
- observability-конфигурация и роли защищены CODEOWNERS.

## Неудачный инцидент и восстановление

Инцидент: остановка БД preprod.

1. `docker stop conference-cd-db`.
2. `/internal/health` → 503.
3. `/internal/metrics` → `conference_database_up 0` (при этом `/internal/metrics` продолжает отвечать 200).
4. Prometheus: `ConferenceDatabaseDown` → firing.
5. Grafana: панель БД красная, доступность приложения — зелёная.
6. В логах — `request_error` с `path=/internal/health`, `status=503` и `request_id`.
7. `docker start conference-cd-db`.
8. `/internal/health` → 200, `conference_database_up 1`, алерт снят.

## Пост-инцидентное улучшение

После инцидента добавлен тест `test_metrics_is_available_when_database_fails`: он фиксирует, что сбой БД не отключает наблюдаемость приложения. Также отключён uvicorn access-log, чтобы журнал приложения оставался единым структурированным JSON-потоком.

## Защита

CODEOWNERS назначает владельцев на `observability/`, `ansible/` и `deploy/`; обязательные проверки и review включены на `main`. Изменение правил, дашбордов или метрик не может быть принято без согласования.
