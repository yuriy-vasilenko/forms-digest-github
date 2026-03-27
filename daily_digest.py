import os
from datetime import datetime
from zoneinfo import ZoneInfo
import requests

FORMS_PUBLIC_API_HOST = "https://api.forms.yandex.net"

FORMS_OAUTH_TOKEN = os.environ["FORMS_OAUTH_TOKEN"]
SURVEY_ID = os.environ["SURVEY_ID"]
TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
TELEGRAM_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

# Настройки
TIMEZONE = os.getenv("TIMEZONE", "Europe/Moscow")
FIELD_INITIATOR = os.getenv("FIELD_INITIATOR", "Инициатор")
FIELD_TASK = os.getenv("FIELD_TASK", "Краткая задача / проблема")
DIGEST_SCOPE = os.getenv("DIGEST_SCOPE", "today").strip().lower()  # today | all
TITLE_PREFIX = os.getenv("TITLE_PREFIX", "Список задач")


def get_value(item):
    value = item.get("value")
    if value is None:
        return ""
    if isinstance(value, list):
        parts = []
        for x in value:
            if isinstance(x, dict):
                parts.append(x.get("label") or x.get("value") or str(x))
            else:
                parts.append(str(x))
        return ", ".join(parts)
    return str(value)


def fetch_answers(survey_id: str, page_size: int = 100):
    headers = {"Authorization": f"OAuth {FORMS_OAUTH_TOKEN}"}
    path = f"/v1/surveys/{survey_id}/answers?page_size={page_size}"

    columns = None
    answers = []

    while True:
        url = f"{FORMS_PUBLIC_API_HOST}{path}"
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        result = response.json()

        if columns is None:
            columns = result.get("columns") or []

        answers.extend(result.get("answers") or [])

        next_page = result.get("next")
        if not next_page:
            break

        path = next_page.get("next_url")
        if not path:
            break

    return columns, answers


def parse_created(value: str, tz: ZoneInfo) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(tz)


def build_report() -> str:
    tz = ZoneInfo(TIMEZONE)
    columns, answers = fetch_answers(SURVEY_ID)
    col_texts = [c.get("text", "") for c in columns]

    try:
        idx_initiator = col_texts.index(FIELD_INITIATOR)
        idx_task = col_texts.index(FIELD_TASK)
    except ValueError as exc:
        raise RuntimeError(
            f"Не найдено поле формы. Проверьте названия переменных: {FIELD_INITIATOR!r} и {FIELD_TASK!r}. "
            f"Сейчас API видит такие колонки: {col_texts}"
        ) from exc

    rows = []
    today = datetime.now(tz).date()

    for answer in answers:
        created = parse_created(answer["created"], tz)
        if DIGEST_SCOPE == "today" and created.date() != today:
            continue

        data = answer.get("data") or []
        values = [get_value(item) for item in data]

        initiator = values[idx_initiator].strip() if idx_initiator < len(values) else ""
        task = values[idx_task].strip() if idx_task < len(values) else ""

        if not initiator and not task:
            continue

        rows.append({
            "created": created,
            "initiator": initiator,
            "task": task,
        })

    rows.sort(key=lambda x: x["created"])

    date_suffix = datetime.now(tz).strftime("%d.%m.%Y")
    title = f"{TITLE_PREFIX} на {date_suffix}" if DIGEST_SCOPE == "today" else f"{TITLE_PREFIX} — общий список"
    lines = [title, ""]

    if not rows:
        lines.append("Записей нет.")
        return "\n".join(lines)

    for i, row in enumerate(rows, 1):
        lines.append(f"{i}. {row['initiator']} — {row['task']}")

    return "\n".join(lines)


def split_message(text: str, limit: int = 4096):
    parts = []
    current = []

    for line in text.splitlines():
        candidate_lines = current + [line]
        candidate = "\n".join(candidate_lines).strip()
        if len(candidate) <= limit:
            current.append(line)
        else:
            if current:
                parts.append("\n".join(current).strip())
            current = [line]

    if current:
        parts.append("\n".join(current).strip())

    return parts


def send_to_telegram(text: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    for part in split_message(text):
        response = requests.post(
            url,
            json={
                "chat_id": TELEGRAM_CHAT_ID,
                "text": part,
            },
            timeout=30,
        )
        response.raise_for_status()


def main():
    report = build_report()
    send_to_telegram(report)
    print("Отчет отправлен")


if __name__ == "__main__":
    main()
