"""
Модуль для управления конфигами BFDeck
"""

import json

# Дефолтная конфигурация
DEFAULT_CONFIG = {
    "buttons": [{"pin": i, "enabled": i in [0, 1, 2]} for i in range(14)],
    "encoder1": {
        "pin_a": 28,
        "pin_b": 27,
        "enabled": False
    },
    "encoder2": {
        "pin_a": 14,
        "pin_b": 15,
        "pin_btn": 26,
        "enabled": False
    },
    "led_strip": {
        "pin": 29,
        "count": 10,
        "enabled": False
    },
    "debounce_ms": 50,
    "encoder_poll_ms": 1,
    "encoder_filter_threshold": 2,
    "led_update_ms": 50
}


def load_config():
    """
    Загружает конфигурацию из config.json.
    Returns:
        dict: Словарь конфигурации или дефолтная конфигурация при ошибке.
    """
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
            print("Config loaded successfully")
            return config
    except Exception as e:
        print(f"Error loading config: {e}")
        print("Using default config")
        return DEFAULT_CONFIG.copy()

def save_config(config_dict):
    """
    Сохраняет конфигурацию в config.json.
    Args:
        config_dict (dict): Словарь конфигурации для сохранения.
    Returns:
        bool: True если успешно, False при ошибке.
    """
    try:
        with open('config.json', 'w') as f:
            json.dump(config_dict, f)
            print("Config saved successfully")
            return True
    except Exception as e:
        print(f"Error saving config: {e}")
        return False

def get_enabled_buttons(config):
    """
    Возвращает список пинов активных кнопок.
    Args:
        config (dict): Словарь конфигурации.
    Returns:
        list: Список номеров пинов где enabled=True.
    """
    buttons = config.get('buttons', [])
    return [btn['pin'] for btn in buttons if btn.get('enabled', False)]

def get_encoder_cfg(config, enc_id):
    """
    Возвращает конфигурацию энкодера.
    Args:
        config (dict): Словарь конфигурации.
        enc_id (int): ID энкодера (1 или 2).
    Returns:
        dict or None: Конфигурация энкодера или None если отключен.
    """
    key = f'encoder{enc_id}'
    enc_cfg = config.get(key, {})

    if enc_cfg.get('enabled', False):
        return enc_cfg
    return None


def get_led_cfg(config):
    """
    Возвращает конфигурацию LED ленты.
    Args:
        config (dict): Словарь конфигурации.
    Returns:
        dict or None: Конфигурация LED или None если отключена.
    """
    led_cfg = config.get('led_strip', {})

    if led_cfg.get('enabled', False):
        return led_cfg
    return None

