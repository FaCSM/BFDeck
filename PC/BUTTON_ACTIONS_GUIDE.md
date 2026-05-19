# BUTTON ACTIONS GUIDE

Документ описывает все типы действий, которые можно назначить кнопкам в приложении `HID/new/main.py`.

## Важно

- Действие кнопки выполняется только на событии `RELEASED`.
- Если тип действия `none`, команда не выполняется.
- Для большинства действий используется `pyautogui`.

## 1. `none`

Назначение отсутствует.

- Параметры: пусто
- Результат: ничего не выполняется

## 2. `keyboard`

Нажатие клавиши или сочетания клавиш через `pyautogui.hotkey(...)`.

- Параметры: строка вида `Ctrl+C`, `Alt+Tab`, `Shift+F10`, `Win+R`
- Формат:
  - Разделитель комбинаций: `+`
  - Регистр не важен
  - Пробелы удаляются автоматически

Поддерживаемые алиасы:

- `ctrl`, `control` -> `ctrl`
- `win`, `windows` -> `win`
- `enter`, `return` -> `enter`
- `esc`, `escape` -> `escape`
- `del`, `delete` -> `delete`
- `volume` и мультимедиа клавиши сюда не относятся (используйте `multimedia`)

Примеры:

- `Ctrl+C`
- `Ctrl+Shift+S`
- `Alt+Tab`
- `Win+R`
- `PageUp`

## 3. `multimedia`

Мультимедийные команды через `pyautogui.press(...)`.

- Параметры: одно слово или snake_case
- Пробелы заменяются на `_`
- Регистр не важен

Поддерживаемые значения:

- `volume_up`, `volumeup`
- `volume_down`, `volumedown`
- `mute`, `volume_mute`
- `play`, `pause`, `play_pause`, `playpause`
- `next`, `next_track`
- `prev`, `previous`, `prev_track`
- `stop`

Примеры:

- `volume_up`
- `mute`
- `play_pause`
- `next_track`

## 4. `launch_app`

Запуск приложения или shell-команды через `subprocess.Popen(..., shell=True)`.

- Параметры:
  - Путь к `.exe`/скрипту
  - Или команда оболочки

Поведение:

- Если путь существует: запуск файла
- Если путь не найден: попытка запуска как команды

Примеры:

- `C:\Program Files\Google\Chrome\Application\chrome.exe`
- `notepad`
- `code`
- `explorer C:\Users`

## 5. `macro`

Последовательность команд, разделенных запятыми.

- Разделитель шагов: `,`
- Поддерживаются 3 вида шага:
  - `delay:<ms>` -> пауза в миллисекундах
  - `type:<text>` -> печать текста
  - `<key>` -> одиночное нажатие клавиши через `pyautogui.press(...)`

Примеры:

- `ctrl,shift,esc`
- `type:Hello world,enter`
- `ctrl,s,delay:300,alt,tab`
- `type:Build started,enter,delay:500,type:Build done`

## 6. `script`

Выполнение Python-кода через `exec(...)`.

- Параметры:
  - Либо путь к `.py` файлу
  - Либо inline Python-код

Примеры:

- `C:\scripts\my_action.py`
- `print('Hello from button')`

## Рекомендации

- Для системных hotkey лучше использовать `keyboard`.
- Для громкости/плеера лучше использовать `multimedia`.
- Для цепочек действий используйте `macro`.
- `script` используйте аккуратно: выполняется как есть.

## Диагностика проблем

- Команда не выполняется: проверьте тип действия и параметры.
- Нет реакции на кнопки: убедитесь, что устройство подключено и кнопка включена в конфиге.
- Ошибки клавиш/мультимедиа: проверьте, что установлен `pyautogui` в активном окружении.
