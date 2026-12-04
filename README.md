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

```bash
pyinstaller deeplink_runner_qt.spec
```
