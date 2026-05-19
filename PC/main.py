"""BFDeck - Графический интерфейс для управления RP2040 Custom HID устройством."""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import queue
import colorsys
import math
from pathlib import Path
from typing import Optional, Dict, Any
from integration_examples import RP2040Device


class BFDeckApp:
    """Главное приложение BFDeck."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("BFDeck APP")

        # Настройка размера окна
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        window_width = int(screen_width * 2 / 3)
        window_height = int(screen_height * 2 / 3)
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        root.geometry(f"{window_width}x{window_height}+{x}+{y}")
        root.minsize(1000, 700)

        # Путь к файлу настроек приложения
        self.settings_file = Path(__file__).parent / "app_settings.json"
        self.last_profile_path: Optional[str] = None

        # Состояние приложения
        self.device: Optional[RP2040Device] = None
        self.device_config: Optional[Dict[str, Any]] = None
        self.selected_element: Optional[Dict[str, Any]] = None  # {'type': 'button'/'encoder', 'index': int}
        self.button_assignments: Dict[int, Dict[str, Any]] = {}  # pin -> assignment
        self.encoder_assignments: Dict[int, Dict[str, Any]] = {}  # enc_id -> assignment
        self.current_language = 'ru'
        self.current_led_rgb = (255, 0, 0)
        self._brightness_job = None
        self._awaiting_config = False
        self._color_wheel_image = None
        self._encoder_image = None

        # Загрузка настроек приложения
        self._load_app_settings()

        # Переводы
        self.translations = {
            'ru': {
                'title': 'BFDeck APP',
                'global_settings': 'Глобальные настройки',
                'device_status': 'Статус устройства',
                'connected': 'Подключено',
                'disconnected': 'Не подключено',
                'connect': 'Подключить',
                'disconnect': 'Отключить',
                'led_control': 'Управление подсветкой',
                'mode': 'Режим',
                'brightness': 'Яркость',
                'language': 'Язык',
                'profiles': 'Управление профилями',
                'load_profile': 'Загрузить профиль',
                'save_profile': 'Сохранить профиль',
                'sync': 'Синхронизировать',
                'info': 'Информация',
                'element_settings': 'Настройки элемента',
                'buttons': 'Кнопки',
                'encoders': 'Энкодеры',
                'button': 'Кнопка',
                'encoder': 'Энкодер',
                'led': 'Подсветка',
                'mode_label': 'Режим:',
                'brightness_label': 'Яркость:',
                'colors_label': 'Цвета:',
                'apply_rgb': 'Применить RGB',
                'color_wheel': 'Цветовое колесо',
                'profiles_hint': 'Сохранение назначений кнопок в файл',
                'default_settings_title': 'Выберите элемент для настройки',
                'default_settings_subtitle': 'Кликните на кнопку или энкодер ниже',
                'no_buttons': 'Подключите устройство\nдля отображения кнопок',
                'configure': 'Настроить',
                'button_title': 'Кнопка',
                'pin': 'пин',
                'action_type': 'Тип действия:',
                'params': 'Параметры:',
                'params_hint': 'Например: Ctrl+C, Volume_Up',
                'apply': 'Применить',
                'current_assignment': 'Текущее назначение',
                'unassigned': 'Не назначено',
                'encoder_title': 'Энкодер',
                'cw_title': 'По часовой (CW)',
                'ccw_title': 'Против часовой (CCW)',
                'encoder_button': 'Кнопка',
                'select_profile': 'Выберите профиль',
                'save_profile_title': 'Сохранить профиль',
                'success': 'Успех',
                'load_ok': 'Профиль успешно загружен',
                'save_ok': 'Профиль успешно сохранен',
                'error': 'Ошибка',
                'load_error': 'Не удалось загрузить профиль:\n{error}',
                'save_error': 'Не удалось сохранить профиль:\n{error}',
                'device_connect_error': 'Не удалось подключиться к устройству',
                'color_wheel_title': 'Color Wheel',
                'rgb_int_error': 'RGB значения должны быть целыми числами 0..255',
                'rgb_range_error': 'RGB значения должны быть в диапазоне 0..255',
            },
            'en': {
                'title': 'BFDeck APP',
                'global_settings': 'Global Settings',
                'device_status': 'Device Status',
                'connected': 'Connected',
                'disconnected': 'Disconnected',
                'connect': 'Connect',
                'disconnect': 'Disconnect',
                'led_control': 'LED Control',
                'mode': 'Mode',
                'brightness': 'Brightness',
                'language': 'Language',
                'profiles': 'Profile Management',
                'load_profile': 'Load Profile',
                'save_profile': 'Save Profile',
                'sync': 'Synchronize',
                'info': 'Information',
                'element_settings': 'Element Settings',
                'buttons': 'Buttons',
                'encoders': 'Encoders',
                'button': 'Button',
                'encoder': 'Encoder',
                'led': 'LED Strip',
                'mode_label': 'Mode:',
                'brightness_label': 'Brightness:',
                'colors_label': 'Colors:',
                'apply_rgb': 'Apply RGB',
                'color_wheel': 'Color Wheel',
                'profiles_hint': 'Save button assignments to a file',
                'default_settings_title': 'Select an element to configure',
                'default_settings_subtitle': 'Click a button or encoder below',
                'no_buttons': 'Connect the device\nto display buttons',
                'configure': 'Configure',
                'button_title': 'Button',
                'pin': 'pin',
                'action_type': 'Action type:',
                'params': 'Parameters:',
                'params_hint': 'Example: Ctrl+C, Volume_Up',
                'apply': 'Apply',
                'current_assignment': 'Current assignment',
                'unassigned': 'Unassigned',
                'encoder_title': 'Encoder',
                'cw_title': 'Clockwise (CW)',
                'ccw_title': 'Counter-clockwise (CCW)',
                'encoder_button': 'Button',
                'select_profile': 'Select profile',
                'save_profile_title': 'Save profile',
                'success': 'Success',
                'load_ok': 'Profile loaded successfully',
                'save_ok': 'Profile saved successfully',
                'error': 'Error',
                'load_error': 'Failed to load profile:\n{error}',
                'save_error': 'Failed to save profile:\n{error}',
                'device_connect_error': 'Failed to connect to device',
                'color_wheel_title': 'Color Wheel',
                'rgb_int_error': 'RGB values must be integers 0..255',
                'rgb_range_error': 'RGB values must be in range 0..255',
            }
        }

        # Очередь событий для thread-safe передачи из HID потока
        self.event_queue = queue.Queue()

        # Настройка темной темы
        self.setup_theme()

        # Создание UI
        self.create_ui()

        # Запуск обработки событий
        self._process_events()

        # Автоматическое подключение при запуске
        self.root.after(500, self.try_connect)

    def _process_events(self):
        """Обрабатывает события из очереди в главном потоке."""
        try:
            while True:
                event = self.event_queue.get_nowait()
                event_type = event[0]

                if event_type == 'button_release':
                    self._handle_button_release(event[1])
                elif event_type == 'encoder_rotate':
                    self._handle_encoder_rotate(event[1], event[2])
                elif event_type == 'encoder_button':
                    self._handle_encoder_button(event[1], event[2])
                elif event_type == 'config_received':
                    self._apply_device_config(event[1])
                elif event_type == 'patterns_received':
                    self.log_info(f"Паттерны устройства: {event[1]}")
        except queue.Empty:
            pass

        # Повторяем каждые 10 мс
        self.root.after(10, self._process_events)

    def _load_app_settings(self):
        """Загрузка настроек приложения."""
        try:
            if self.settings_file.exists():
                with open(self.settings_file, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
                self.last_profile_path = settings.get('last_profile')
                self.current_language = settings.get('language', 'ru')
        except Exception:
            pass

    def _save_app_settings(self):
        """Сохранение настроек приложения."""
        try:
            settings = {
                'last_profile': self.last_profile_path,
                'language': self.current_language
            }
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(settings, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def _load_last_profile(self):
        """Загрузка последнего использованного профиля."""
        if self.last_profile_path and Path(self.last_profile_path).exists():
            try:
                with open(self.last_profile_path, 'r', encoding='utf-8') as f:
                    profile = json.load(f)

                self.button_assignments = profile.get('button_assignments', {})
                self.encoder_assignments = profile.get('encoder_assignments', {})

                # Конвертируем ключи обратно в int
                self.button_assignments = {int(k): v for k, v in self.button_assignments.items()}
                self.encoder_assignments = {int(k): v for k, v in self.encoder_assignments.items()}

                self.log_info(f"Профиль загружен: {Path(self.last_profile_path).name}")
            except Exception as e:
                self.log_info(f"⚠ Не удалось загрузить последний профиль: {e}")

    def tr(self, key: str) -> str:
        """Получить перевод для ключа."""
        return self.translations[self.current_language].get(key, key)

    def setup_theme(self):
        """Настройка темной темы."""
        style = ttk.Style()
        style.theme_use('clam')

        # Цвета темной темы
        bg_dark = '#2b2b2b'
        bg_medium = '#3c3f41'
        bg_light = '#4e5254'
        fg_color = '#bbbbbb'
        select_color = '#4a88c7'

        style.configure('TFrame', background=bg_dark)
        style.configure('TLabel', background=bg_dark, foreground=fg_color)
        style.configure('TLabelframe', background=bg_dark, foreground=fg_color, borderwidth=1)
        style.configure('TLabelframe.Label', background=bg_dark, foreground=fg_color)
        style.configure('TButton', background=bg_medium, foreground=fg_color, borderwidth=0, padding=6)
        style.map('TButton', background=[('active', bg_light), ('pressed', select_color)])
        style.configure('TNotebook', background=bg_dark, borderwidth=0)
        style.configure('TNotebook.Tab', background=bg_medium, foreground=fg_color, padding=[10, 5])
        style.map('TNotebook.Tab', background=[('selected', bg_light)])

        self.root.configure(bg=bg_dark)

        # Сохраняем цвета для использования
        self.colors = {
            'bg_dark': bg_dark,
            'bg_medium': bg_medium,
            'bg_light': bg_light,
            'fg_color': fg_color,
            'select_color': select_color,
            'success': '#4caf50',
            'error': '#f44336',
        }

    def create_ui(self):
        """Создание пользовательского интерфейса."""
        # Основной контейнер
        main_container = ttk.Frame(self.root, padding="10")
        main_container.grid(row=0, column=0, sticky="nsew")
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        # Левая панель (35%)
        left_panel = ttk.Frame(main_container)
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        main_container.grid_columnconfigure(0, weight=35, minsize=300)
        main_container.grid_rowconfigure(0, weight=1)

        # Правая панель (65%)
        right_panel = ttk.Frame(main_container)
        right_panel.grid(row=0, column=1, sticky="nsew")
        main_container.grid_columnconfigure(1, weight=65)

        # Создание содержимого панелей
        self.create_left_panel(left_panel)
        self.create_right_panel(right_panel)

    def create_left_panel(self, parent: ttk.Frame):
        """Создание левой панели с глобальными настройками."""
        # Статус устройства
        status_frame = ttk.LabelFrame(parent, text=self.tr('device_status'), padding="10")
        status_frame.pack(fill="x", pady=(0, 10))

        status_container = ttk.Frame(status_frame)
        status_container.pack(fill="x")

        self.status_indicator = tk.Canvas(status_container, width=12, height=12,
                                          bg=self.colors['bg_dark'], highlightthickness=0)
        self.status_indicator.pack(side="left", padx=(0, 8))
        self.status_circle = self.status_indicator.create_oval(2, 2, 10, 10,
                                                                fill=self.colors['error'], outline="")

        self.status_label = ttk.Label(status_container, text=self.tr('disconnected'))
        self.status_label.pack(side="left")

        self.connect_btn = ttk.Button(status_frame, text=self.tr('connect'),
                                      command=self.try_connect)
        self.connect_btn.pack(fill="x", pady=(10, 0))

        # Управление подсветкой
        self.led_frame = ttk.LabelFrame(parent, text=self.tr('led_control'), padding="8")
        self.led_frame.pack(fill="x", pady=(0, 10))
        self.led_frame.pack_forget()  # Скрыто по умолчанию

        # Режим и яркость в одну строку
        controls_row = ttk.Frame(self.led_frame)
        controls_row.pack(fill="x", pady=(0, 8))

        # Режим (левая колонка)
        mode_col = ttk.Frame(controls_row)
        mode_col.pack(side="left", fill="x", expand=True, padx=(0, 5))

        ttk.Label(mode_col, text=self.tr('mode_label'), font=("Arial", 8)).pack(anchor="w")
        self.led_mode_var = tk.StringVar(value="static")
        self.led_mode_combo = ttk.Combobox(mode_col, textvariable=self.led_mode_var,
                           values=["off", "static", "rainbow", "breathing"],
                           state="readonly", width=10, font=("Arial", 8))
        led_mode_combo = self.led_mode_combo
        led_mode_combo.pack(fill="x", pady=(2, 0))
        led_mode_combo.bind('<<ComboboxSelected>>', self.on_led_mode_changed)

        # Яркость (правая колонка)
        brightness_col = ttk.Frame(controls_row)
        brightness_col.pack(side="left", fill="x", expand=True)

        brightness_header = ttk.Frame(brightness_col)
        brightness_header.pack(fill="x")
        ttk.Label(brightness_header, text=self.tr('brightness_label'), font=("Arial", 8)).pack(side="left")
        self.brightness_label = ttk.Label(brightness_header, text="128",
                                          font=("Arial", 8), foreground=self.colors['select_color'])
        self.brightness_label.pack(side="right")

        self.brightness_var = tk.IntVar(value=128)
        brightness_scale = ttk.Scale(brightness_col, from_=0, to=255,
                                    variable=self.brightness_var, orient="horizontal",
                                    command=self.on_brightness_changed)
        brightness_scale.pack(fill="x", pady=(2, 0))

        # Палитра цветов (компактная)
        ttk.Label(self.led_frame, text=self.tr('colors_label'), font=("Arial", 8)).pack(anchor="w", pady=(0, 3))
        colors_frame = ttk.Frame(self.led_frame)
        colors_frame.pack(fill="x")

        preset_colors = [
            ('#FF0000', 'Red'), ('#00FF00', 'Green'), ('#0000FF', 'Blue'),
            ('#FFFF00', 'Yellow'), ('#FF00FF', 'Magenta'), ('#00FFFF', 'Cyan'),
        ]

        for i, (color, name) in enumerate(preset_colors):
            btn = tk.Button(colors_frame, bg=color, width=2, height=1,
                          relief="flat", cursor="hand2", borderwidth=0,
                          command=lambda c=color: self.set_led_color(c))
            btn.grid(row=0, column=i, padx=1, pady=0, sticky="ew")
            colors_frame.grid_columnconfigure(i, weight=1)

        # Ручной ввод RGB
        rgb_frame = ttk.Frame(self.led_frame)
        rgb_frame.pack(fill="x", pady=(6, 0))

        ttk.Label(rgb_frame, text="R", font=("Arial", 8)).grid(row=0, column=0, padx=(0, 2))
        self.rgb_r_var = tk.StringVar(value="255")
        ttk.Entry(rgb_frame, textvariable=self.rgb_r_var, width=4, font=("Arial", 8)).grid(row=0, column=1, padx=(0, 6))

        ttk.Label(rgb_frame, text="G", font=("Arial", 8)).grid(row=0, column=2, padx=(0, 2))
        self.rgb_g_var = tk.StringVar(value="0")
        ttk.Entry(rgb_frame, textvariable=self.rgb_g_var, width=4, font=("Arial", 8)).grid(row=0, column=3, padx=(0, 6))

        ttk.Label(rgb_frame, text="B", font=("Arial", 8)).grid(row=0, column=4, padx=(0, 2))
        self.rgb_b_var = tk.StringVar(value="0")
        ttk.Entry(rgb_frame, textvariable=self.rgb_b_var, width=4, font=("Arial", 8)).grid(row=0, column=5, padx=(0, 6))

        ttk.Button(rgb_frame, text=self.tr('apply_rgb'), command=self.apply_rgb_input).grid(row=0, column=6, sticky="ew")
        rgb_frame.grid_columnconfigure(6, weight=1)

        # Встроенный color wheel
        ttk.Button(self.led_frame, text=f"🎨 {self.tr('color_wheel')}",
                  command=self.choose_custom_color).pack(fill="x", pady=(5, 0))

        # Язык
        lang_frame = ttk.LabelFrame(parent, text=self.tr('language'), padding="10")
        lang_frame.pack(fill="x", pady=(0, 10))

        self.lang_var = tk.StringVar(value="Русский" if self.current_language == 'ru' else "English")
        lang_combo = ttk.Combobox(lang_frame, textvariable=self.lang_var,
                                  values=["Русский", "English"], state="readonly")
        lang_combo.pack(fill="x")
        lang_combo.bind('<<ComboboxSelected>>', self.on_language_changed)

        # Профили (сохранение/загрузка назначений кнопок)
        profiles_frame = ttk.LabelFrame(parent, text=self.tr('profiles'), padding="10")
        profiles_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(profiles_frame,
             text=self.tr('profiles_hint'),
                 font=("Arial", 8),
                 foreground="#888888").pack(anchor="w", pady=(0, 5))

        ttk.Button(profiles_frame, text=f"📂 {self.tr('load_profile')}",
                  command=self.load_profile).pack(fill="x", pady=(0, 5))
        ttk.Button(profiles_frame, text=f"💾 {self.tr('save_profile')}",
                  command=self.save_profile).pack(fill="x", pady=(0, 5))

        # Информационная панель
        info_frame = ttk.LabelFrame(parent, text=self.tr('info'), padding="10")
        info_frame.pack(fill="both", expand=True)

        info_container = ttk.Frame(info_frame)
        info_container.pack(fill="both", expand=True)

        self.info_text = tk.Text(info_container, height=8, bg=self.colors['bg_medium'],
                                fg=self.colors['fg_color'], relief="flat", wrap="word",
                                state="disabled", font=("Consolas", 9))
        self.info_text.pack(side="left", fill="both", expand=True)

        info_scroll = ttk.Scrollbar(info_container, orient="vertical",
                                   command=self.info_text.yview)
        info_scroll.pack(side="right", fill="y")
        self.info_text.config(yscrollcommand=info_scroll.set)

    def create_right_panel(self, parent: ttk.Frame):
        """Создание правой панели."""
        # Верхняя панель - настройки элемента (50%)
        top_panel = ttk.LabelFrame(parent, text=self.tr('element_settings'), padding="10")
        top_panel.grid(row=0, column=0, sticky="nsew", pady=(0, 5))
        parent.grid_rowconfigure(0, weight=50)
        parent.grid_columnconfigure(0, weight=1)

        self.create_element_settings(top_panel)

        # Нижняя панель (50%)
        bottom_panel = ttk.Frame(parent)
        bottom_panel.grid(row=1, column=0, sticky="nsew")
        parent.grid_rowconfigure(1, weight=50)

        # Левая часть - кнопки (60%)
        buttons_panel = ttk.LabelFrame(bottom_panel, text=self.tr('buttons'), padding="10")
        buttons_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        bottom_panel.grid_columnconfigure(0, weight=60)
        bottom_panel.grid_rowconfigure(0, weight=1)

        self.create_buttons_panel(buttons_panel)

        # Правая часть - энкодеры (40%)
        encoders_panel = ttk.LabelFrame(bottom_panel, text=self.tr('encoders'), padding="10")
        encoders_panel.grid(row=0, column=1, sticky="nsew")
        bottom_panel.grid_columnconfigure(1, weight=40)

        self.create_encoders_panel(encoders_panel)

    def create_element_settings(self, parent: ttk.Frame):
        """Создание панели настроек элемента."""
        # Универсальная панель настроек (без вкладок)
        self.settings_content = ttk.Frame(parent, padding="10")
        self.settings_content.pack(fill="both", expand=True)

        # Показываем приглашение по умолчанию
        self.show_default_settings_message()

    def show_default_settings_message(self):
        """Показать сообщение по умолчанию в панели настроек."""
        for widget in self.settings_content.winfo_children():
            widget.destroy()

        msg_frame = ttk.Frame(self.settings_content)
        msg_frame.pack(expand=True)

        ttk.Label(msg_frame, text=self.tr('default_settings_title'),
                 font=("Arial", 12), foreground=self.colors['fg_color']).pack(pady=10)
        ttk.Label(msg_frame, text=self.tr('default_settings_subtitle'),
                 font=("Arial", 9), foreground="#888888").pack()

    def create_buttons_panel(self, parent: ttk.Frame):
        """Создание панели кнопок."""
        # Контейнер для сообщения "нет кнопок"
        self.buttons_container = ttk.Frame(parent)
        self.buttons_container.pack(fill="both", expand=True)

        # Сообщение по умолчанию
        self.no_buttons_label = ttk.Label(self.buttons_container,
                                          text=self.tr('no_buttons'),
                                          font=("Arial", 10),
                                          foreground="#888888",
                                          justify="center")
        self.no_buttons_label.pack(expand=True)

        # Canvas для прокрутки (создаем, но не показываем)
        self.buttons_canvas = tk.Canvas(self.buttons_container, bg=self.colors['bg_dark'],
                                       highlightthickness=0)
        self.buttons_scrollbar = ttk.Scrollbar(self.buttons_container, orient="vertical",
                                               command=self.buttons_canvas.yview)

        self.buttons_scrollable_frame = ttk.Frame(self.buttons_canvas)
        self.buttons_scrollable_frame.bind("<Configure>",
                             lambda e: self.buttons_canvas.configure(scrollregion=self.buttons_canvas.bbox("all")))

        self.buttons_canvas.create_window((0, 0), window=self.buttons_scrollable_frame, anchor="nw")
        self.buttons_canvas.configure(yscrollcommand=self.buttons_scrollbar.set)

        # Словарь виджетов кнопок: pin -> widget (пока пустой)
        self.button_widgets = {}

        # Прокрутка колесом мыши
        def on_mousewheel(event):
            self.buttons_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        self.buttons_canvas.bind_all("<MouseWheel>", on_mousewheel)

    def create_encoders_panel(self, parent: ttk.Frame):
        """Создание панели энкодеров."""
        container = ttk.Frame(parent)
        container.pack(fill="both", expand=True)

        encoder_image = self.load_encoder_png(70)

        # Энкодер 1
        self.enc1_frame = ttk.Frame(container)
        self.enc1_frame.pack(fill="x", pady=(0, 10))
        self.enc1_frame.pack_forget()  # Скрыто по умолчанию

        if encoder_image:
            enc1_visual = tk.Label(self.enc1_frame, image=encoder_image,
                                   bg=self.colors['bg_dark'], borderwidth=0)
            enc1_visual.image = encoder_image
            enc1_visual.pack(pady=5)
        else:
            enc1_canvas = tk.Canvas(self.enc1_frame, width=70, height=70,
                                   bg=self.colors['bg_dark'], highlightthickness=0)
            enc1_canvas.pack(pady=5)
            enc1_canvas.create_oval(10, 10, 60, 60, fill='#5a5a59', outline='#3f3f3e', width=2)
            enc1_canvas.create_line(35, 15, 35, 30, fill='#ffffff', width=3)

        self.enc1_meta_label = ttk.Label(self.enc1_frame, text="ENC 1",
                         justify="center", font=("Arial", 9))
        self.enc1_meta_label.pack()

        enc1_btn = ttk.Button(self.enc1_frame, text=self.tr('configure'),
                             command=lambda: self.select_encoder(1))
        enc1_btn.pack(pady=(5, 0))

        # Энкодер 2
        self.enc2_frame = ttk.Frame(container)
        self.enc2_frame.pack(fill="x", pady=(0, 10))
        self.enc2_frame.pack_forget()  # Скрыто по умолчанию

        if encoder_image:
            enc2_visual = tk.Label(self.enc2_frame, image=encoder_image,
                                   bg=self.colors['bg_dark'], borderwidth=0)
            enc2_visual.image = encoder_image
            enc2_visual.pack(pady=5)
        else:
            enc2_canvas = tk.Canvas(self.enc2_frame, width=70, height=70,
                                   bg=self.colors['bg_dark'], highlightthickness=0)
            enc2_canvas.pack(pady=5)
            enc2_canvas.create_oval(10, 10, 60, 60, fill='#5a5a59', outline='#3f3f3e', width=2)
            enc2_canvas.create_line(35, 15, 35, 30, fill='#ffffff', width=3)

        self.enc2_meta_label = ttk.Label(self.enc2_frame, text="ENC 2 + BTN",
                         justify="center", font=("Arial", 9))
        self.enc2_meta_label.pack()

        enc2_btn = ttk.Button(self.enc2_frame, text=self.tr('configure'),
                             command=lambda: self.select_encoder(2))
        enc2_btn.pack(pady=(5, 0))

    def load_encoder_png(self, size=70):
        """Загружает encoder.png и подготавливает изображение для UI энкодеров."""
        try:
            if self._encoder_image:
                return self._encoder_image

            from PIL import Image, ImageTk

            png_path = Path(__file__).parent / "encoder.png"
            if not png_path.exists():
                return None

            image = Image.open(png_path)
            image = image.resize((size, size), Image.Resampling.LANCZOS)
            self._encoder_image = ImageTk.PhotoImage(image)
            return self._encoder_image
        except Exception as e:
            self.log_info(f"⚠ Ошибка загрузки encoder.png: {e}")
            return None

    # ===== Обработчики событий =====

    def select_button(self, pin: int):
        """Выбор кнопки для настройки."""
        self.selected_element = {'type': 'button', 'index': pin}

        # Подсветка выбранной кнопки
        for btn_pin, btn in self.button_widgets.items():
            if btn_pin == pin:
                btn.config(bg=self.colors['select_color'])
            else:
                try:
                    if btn.cget('state') != 'disabled':
                        btn.config(bg='#5a5a59')
                except:
                    pass

        # Обновление панели настроек
        self.update_button_settings(pin)
        self.log_info(f"Выбрана кнопка (пин {pin})")

    def select_encoder(self, enc_id: int):
        """Выбор энкодера для настройки."""
        self.selected_element = {'type': 'encoder', 'index': enc_id}
        self.update_encoder_settings(enc_id)
        self.log_info(f"Выбран энкодер {enc_id}")

    def update_button_settings(self, pin: int):
        """Обновление панели настроек кнопки."""
        # Очищаем предыдущее содержимое
        for widget in self.settings_content.winfo_children():
            widget.destroy()

        # Заголовок
        header = ttk.Frame(self.settings_content)
        header.pack(fill="x", pady=(0, 10))

        ttk.Label(header, text=f"{self.tr('button_title')} #{pin}",
                 font=("Arial", 13, "bold")).pack(side="left")
        ttk.Label(header, text=f"{self.tr('pin')} {pin}",
                 font=("Arial", 9), foreground="#888888").pack(side="left", padx=(5, 0))

        # Тип действия
        ttk.Label(self.settings_content, text=self.tr('action_type'),
                 font=("Arial", 9)).pack(anchor="w", pady=(0, 3))
        action_type_var = tk.StringVar(value=self._default_action_type_label())
        action_combo = ttk.Combobox(self.settings_content,
                                    textvariable=action_type_var,
                                    values=self._button_action_options(),
                                    state="readonly", font=("Arial", 9))
        action_combo.pack(fill="x", pady=(0, 10))

        # Параметры
        ttk.Label(self.settings_content, text=self.tr('params'),
                 font=("Arial", 9)).pack(anchor="w", pady=(0, 3))
        param_entry = ttk.Entry(self.settings_content, font=("Arial", 9))
        param_entry.pack(fill="x", pady=(0, 3))

        # Подставляем текущее назначение в поля редактирования
        existing_assignment = self.button_assignments.get(pin, {})
        if existing_assignment:
            existing_type = existing_assignment.get('type', 'none')
            if ' - ' in existing_type:
                existing_type = existing_type.split(' - ')[0]
            action_type_var.set(self._button_action_label_from_type(existing_type))
            param_entry.insert(0, existing_assignment.get('params', ''))

        ttk.Label(self.settings_content,
             text=self.tr('params_hint'),
                 font=("Arial", 8), foreground="#666666").pack(anchor="w", pady=(0, 10))

        # Кнопка применить
        ttk.Button(self.settings_content, text=f"✓ {self.tr('apply')}",
                  command=lambda: self.apply_button_assignment(pin, action_type_var.get(),
                                                               param_entry.get())).pack(fill="x", pady=(0, 10))

        # Разделитель
        ttk.Separator(self.settings_content, orient="horizontal").pack(fill="x", pady=(0, 10))

        # Текущее назначение
        current_frame = ttk.LabelFrame(self.settings_content, text=self.tr('current_assignment'), padding="8")
        current_frame.pack(fill="x")

        assignment = self.button_assignments.get(pin, {})
        if assignment:
            action_type = assignment.get('type', 'none').split(' - ')[0]
            params = assignment.get('params', 'N/A')
            text = f"{action_type}: {params}"
            color = self.colors['select_color']
        else:
            text = self.tr('unassigned')
            color = "#888888"

        ttk.Label(current_frame, text=text, foreground=color,
                 font=("Arial", 9)).pack(anchor="w")

    def update_encoder_settings(self, enc_id: int):
        """Обновление панели настроек энкодера."""
        # Очищаем предыдущее содержимое
        for widget in self.settings_content.winfo_children():
            widget.destroy()

        # Заголовок
        header = ttk.Frame(self.settings_content)
        header.pack(fill="x", pady=(0, 10))

        ttk.Label(header, text=f"{self.tr('encoder_title')} {enc_id}",
                 font=("Arial", 13, "bold")).pack(side="left")

        # Проверяем наличие кнопки у энкодера
        has_button = enc_id == 2

        # Настройки для вращения CW (по часовой)
        cw_frame = ttk.LabelFrame(self.settings_content, text=f"⟳ {self.tr('cw_title')}", padding="8")
        cw_frame.pack(fill="x", pady=(0, 8))

        ttk.Label(cw_frame, text=self.tr('action_type'), font=("Arial", 9)).pack(anchor="w", pady=(0, 2))
        cw_action_var = tk.StringVar(value="none")
        cw_combo = ttk.Combobox(cw_frame, textvariable=cw_action_var,
                               values=["none", "keyboard", "multimedia", "macro"],
                               state="readonly", font=("Arial", 9))
        cw_combo.pack(fill="x", pady=(0, 5))

        ttk.Label(cw_frame, text=self.tr('params'), font=("Arial", 9)).pack(anchor="w", pady=(0, 2))
        cw_param = ttk.Entry(cw_frame, font=("Arial", 9))
        cw_param.pack(fill="x")

        # Настройки для вращения CCW (против часовой)
        ccw_frame = ttk.LabelFrame(self.settings_content, text=f"⟲ {self.tr('ccw_title')}", padding="8")
        ccw_frame.pack(fill="x", pady=(0, 8))

        ttk.Label(ccw_frame, text=self.tr('action_type'), font=("Arial", 9)).pack(anchor="w", pady=(0, 2))
        ccw_action_var = tk.StringVar(value="none")
        ccw_combo = ttk.Combobox(ccw_frame, textvariable=ccw_action_var,
                                values=["none", "keyboard", "multimedia", "macro"],
                                state="readonly", font=("Arial", 9))
        ccw_combo.pack(fill="x", pady=(0, 5))

        ttk.Label(ccw_frame, text=self.tr('params'), font=("Arial", 9)).pack(anchor="w", pady=(0, 2))
        ccw_param = ttk.Entry(ccw_frame, font=("Arial", 9))
        ccw_param.pack(fill="x")

        # Настройки для кнопки (только для энкодера 2)
        if has_button:
            btn_frame = ttk.LabelFrame(self.settings_content, text=f"🔘 {self.tr('encoder_button')}", padding="8")
            btn_frame.pack(fill="x", pady=(0, 8))

            ttk.Label(btn_frame, text=self.tr('action_type'), font=("Arial", 9)).pack(anchor="w", pady=(0, 2))
            btn_action_var = tk.StringVar(value="none")
            btn_combo = ttk.Combobox(btn_frame, textvariable=btn_action_var,
                                    values=["none", "keyboard", "multimedia", "launch_app"],
                                    state="readonly", font=("Arial", 9))
            btn_combo.pack(fill="x", pady=(0, 5))

            ttk.Label(btn_frame, text=self.tr('params'), font=("Arial", 9)).pack(anchor="w", pady=(0, 2))
            btn_param = ttk.Entry(btn_frame, font=("Arial", 9))
            btn_param.pack(fill="x")
        else:
            btn_action_var = tk.StringVar(value="none")
            btn_param = tk.Entry(self.settings_content)

        # Подставляем текущее назначение энкодера в поля редактирования
        existing_assignment = self.encoder_assignments.get(enc_id, {})

        cw_existing = existing_assignment.get('cw', {})
        cw_action_var.set(cw_existing.get('type', 'none') or 'none')
        cw_param.insert(0, cw_existing.get('params', '') or '')

        ccw_existing = existing_assignment.get('ccw', {})
        ccw_action_var.set(ccw_existing.get('type', 'none') or 'none')
        ccw_param.insert(0, ccw_existing.get('params', '') or '')

        if has_button:
            btn_existing = existing_assignment.get('button', {})
            btn_action_var.set(btn_existing.get('type', 'none') or 'none')
            btn_param.insert(0, btn_existing.get('params', '') or '')

        # Кнопка применить
        ttk.Button(self.settings_content, text=f"✓ {self.tr('apply')}",
                  command=lambda: self.apply_encoder_assignment(enc_id,
                                                                cw_action_var.get(), cw_param.get(),
                                                                ccw_action_var.get(), ccw_param.get(),
                                                                btn_action_var.get() if has_button else None,
                                                                btn_param.get() if has_button else None)).pack(fill="x")

    def apply_encoder_assignment(self, enc_id: int, cw_action: str, cw_param: str,
                                 ccw_action: str, ccw_param: str,
                                 btn_action: str = None, btn_param: str = None):
        """Применение назначений к энкодеру."""
        self.encoder_assignments[enc_id] = {
            'cw': {'type': cw_action, 'params': cw_param},
            'ccw': {'type': ccw_action, 'params': ccw_param}
        }

        if btn_action:
            self.encoder_assignments[enc_id]['button'] = {'type': btn_action, 'params': btn_param}

        self.log_info(f"Назначения применены к энкодеру {enc_id}")
        self.update_encoder_settings(enc_id)

    def apply_button_assignment(self, pin: int, action_type: str, params: str):
        """Применение назначения к кнопке."""
        self.button_assignments[pin] = {
            'type': action_type,
            'params': params
        }
        self.log_info(f"Назначение применено к кнопке {pin}: {action_type} ({params})")
        self.update_button_settings(pin)

    # ===== Выполнение действий =====

    def _handle_button_press(self, pin: int):
        """Обработка нажатия физической кнопки."""
        self.log_info(f"[BUTTON] Pin {pin} PRESSED")

        # Подсветим кнопку в UI
        if pin in self.button_widgets:
            try:
                self.button_widgets[pin].config(bg=self.colors['success'])
            except:
                pass

        # Команды кнопок выполняются только на RELEASE.

    def _handle_button_release(self, pin: int):
        """Обработка отпускания физической кнопки."""
        self.log_info(f"[BUTTON] Pin {pin} RELEASED")

        assignment = self.button_assignments.get(pin)
        if assignment:
            self._execute_action(assignment, f"Кнопка {pin} (release)")

        # Возвращаем цвет кнопки в UI
        if pin in self.button_widgets:
            try:
                # Если кнопка выбрана - оставляем синей, иначе серой
                if self.selected_element and self.selected_element.get('type') == 'button' and self.selected_element.get('index') == pin:
                    self.button_widgets[pin].config(bg=self.colors['select_color'])
                else:
                    self.button_widgets[pin].config(bg='#5a5a59')
            except:
                pass

    def _handle_encoder_rotate(self, enc_id: int, delta: int):
        """Обработка вращения энкодера."""
        self.log_info(f"[ENCODER] {enc_id} delta: {delta:+d}")

        assignment = self.encoder_assignments.get(enc_id)
        if assignment:
            if delta > 0:
                # По часовой стрелке
                action = assignment.get('cw')
                if action:
                    self._execute_action(action, f"Энкодер {enc_id} CW")
            else:
                # Против часовой
                action = assignment.get('ccw')
                if action:
                    self._execute_action(action, f"Энкодер {enc_id} CCW")

    def _handle_encoder_button(self, enc_id: int, pressed: bool):
        """Обработка нажатия кнопки энкодера."""
        state = "PRESSED" if pressed else "RELEASED"
        self.log_info(f"[ENCODER] {enc_id} button {state}")

        if pressed:
            assignment = self.encoder_assignments.get(enc_id)
            if assignment:
                action = assignment.get('button')
                if action:
                    self._execute_action(action, f"Кнопка энкодера {enc_id}")

    def _execute_action(self, assignment: Dict[str, Any], source: str):
        """Выполнение назначенного действия."""
        action_type = assignment.get('type', 'none')
        params = assignment.get('params', '')

        # Извлекаем тип действия (убираем " - описание")
        if ' - ' in action_type:
            action_type = action_type.split(' - ')[0]

        if action_type == 'none' or not action_type:
            return

        self.log_info(f"→ {source}: {action_type} ({params})")

        try:
            if action_type == 'keyboard':
                self._execute_keyboard_action(params)
            elif action_type == 'multimedia':
                self._execute_multimedia_action(params)
            elif action_type == 'launch_app':
                self._execute_launch_app(params)
            elif action_type == 'macro':
                self._execute_macro(params)
            elif action_type == 'script':
                self._execute_script(params)
        except Exception as e:
            self.log_info(f"✗ Ошибка выполнения {action_type}: {e}")

    def _execute_keyboard_action(self, params: str):
        """Выполнение клавиатурного действия."""
        try:
            import pyautogui

            # Преобразуем формат "Ctrl+C" в pyautogui формат
            keys = params.lower().replace(' ', '').split('+')

            # Сопоставление имен клавиш
            key_map = {
                'ctrl': 'ctrl',
                'control': 'ctrl',
                'alt': 'alt',
                'shift': 'shift',
                'win': 'win',
                'windows': 'win',
                'enter': 'enter',
                'return': 'enter',
                'esc': 'escape',
                'escape': 'escape',
                'tab': 'tab',
                'space': 'space',
                'backspace': 'backspace',
                'delete': 'delete',
                'del': 'delete',
                'home': 'home',
                'end': 'end',
                'pageup': 'pageup',
                'pagedown': 'pagedown',
                'up': 'up',
                'down': 'down',
                'left': 'left',
                'right': 'right',
            }

            # Применяем сопоставление
            mapped_keys = [key_map.get(k, k) for k in keys]

            # Выполняем комбинацию
            pyautogui.hotkey(*mapped_keys)
            self.log_info(f"  ✓ Нажато: {' + '.join(mapped_keys)}")

        except ImportError:
            self.log_info("  ⚠ pyautogui не установлен. Установите: pip install pyautogui")
        except Exception as e:
            self.log_info(f"  ✗ Ошибка клавиатуры: {e}")

    def _execute_multimedia_action(self, params: str):
        """Выполнение мультимедийного действия."""
        try:
            import pyautogui

            action = params.lower().replace(' ', '_')

            multimedia_map = {
                'volume_up': 'volumeup',
                'volumeup': 'volumeup',
                'volume_down': 'volumedown',
                'volumedown': 'volumedown',
                'mute': 'volumemute',
                'volume_mute': 'volumemute',
                'play': 'playpause',
                'pause': 'playpause',
                'play_pause': 'playpause',
                'playpause': 'playpause',
                'next': 'nexttrack',
                'next_track': 'nexttrack',
                'prev': 'prevtrack',
                'previous': 'prevtrack',
                'prev_track': 'prevtrack',
                'stop': 'stop',
            }

            key = multimedia_map.get(action)
            if key:
                pyautogui.press(key)
                self.log_info(f"  ✓ Мультимедиа: {key}")
            else:
                self.log_info(f"  ⚠ Неизвестное мультимедиа действие: {params}")

        except ImportError:
            self.log_info("  ⚠ pyautogui не установлен")
        except Exception as e:
            self.log_info(f"  ✗ Ошибка мультимедиа: {e}")

    def _execute_launch_app(self, params: str):
        """Запуск приложения."""
        try:
            import subprocess
            import os

            if os.path.exists(params):
                subprocess.Popen(params, shell=True)
                self.log_info(f"  ✓ Запущено: {params}")
            else:
                # Попробуем запустить как команду
                subprocess.Popen(params, shell=True)
                self.log_info(f"  ✓ Команда: {params}")

        except Exception as e:
            self.log_info(f"  ✗ Ошибка запуска: {e}")

    def _execute_macro(self, params: str):
        """Выполнение макроса (последовательность клавиш)."""
        try:
            import pyautogui
            import time

            # Формат макроса: key1,key2,key3 или key1;delay;key2
            commands = params.split(',')

            for cmd in commands:
                cmd = cmd.strip()
                if cmd.startswith('delay:'):
                    # Задержка в миллисекундах
                    delay_ms = int(cmd.split(':')[1])
                    time.sleep(delay_ms / 1000)
                elif cmd.startswith('type:'):
                    # Ввод текста
                    text = cmd.split(':', 1)[1]
                    pyautogui.typewrite(text, interval=0.05)
                else:
                    # Нажатие клавиши
                    pyautogui.press(cmd)

            self.log_info(f"  ✓ Макрос выполнен")

        except ImportError:
            self.log_info("  ⚠ pyautogui не установлен")
        except Exception as e:
            self.log_info(f"  ✗ Ошибка макроса: {e}")

    def _execute_script(self, params: str):
        """Выполнение Python скрипта."""
        try:
            # params может быть путем к файлу или кодом
            if params.endswith('.py') and Path(params).exists():
                exec(open(params).read())
            else:
                exec(params)
            self.log_info(f"  ✓ Скрипт выполнен")
        except Exception as e:
            self.log_info(f"  ✗ Ошибка скрипта: {e}")

    # ===== Работа с устройством =====

    def try_connect(self):
        """Попытка подключения к устройству."""
        if self.device:
            self.disconnect_device()
            return

        self.log_info("Подключение к устройству...")

        def on_button_press(pin):
            # Игнорируем PRESSED: команды и обработка только на RELEASE.
            return

        def on_button_release(pin):
            self.event_queue.put(('button_release', pin))

        def on_encoder_rotate(enc_id, delta):
            self.event_queue.put(('encoder_rotate', enc_id, delta))

        def on_encoder_button(enc_id, pressed):
            self.event_queue.put(('encoder_button', enc_id, pressed))

        def on_config_received(config):
            self.event_queue.put(('config_received', config))

        def on_patterns_received(patterns):
            self.event_queue.put(('patterns_received', patterns))

        self.device = RP2040Device(
            on_button_press=on_button_press,
            on_button_release=on_button_release,
            on_encoder_rotate=on_encoder_rotate,
            on_encoder_button=on_encoder_button,
            on_config_received=on_config_received,
            on_patterns_received=on_patterns_received
        )

        if self.device.connect():
            self.device.start_listening()
            self.status_indicator.itemconfig(self.status_circle, fill=self.colors['success'])
            self.status_label.config(text=self.tr('connected'))
            self.connect_btn.config(text=self.tr('disconnect'))
            self.log_info("✓ Устройство подключено")

            # Загрузка конфигурации
            self.root.after(500, self.request_device_config)
        else:
            self.device = None
            self.log_info("✗ Не удалось подключиться к устройству")
            messagebox.showerror(self.tr('error'), self.tr('device_connect_error'))

    def disconnect_device(self):
        """Отключение от устройства."""
        if self.device:
            self.device.disconnect()
            self.device = None

        self._awaiting_config = False
        self.device_config = None
        self._reset_dynamic_ui()

        self.status_indicator.itemconfig(self.status_circle, fill=self.colors['error'])
        self.status_label.config(text=self.tr('disconnected'))
        self.connect_btn.config(text=self.tr('connect'))
        self.log_info("Устройство отключено")

    def request_device_config(self):
        """Запрос конфигурации с устройства."""
        if not self.device:
            self.log_info("⚠ Устройство не подключено")
            return

        self._awaiting_config = True
        self._reset_dynamic_ui()
        self.log_info("Запрос конфигурации с устройства...")
        self.device.request_config()
        self.root.after(2000, self._on_config_timeout)

    def _on_config_timeout(self):
        """Обрабатывает ситуацию, когда конфиг не пришел в ожидаемое время."""
        if self._awaiting_config:
            self._awaiting_config = False
            self.log_info("⚠ Конфигурация не получена (таймаут)")

    def _apply_device_config(self, config: Dict[str, Any]):
        """Применяет конфигурацию устройства в главном потоке Tkinter."""
        self._awaiting_config = False
        self.device_config = config
        self.update_ui_from_config()
        self.log_info("Конфигурация загружена")
        self._load_last_profile()

    def _reset_dynamic_ui(self):
        """Сбрасывает динамические секции интерфейса в состояние до обнаружения конфига."""
        self.no_buttons_label.pack(expand=True)
        self.buttons_canvas.pack_forget()
        self.buttons_scrollbar.pack_forget()

        for widget in self.buttons_scrollable_frame.winfo_children():
            widget.destroy()
        self.button_widgets.clear()

        self.enc1_frame.pack_forget()
        self.enc2_frame.pack_forget()
        self.led_frame.pack_forget()

    def update_ui_from_config(self):
        """Обновление UI на основе конфигурации."""
        if not self.device_config:
            return

        self._reset_dynamic_ui()

        # Создаем кнопки из конфига
        buttons_config = self.device_config.get("buttons", [])
        enabled_buttons = [btn for btn in buttons_config if btn.get("enabled")]

        self.log_info(f"Создание {len(enabled_buttons)} кнопок из конфигурации")

        if enabled_buttons:
            self.no_buttons_label.pack_forget()
            self.buttons_canvas.pack(side="left", fill="both", expand=True)
            self.buttons_scrollbar.pack(side="right", fill="y")
            # Определяем количество колонок в зависимости от количества кнопок
            num_buttons = len(enabled_buttons)
            if num_buttons <= 4:
                num_cols = 2
                button_size = 110
            elif num_buttons <= 9:
                num_cols = 3
                button_size = 100
            else:
                num_cols = 4
                button_size = 90

            # Загружаем button.svg с нужным размером
            button_image = self.load_button_svg(button_size)

            # Сохраняем ссылки на изображения чтобы не удалились
            self._button_images = []

            for idx, btn_config in enumerate(enabled_buttons):
                pin = btn_config.get("pin")
                row = idx // num_cols
                col = idx % num_cols

                btn_container = ttk.Frame(self.buttons_scrollable_frame)
                btn_container.grid(row=row, column=col, padx=8, pady=8, sticky="nsew")

                if button_image:
                    # Используем SVG изображение
                    btn = tk.Button(btn_container,
                                  image=button_image,
                                  compound="center",
                                  text=f"{pin}",
                                  fg='#ffffff',
                                  font=("Arial", 14, "bold"),
                                  relief="flat",
                                  borderwidth=0,
                                  bg=self.colors['bg_dark'],
                                  activebackground=self.colors['bg_dark'],
                                  cursor="hand2",
                                  command=lambda p=pin: self.select_button(p))
                    self._button_images.append(button_image)
                else:
                    # Заглушка без SVG
                    btn = tk.Button(btn_container,
                                  text=f"BTN\n{pin}",
                                  bg='#5a5a59',
                                  fg='#ffffff',
                                  activebackground='#777776',
                                  relief="flat",
                                  borderwidth=0,
                                  width=10,
                                  height=5,
                                  font=("Arial", 10, "bold"),
                                  cursor="hand2",
                                  command=lambda p=pin: self.select_button(p))

                btn.pack(fill="both", expand=True)
                self.button_widgets[pin] = btn

                self.buttons_scrollable_frame.grid_columnconfigure(col, weight=1)
                self.buttons_scrollable_frame.grid_rowconfigure(row, weight=1)
        else:
            self.log_info("Кнопки в конфигурации не обнаружены")

        # Показать/скрыть энкодеры
        enc1_config = self.device_config.get("encoder1", {})
        if enc1_config.get("enabled"):
            self.enc1_frame.pack(fill="x", pady=(0, 10))
            pin_a = enc1_config.get("pin_a", "?")
            pin_b = enc1_config.get("pin_b", "?")
            self.enc1_meta_label.config(text=f"ENC 1\nПины {pin_a}, {pin_b}")
            self.log_info("Энкодер 1 активирован")

        enc2_config = self.device_config.get("encoder2", {})
        if enc2_config.get("enabled"):
            self.enc2_frame.pack(fill="x", pady=(0, 10))
            pin_a = enc2_config.get("pin_a", "?")
            pin_b = enc2_config.get("pin_b", "?")
            pin_btn = enc2_config.get("pin_btn")
            if pin_btn is None:
                self.enc2_meta_label.config(text=f"ENC 2\nПины {pin_a}, {pin_b}")
            else:
                self.enc2_meta_label.config(text=f"ENC 2 + BTN\nПины {pin_a}, {pin_b}, {pin_btn}")
            self.log_info("Энкодер 2 активирован")

        # Показать/скрыть LED
        led_config = self.device_config.get("led_strip", {})
        if led_config.get("enabled"):
            self.led_frame.pack(fill="x", pady=(0, 10))
            self.log_info(f"LED лента активирована ({led_config.get('count', 0)} LEDs)")

    def load_button_svg(self, size=100):
        """Загрузка button.svg или создание заглушки с градиентом."""
        try:
            from PIL import Image, ImageTk, ImageDraw

            # Проверяем наличие готового PNG
            png_path = Path(__file__).parent / "button.png"
            svg_path = Path(__file__).parent / "button.svg"

            if png_path.exists():
                # Загружаем готовый PNG
                image = Image.open(png_path)
                image = image.resize((size, size), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(image)
                self.log_info(f"✓ button.png загружен ({size}x{size})")
                return photo

            # Создаем красивую заглушку с градиентом (имитируем button.svg)
            image = Image.new('RGBA', (size, size), (0, 0, 0, 0))
            draw = ImageDraw.Draw(image)

            # Рисуем градиентный круг/квадрат как в button.svg
            # Цвета из градиента button.svg: #5a5a59 -> #3f3f3e
            for i in range(size):
                # Градиент от светлого к темному
                ratio = i / size
                r = int(90 * (1 - ratio) + 63 * ratio)
                g = int(90 * (1 - ratio) + 63 * ratio)
                b = int(89 * (1 - ratio) + 62 * ratio)

                # Рисуем эллипс с градиентом
                draw.ellipse([i//4, i//4, size-i//4, size-i//4],
                           fill=(r, g, b, 255))

            # Добавляем внутренний круг для объема
            draw.ellipse([size//6, size//6, size*5//6, size*5//6],
                        fill=(90, 90, 89, 255))

            photo = ImageTk.PhotoImage(image)
            self.log_info(f"✓ Создана заглушка кнопки ({size}x{size})")

            if svg_path.exists():
                self.log_info("  💡 Совет: Экспортируйте button.svg в button.png для лучшего качества")

            return photo

        except ImportError as e:
            self.log_info(f"⚠ PIL не установлен: {e}")
            return None
        except Exception as e:
            self.log_info(f"⚠ Ошибка создания изображения кнопки: {e}")
            return None

    # ===== LED управление =====

    def set_led_color(self, color: str):
        """Установка цвета LED."""
        # Конвертация hex в RGB
        r = int(color[1:3], 16)
        g = int(color[3:5], 16)
        b = int(color[5:7], 16)

        self.current_led_rgb = (r, g, b)
        self.rgb_r_var.set(str(r))
        self.rgb_g_var.set(str(g))
        self.rgb_b_var.set(str(b))

        self._push_led_state_to_device(log_message=f"LED: цвет установлен на {color} (RGB {r},{g},{b})")

    def apply_rgb_input(self):
        """Применяет цвет из полей ручного RGB ввода."""
        try:
            r = int(self.rgb_r_var.get())
            g = int(self.rgb_g_var.get())
            b = int(self.rgb_b_var.get())
        except ValueError:
            messagebox.showerror(self.tr('error'), self.tr('rgb_int_error'))
            return

        for value in (r, g, b):
            if value < 0 or value > 255:
                messagebox.showerror(self.tr('error'), self.tr('rgb_range_error'))
                return

        self.current_led_rgb = (r, g, b)
        self._push_led_state_to_device(log_message=f"LED: RGB применен ({r},{g},{b})")

    def choose_custom_color(self):
        """Открывает встроенное окно выбора цвета (цветовое колесо)."""
        picker = tk.Toplevel(self.root)
        picker.title("Color Wheel")
        picker.resizable(False, False)
        picker.transient(self.root)

        size = 220
        radius = size // 2 - 2
        canvas = tk.Canvas(picker, width=size, height=size, highlightthickness=0, bg=self.colors['bg_dark'])
        canvas.pack(padx=8, pady=8)

        if self._color_wheel_image is None:
            image = tk.PhotoImage(width=size, height=size)
            center = size / 2
            for y in range(size):
                row = []
                for x in range(size):
                    dx = x - center
                    dy = y - center
                    dist = math.sqrt(dx * dx + dy * dy)
                    if dist <= radius:
                        hue = (math.atan2(dy, dx) + math.pi) / (2 * math.pi)
                        sat = min(1.0, dist / radius)
                        rr, gg, bb = colorsys.hsv_to_rgb(hue, sat, 1.0)
                        row.append(f"#{int(rr*255):02x}{int(gg*255):02x}{int(bb*255):02x}")
                    else:
                        row.append(self.colors['bg_dark'])
                image.put("{" + " ".join(row) + "}", to=(0, y))
            self._color_wheel_image = image

        canvas.create_image(0, 0, image=self._color_wheel_image, anchor="nw")

        preview_var = tk.StringVar(value="#ff0000")
        preview = tk.Label(picker, textvariable=preview_var, bg="#ff0000", fg="#ffffff", width=18)
        preview.pack(pady=(0, 6))

        def pick_color(event):
            center = size / 2
            dx = event.x - center
            dy = event.y - center
            dist = math.sqrt(dx * dx + dy * dy)
            if dist > radius:
                return

            hue = (math.atan2(dy, dx) + math.pi) / (2 * math.pi)
            sat = min(1.0, dist / radius)
            rr, gg, bb = colorsys.hsv_to_rgb(hue, sat, 1.0)
            hex_color = f"#{int(rr*255):02X}{int(gg*255):02X}{int(bb*255):02X}"
            preview_var.set(hex_color)
            preview.config(bg=hex_color)
            self.set_led_color(hex_color)

        canvas.bind("<Button-1>", pick_color)
        canvas.bind("<B1-Motion>", pick_color)

    def on_brightness_changed(self, value):
        """Обработка изменения яркости."""
        brightness = int(float(value))
        self.brightness_label.config(text=str(brightness))
        if self._brightness_job:
            self.root.after_cancel(self._brightness_job)
        self._brightness_job = self.root.after(120, self._push_led_state_to_device)

    def on_led_mode_changed(self, event):
        """Обработка изменения режима LED."""
        mode = self.led_mode_var.get()
        self.log_info(f"LED: режим изменен на {mode}")
        self._push_led_state_to_device()

    def _mode_to_pattern_id(self, mode: str) -> int:
        """Преобразует строковый режим UI в ID паттерна прошивки."""
        mapping = {
            "off": 0,
            "static": 1,
            "rainbow": 2,
            "breathing": 3,
        }
        return mapping.get(mode, 1)

    def _push_led_state_to_device(self, log_message: Optional[str] = None):
        """Отправляет на устройство согласованное LED-состояние (mode + brightness + color)."""
        self._brightness_job = None
        if not self.device:
            return

        mode = self.led_mode_var.get()
        brightness = int(self.brightness_var.get())
        pattern_id = self._mode_to_pattern_id(mode)
        self.device.set_pattern(pattern_id, 50, brightness)

        if mode == "static":
            r, g, b = self.current_led_rgb
            self.device.set_all_leds(r, g, b)
        elif mode == "off":
            self.device.set_all_leds(0, 0, 0)

        if log_message:
            self.log_info(log_message)

    # ===== Профили =====

    def load_profile(self):
        """Загрузка профиля из файла."""
        filename = filedialog.askopenfilename(
            title=self.tr('select_profile'),
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            defaultextension=".json"
        )

        if filename:
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    profile = json.load(f)

                self.button_assignments = profile.get('button_assignments', {})
                self.encoder_assignments = profile.get('encoder_assignments', {})
                led_state = profile.get('led_state', {})

                # Конвертируем ключи обратно в int
                self.button_assignments = {int(k): v for k, v in self.button_assignments.items()}
                self.encoder_assignments = {int(k): v for k, v in self.encoder_assignments.items()}

                # Восстанавливаем состояние подсветки из профиля
                mode = led_state.get('mode')
                if mode in ("off", "static", "rainbow", "breathing"):
                    self.led_mode_var.set(mode)

                brightness = led_state.get('brightness')
                if isinstance(brightness, int):
                    brightness = max(0, min(255, brightness))
                    self.brightness_var.set(brightness)
                    self.brightness_label.config(text=str(brightness))

                rgb = led_state.get('rgb')
                if isinstance(rgb, list) and len(rgb) == 3:
                    try:
                        r, g, b = [max(0, min(255, int(v))) for v in rgb]
                        self.current_led_rgb = (r, g, b)
                        self.rgb_r_var.set(str(r))
                        self.rgb_g_var.set(str(g))
                        self.rgb_b_var.set(str(b))
                    except (TypeError, ValueError):
                        pass

                # Если выбран элемент-кнопка, обновим поля редактирования под новое состояние
                if self.selected_element and self.selected_element.get('type') == 'button':
                    self.update_button_settings(self.selected_element.get('index'))
                elif self.selected_element and self.selected_element.get('type') == 'encoder':
                    self.update_encoder_settings(self.selected_element.get('index'))

                # Если устройство подключено, применим LED-состояние из профиля
                self._push_led_state_to_device()

                # Сохраняем путь как последний профиль
                self.last_profile_path = filename
                self._save_app_settings()

                self.log_info(f"Профиль загружен: {Path(filename).name}")
                messagebox.showinfo(self.tr('success'), self.tr('load_ok'))
            except Exception as e:
                self.log_info(f"✗ Ошибка загрузки профиля: {e}")
                messagebox.showerror(self.tr('error'), self.tr('load_error').format(error=e))

    def save_profile(self):
        """Сохранение профиля в файл."""
        filename = filedialog.asksaveasfilename(
            title=self.tr('save_profile_title'),
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            defaultextension=".json"
        )

        if filename:
            try:
                profile = {
                    'button_assignments': self.button_assignments,
                    'encoder_assignments': self.encoder_assignments,
                    'config': self.device_config,
                    'led_state': {
                        'mode': self.led_mode_var.get(),
                        'brightness': int(self.brightness_var.get()),
                        'rgb': [
                            int(self.current_led_rgb[0]),
                            int(self.current_led_rgb[1]),
                            int(self.current_led_rgb[2]),
                        ],
                    },
                }

                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(profile, f, indent=2, ensure_ascii=False)

                # Сохраняем путь как последний профиль
                self.last_profile_path = filename
                self._save_app_settings()

                self.log_info(f"Профиль сохранен: {Path(filename).name}")
                messagebox.showinfo(self.tr('success'), self.tr('save_ok'))
            except Exception as e:
                self.log_info(f"✗ Ошибка сохранения профиля: {e}")
                messagebox.showerror(self.tr('error'), self.tr('save_error').format(error=e))

    # ===== Локализация =====

    def on_language_changed(self, event):
        """Обработка смены языка."""
        lang_text = self.lang_var.get()
        self.current_language = 'ru' if lang_text == 'Русский' else 'en'
        self._save_app_settings()
        self.rebuild_ui_for_language()
        self.log_info(f"Язык изменен на: {lang_text}")

    def rebuild_ui_for_language(self):
        """Пересобирает интерфейс, чтобы применить переводы ко всем заголовкам/кнопкам."""
        for widget in self.root.winfo_children():
            widget.destroy()

        self.root.title(self.tr('title'))
        self.create_ui()

        if self.device:
            self.status_indicator.itemconfig(self.status_circle, fill=self.colors['success'])
            self.status_label.config(text=self.tr('connected'))
            self.connect_btn.config(text=self.tr('disconnect'))
            if self.device_config:
                self.update_ui_from_config()
        else:
            self.status_indicator.itemconfig(self.status_circle, fill=self.colors['error'])
            self.status_label.config(text=self.tr('disconnected'))
            self.connect_btn.config(text=self.tr('connect'))

    def _button_action_options(self):
        """Возвращает локализованные варианты типов действий кнопки."""
        if self.current_language == 'ru':
            return [
                "none - Не назначено",
                "keyboard - Клавиша/сочетание",
                "multimedia - Мультимедиа",
                "launch_app - Запуск приложения",
                "macro - Макрос",
                "script - Скрипт",
            ]

        return [
            "none - Unassigned",
            "keyboard - Key/Shortcut",
            "multimedia - Multimedia",
            "launch_app - Launch app",
            "macro - Macro",
            "script - Script",
        ]

    def _default_action_type_label(self):
        """Возвращает локализованное значение по умолчанию для combobox типа действия."""
        return "none - Не назначено" if self.current_language == 'ru' else "none - Unassigned"

    def _button_action_label_from_type(self, action_type: str):
        """Преобразует внутренний тип кнопки в локализованный label для combobox."""
        ru_map = {
            'none': 'none - Не назначено',
            'keyboard': 'keyboard - Клавиша/сочетание',
            'multimedia': 'multimedia - Мультимедиа',
            'launch_app': 'launch_app - Запуск приложения',
            'macro': 'macro - Макрос',
            'script': 'script - Скрипт',
        }
        en_map = {
            'none': 'none - Unassigned',
            'keyboard': 'keyboard - Key/Shortcut',
            'multimedia': 'multimedia - Multimedia',
            'launch_app': 'launch_app - Launch app',
            'macro': 'macro - Macro',
            'script': 'script - Script',
        }

        mapping = ru_map if self.current_language == 'ru' else en_map
        return mapping.get(action_type, self._default_action_type_label())

    # ===== Лог =====

    def log_info(self, message: str):
        """Добавление сообщения в лог."""
        self.info_text.config(state="normal")
        self.info_text.insert("end", f"{message}\n")
        self.info_text.see("end")
        self.info_text.config(state="disabled")

    def on_closing(self):
        """Обработка закрытия окна."""
        self.disconnect_device()
        self.root.destroy()


def main():
    """Главная функция."""
    root = tk.Tk()
    app = BFDeckApp(root)

    root.protocol("WM_DELETE_WINDOW", app.on_closing)

    # Запускаем главный цикл tkinter
    root.mainloop()


if __name__ == "__main__":
    main()
