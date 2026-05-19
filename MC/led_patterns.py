"""Модуль управления LED лентой с поддержкой паттернов.

Управляет NeoPixel лентой и реализует различные эффекты.
"""

from machine import Pin

try:
    import neopixel
except ImportError:
    print("Warning: neopixel not available")
    neopixel = None


class LEDController:
    """Контроллер для управления LED лентой.

    Поддерживает установку цвета отдельных LED, всей ленты и анимационные паттерны.
    """

    # Доступные паттерны
    PATTERN_OFF = 0
    PATTERN_STATIC = 1
    PATTERN_RAINBOW = 2
    PATTERN_BREATHE = 3

    PATTERN_NAMES = ["off", "static", "rainbow", "breathe"]

    def __init__(self, pin, count):
        """Инициализирует контроллер LED ленты.

        Args:
            pin (int): Номер пина подключения ленты.
            count (int): Количество LED в ленте.
        """
        self.count = count
        self.pattern_id = self.PATTERN_STATIC
        self.speed = 50  # Скорость анимации (0-255)
        self.brightness = 128  # Яркость (0-255)
        self.tick = 0  # Счётчик для анимации

        if neopixel:
            self.np = neopixel.NeoPixel(Pin(pin), count)
            # Инициализация: выключаем все LED
            self.set_all(0, 0, 0)
        else:
            self.np = None
            print("LED strip disabled: neopixel not available")

    def _apply_brightness(self, r, g, b):
        """Применяет яркость к цвету.

        Args:
            r, g, b (int): Компоненты цвета (0-255).

        Returns:
            tuple: (r, g, b) с применённой яркостью.
        """
        return (
            (r * self.brightness) // 255,
            (g * self.brightness) // 255,
            (b * self.brightness) // 255
        )

    def set_color(self, idx, r, g, b):
        """Устанавливает цвет отдельного LED.

        Args:
            idx (int): Индекс LED (0 до count-1).
            r, g, b (int): Компоненты цвета (0-255).
        """
        if not self.np or idx >= self.count:
            return

        color = self._apply_brightness(r, g, b)
        self.np[idx] = color
        self.np.write()

    def set_all(self, r, g, b):
        """Устанавливает цвет всей ленты.

        Args:
            r, g, b (int): Компоненты цвета (0-255).
        """
        if not self.np:
            return

        color = self._apply_brightness(r, g, b)
        for i in range(self.count):
            self.np[i] = color
        self.np.write()

    def set_pattern(self, pattern_id, speed, brightness):
        """Устанавливает паттерн анимации.

        Args:
            pattern_id (int): ID паттерна (PATTERN_*).
            speed (int): Скорость анимации (0-255).
            brightness (int): Яркость (0-255).
        """
        self.pattern_id = pattern_id
        self.speed = speed
        self.brightness = brightness
        self.tick = 0

        # Если паттерн OFF, сразу выключаем
        if pattern_id == self.PATTERN_OFF:
            self.set_all(0, 0, 0)

    def update(self):
        """Обновляет анимацию LED ленты.

        Должно вызываться периодически из таймера (например каждые 50ms).
        """
        if not self.np:
            return

        self.tick += 1

        if self.pattern_id == self.PATTERN_OFF:
            # Паттерн OFF: выключить все
            if self.tick == 1:  # Выключаем только один раз
                self.set_all(0, 0, 0)

        elif self.pattern_id == self.PATTERN_STATIC:
            # Паттерн STATIC: не меняем цвета
            pass

        elif self.pattern_id == self.PATTERN_RAINBOW:
            # TODO: Реализовать эффект радуги
            # Заглушка: мигание красным
            pass

        elif self.pattern_id == self.PATTERN_BREATHE:
            # TODO: Реализовать эффект дыхания
            # Заглушка: мигание синим
            pass

    def off(self):
        """Выключает всю ленту."""
        self.set_pattern(self.PATTERN_OFF, 0, 0)

    @staticmethod
    def get_pattern_names():
        """Возвращает список имён паттернов.

        Returns:
            list: Список строк с именами паттернов.
        """
        return LEDController.PATTERN_NAMES.copy()

