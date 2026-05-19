"""Примеры интеграции RP2040 HID устройства с приложением.

Этот файл содержит примеры использования hid_client для интеграции
с вашим основным приложением (например, Tkinter GUI).
"""

import hid
import threading
import time
import json
from typing import Callable, Optional


class RP2040Device:
    """Упрощённый класс для интеграции с приложением."""

    def __init__(self,
                 on_button_press: Optional[Callable[[int], None]] = None,
                 on_button_release: Optional[Callable[[int], None]] = None,
                 on_encoder_rotate: Optional[Callable[[int, int], None]] = None,
                 on_encoder_button: Optional[Callable[[int, bool], None]] = None,
                 on_config_received: Optional[Callable[[dict], None]] = None,
                 on_patterns_received: Optional[Callable[[str], None]] = None):
        """Инициализирует устройство с callback'ами.

        Args:
            on_button_press: Callback для нажатия кнопки (pin)
            on_button_release: Callback для отпускания кнопки (pin)
            on_encoder_rotate: Callback для вращения энкодера (enc_id, delta)
            on_encoder_button: Callback для кнопки энкодера (enc_id, pressed)
        """
        self.device = None
        self.running = False
        self.read_thread = None

        # Callbacks
        self.on_button_press = on_button_press
        self.on_button_release = on_button_release
        self.on_encoder_rotate = on_encoder_rotate
        self.on_encoder_button = on_encoder_button
        self.on_config_received = on_config_received
        self.on_patterns_received = on_patterns_received

        # Event types
        self.EVENT_BUTTON_PRESS = 0x01
        self.EVENT_BUTTON_RELEASE = 0x02
        self.EVENT_ENCODER_DELTA = 0x03
        self.EVENT_CONFIG_CHUNK = 0x04
        self.EVENT_ENCODER_BTN_PRESS = 0x05
        self.EVENT_ENCODER_BTN_RELEASE = 0x06

        # Commands
        self.CMD_SET_LED_SINGLE = 0x10
        self.CMD_SET_LED_ALL = 0x11
        self.CMD_SET_LED_PATTERN = 0x12
        self.CMD_REQUEST_CONFIG = 0x20
        self.CMD_GET_PATTERNS = 0x30

        self.config_buffer = {}
        self.patterns_buffer = ""

    def connect(self, vid=0x2E8A, pid=0x0005) -> bool:
        """Подключается к устройству.

        Returns:
            bool: True если успешно подключено.
        """
        try:
            devices = hid.enumerate(vid, pid)
            if not devices:
                print("RP2040 device not found")
                return False

            self.device = hid.device()
            self.device.open_path(devices[0]['path'])
            self.device.set_nonblocking(1)

            print("RP2040 connected!")
            return True
        except Exception as e:
            print(f"Connection error: {e}")
            return False

    def start_listening(self):
        """Запускает поток чтения событий."""
        if not self.device:
            return

        self.running = True
        self.read_thread = threading.Thread(target=self._read_loop, daemon=True)
        self.read_thread.start()

    def stop_listening(self):
        """Останавливает поток чтения."""
        self.running = False
        if self.read_thread:
            self.read_thread.join(timeout=1.0)

    def disconnect(self):
        """Отключается от устройства."""
        self.stop_listening()
        if self.device:
            self.device.close()
            self.device = None

    def _read_loop(self):
        """Цикл чтения событий (в отдельном потоке)."""
        while self.running:
            try:
                data = self.device.read(65, timeout_ms=100)
                if data and len(data) > 1 and data[1] > 0:
                    self._handle_event(data)
            except Exception as e:
                if self.running:  # Только если не остановлено намеренно
                    print(f"Read error: {e}")
                break
            time.sleep(0.01)

    def _handle_event(self, data):
        """Обрабатывает событие от устройства."""
        event_type = data[1]

        if event_type == self.EVENT_BUTTON_PRESS:
            pin = data[2]
            if self.on_button_press:
                self.on_button_press(pin)

        elif event_type == self.EVENT_BUTTON_RELEASE:
            pin = data[2]
            if self.on_button_release:
                self.on_button_release(pin)

        elif event_type == self.EVENT_ENCODER_DELTA:
            enc_id = data[2]
            delta = data[3] if data[3] < 128 else data[3] - 256
            if self.on_encoder_rotate:
                self.on_encoder_rotate(enc_id, delta)

        elif event_type == self.EVENT_ENCODER_BTN_PRESS:
            enc_id = data[2]
            if self.on_encoder_button:
                self.on_encoder_button(enc_id, True)

        elif event_type == self.EVENT_ENCODER_BTN_RELEASE:
            enc_id = data[2]
            if self.on_encoder_button:
                self.on_encoder_button(enc_id, False)

        elif event_type == self.EVENT_CONFIG_CHUNK:
            offset_hi = data[2]
            offset_lo = data[3]

            if offset_hi == 0xFF and offset_lo == 0xFF:
                self._process_config_complete()
            elif offset_hi == 0xFE and offset_lo == 0xFE:
                patterns_data = bytes(data[4:]).decode('utf-8', errors='ignore').rstrip('\x00')
                self.patterns_buffer = patterns_data
                if self.on_patterns_received:
                    self.on_patterns_received(patterns_data)
            else:
                offset = (offset_hi << 8) | offset_lo
                chunk = bytes(data[4:]).decode('utf-8', errors='ignore').rstrip('\x00')
                self.config_buffer[offset] = chunk

    def _process_config_complete(self):
        """Собирает и парсит JSON конфигурации после получения всех чанков."""
        if not self.config_buffer:
            return

        offsets = sorted(self.config_buffer.keys())
        config_str = ''.join(self.config_buffer[off] for off in offsets)
        self.config_buffer = {}

        try:
            config = json.loads(config_str)
            if self.on_config_received:
                self.on_config_received(config)
        except Exception as e:
            print(f"Config parse error: {e}")

    def _send_command(self, cmd, *params):
        """Отправляет команду на устройство."""
        if not self.device:
            return False

        try:
            report = bytearray(65)
            report[0] = 0x00
            report[1] = cmd
            for i, param in enumerate(params):
                if i + 2 < 65:
                    report[i + 2] = param & 0xFF
            self.device.write(bytes(report))
            return True
        except Exception as e:
            print(f"Send error: {e}")
            return False

    # Простые команды управления LED

    def set_led(self, idx: int, r: int, g: int, b: int):
        """Устанавливает цвет одного LED."""
        self._send_command(self.CMD_SET_LED_SINGLE, idx, r, g, b)

    def set_all_leds(self, r: int, g: int, b: int):
        """Устанавливает цвет всех LED."""
        self._send_command(self.CMD_SET_LED_ALL, r, g, b)

    def set_pattern(self, pattern_id: int, speed: int = 50, brightness: int = 128):
        """Устанавливает паттерн анимации."""
        self._send_command(self.CMD_SET_LED_PATTERN, pattern_id, speed, brightness)

    def request_config(self):
        """Запрашивает конфигурацию с устройства."""
        self.config_buffer = {}
        self._send_command(self.CMD_REQUEST_CONFIG)

    def get_patterns(self):
        """Запрашивает список доступных LED паттернов."""
        self.patterns_buffer = ""
        self._send_command(self.CMD_GET_PATTERNS)


# ===== ПРИМЕР 1: Простое консольное приложение =====

def example_console():
    """Простой пример: вывод событий в консоль."""

    def on_button(pin):
        print(f"Button {pin} pressed!")

    def on_encoder(enc_id, delta):
        print(f"Encoder {enc_id} rotated: {delta:+d}")

    device = RP2040Device(
        on_button_press=on_button,
        on_encoder_rotate=on_encoder
    )

    if device.connect():
        device.start_listening()

        # Установить LED в красный
        device.set_all_leds(255, 0, 0)
        time.sleep(1)

        # Выключить
        device.set_all_leds(0, 0, 0)

        try:
            while True:
                time.sleep(0.1)
        except KeyboardInterrupt:
            pass

        device.disconnect()


# ===== ПРИМЕР 2: Интеграция с Tkinter =====

def example_tkinter():
    """Пример интеграции с Tkinter GUI."""
    import tkinter as tk

    root = tk.Tk()
    root.title("RP2040 HID Example")
    root.geometry("400x300")

    # Label для отображения событий
    status_label = tk.Label(root, text="Waiting for events...", font=("Arial", 14))
    status_label.pack(pady=20)

    # Счётчик для энкодера
    counter = tk.IntVar(value=0)
    counter_label = tk.Label(root, textvariable=counter, font=("Arial", 24))
    counter_label.pack(pady=20)

    # Callbacks
    def on_button_press(pin):
        status_label.config(text=f"Button {pin} PRESSED", fg="green")
        root.after(500, lambda: status_label.config(text="Waiting...", fg="black"))

    def on_encoder_rotate(enc_id, delta):
        current = counter.get()
        counter.set(current + delta)
        status_label.config(text=f"Encoder {enc_id}: {delta:+d}", fg="blue")

    # Подключение устройства
    device = RP2040Device(
        on_button_press=on_button_press,
        on_encoder_rotate=on_encoder_rotate
    )

    if device.connect():
        device.start_listening()

        # Кнопки управления LED
        led_frame = tk.Frame(root)
        led_frame.pack(pady=20)

        tk.Button(
            led_frame,
            text="Red",
            bg="red",
            command=lambda: device.set_all_leds(255, 0, 0)
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            led_frame,
            text="Green",
            bg="green",
            command=lambda: device.set_all_leds(0, 255, 0)
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            led_frame,
            text="Blue",
            bg="blue",
            command=lambda: device.set_all_leds(0, 0, 255)
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            led_frame,
            text="Off",
            command=lambda: device.set_all_leds(0, 0, 0)
        ).pack(side=tk.LEFT, padx=5)

        def on_closing():
            device.disconnect()
            root.destroy()

        root.protocol("WM_DELETE_WINDOW", on_closing)
        root.mainloop()
    else:
        print("Failed to connect to device")
        root.destroy()


# ===== ПРИМЕР 3: Привязка к действиям =====

def example_actions():
    """Пример привязки кнопок к конкретным действиям."""

    # Карта действий для кнопок
    button_actions = {
        0: lambda: print("Action: Play/Pause"),
        1: lambda: print("Action: Next track"),
        2: lambda: print("Action: Previous track"),
        3: lambda: print("Action: Volume up"),
        4: lambda: print("Action: Volume down"),
    }

    # Карта действий для энкодеров
    encoder_actions = {
        1: lambda delta: print(f"Action: Scroll {delta} lines"),
        2: lambda delta: print(f"Action: Adjust volume {delta:+d}"),
    }

    def on_button_press(pin):
        action = button_actions.get(pin)
        if action:
            action()

    def on_encoder_rotate(enc_id, delta):
        action = encoder_actions.get(enc_id)
        if action:
            action(delta)

    device = RP2040Device(
        on_button_press=on_button_press,
        on_encoder_rotate=on_encoder_rotate
    )

    if device.connect():
        device.start_listening()
        print("Device ready! Press buttons or rotate encoders...")
        print("Press Ctrl+C to exit")

        try:
            while True:
                time.sleep(0.1)
        except KeyboardInterrupt:
            pass

        device.disconnect()


if __name__ == "__main__":
    print("RP2040 Integration Examples")
    print("=" * 50)
    print("1. Console example")
    print("2. Tkinter GUI example")
    print("3. Action binding example")
    print()

    choice = input("Select example (1-3): ").strip()

    if choice == "1":
        example_console()
    elif choice == "2":
        example_tkinter()
    elif choice == "3":
        example_actions()
    else:
        print("Invalid choice")

