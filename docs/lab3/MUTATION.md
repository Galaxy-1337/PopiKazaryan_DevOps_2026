# ЛР3. Mutation testing

## Команда

```bash
make mutate
```

Запускается скрипт `scripts/mutation_check.py`. Он по очереди меняет одно условие
в исходном коде, запускает соответствующий тест и обязательно восстанавливает файл.

## Мутанты

| Файл | Было | Стало | Тест |
|---|---|---|---|
| `app/services.py` | `taken >= section.capacity` | `taken > section.capacity` | `test_section_capacity_is_enforced` |
| `app/services.py` | `score >= 6` | `score > 6` | `test_thesis_score_six_is_accepted` |
| `app/schemas.py` | `value < starts_on` | `value <= starts_on` | `test_conference_single_day_is_allowed` |

## Результат

Все три мутанта убиты: соответствующие тесты падают при изменении условия.

## Граничные тесты

Дополнительно добавлены проверки:

- однодневная конференция (`starts_on == ends_on`);
- вместимость секции: `1` и `1000` допустимы, `0` и `1001` отклоняются;
- оценка тезисов `6` принимает работу.

## Защита

Если преподаватель изменит условие в `app/services.py` или `app/schemas.py`,
затронутый тест должен упасть. Скрипт показывает, что тесты действительно
реагируют на изменение логики, а не только на синтаксис.
