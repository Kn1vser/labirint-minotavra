"""Логика теста и составление плана обучения.

Как работает тест:
  1. Начинаем с уровня A1 и задаём несколько вопросов этого уровня.
  2. Если правильных ответов достаточно — уровень пройден, идём на следующий.
  3. Если нет — тест заканчивается. Итоговый уровень = последний пройденный.
  4. Темы, в которых были ошибки, попадают в план как «слабые места».

Класс PlacementTest ничего не печатает и не читает с клавиатуры, поэтому его
можно подключить к любому интерфейсу: консоль, Telegram-бот, сайт, приложение.
"""

import math
import random

from .questions import (ALL_LEVELS, HOURS_TO_REACH, LEVEL_NAMES, LEVELS,
                        QUESTIONS, SKILLS, TOPICS)


class PlacementTest:
    def __init__(self, questions_per_level=6, pass_score=4, seed=None):
        """
        questions_per_level — сколько вопросов задавать на каждом уровне.
        pass_score          — сколько правильных ответов нужно, чтобы пройти уровень.
        seed                — число для random (одинаковый seed = одинаковые вопросы).
        """
        self.questions_per_level = questions_per_level
        self.pass_score = pass_score
        self.random = random.Random(seed)

        self.level_index = 0      # номер текущего уровня в LEVELS
        self.batch = []           # вопросы текущего уровня
        self.position = 0         # номер вопроса внутри batch
        self.current = None       # вопрос, который сейчас показан
        self.finished = False

        self.scores = {}          # {"A1": {"correct": 5, "total": 6}, ...}
        self.passed_levels = []   # уровни, которые пройдены
        self.mistakes = []        # ошибки — для разбора и плана обучения
        self.answered = 0

        self._start_level()

    # ---------- Публичные методы ----------

    def next_question(self):
        """Вернуть следующий вопрос (словарь) или None, если тест закончен.

        Варианты ответа уже перемешаны. Отвечать нужно номером варианта
        (с нуля) через метод answer().
        """
        if self.finished:
            return None

        question = self.batch[self.position]
        options = [question["answer"]] + question["wrong"]
        self.random.shuffle(options)

        self.current = {"question": question, "options": options}
        return {
            "number": self.answered + 1,
            "level": LEVELS[self.level_index],
            "text": question["text"],
            "options": options,
        }

    def answer(self, option_index):
        """Принять ответ. option_index — номер варианта (0, 1, 2, 3)
        или None, если пользователь выбрал «не знаю».
        Возвращает True, если ответ правильный.
        """
        if self.current is None:
            raise RuntimeError("Сначала вызовите next_question()")

        question = self.current["question"]
        options = self.current["options"]
        self.current = None

        if option_index is None:
            chosen = None
        elif 0 <= option_index < len(options):
            chosen = options[option_index]
        else:
            raise ValueError("Нет варианта с номером " + str(option_index))

        level = LEVELS[self.level_index]
        is_correct = chosen == question["answer"]

        self.answered += 1
        self.scores[level]["total"] += 1
        if is_correct:
            self.scores[level]["correct"] += 1
        else:
            self.mistakes.append({
                "level": level,
                "topic": question["topic"],
                "text": question["text"],
                "your_answer": chosen,
                "correct_answer": question["answer"],
                "explain": question["explain"],
            })

        self.position += 1
        self._check_level()
        return is_correct

    def is_finished(self):
        return self.finished

    def result(self):
        """Итог теста в виде словаря — его удобно сохранить в JSON."""
        if self.passed_levels:
            level = self.passed_levels[-1]
        else:
            level = "A0"

        correct = sum(s["correct"] for s in self.scores.values())

        return {
            "level": level,
            "level_name": LEVEL_NAMES[level],
            "answered": self.answered,
            "correct": correct,
            "scores": self.scores,
            "passed_levels": self.passed_levels,
            "weak_topics": self._weak_topics(),
            "mistakes": self.mistakes,
        }

    # ---------- Внутренние методы ----------

    def _start_level(self):
        level = LEVELS[self.level_index]
        pool = QUESTIONS[level]
        count = min(self.questions_per_level, len(pool))
        self.batch = self.random.sample(pool, count)
        self.position = 0
        self.scores[level] = {"correct": 0, "total": 0}

    def _check_level(self):
        """Решить, что делать дальше: продолжить уровень, перейти выше или закончить."""
        level = LEVELS[self.level_index]
        score = self.scores[level]
        wrong = score["total"] - score["correct"]
        allowed_wrong = len(self.batch) - self.pass_score

        # Ошибок уже больше, чем можно, — уровень точно не пройден, дальше не мучаем.
        if wrong > allowed_wrong:
            self.finished = True
            return

        # Вопросы уровня ещё остались.
        if self.position < len(self.batch):
            return

        # Уровень пройден.
        self.passed_levels.append(level)
        if self.level_index + 1 < len(LEVELS):
            self.level_index += 1
            self._start_level()
        else:
            self.finished = True

    def _weak_topics(self):
        """Темы с ошибками, без повторов, в порядке от простых к сложным."""
        topics = []
        for mistake in self.mistakes:
            if mistake["topic"] not in topics:
                topics.append(mistake["topic"])
        topics.sort(key=lambda t: ALL_LEVELS.index(TOPICS[t]["level"]))
        return topics


def build_learning_path(result, minutes_per_day=30):
    """Составить план обучения по результату теста.

    result          — словарь из PlacementTest.result()
    minutes_per_day — сколько минут в день человек готов заниматься

    План состоит из шагов:
      review — повторить темы своего уровня (и ниже), где были ошибки;
      learn  — новые темы следующего уровня (сначала те, где были ошибки).
    """
    level = result["level"]
    target = ALL_LEVELS[min(ALL_LEVELS.index(level) + 1, len(ALL_LEVELS) - 1)]
    level_number = ALL_LEVELS.index(level)
    weak = result["weak_topics"]

    steps = []

    # 1. Повторение: слабые темы текущего уровня и ниже.
    for topic in weak:
        if ALL_LEVELS.index(TOPICS[topic]["level"]) <= level_number:
            steps.append(_make_step("review", topic))

    # 2. Новый материал: темы целевого уровня, проблемные — первыми.
    target_topics = [t for t in TOPICS if TOPICS[t]["level"] == target]
    target_topics.sort(key=lambda t: t not in weak)
    for topic in target_topics:
        steps.append(_make_step("learn", topic))

    for number, step in enumerate(steps, start=1):
        step["step"] = number

    hours = HOURS_TO_REACH[target]
    weeks = math.ceil(hours * 60 / (minutes_per_day * 7))

    return {
        "current_level": level,
        "current_level_name": LEVEL_NAMES[level],
        "target_level": target,
        "target_level_name": LEVEL_NAMES[target],
        "minutes_per_day": minutes_per_day,
        "estimated_hours": hours,
        "estimated_weeks": weeks,
        "steps": steps,
        "skills": SKILLS[target],
    }


def _make_step(step_type, topic):
    info = TOPICS[topic]
    return {
        "type": step_type,
        "topic": topic,
        "level": info["level"],
        "title": info["title"],
        "description": info["description"],
    }
