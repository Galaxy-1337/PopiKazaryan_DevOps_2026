# ЛР8. Заметки для отчёта

## Идея

Работающая система должна не только отвечать на запросы, но и объяснять своё состояние. Логи нужны для причины, метрики — для динамики и алертов, дашборд — для быстрого взгляда, runbook — для восстановления.

## Реализация

- JSON-логи с `request_id`, `event`, `path`, `status`, `duration_ms`; секреты исключены тестом;
- `/internal/metrics`: состояние приложения/БД, запросы, ошибки, гистограмма, число конференций;
- Prometheus + Grafana + node-exporter + cAdvisor;
- 5 правил алертов;
- provisioning datasource/dashboard в репозитории;
- Ansible-роль observability, порты 3000/9090;
- runbook и post-incident тест.

## Инцидент

Остановлена `conference-cd-db`:
- health → 503;
- `conference_database_up` → 0;
- `ConferenceDatabaseDown` → firing;
- в логах `request_error` с тем же request_id;
- после запуска БД health → 200, метрика → 1, алерт снят.

## Улучшение

Добавлен тест `test_metrics_is_available_when_database_fails`, проверяющий, что `/internal/metrics` отвечает при недоступной БД; Uvicorn access-log отключён для чистого JSON-потока.

## Барьеры

CI проверяет код и тесты; CD — сборку/публикацию/деплой; Ansible — конфигурацию и firewall; CODEOWNERS/branch protection — ревью; Prometheus/Grafana — обнаружение; runbook — восстановление.
