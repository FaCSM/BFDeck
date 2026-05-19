"""Клиентское приложение для работы с RP2040 Custom HID устройством.

Позволяет принимать события от устройства и отправлять команды управления.
"""

import hid
import time
import threading
import json


class HIDClient:
    """Клиент для работы с RP2040 HID устройством."""

    # Event types (от устройства)
    EVENT_BUTTON_PRESS = 0x01
    EVENT_BUTTON_RELEASE = 0x02
    EVENT_ENCODER_DELTA = 0x03
    EVENT_CONFIG_CHUNK = 0x04
    EVENT_ENCODER_BTN_PRESS = 0x05
    EVENT_ENCODER_BTN_RELEASE = 0x06

    # Commands (к устройству)
    CMD_SET_LED_SINGLE = 0x10
    CMD_SET_LED_ALL = 0x11
    CMD_SET_LED_PATTERN = 0x12
    CMD_REQUEST_CONFIG = 0x20
    CMD_SAVE_CONFIG = 0x21
    CMD_GET_PATTERNS = 0x30

    # Стандартные VID/PID для RP2040
    VENDOR_ID = 0x2E8A
    PRODUCT_ID = 0x0005

    def __init__(self, vid=None, pid=None):
        """Инициализирует клиент.

        Args:
            vid (int): Vendor ID устройства.
            pid (int): Product ID устройства.
        """
        self.vid = vid or self.VENDOR_ID
        self.pid = pid or self.PRODUCT_ID
        self.device = None
        self.running = False
        self.config_buffer = {}
        self.patterns_buffer = ""

    def connect(self):
        """Подключается к HID устройству.

        Returns:
            bool: True если подключено успешно.
        """
        try:
            print(f"Searching for device (VID:0x{self.vid:04X}, PID:0x{self.pid:04X})...")

            # Поиск устройств
            devices = hid.enumerate(self.vid, self.pid)

            if not devices:
                print("Device not found!")
                print("\nAvailable HID devices:")
                all_devices = hid.enumerate()
                for dev in all_devices:
                    print(f"  VID:0x{dev['vendor_id']:04X} PID:0x{dev['product_id']:04X} - {dev['product_string']}")
                return False

            # Выбираем первое устройство
            target = devices[0]
            print(f"Found: {target['product_string']}")
            print(f"  Manufacturer: {target['manufacturer_string']}")

            # Открываем устройство
            self.device = hid.device()
            self.device.open_path(target['path'])
            self.device.set_nonblocking(1)

            print("✓ Connected!\n")
            return True

        except Exception as e:
            print(f"✗ Connection error: {e}")
            return False

    def disconnect(self):
        """Отключается от устройства."""
        if self.device:
            self.device.close()
            print("Disconnected")

    def send_command(self, cmd, *params):
        """Отправляет команду на устройство.

        Args:
            cmd (int): Код команды.
            *params: Параметры команды.

        Returns:
            bool: True если отправлено успешно.
        """
        if not self.device:
            print("Device not connected!")
            return False

        try:
            report = bytearray(65)
            report[0] = 0x00  # Report ID
            report[1] = cmd

            # Копируем параметры
            for i, param in enumerate(params):
                if i + 2 < 65:
                    report[i + 2] = param & 0xFF

            # DEBUG: Показываем что отправляем
            print(f"[CLIENT] Sending command: 0x{cmd:02X}")
            print(f"[CLIENT] Report bytes: {' '.join(f'{b:02X}' for b in report[:8])}")

            self.device.write(bytes(report))
            return True

        except Exception as e:
            print(f"✗ Send error: {e}")
            return False

    def read_events(self):
        """Читает события от устройства (для потока)."""
        print("Listening for events... (Ctrl+C to stop)\n")
        print("-" * 60)

        self.running = True

        while self.running:
            try:
                data = self.device.read(65, timeout_ms=100)

                if data and len(data) > 1 and data[1] > 0:
                    self._decode_event(data)

            except Exception as e:
                print(f"Read error: {e}")
                break

            time.sleep(0.01)

    def _decode_event(self, data):
        """Декодирует событие от устройства.

        Args:
            data (bytes): Данные репорта.
        """
        event_type = data[1]
        # DEBUG: Показываем первые несколько байт
        # print(f"[DEBUG] Event type: 0x{event_type:02X}, data: {' '.join(f'{b:02X}' for b in data[2:8])}")

        if event_type == self.EVENT_BUTTON_PRESS:
            pin = data[2]
            print(f"[BUTTON] Pin {pin} PRESSED")

        elif event_type == self.EVENT_BUTTON_RELEASE:
            pin = data[2]
            print(f"[BUTTON] Pin {pin} RELEASED")

        elif event_type == self.EVENT_ENCODER_DELTA:
            enc_id = data[2]
            # Конвертируем unsigned в signed int8
            delta = data[3] if data[3] < 128 else data[3] - 256
            print(f"[ENCODER] Encoder {enc_id} delta: {delta:+d}")

        elif event_type == self.EVENT_ENCODER_BTN_PRESS:
            enc_id = data[2]
            print(f"[ENCODER] Encoder {enc_id} button PRESSED")

        elif event_type == self.EVENT_ENCODER_BTN_RELEASE:
            enc_id = data[2]
            print(f"[ENCODER] Encoder {enc_id} button RELEASED")

        elif event_type == self.EVENT_CONFIG_CHUNK:
            offset_hi = data[2]
            offset_lo = data[3]

            print(f"[DEBUG] CONFIG_CHUNK: offset_hi=0x{offset_hi:02X}, offset_lo=0x{offset_lo:02X}")

            # Проверяем специальные маркеры
            if offset_hi == 0xFF and offset_lo == 0xFF:
                # Конец конфига
                print("[DEBUG] Final marker received")
                self._process_config_complete()
            elif offset_hi == 0xFE and offset_lo == 0xFE:
                # Список паттернов
                patterns_data = bytes(data[4:]).decode('utf-8').rstrip('\x00')
                self.patterns_buffer = patterns_data
                print(f"[PATTERNS] {patterns_data}")
            else:
                # Chunk конфига
                offset = (offset_hi << 8) | offset_lo
                chunk = bytes(data[4:]).decode('utf-8').rstrip('\x00')
                print(f"[DEBUG] Received chunk at offset {offset}, length {len(chunk)}")
                self.config_buffer[offset] = chunk

    def _process_config_complete(self):
        """Обрабатывает полученный конфиг."""
        if not self.config_buffer:
            print("[CONFIG] Empty config received")
            return

        # Собираем chunks по порядку
        offsets = sorted(self.config_buffer.keys())
        config_str = ''.join(self.config_buffer[off] for off in offsets)
        self.config_buffer = {}

        try:
            config = json.loads(config_str)
            print("[CONFIG] Received:")
            # Форматированный вывод конфига
            config_str_formatted = json.dumps(config)
            print(config_str_formatted)
        except Exception as e:
            print(f"[CONFIG] Parse error: {e}")
            print(f"Raw data: {config_str[:200]}")

    # ===== Команды управления =====

    def led_single(self, idx, r, g, b):
        """Устанавливает цвет одного LED.

        Args:
            idx (int): Индекс LED.
            r, g, b (int): Компоненты цвета (0-255).
        """
        print(f"→ Set LED {idx} to RGB({r}, {g}, {b})")
        self.send_command(self.CMD_SET_LED_SINGLE, idx, r, g, b)

    def led_all(self, r, g, b):
        """Устанавливает цвет всех LED.

        Args:
            r, g, b (int): Компоненты цвета (0-255).
        """
        print(f"→ Set all LEDs to RGB({r}, {g}, {b})")
        self.send_command(self.CMD_SET_LED_ALL, r, g, b)

    def led_pattern(self, pattern_id, speed, brightness):
        """Устанавливает паттерн анимации.

        Args:
            pattern_id (int): ID паттерна.
            speed (int): Скорость (0-255).
            brightness (int): Яркость (0-255).
        """
        print(f"→ Set pattern {pattern_id} (speed={speed}, brightness={brightness})")
        self.send_command(self.CMD_SET_LED_PATTERN, pattern_id, speed, brightness)

    def request_config(self):
        """Запрашивает конфигурацию с устройства."""
        print("→ Requesting config...")
        self.config_buffer = {}
        self.send_command(self.CMD_REQUEST_CONFIG)

    def save_config(self, config_path):
        """Загружает конфиг из файла и отправляет на устройство.

        Args:
            config_path (str): Путь к файлу конфигурации.
        """
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config_str = f.read()

            print(f"→ Sending config from {config_path}...")

            # Отправляем конфиг (до 62 байт за раз)
            config_bytes = config_str.encode('utf-8')

            if len(config_bytes) > 62:
                print("Warning: config too large, truncating to 62 bytes")
                config_bytes = config_bytes[:62]

            self.send_command(self.CMD_SAVE_CONFIG, *config_bytes)
            print("✓ Config sent (device will reboot)")

        except Exception as e:
            print(f"✗ Error: {e}")

    def get_patterns(self):
        """Запрашивает список паттернов."""
        print("→ Requesting patterns...")
        self.patterns_buffer = ""
        self.send_command(self.CMD_GET_PATTERNS)


def interactive_mode(client):
    """Интерактивный режим работы с устройством.

    Args:
        client (HIDClient): Клиент устройства.
    """
    print("\n" + "=" * 60)
    print("Interactive Mode")
    print("=" * 60)
    print("Commands:")
    print("  led <idx> <r> <g> <b>       - Set single LED color")
    print("  led_all <r> <g> <b>         - Set all LEDs color")
    print("  pattern <id> <spd> <bri>    - Set LED pattern")
    print("  get_config                  - Request config from device")
    print("  save_config <file.json>     - Upload config to device")
    print("  patterns                    - Get available patterns")
    print("  help                        - Show this help")
    print("  quit                        - Exit")
    print()

    while client.running:
        try:
            user_input = input(">>> ").strip()

            if not user_input:
                continue

            parts = user_input.split()
            cmd = parts[0].lower()

            if cmd == 'quit' or cmd == 'exit':
                client.running = False
                break

            elif cmd == 'help':
                print("Commands: led, led_all, pattern, get_config, save_config, patterns, quit")

            elif cmd == 'led' and len(parts) >= 5:
                idx = int(parts[1])
                r = int(parts[2])
                g = int(parts[3])
                b = int(parts[4])
                client.led_single(idx, r, g, b)

            elif cmd == 'led_all' and len(parts) >= 4:
                r = int(parts[1])
                g = int(parts[2])
                b = int(parts[3])
                client.led_all(r, g, b)

            elif cmd == 'pattern' and len(parts) >= 4:
                pattern_id = int(parts[1])
                speed = int(parts[2])
                brightness = int(parts[3])
                client.led_pattern(pattern_id, speed, brightness)

            elif cmd == 'get_config':
                client.request_config()

            elif cmd == 'save_config' and len(parts) >= 2:
                client.save_config(parts[1])

            elif cmd == 'patterns':
                client.get_patterns()

            else:
                print("Unknown command. Type 'help' for available commands.")

        except KeyboardInterrupt:
            print("\n\nExiting...")
            client.running = False
            break

        except Exception as e:
            print(f"Error: {e}")


def main():
    """Главная функция."""
    print("=" * 60)
    print("RP2040 Custom HID Client")
    print("=" * 60)
    print()

    # Создаём клиент
    client = HIDClient()

    # Подключаемся
    if not client.connect():
        return

    try:
        # Запускаем поток чтения событий
        read_thread = threading.Thread(target=client.read_events, daemon=True)
        read_thread.start()

        # Даём время на запуск потока
        time.sleep(0.5)

        # Интерактивный режим
        interactive_mode(client)

    finally:
        client.running = False
        client.disconnect()


if __name__ == "__main__":
    main()

