"""
Модуль для работы с энкодерами с использованием Gray-code.
"""

from machine import Pin

class RotaryEncoder:
    """
Класс для работы с инкрементальным энкодером.
    """
    # Lookup-таблица для Gray-code декодирования
    GRAY_TABLE = {
        0b0000: 0,  # 00 -> 00: нет изменения
        0b0001: 1,  # 00 -> 01: CW
        0b0010: -1,  # 00 -> 10: CCW
        0b0011: 0,  # 00 -> 11: недопустимый переход
        0b0100: -1,  # 01 -> 00: CCW
        0b0101: 0,  # 01 -> 01: нет изменения
        0b0110: 0,  # 01 -> 10: недопустимый переход
        0b0111: 1,  # 01 -> 11: CW
        0b1000: 1,  # 10 -> 00: CW
        0b1001: 0,  # 10 -> 01: недопустимый переход
        0b1010: 0,  # 10 -> 10: нет изменения
        0b1011: -1,  # 10 -> 11: CCW
        0b1100: 0,  # 11 -> 00: недопустимый переход
        0b1101: -1,  # 11 -> 01: CCW
        0b1110: 1,  # 11 -> 10: CW
        0b1111: 0,  # 11 -> 11: нет изменения
    }

    def __init__(self, pin_a, pin_b, filter_threshold=2):
    """
    Инициализирует энкодер.
    """
        self.pin_a = Pin(pin_a, Pin.IN, Pin.PULL_UP)
        self.pin_b = Pin(pin_b, Pin.IN, Pin.PULL_UP)
        self.filter_threshold = filter_threshold

        # Инициализация состояния (инвертируем из-за PULL_UP)
        a = not self.pin_a.value()
        b = not self.pin_b.value()
        self.prev_state = (a << 1) | b

        self.delta = 0

        self.filter_count = 0
        self.last_direction = 0

    def poll(self):
        """
        Опрашивает энкодер и обновляет дельту вращения.
        """
        a = not self.pin_a.value()
        b = not self.pin_b.value()
        curr_state = (a << 1) | b

        # Формируем ключ для lookup-таблицы
        state_key = (self.prev_state << 2) | curr_state

        # Получаем направление из таблицы
        step = self.GRAY_TABLE.get(state_key, 0)

        if step != 0:
            # Фильтр дребезга: проверяем согласованность направления
            if step == self.last_direction:
                self.filter_count += 1
                if self.filter_count >= self.filter_threshold:
                    # Дребезг отфильтрован, добавляем к дельте
                    self.delta += step
                    self.filter_count = 0
            else:
                # Направление изменилось, сбрасываем счётчик
                self.filter_count = 1
                self.last_direction = step

        # Сохраняем текущее состояние
        self.prev_state = curr_state


def get_delta(self):
    """
    Возвращает накопленную дельту и сбрасывает её.
    """
    # Обрезаем до int8 диапазона
    result = max(-127, min(127, self.delta))
    self.delta = 0
    return result


def reset(self):
    """
    Сбрасывает состояние энкодера.
    """
    a = not self.pin_a.value()
    b = not self.pin_b.value()
    self.prev_state = (a << 1) | b
    self.delta = 0
    self.filter_count = 0
    self.last_direction = 0

