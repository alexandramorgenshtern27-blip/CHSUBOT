import json
import re
from datetime import datetime
from pathlib import Path

SOURCE_FILE = "Расписание.txt"
TARGET_FILE = "manual_schedule.json"

DATE_RE = re.compile(r"^\d{2}\.\d{2}\.\d{4}$")
TIME_RE = re.compile(r"^\d{2}:\d{2}\s*-\s*\d{2}:\d{2}$")

TYPE_MAP = {
    "Л": "Лекция",
    "П": "Практические занятия",
    "З": "Зачет",
    "Э": "Экзамен",
    "ИКР": "Индивидуальная контактная работа",
}


def is_address_line(text: str) -> bool:
    return (
        text.startswith("пр-кт ")
        or text.startswith("ул. ")
        or text.startswith("пер. ")
        or text.startswith("наб. ")
    )


def parse_lessons(raw_lines: list[str]) -> list[dict]:
    lines = [line.strip() for line in raw_lines]
    lines = [line for line in lines if line and line != "В начало"]

    lessons: list[dict] = []
    i = 0
    while i < len(lines):
        if not DATE_RE.match(lines[i]):
            i += 1
            continue

        # Минимальная длина блока записи.
        if i + 7 >= len(lines):
            break

        date = lines[i]
        # i+1 это день недели, не используем.
        time_range = lines[i + 2]
        lesson_type_raw = lines[i + 3]
        discipline = lines[i + 4]
        cursor = i + 5

        # В дампе иногда дисциплина задублирована.
        if cursor < len(lines) and lines[cursor] == discipline:
            cursor += 1

        if not TIME_RE.match(time_range):
            i += 1
            continue

        # Адрес обычно сразу после дисциплины.
        address = lines[cursor] if cursor < len(lines) else ""
        if not is_address_line(address):
            # Если структура сдвинулась, пробуем найти ближайшую похожую строку адреса.
            found_address = ""
            for j in range(cursor, min(cursor + 4, len(lines))):
                if is_address_line(lines[j]):
                    found_address = lines[j]
                    cursor = j
                    break
            address = found_address

        classroom = lines[cursor + 1] if cursor + 1 < len(lines) else "—"
        teacher = lines[cursor + 2] if cursor + 2 < len(lines) else "-"

        start_time, end_time = [part.strip() for part in time_range.split("-")]
        teachers = {}
        if teacher and teacher != "-":
            teachers = {"0": {"fio": teacher}}

        lessons.append(
            {
                "date": date,
                "startTime": start_time,
                "endTime": end_time,
                "discipline": discipline,
                "groupType": TYPE_MAP.get(lesson_type_raw, lesson_type_raw),
                "address": address,
                "classroom": classroom,
                "teachers": teachers,
            }
        )

        # Следующая запись начинается с новой даты.
        i = cursor + 3

    # Удалим точные дубли.
    unique = {}
    for lesson in lessons:
        key = (
            lesson["date"],
            lesson["startTime"],
            lesson["endTime"],
            lesson["discipline"],
            lesson["classroom"],
            lesson["groupType"],
        )
        unique[key] = lesson

    result = list(unique.values())
    result.sort(
        key=lambda x: (
            datetime.strptime(x["date"], "%d.%m.%Y"),
            x["startTime"],
            x["discipline"],
        )
    )
    return result


def main() -> None:
    source = Path(__file__).with_name(SOURCE_FILE)
    target = Path(__file__).with_name(TARGET_FILE)

    if not source.exists():
        raise FileNotFoundError(f"Не найден файл: {source.name}")

    raw_lines = source.read_text(encoding="utf-8").splitlines()
    lessons = parse_lessons(raw_lines)

    target.write_text(
        json.dumps({"lessons": lessons}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Готово: {len(lessons)} записей сохранено в {target.name}")


if __name__ == "__main__":
    main()
