"""Тест на определение уровня английского (A0–C1) и план обучения.

Пример:
    from english_test import PlacementTest, build_learning_path

    test = PlacementTest()
    while not test.is_finished():
        q = test.next_question()
        test.answer(0)              # номер варианта, который выбрал пользователь
    result = test.result()
    plan = build_learning_path(result, minutes_per_day=30)
"""

from .placement import PlacementTest, build_learning_path

__all__ = ["PlacementTest", "build_learning_path"]
