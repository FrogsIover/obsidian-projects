# 📊 Воронка лидов — дашборд

> Каждый лид = отдельный файл в `Leads/inbox/` по шаблону `_Template-Lead.md`.
> Статусы: `new → contacted → replied → call → proposal → won / lost`

## Активные лиды (нужно действие)
```dataview
TABLE platform AS "Площадка", status AS "Статус", next_step AS "След. шаг", next_date AS "Когда"
FROM "Leads/inbox"
WHERE type = "lead" AND status != "won" AND status != "lost"
SORT next_date ASC
```

## Воронка по стадиям
```dataview
TABLE length(rows) AS "Кол-во"
FROM "Leads/inbox"
WHERE type = "lead"
GROUP BY status
```

## Выиграно
```dataview
LIST
FROM "Leads/inbox"
WHERE type = "lead" AND status = "won"
```

---
**Примечание:** блоки `dataview` работают, если установить плагин Dataview.
Без него — просто открывай папку `Leads/inbox/` и смотри файлы (в свойствах виден статус).
