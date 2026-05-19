"""Main файл для МК RB2040
"""

#импорт
from micropython import const
import time
import machine
from machine import Pin, Timer
import json
try:
    import usb.device
    from usb.device.hid import HIDInterface
except ImportError:
    print("ERROR: usb.device not found!")
    usb = None

import config_manager
from events import EventQueue
from encoder import RotaryEncoder
from led_patterns import LEDController


class CustomHIDInterface(HIDInterface):
    """
    Кастомный HID интерфейс для обмена данными между МК и ПК. Использует 64-байтные отчеты для приема команд от ПК.
    """
    def __init__(self, on_command_callback):
        """

        """
        super().__init__(
            self._get_report_descriptor(),
            set_report_buf=bytearray(64),
            protocol=0x00,
            interface_str="BFDeck HID Interface",
        )
        self.on_command_callback = on_command_callback

    def _get_report_descriptor(self):
        """
        Возвращает дескриптор HID репорта для Raw HID (64 байта).
        """
        return bytes([
            0x06, 0x00, 0xFF,  # Usage Page (Vendor Defined)
            0x09, 0x01,        # Usage (Vendor Defined)
            0xA1, 0x01,        # Collection (Application)
            0x15, 0x00,        #   Logical Minimum (0)
            0x26, 0xFF, 0x00,  #   Logical Maximum (255)
            0x75, 0x08,        #   Report Size (8 bits)
            0x95, 0x40,        #   Report Count (64 bytes)
            0x09, 0x01,        #   Usage (Vendor Defined)
            0x81, 0x02,        #   Input (Data, Var, Abs)
            0x09, 0x01,        #   Usage (Vendor Defined)
            0x91, 0x02,        #   Output (Data, Var, Abs)
            0xC0               # End Collection
        ])

    def on_set_report(self, report_data, report_id, report_type):
        """
        Обработчик входящих Output reports от ПК.
        """
        print("CustomHIDInterface: on_set_report: id=%d, type=%d, len=%d" % (report_id, report_type, len(report_data)))
        data_hex = ' '.join('%02X' % x for x in report_data[:8])
        print("CustomHIDInterface: Data: " + data_hex)
        if self.on_command_callback:
            self.on_command_callback(report_data)

class HIDDevice:
    """
    Main HID класс
    """
    CMD_SET_LED_SINGLE = 0x10
    CMD_SET_LED_ALL = 0x11
    CMD_SET_LED_PATTERN = 0x12
    CMD_REQUEST_CONFIG = 0x20
    CMD_SAVE_CONFIG = 0x21
    CMD_GET_PATTERNS = 0x30

    def __init__(self):
        """
        Инициализация устройства: загрузка конфига, настройка кнопок, энкодеров, LED и HID интерфейса.
        """
        print("HIDDevice: BFDeck initializing...")

        #получение конфига
        self.config = config_manager.load_config()
        #инициализация
        self.event_queue = EventQueue(maxlen=20)
        self.buttons = {}
        self.button_states = {}  # Состояния кнопок
        self.encoders = {}
        self.encoder_button_pin = None
        self.led_controller = None
        self.hid = None

        #дебаунс кнопок
        self.last_trigger = {}
        self.debounce_ms = self.config.get("debounce_ms", 50)

        #флаги
        self.pending_send_config = False
        self.pending_send_patterns = False

        # Инит компонентов
        self._init_buttons()
        self._init_encoders()
        self._init_led()
        self._init_hid()

        print("HIDDevice: BFDeck initialized successfully.")

    def _init_buttons(self):
        """
        Инициализация кнопок на основе конфига. Настройка пинов и прерываний.
        """
        enabled_pins = config_manager.get_enabled_buttons(self.config)
        print("HIDDevice: _init_buttons: Initializing buttons on pins: %s" % enabled_pins)

        for pin_num in enabled_pins:

            pin = Pin(pin_num, Pin.IN, Pin.PULL_DOWN)
            self.buttons[pin_num] = pin
            self.last_trigger[pin_num] = 0
            self.button_states[pin_num] = 0

            pin.irq(trigger=Pin.IRQ_RISING | Pin.IRQ_FALLING, handler=self._on_button_change)

    def _on_button_change(self, pin):
        """
        Обработка изменения состояния кнопки. Реализует дебаунс и добавляет события в очередь.
        """
        current_time = time.ticks_ms()
        pin_id = None

        for pin_num, p in self.buttons.items():
            if p == pin:
                pin_id = pin_num
                break
        if pin_id is None:
            print("HIDDevice: _on_button_change: Unknown pin triggered")
            return
        if time.ticks_diff(current_time, self.last_trigger.get(pin_id,0)) < self.debounce_ms:
            return
        self.last_trigger[pin_id] = current_time

        state = pin.value()

        if state:
            self.event_queue.push(EventQueue.EVENT_BUTTON_PRESS, pin_id)
        else:
            self.event_queue.push(EventQueue.EVENT_BUTTON_RELEASE, pin_id)

    def _init_encoders(self):
        """
        Инициализация энкодеров на основе конфига. Настройка пинов и таймера для опроса.
        """
        poll_ms = self.config.get('encoder_poll_ms', 1)
        filter_threshold = self.config.get('encoder_filter_threshold', 2)

        # Энкодер 1
        enc1_cfg = config_manager.get_encoder_cfg(self.config, 1)
        if enc1_cfg:
            print(f"HIDDevice: _init_encoders: Initializing encoder 1: pins {enc1_cfg['pin_a']}, {enc1_cfg['pin_b']}")
            self.encoders[1] = RotaryEncoder(
                enc1_cfg['pin_a'],
                enc1_cfg['pin_b'],
                filter_threshold
            )

        # Энкодер 2
        enc2_cfg = config_manager.get_encoder_cfg(self.config, 2)
        if enc2_cfg:
            print(f"HIDDevice: _init_encoders: Initializing encoder 2: pins {enc2_cfg['pin_a']}, {enc2_cfg['pin_b']}")
            self.encoders[2] = RotaryEncoder(
                enc2_cfg['pin_a'],
                enc2_cfg['pin_b'],
                filter_threshold
            )

            # Кнопка энкодера 2
            if 'pin_btn' in enc2_cfg:
                btn_pin = enc2_cfg['pin_btn']
                print(f"HIDDevice: _init_encoders: Initializing encoder button: pin {btn_pin}")
                self.encoder_button_pin = Pin(btn_pin, Pin.IN, Pin.PULL_DOWN)
                self.last_trigger[f'enc_btn_{btn_pin}'] = 0

                self.encoder_button_pin.irq(
                    trigger=Pin.IRQ_RISING,
                    handler=self._on_encoder_button_press
                )
                self.encoder_button_pin.irq(
                    trigger=Pin.IRQ_FALLING,
                    handler=self._on_encoder_button_release
                )

        # Таймер для опроса энкодеров
        if self.encoders:
            self.encoder_timer = Timer()
            self.encoder_timer.init(
                period=poll_ms,
                mode=Timer.PERIODIC,
                callback=self._poll_encoders
            )

    def _on_encoder_button_press(self, pin):
        """
        Обработчик нажатия кнопки энкодера.
        """
        current_time = time.ticks_ms()
        key = f'enc_btn_{pin}'

        if time.ticks_diff(current_time, self.last_trigger.get(key, 0)) < self.debounce_ms:
            return

        self.last_trigger[key] = current_time
        self.event_queue.push(EventQueue.EVENT_ENCODER_BTN_PRESS, 2)

    def _on_encoder_button_release(self, pin):
        """
        Обработчик отпускания кнопки энкодера.
        """
        current_time = time.ticks_ms()
        key = f'enc_btn_{pin}'

        if time.ticks_diff(current_time, self.last_trigger.get(key, 0)) < self.debounce_ms:
            return

        self.last_trigger[key] = current_time
        self.event_queue.push(EventQueue.EVENT_ENCODER_BTN_RELEASE, 2)

    def _poll_encoders(self, timer):
        """
        Опрос энкодеров. Вызывается таймером. Получает дельту от каждого энкодера и добавляет события в очередь.
        """
        for enc_id, encoder in self.encoders.items():
            encoder.poll()
            delta = encoder.get_delta()
            if delta != 0:
                self.event_queue.push(EventQueue.EVENT_ENCODER_DELTA, enc_id, delta)

    def _init_led(self):
        led_cfg = config_manager.get_led_cfg(self.config)
        if led_cfg:
            print(f"HIDDevice: _init_led: Initializing LED strip: pin {led_cfg['pin']}, count {led_cfg['count']}")
            self.led_controller = LEDController(led_cfg['pin'], led_cfg['count'])

            # Таймер для обновления LED анимации
            led_update_ms = self.config.get('led_update_ms', 50)
            self.led_timer = Timer()
            self.led_timer.init(
                period=led_update_ms,
                mode=Timer.PERIODIC,
                callback=self._update_led
            )

    def _update_led(self):
        """Таймер для обновления LED анимации. Вызывается периодически. Вызывает метод update у LED контроллера."""
        if self.led_controller:
            self.led_controller.update()

    def _init_hid(self):
        """
        Инициализирует HID интерфейс
        """
        if not usb:
            print("HIDDevice: _init_hid: USB support not available, HID interface will not be initialized.")
            return

        print("HIDDevice: _init_hid: Initializing HID interface")
        self.hid = CustomHIDInterface(self._on_command_received)
        usb.device.get().init(self.hid, builtin_driver=True)
        print("HIDDevice: _init_hid: HID interface initialized successfully, wait connecting to host...")

        while not self.hid.is_open():
            time.sleep_ms(100)

        print("HIDDevice: _init_hid: Host connected, HID interface is open.")

    def _on_command_received(self, report_data):
        """
        Обработка команд от ПК.
        """
        print("HIDDevice: _on_command_received: [CMD] called, len=%d" % len(report_data))

        if len(report_data) < 1:
            print("HIDDevice: _on_command_received: Invalid report length")
            return

        cmd = report_data[0]
        print("HIDDevice: _on_command_received: Command ID: 0x%02X" % cmd)

        # Команды управления LED
        if cmd == self.CMD_SET_LED_SINGLE and len(report_data) >= 5:
            if self.led_controller:
                idx = report_data[1]
                r = report_data[2]
                g = report_data[3]
                b = report_data[4]
                self.led_controller.set_color(idx, r, g, b)

        elif cmd == self.CMD_SET_LED_ALL and len(report_data) >= 4:
            if self.led_controller:
                r = report_data[1]
                g = report_data[2]
                b = report_data[3]
                self.led_controller.set_all(r, g, b)

        elif cmd == self.CMD_SET_LED_PATTERN and len(report_data) >= 4:
            if self.led_controller:
                pattern_id = report_data[1]
                speed = report_data[2]
                brightness = report_data[3]
                self.led_controller.set_pattern(pattern_id, speed, brightness)

        # Команды работы с конфигом
        elif cmd == self.CMD_REQUEST_CONFIG:
            print("HIDDevice: _on_command_received: REQUEST_CONFIG matched!")
            self.pending_send_config = True

        elif cmd == self.CMD_SAVE_CONFIG:
            print("HIDDevice: _on_command_received: SAVE_CONFIG matched!")
            self._receive_config(report_data[1:])

        elif cmd == self.CMD_GET_PATTERNS:
            print("HIDDevice: _on_command_received: GET_PATTERNS matched!")
            self.pending_send_patterns = True

        else:
            print("HIDDevice: _on_command_received: Unknown: 0x%02X" % cmd)

    def _send_config(self):
        """
        Отправляет конфигурацию по чанкам.
        """
        print("HIDDevice: _send_config: Sending config...")
        try:
            with open('config.json', 'r') as f:
                config_str = f.read()

            print(f"HIDDevice: _send_config: Config length: {len(config_str)} bytes")

            offset = 0
            chunk_size = 60

            while offset < len(config_str):
                chunk = config_str[offset:offset + chunk_size]
                report = bytearray(64)
                report[0] = 0x00
                report[1] = EventQueue.EVENT_CONFIG_CHUNK
                report[2] = (offset >> 8) & 0xFF  # offset high byte
                report[3] = offset & 0xFF  # offset low byte

                chunk_bytes = chunk.encode('utf-8')
                report[4:4 + len(chunk_bytes)] = chunk_bytes

                print(f"HIDDevice: _send_config: Sending chunk at offset {offset}, size {len(chunk_bytes)}")
                self.hid.send_report(bytes(report))
                time.sleep_ms(10)

                offset += chunk_size

            # Отправляем финальный пустой chunk (маркер конца)
            print("HIDDevice: _send_config: Sending final marker")
            report = bytearray(64)
            report[0] = 0x00
            report[1] = EventQueue.EVENT_CONFIG_CHUNK
            report[2] = 0xFF
            report[3] = 0xFF
            self.hid.send_report(bytes(report))
            print("HIDDevice: _send_config: Config sent successfully")

        except Exception as e:
            print(f"HIDDevice: _send_config: Error sending config: {e}")

    def _receive_config(self, data):
        """
        Получение конфига от ПК. Собирает чанки и сохраняет в файл.
        """
        try:
            # Убираем trailing нули
            config_str = data.decode('utf-8').rstrip('\x00')

            if not config_str:
                return

            # Парсим JSON
            new_config = json.loads(config_str)

            # Сохраняем
            if config_manager.save_config(new_config):
                print("HIDDevice: _receive_config: Config saved, rebooting...")
                time.sleep_ms(500)
                machine.soft_reset()

        except Exception as e:
            print(f"HIDDevice: _receive_config: Error receiving config: {e}")

    def _send_patterns(self):
        """
        Отправляет список доступных паттернов.
        """
        patterns = LEDController.get_pattern_names()
        patterns_str = ','.join(patterns)

        report = bytearray(64)
        report[0] = 0x00
        report[1] = EventQueue.EVENT_CONFIG_CHUNK
        report[2] = 0xFE  # Специальный маркер для паттернов
        report[3] = 0xFE

        patterns_bytes = patterns_str.encode('utf-8')
        report[4:4+len(patterns_bytes)] = patterns_bytes

        self.hid.send_report(bytes(report))

    def run(self):
        """
        Главный цикл обработчика событий.
        """
        print("HIDDevice: run: Starting main loop...")


        while True:
            # Проверка отложенных действий
            if self.pending_send_config:
                self.pending_send_config = False
                self._send_config()

            if self.pending_send_patterns:
                self.pending_send_patterns = False
                self._send_patterns()

            # Обработка событий из очереди
            if not self.event_queue.is_empty():
                event = self.event_queue.pop()
                if event:
                    self._send_event(event)

            time.sleep_ms(5)
            time.sleep_ms(5)

    def _send_event(self, event):
        """
        Отправляет событие на ПК через HID.
        """
        if not self.hid or not self.hid.is_open():
            return

        event_type, data1, data2 = event

        report = bytearray(64)
        report[0] = 0x00
        report[1] = event_type
        report[2] = data1 & 0xFF

        # Конвертируем signed int8 для энкодеров
        if event_type == EventQueue.EVENT_ENCODER_DELTA:
            if data2 < 0:
                report[3] = (data2 + 256) & 0xFF
            else:
                report[3] = data2 & 0xFF
        else:
            report[3] = data2 & 0xFF

        self.hid.send_report(bytes(report))

def main():
    try:
        device = HIDDevice()
        device.run()
    except Exception as e:
        print(f"main: Fatal error: {e}")
        import sys
        sys.print_exception(e)


if __name__ == "__main__":
    main()
