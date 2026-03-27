# Yandex Forms → Telegram daily digest via GitHub Actions

Этот репозиторий раз в день читает ответы из Yandex Forms и отправляет один общий список в Telegram.

## Что нужно подготовить

1. Yandex Form с полями:
   - `Инициатор`
   - `Краткая задача / проблема`
2. OAuth-токен Яндекса с правом `forms:read`
3. `SURVEY_ID` формы
4. Telegram bot token
5. Telegram chat ID

## Какие GitHub Secrets создать

- `FORMS_OAUTH_TOKEN`
- `SURVEY_ID`
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`

## Как поменять режим отчета

Файл workflow содержит переменную:

- `DIGEST_SCOPE: 'today'` — только записи за текущий день
- `DIGEST_SCOPE: 'all'` — общий накопительный список

## Как поменять время

В `.github/workflows/daily-digest.yml` сейчас стоит:

```yaml
schedule:
  - cron: '30 16 * * *'
    timezone: 'Europe/Moscow'
```

Это запуск каждый день в 16:30 по Москве.

## Локальный тест

```bash
pip install -r requirements.txt
export FORMS_OAUTH_TOKEN=...
export SURVEY_ID=...
export TELEGRAM_BOT_TOKEN=...
export TELEGRAM_CHAT_ID=...
python daily_digest.py
```

## Что делает скрипт

- забирает ответы формы через Yandex Forms API
- сортирует записи по времени создания
- собирает один список
- отправляет его в Telegram
- если сообщение длиннее лимита Telegram, разбивает его на части
