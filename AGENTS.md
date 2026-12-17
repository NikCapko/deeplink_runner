# AGENTS.md

Инструкции для ИИ-агентов и контрибьюторов, работающих с этим репозиторием.

## О проекте

**Deeplink Runner** — настольная утилита для запуска Android deeplink'ов через ADB.
Есть выбор устройства, история запусков, избранное с названиями, импорт/экспорт в JSON.
Интерфейс на русском языке, тёмная и светлая темы в цветах VS Code Dark+/Light+.

## Стек

- Python 3.9+
- **PySide6** (Qt 6). Проект переведён с PyQt5 — не возвращайте PyQt5/PyQt6 и не смешивайте биндинги.
- Сборка: PyInstaller через `build.py` (кроссплатформенная обёртка, запускается
  на целевой ОС). Spec-файл генерируется автоматически в `build/pyinstaller/`
  и не коммитится (`*.spec` в `.gitignore`).

## Структура

```
deeplink_runner_qt.py  # точка входа, UI и логика ADB/данных
theme.py               # палитры, QPalette и QSS тем VS Code Dark+/Light+, иконки темы
build.py               # сборка через PyInstaller под macOS/Windows/Linux
requirements.txt       # зависимости (PySide6)
README.md              # описание и инструкции для пользователя
assets/icon.svg        # исходник иконки приложения
assets/icon.png        # иконка 1024x1024 (Linux, иконка окна)
assets/icon.icns       # иконка macOS (генерируется из SVG)
assets/icon.ico        # иконка Windows (генерируется из SVG)
assets/icons/hicolor/<size>x<size>/apps/deeplink-runner.png
                       # иконки Linux для установки (генерируются из SVG)
packaging/linux/deeplink-runner.desktop  # шаблон пункта меню Linux
tools/make_icons.py    # регенерация PNG/ICNS/ICO и hicolor-иконок Linux
tools/install_linux.py # установка бинарника, иконок и .desktop в ~/.local
sample/preview_dark.png  # скриншот интерфейса, тёмная тема (обновляйте при заметных изменениях UI)
sample/preview_light.png # скриншот интерфейса, светлая тема
```

## Запуск и проверка

```bash
source .venv/bin/activate
pip install -r requirements.txt
python deeplink_runner_qt.py
```

Headless-проверка, что приложение собирается и запускается:

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/python -c "
from PySide6.QtWidgets import QApplication
from theme import apply_theme
import deeplink_runner_qt as m
app = QApplication([])
apply_theme(app)
w = m.DeeplinkLauncher()
w.show()
print('OK')
"
```

Перед коммитом минимум:
- `python -m py_compile deeplink_runner_qt.py theme.py`
- headless-запуск выше без ошибок и предупреждений Qt о QSS;
- при изменениях избранного — сценарий: старый JSON → миграция в папки,
  перемещение/порядок → сохранение → повторная загрузка, импорт v1 и v2.

## Правила разработки

- **Qt6/PySide6 API**: используйте scoped-enum'ы (`QMessageBox.StandardButton.Yes`,
  `QSizePolicy.Policy.Expanding`), `app.exec()` вместо `exec_()`.
- **Тема**: все цвета и стили — в `theme.py` (`DARK_COLORS`/`LIGHT_COLORS`),
  не хардкодьте цвета в виджетах. Переключение — `apply_theme(app, mode)` +
  `save_theme_mode()`, выбор хранится в `QSettings` (организация/приложение
  `DeeplinkRunner`). Для акцентной кнопки используйте `setObjectName("primaryButton")`,
  для опасного действия — `setObjectName("dangerButton")`,
  для приглушённого текста — `setObjectName("mutedLabel")`.
- **Иконки**: источник истины — `assets/icon.svg`. Не правьте
  `icon.png/.icns/.ico` и `assets/icons/hicolor/` руками, а перегенерируйте:
  `python tools/make_icons.py`. Иконка окна берётся через
  `app_icon()`/`resource_path()`; в собранный бандл PNG попадает через
  `--add-data` в `build.py`.
- **Linux-интеграция**: имя иконки `deeplink-runner` должно совпадать с
  `Icon=` в `packaging/linux/deeplink-runner.desktop` и с
  `app.setDesktopFileName("deeplink-runner")` в `main()`. Установка —
  `tools/install_linux.py` (кладёт бинарник в `~/.local/bin`, иконки в
  hicolor, пункт меню в `~/.local/share/applications`).
- **UI-тексты** — на русском, в стиле существующих.
- **Данные**: `deeplinks.json` в системной папке приложения (см. `get_app_data_dir()`).
  Ключ `APP_NAME` менять нельзя — это сломает доступ к уже сохранённым данным.
- **Избранное**: `FavoritesTree` (`QTreeWidget`) с папками **только одного уровня**
  и drag&drop. Не возвращайте `QListWidget`. Порядок и вложенность хранятся в JSON,
  источник истины для UI — дерево; после любого изменения вызывайте
  `persist_favorites()`. В корне папки всегда идут выше ссылок: новые папки
  вставляйте через `insert_folder_item()`, после drag&drop вызывайте
  `enforce_root_order()` (это уже делает `dropEvent`). Префикс `|_ ` у ссылок
  внутри папок — только отображение; имя и deeplink хранятся в ролях
  `ROLE_NAME`/`ROLE_DEEPLINK`, текст обновляйте через `update_favorite_labels()`.
  Состояние папок хранится в поле `expanded`; изменения ловятся через
  `itemExpanded`/`itemCollapsed`. При загрузке и импорте подавляйте запись
  флагом `_loading_favorites`, чтобы не пересохранять файл на старте.
- **Формат данных v2**: `favorites` — список узлов `{"type": "link", ...}` и
  `{"type": "folder", "children": [...]}`. `load_data()` автоматически мигрирует
  старый плоский формат через `normalize_favorites()`; импорт принимает обе версии,
  экспорт пишет версию 2. При изменении схемы обновляйте нормализацию,
  импорт и экспорт вместе.
- **ADB**: путь ищется в `resolve_adb()`; учитывайте Windows/macOS/Linux.
  Внешние команды запускайте с `capture_output=True` и таймаутом.
- **Сигналы Qt**: помните, что `clicked` передаёт `bool`. Если слот принимает
  необязательный аргумент (например `refresh_devices(notify=True)`), подключайте
  через `lambda: ...`, иначе `False` попадёт в параметр.
- Не удаляйте пользовательские данные и не выполняйте `adb`-команды, меняющие
  состояние устройства, без явной просьбы.
- Не запускайте GUI-приложения в фоне без необходимости; для проверок используйте
  `QT_QPA_PLATFORM=offscreen`.
- **Никогда не запускайте тесты и одноразовые скрипты на реальном файле данных.**
  Подменяйте `deeplink_runner_qt.DATA_FILE` на путь в `/tmp` или задавайте
  `DEEPLINK_RUNNER_DATA_FILE`. Иначе `save_data()`/`persist_favorites()` затрут
  данные пользователя. Перед экспериментами делайте копию `deeplinks.json`.
  При каждом сохранении приложение само создаёт `deeplinks.json.bak`.

## Обновление превью

Скриншоты `sample/preview_dark.png` и `sample/preview_light.png` делаются
headless-рендером окна с демо-данными (подмените `load_data`/`get_devices_info`
и `DATA_FILE`), примерно так:

```python
for mode, filename in (
    ("dark", "sample/preview_dark.png"),
    ("light", "sample/preview_light.png"),
):
    apply_theme(app, mode)
    window = m.DeeplinkLauncher(theme_mode=mode)
    window.show()
    app.processEvents()
    window.grab().save(filename)
    window.close()
    window.deleteLater()
    app.processEvents()
```

Не коммитьте скриншоты с реальными ссылками и серийниками устройств — только демо-данные.

## Git

- Не коммитьте `build/`, `dist/`, `__pycache__/`, `*.spec`, `.venv`.
- Сообщения коммитов — короткие, в стиле истории (`add ...`, `fix ...`, `update ...`).
