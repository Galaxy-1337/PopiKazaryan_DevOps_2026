# ЛР5. Чек-лист

| № | Задание | Статус | Подтверждение |
|---|---|---|---|
| 1 | Выбрать систему CI | выполнено | GitHub Actions; обоснование в `CI.md` |
| 2 | Подключить репозиторий к CI и registry | выполнено | GitHub Actions, GHCR |
| 3 | Триггеры push, pull request, main | выполнено | `on.push`, `on.pull_request`, push в `main` |
| 4 | Перенести локальные команды | выполнено | jobs style/tests/migrations/backup/security/container |
| 5 | Разделить pipeline на этапы | выполнено | 8 jobs, включая build и publish |
| 6 | Все проверки в DinD | выполнено | сервис `docker:27.1.1-dind` во всех jobs |
| 7 | Отдельная тестовая БД | выполнено | `data/ci.db`, `data/ci-migrations.db`, `data/smoke.db` |
| 8 | Сохранять отчёты | выполнено | artifacts test-reports, security-reports, trivy-report, conference-image |
| 9 | Кэширование зависимостей | выполнено | `actions/cache`, `.pip-cache` |
| 10 | Тег образа по commit SHA | выполнено | `ghcr.io/...:<GITHUB_SHA>` |
| 11 | Запрет публикации при ошибке | выполнено | `build` needs все проверки, `publish` needs build |
| 12 | Секреты в защищённых переменных | выполнено | GitHub Actions secrets |
| 13 | Поиск секретов, зависимостей, образа | выполнено | `secret_scan`, `pip-audit`, `trivy` |
| 14 | Защита критических файлов | выполнено | `.github/CODEOWNERS` и правила ветки |
| 15 | Защита через CODEOWNERS | выполнено | `CODEOWNERS` + branch protection |
| 16 | Демонстрация успеха и падения | выполнено | успешный run и отдельные сценарии проверок |
