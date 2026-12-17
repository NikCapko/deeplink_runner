# Deeplink Runner

Небольшая утилита для запуска диплинков на Android-устройствах через ADB,
с историей, избранным и импортом/экспортом в JSON.

<p align="center">
  <img src="sample/preview_dark.png" width="49%" alt="Тёмная тема">
  <img src="sample/preview_light.png" width="49%" alt="Светлая тема">
</p>

## Стек

- Python 3.9+
- [PySide6](https://doc.qt.io/qtforpython-6/) (Qt 6)
- Тёмная и светлая темы в цветах **VS Code Dark+ / Light+**

## Установка

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Также нужен `adb` из Android platform-tools в `PATH`.

## Запуск

```bash
python deeplink_runner_qt.py
```

## Возможности

- выбор подключённого устройства (серийник, модель, версия Android);
- запуск диплинка на выбранном устройстве;
- история запусков;
- избранное в виде дерева: папки и ссылки;
- ссылки внутри папок помечаются префиксом `|_` для наглядности;
- состояние папок (свёрнута/развёрнута) запоминается между запусками;
- папки всегда отображаются сверху, новая папка добавляется в конец блока папок;
- клик по папке сворачивает/разворачивает её;
- ручной порядок и перемещение drag&drop (ссылки — между папками и корнем,
  папки — только верхнего уровня; после перемещения папки снова оказываются сверху;
  свёрнутая папка не раскрывается при перемещении в неё ссылки);
- переименование и удаление записей и папок;
- импорт и экспорт данных в JSON (поддерживается старый формат без папок);
- тёмная/светлая тема VS Code, переключение иконкой в правом нижнем углу
  статус-бара (выбор запоминается);
- статус-бар с состоянием ADB.

Данные хранятся в `deeplinks.json` в системной папке приложения:

- Linux: `~/.local/share/ADB Deeplink Launcher/`
- macOS: `~/Library/Application Support/ADB Deeplink Launcher/`
- Windows: `%APPDATA%\ADB Deeplink Launcher\`

Формат избранного (версия 2):

```json
"favorites": [
  {
    "type": "folder",
    "name": "Работа",
    "expanded": true,
    "children": [
      {"type": "link", "name": "Профиль", "deeplink": "myapp://open/profile"}
    ]
  },
  {"type": "link", "name": "Корзина", "deeplink": "myapp://open/cart"}
]
```

Перед каждой записью создаётся резервная копия `deeplinks.json.bak`.

## Сборка

Для сборки используется `build.py` (обёртка над PyInstaller). PyInstaller
не умеет кросс-компиляцию, поэтому скрипт запускается на каждой целевой ОС:

```bash
pip install pyinstaller   # или: python build.py --install-deps

python build.py           # сборка под текущую ОС в dist/
python build.py --onefile # один файл вместо папки
python build.py --zip     # дополнительно zip-архив для раздачи
python build.py --console # с консолью (для отладки)
python build.py --dry-run # показать команду сборки без запуска
```

Результат:

- macOS — `dist/DeeplinkRunner.app`;
- Windows — `dist/DeeplinkRunner/DeeplinkRunner.exe` (`--onefile` — `dist/DeeplinkRunner.exe`);
- Linux — `dist/DeeplinkRunner/` (`--onefile` — `dist/DeeplinkRunner`).

Иконка подхватывается из `assets/icon.icns` (macOS), `assets/icon.ico`
(Windows) или `assets/icon.png` (Linux), либо задаётся через `--icon`.
Исходник — `assets/icon.svg`; после его изменения перегенерируйте форматы:

```bash
python tools/make_icons.py
```

Скрипт также раскладывает PNG по размерам в `assets/icons/hicolor/` —
это набор для установки на Linux.

### Установка на Linux

Кроме бинарника, для меню нужны иконки темы hicolor и `.desktop`-файл.
Скрипт установки копирует программу в `~/.local/bin`, иконки — в
`~/.local/share/icons/hicolor`, пункт меню — в
`~/.local/share/applications`, после чего обновляет кэши:

```bash
python tools/install_linux.py                 # dist/DeeplinkRunner → ~/.local
python tools/install_linux.py --app ~/bin/my_build
python tools/install_linux.py --prefix /usr/local
python tools/install_linux.py --uninstall
```

Шаблон пункта меню лежит в `packaging/linux/deeplink-runner.desktop`;
при установке в `Exec=`/`TryExec=` подставляется полный путь к бинарнику.

Бандл macOS не подписан: для распространения его нужно подписать и
нотаризовать, иначе Gatekeeper заблокирует запуск.
