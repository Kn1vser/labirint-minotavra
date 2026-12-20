"""Консольная версия теста. Запуск из корня проекта:

    python -m english_test
"""

import json

from . import PlacementTest, build_learning_path

RESULT_FILE = "english_test_result.json"


def ask_minutes():
    text = input("Сколько минут в день готовы заниматься? (Enter — 30): ").strip()
    if text.isdigit() and int(text) > 0:
        return int(text)
    return 30


def ask_option(count):
    """Спрашивать, пока не введут номер варианта. 0 — «не знаю»."""
    while True:
        text = input("Ваш ответ (1-" + str(count) + ", 0 — не знаю): ").strip()
        if text.isdigit() and 0 <= int(text) <= count:
            number = int(text)
            if number == 0:
                return None
            return number - 1
        print("Введите число от 0 до", count)


def main():
    print("=== Тест на уровень английского ===")
    print("Выберите слово, которое подходит вместо ___.")
    print("Если не знаете ответ — вводите 0, не угадывайте: так план будет точнее.\n")

    minutes = ask_minutes()
    test = PlacementTest()

    while not test.is_finished():
        q = test.next_question()
        print("\nВопрос", q["number"], "(уровень " + q["level"] + ")")
        print("  " + q["text"])
        for i, option in enumerate(q["options"], start=1):
            print("   ", i, "-", option)
        test.answer(ask_option(len(q["options"])))

    result = test.result()
    plan = build_learning_path(result, minutes_per_day=minutes)

    print("\n=== Результат ===")
    print("Ваш уровень:", result["level"], "—", result["level_name"])
    print("Правильных ответов:", result["correct"], "из", result["answered"])
    for level, score in result["scores"].items():
        print("  ", level + ":", score["correct"], "/", score["total"])

    if result["mistakes"]:
        print("\n=== Разбор ошибок ===")
        for m in result["mistakes"]:
            print("-", m["text"].replace("___", m["correct_answer"]))
            print("   ваш ответ:", m["your_answer"] or "не знаю")
            print("   ", m["explain"])

    print("\n=== Ваш план обучения ===")
    print("Цель:", plan["target_level"], "—", plan["target_level_name"])
    print("Примерно", plan["estimated_hours"], "часов, это около",
          plan["estimated_weeks"], "недель при", minutes, "мин. в день.\n")
    for step in plan["steps"]:
        mark = "Повторить" if step["type"] == "review" else "Изучить"
        print(str(step["step"]) + ".", mark + ":", step["title"], "(" + step["level"] + ")")
        print("    ", step["description"])

    print("\nНавыки для тренировки:")
    for skill in plan["skills"]:
        print("  •", skill)

    with open(RESULT_FILE, "w", encoding="utf-8") as f:
        json.dump({"result": result, "plan": plan}, f, ensure_ascii=False, indent=2)
    print("\nРезультат сохранён в", RESULT_FILE)


if __name__ == "__main__":
    main()
