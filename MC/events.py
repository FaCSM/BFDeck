"""
Модуль управления очередью событий.
"""

class deque:
    """
    Простая реализация deque с поддержкой maxlen.
    """

    def __init__(self, maxlen=None):
        """
        Инициализирует deque.
        """
        self._data = []
        self._maxlen = maxlen

    def append(self, item):
        """
        Добавляет элемент в конец очереди.
        """
        self._data.append(item)
        if self._maxlen and len(self._data) > self._maxlen:
            self._data.pop(0)

    def popleft(self):
        """
        Извлекает элемент из начала очереди.
        """
        if self._data:
            return self._data.pop(0)
        raise IndexError("pop from empty deque")

    def __len__(self):
        """
        Возвращает размер очереди.
        """
        return len(self._data)


class EventQueue:
    """
    Очередь событий с фиксированным размером.
    При переполнении старые события отбрасываются.
    """

    # Event types
    EVENT_BUTTON_PRESS = 0x01
    EVENT_BUTTON_RELEASE = 0x02
    EVENT_ENCODER_DELTA = 0x03
    EVENT_CONFIG_CHUNK = 0x04
    EVENT_ENCODER_BTN_PRESS = 0x05
    EVENT_ENCODER_BTN_RELEASE = 0x06

    def __init__(self, maxlen=20):
        """
        Инициализирует очередь событий.
        """
        self._queue = deque(maxlen=maxlen)

    def push(self, event_type, data1, data2=0):
        """
        Добавляет событие в очередь.
        """
        self._queue.append((event_type, data1, data2))

    def pop(self):
        """
        Извлекает событие из очереди.
        """
        try:
            return self._queue.popleft()
        except IndexError:
            return None

    def is_empty(self):
        """
        Проверяет пустая ли очередь.
        """
        return len(self._queue) == 0

    def size(self):
        """
        Возвращает текущий размер очереди.
        """
        return len(self._queue)

