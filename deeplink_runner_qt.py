#!/usr/bin/env python3

import json
import os
import shutil
import subprocess
import sys

from PySide6.QtCore import QSettings, QSize, Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QStyle,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from theme import apply_theme, theme_icon

APP_NAME = "ADB Deeplink Launcher"

SETTINGS_ORG = "DeeplinkRunner"
SETTINGS_APP = "DeeplinkRunner"

THEME_DARK = "dark"
THEME_LIGHT = "light"

NODE_FOLDER = "folder"
NODE_LINK = "link"
NESTED_LINK_PREFIX = "|_ "

ROLE_NODE_TYPE = Qt.ItemDataRole.UserRole
ROLE_NAME = Qt.ItemDataRole.UserRole + 1
ROLE_DEEPLINK = Qt.ItemDataRole.UserRole + 2


def resolve_adb():
    candidates = [
        "adb",  # если вдруг повезёт
        "/opt/homebrew/bin/adb",  # macOS Apple Silicon
        "/usr/local/bin/adb",  # macOS Intel
        "/usr/bin/adb",  # редко, но бывает
    ]

    # Windows
    if sys.platform.startswith("win"):
        candidates.extend(
            [
                os.path.join(
                    os.environ.get("LOCALAPPDATA", ""),
                    "Android",
                    "Sdk",
                    "platform-tools",
                    "adb.exe",
                ),
                os.path.join(
                    os.environ.get("ProgramFiles", ""),
                    "Android",
                    "platform-tools",
                    "adb.exe",
                ),
            ]
        )

    # Linux
    if sys.platform.startswith("linux"):
        candidates.extend(["/usr/bin/adb", "/bin/adb"])

    for path in candidates:
        if shutil.which(path) or os.path.exists(path):
            return path

    return None


def get_app_data_dir():
    if sys.platform == "darwin":  # macOS
        base = os.path.join(os.path.expanduser("~"), "Library", "Application Support")
    elif sys.platform.startswith("win"):  # Windows
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
    else:  # Linux и остальные
        base = os.path.join(os.path.expanduser("~"), ".local", "share")

    app_dir = os.path.join(base, APP_NAME)
    os.makedirs(app_dir, exist_ok=True)
    return app_dir


ADB_PATH = resolve_adb()
DATA_FILE = os.environ.get("DEEPLINK_RUNNER_DATA_FILE") or os.path.join(
    get_app_data_dir(), "deeplinks.json"
)


def resource_path(relative_path):
    """Путь к ресурсу и из исходников, и из собранного PyInstaller бандла."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative_path)


def app_icon():
    icon_path = resource_path(os.path.join("assets", "icon.png"))
    return QIcon(icon_path) if os.path.isfile(icon_path) else QIcon()


def load_theme_mode():
    mode = QSettings(SETTINGS_ORG, SETTINGS_APP).value("theme", THEME_DARK)
    return mode if mode in (THEME_DARK, THEME_LIGHT) else THEME_DARK


def save_theme_mode(mode):
    QSettings(SETTINGS_ORG, SETTINGS_APP).setValue("theme", mode)


# ---------- ADB ----------
def get_devices_info():
    devices = []

    if not ADB_PATH:
        return devices

    try:
        result = subprocess.run(
            [ADB_PATH, "devices", "-l"], capture_output=True, text=True, check=True
        )

        lines = result.stdout.strip().splitlines()[1:]

        for line in lines:
            if "device" not in line:
                continue

            parts = line.split()
            serial = parts[0]

            info = {"serial": serial, "model": "Unknown", "android": "?"}

            # model из adb devices -l
            for part in parts:
                if part.startswith("model:"):
                    info["model"] = part.replace("model:", "").replace("_", " ")

            # версия Android
            try:
                version = subprocess.run(
                    [
                        ADB_PATH,
                        "-s",
                        serial,
                        "shell",
                        "getprop",
                        "ro.build.version.release",
                    ],
                    capture_output=True,
                    text=True,
                    timeout=2,
                ).stdout.strip()

                if version:
                    info["android"] = version
            except Exception:
                pass

            devices.append(info)

    except Exception:
        pass

    return devices


def run_deeplink(device, deeplink):
    if not ADB_PATH:
        raise RuntimeError("adb не найден. Установите Android platform-tools.")

    cmd = [ADB_PATH]
    if device:
        cmd += ["-s", device]

    cmd += ["shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", deeplink]

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
    output = (result.stdout + result.stderr).strip()

    if result.returncode != 0 or "Error:" in output or "Error type" in output:
        raise RuntimeError(output or f"adb завершился с кодом {result.returncode}")


# ---------- Data ----------
def make_link_node(name, deeplink):
    return {
        "type": NODE_LINK,
        "name": str(name or "").strip() or deeplink,
        "deeplink": deeplink,
    }


def normalize_favorites(raw):
    """Приводит избранное к формату v2 (папки + ссылки).

    Поддерживает старый плоский формат: [{"name": ..., "deeplink": ...}].
    """
    favorites = []

    if not isinstance(raw, list):
        return favorites

    for item in raw:
        if not isinstance(item, dict):
            continue

        if item.get("type") == NODE_FOLDER or "children" in item:
            name = str(item.get("name") or "").strip() or "Без названия"
            children = []

            for child in item.get("children", []):
                if not isinstance(child, dict):
                    continue

                deeplink = str(child.get("deeplink") or "").strip()
                if deeplink:
                    children.append(
                        make_link_node(child.get("name", ""), deeplink)
                    )

            favorites.append(
                {
                    "type": NODE_FOLDER,
                    "name": name,
                    "expanded": bool(item.get("expanded", True)),
                    "children": children,
                }
            )
            continue

        deeplink = str(item.get("deeplink") or "").strip()
        if deeplink:
            favorites.append(make_link_node(item.get("name", ""), deeplink))

    return favorites


def empty_data():
    return {"version": 2, "history": [], "favorites": []}


def load_data():
    if not os.path.exists(DATA_FILE):
        return empty_data()

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return empty_data()

    if not isinstance(data, dict):
        return empty_data()

    data["history"] = [
        link for link in data.get("history", []) if isinstance(link, str)
    ]
    data["favorites"] = normalize_favorites(data.get("favorites", []))
    data["version"] = 2
    return data


def save_data(data):
    try:
        if os.path.exists(DATA_FILE):
            shutil.copy2(DATA_FILE, DATA_FILE + ".bak")
    except Exception:
        pass

    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        QMessageBox.critical(
            None, "Ошибка сохранения", f"Не удалось сохранить данные:\n{e}"
        )


# ---------- UI ----------
class FavoritesTree(QTreeWidget):
    """Дерево избранного: папки (один уровень) и ссылки."""

    orderChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setHeaderHidden(True)
        self.setColumnCount(1)
        self.setIndentation(14)
        self.setUniformRowHeights(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)

    @staticmethod
    def is_folder(item):
        return item is not None and item.data(0, ROLE_NODE_TYPE) == NODE_FOLDER

    @staticmethod
    def is_link(item):
        return item is not None and item.data(0, ROLE_NODE_TYPE) == NODE_LINK

    def insert_folder_item(self, item):
        """Вставляет папку в конец блока папок (до ссылок)."""
        root = self.invisibleRootItem()
        folders = sum(
            1 for index in range(root.childCount()) if self.is_folder(root.child(index))
        )
        self.insertTopLevelItem(folders, item)

    def enforce_root_order(self):
        """Держит папки выше ссылок, сохраняя порядок внутри групп."""
        root = self.invisibleRootItem()
        items = [root.child(index) for index in range(root.childCount())]
        ordered = [item for item in items if self.is_folder(item)]
        ordered += [item for item in items if self.is_link(item)]

        if items == ordered:
            return False

        expanded = [
            (item, item.isExpanded()) for item in ordered if self.is_folder(item)
        ]
        current = self.currentItem()

        self.blockSignals(True)
        try:
            for item in ordered:
                root.removeChild(item)
            for item in ordered:
                root.addChild(item)

            for item, state in expanded:
                item.setExpanded(state)
            if current is not None:
                self.setCurrentItem(current)
        finally:
            self.blockSignals(False)

        return True

    def dropEvent(self, event):
        target = self.itemAt(event.position().toPoint())
        dragged = self.currentItem()

        if dragged is None:
            event.ignore()
            return

        position = self.dropIndicatorPosition()
        on_item = (
            position == QAbstractItemView.DropIndicatorPosition.OnItem
        )

        if self.is_folder(dragged):
            # Папки живут только в корне и не вкладываются друг в друга.
            if target is not None and (target.parent() is not None or on_item):
                event.ignore()
                return
        else:
            # Ссылку нельзя сделать дочерней для другой ссылки.
            if target is not None and on_item and not self.is_folder(target):
                event.ignore()
                return

        super().dropEvent(event)

        self.enforce_root_order()
        self.orderChanged.emit()


class DeeplinkLauncher(QMainWindow):
    def __init__(self, theme_mode=THEME_DARK):
        super().__init__()

        self.theme_mode = (
            theme_mode if theme_mode in (THEME_DARK, THEME_LIGHT) else THEME_DARK
        )
        self.adb_path = ADB_PATH
        self.devices = get_devices_info()
        self.data = load_data()
        self._loading_favorites = False

        self.setWindowTitle(APP_NAME)
        self.resize(960, 620)
        self.setMinimumSize(820, 480)

        self.init_ui()
        self.refresh_devices(notify=False)

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(16, 14, 16, 12)
        main_layout.setSpacing(12)

        # ---------- Header ----------
        header_layout = QHBoxLayout()
        header_layout.setSpacing(8)

        title = QLabel("Deeplink Runner")
        title.setObjectName("appTitle")
        header_layout.addWidget(title)
        header_layout.addStretch()

        import_btn = QPushButton("Импорт…")
        import_btn.setToolTip("Импортировать диплинки из JSON-файла")
        import_btn.clicked.connect(self.import_deeplinks)

        export_btn = QPushButton("Экспорт…")
        export_btn.setToolTip("Экспортировать историю и избранное в JSON-файл")
        export_btn.clicked.connect(self.export_deeplinks)

        header_layout.addWidget(import_btn)
        header_layout.addWidget(export_btn)
        main_layout.addLayout(header_layout)

        # ---------- Device selector ----------
        device_layout = QHBoxLayout()
        device_layout.setSpacing(8)

        device_label = QLabel("Устройство:")
        device_layout.addWidget(device_label)

        self.device_combo = QComboBox()
        self.device_combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.device_combo.setMinimumWidth(280)
        device_layout.addWidget(self.device_combo, 1)

        refresh_btn = QPushButton("Обновить")
        refresh_btn.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        refresh_btn.setToolTip("Обновить список устройств")
        refresh_btn.clicked.connect(lambda: self.refresh_devices())
        device_layout.addWidget(refresh_btn)

        main_layout.addLayout(device_layout)

        # ---------- Deeplink input ----------
        input_label_layout = QHBoxLayout()
        input_label_layout.addWidget(QLabel("Deeplink:"))

        hint_label = QLabel("Enter — запустить, двойной клик по записи — открыть")
        hint_label.setObjectName("mutedLabel")
        input_label_layout.addStretch()
        input_label_layout.addWidget(hint_label)

        main_layout.addLayout(input_label_layout)

        self.deeplink_input = QLineEdit()
        self.deeplink_input.setObjectName("deeplinkInput")
        self.deeplink_input.setPlaceholderText("myapp://open/screen?id=42")
        self.deeplink_input.setClearButtonEnabled(True)
        self.deeplink_input.returnPressed.connect(self.launch)
        main_layout.addWidget(self.deeplink_input)

        # ---------- Action buttons ----------
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(8)

        launch_btn = QPushButton("Запустить")
        launch_btn.setObjectName("primaryButton")
        launch_btn.setToolTip("Отправить deeplink на выбранное устройство")
        launch_btn.clicked.connect(self.launch)

        fav_btn = QPushButton("В избранное")
        fav_btn.setToolTip("Сохранить deeplink в избранное")
        fav_btn.clicked.connect(self.add_to_favorites)

        actions_layout.addWidget(launch_btn)
        actions_layout.addWidget(fav_btn)
        actions_layout.addStretch()

        main_layout.addLayout(actions_layout)

        # ---------- Lists ----------
        lists_layout = QHBoxLayout()
        lists_layout.setSpacing(12)

        # History
        history_box = QGroupBox("История")
        history_layout = QVBoxLayout(history_box)
        history_layout.setSpacing(8)

        self.history_list = QListWidget()
        self.history_list.itemDoubleClicked.connect(self.launch_from_history)
        self.history_list.itemClicked.connect(self.fill_from_history)

        for link in self.data["history"]:
            self.history_list.addItem(link)

        clear_history_btn = QPushButton("Очистить историю")
        clear_history_btn.clicked.connect(self.clear_history)

        history_layout.addWidget(self.history_list)
        history_layout.addWidget(clear_history_btn)

        # Favorites
        favorites_box = QGroupBox("Избранное")
        favorites_layout = QVBoxLayout(favorites_box)
        favorites_layout.setSpacing(8)

        self.favorites_tree = FavoritesTree()
        self.favorites_tree.setToolTip(
            "Клик по папке — свернуть или развернуть.\n"
            "Двойной клик по ссылке — запустить."
        )
        self.favorites_tree.itemDoubleClicked.connect(self.launch_from_favorite)
        self.favorites_tree.itemClicked.connect(self.fill_from_favorite)
        self.favorites_tree.itemExpanded.connect(
            self.on_favorite_expansion_changed
        )
        self.favorites_tree.itemCollapsed.connect(
            self.on_favorite_expansion_changed
        )
        self.favorites_tree.orderChanged.connect(self.persist_favorites)
        self.favorites_tree.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )
        self.favorites_tree.customContextMenuRequested.connect(
            self.show_favorites_menu
        )
        self.populate_favorites()

        create_folder_btn = QPushButton("Новая папка")
        create_folder_btn.setToolTip("Создать папку в корне избранного")
        create_folder_btn.clicked.connect(self.create_folder)

        rename_btn = QPushButton("Переименовать")
        rename_btn.clicked.connect(self.rename_favorite)

        delete_btn = QPushButton("Удалить")
        delete_btn.clicked.connect(self.delete_favorite)

        clear_btn = QPushButton("Удалить все")
        clear_btn.setObjectName("dangerButton")
        clear_btn.clicked.connect(self.clear_favorite)

        favorites_layout.addWidget(self.favorites_tree)

        fav_buttons_top = QHBoxLayout()
        fav_buttons_top.setSpacing(8)
        fav_buttons_top.addWidget(create_folder_btn)
        fav_buttons_top.addWidget(rename_btn)

        fav_buttons_bottom = QHBoxLayout()
        fav_buttons_bottom.setSpacing(8)
        fav_buttons_bottom.addWidget(delete_btn)
        fav_buttons_bottom.addWidget(clear_btn)

        favorites_layout.addLayout(fav_buttons_top)
        favorites_layout.addLayout(fav_buttons_bottom)

        lists_layout.addWidget(history_box)
        lists_layout.addWidget(favorites_box)

        main_layout.addLayout(lists_layout, 1)

        self.init_theme_switch()
        self.update_status()

    # ---------- Theme ----------
    def init_theme_switch(self):
        self.theme_button = QToolButton()
        self.theme_button.setObjectName("themeButton")
        self.theme_button.setAutoRaise(True)
        self.theme_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme_button.setFixedSize(24, 24)
        self.theme_button.setIconSize(QSize(18, 18))
        self.theme_button.clicked.connect(self.toggle_theme)
        self.statusBar().addPermanentWidget(self.theme_button)
        self.update_theme_button()

    def update_theme_button(self):
        if self.theme_mode == THEME_DARK:
            icon_name = "sun"
            tooltip = "Включить светлую тему"
        else:
            icon_name = "moon"
            tooltip = "Включить тёмную тему"

        self.theme_button.setIcon(theme_icon(icon_name))
        self.theme_button.setToolTip(tooltip)
        self.theme_button.setAccessibleName(tooltip)

    def toggle_theme(self):
        self.set_theme(
            THEME_LIGHT if self.theme_mode == THEME_DARK else THEME_DARK
        )

    def set_theme(self, mode):
        if mode not in (THEME_DARK, THEME_LIGHT) or mode == self.theme_mode:
            return

        self.theme_mode = mode
        apply_theme(QApplication.instance(), mode)
        save_theme_mode(mode)
        self.update_theme_button()

    # ---------- Devices ----------
    def current_device(self):
        return self.device_combo.currentData()

    def refresh_devices(self, notify=True):
        current_serial = self.current_device()

        self.devices = get_devices_info()

        self.device_combo.blockSignals(True)
        self.device_combo.clear()

        if self.devices:
            for device in self.devices:
                self.device_combo.addItem(self.format_device(device), device["serial"])

            # попытка восстановить выбранное устройство
            if current_serial:
                index = self.device_combo.findData(current_serial)
                if index >= 0:
                    self.device_combo.setCurrentIndex(index)

            self.device_combo.setEnabled(True)
        else:
            self.device_combo.addItem("Устройства не найдены", None)
            self.device_combo.setEnabled(False)

        self.device_combo.blockSignals(False)
        self.update_status()

        if notify and not self.devices:
            QMessageBox.information(
                self,
                "ADB",
                "Устройства не найдены.\n\n"
                "Проверьте, что:\n"
                "• adb установлен\n"
                "• устройство подключено\n"
                "• включён USB debugging",
            )

    def update_status(self):
        if not self.adb_path:
            text = "ADB не найден — запуск недоступен"
        elif not self.devices:
            text = "ADB: устройства не найдены"
        else:
            serial = self.current_device()
            text = f"ADB: устройств — {len(self.devices)}"
            if serial:
                text += f" • выбрано: {serial}"

        self.statusBar().showMessage(text)

    # ---------- Actions ----------
    def launch(self):
        deeplink = self.deeplink_input.text().strip()
        if not deeplink:
            QMessageBox.warning(self, "Ошибка", "Введите диплинк")
            return

        if not self.adb_path:
            QMessageBox.critical(
                self,
                "ADB не найден",
                "adb не найден в системе.\n\n"
                "Установите Android platform-tools и добавьте adb в PATH.",
            )
            return

        if not self.devices:
            QMessageBox.warning(
                self,
                "Устройство не выбрано",
                "Подключите устройство и обновите список.",
            )
            return

        try:
            run_deeplink(self.current_device(), deeplink)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка ADB", str(e))
            return

        if deeplink not in self.data["history"]:
            self.data["history"].insert(0, deeplink)
            self.history_list.insertItem(0, deeplink)
            save_data(self.data)

    # ---------- Favorites ----------
    def populate_favorites(self):
        self._loading_favorites = True
        try:
            self.favorites_tree.clear()
            for node in self.data.get("favorites", []):
                item = self.make_tree_item(node)
                self.favorites_tree.addTopLevelItem(item)
                if self.favorites_tree.is_folder(item):
                    item.setExpanded(bool(node.get("expanded", True)))
            self.favorites_tree.enforce_root_order()
        finally:
            self._loading_favorites = False

    def make_tree_item(self, node, nested=False):
        if node.get("type") == NODE_FOLDER:
            name = node.get("name") or "Без названия"
            item = QTreeWidgetItem([name])
            item.setData(0, ROLE_NODE_TYPE, NODE_FOLDER)
            item.setData(0, ROLE_NAME, name)
            item.setIcon(
                0, self.style().standardIcon(QStyle.StandardPixmap.SP_DirIcon)
            )

            font = item.font(0)
            font.setBold(True)
            item.setFont(0, font)

            item.setFlags(
                Qt.ItemFlag.ItemIsEnabled
                | Qt.ItemFlag.ItemIsSelectable
                | Qt.ItemFlag.ItemIsDragEnabled
                | Qt.ItemFlag.ItemIsDropEnabled
            )

            for child in node.get("children", []):
                if child.get("type") == NODE_LINK and child.get("deeplink"):
                    item.addChild(self.make_tree_item(child, nested=True))

            return item

        deeplink = node.get("deeplink", "")
        name = node.get("name") or deeplink
        item = QTreeWidgetItem(
            [
                self.format_favorite(
                    {"name": name, "deeplink": deeplink}, nested=nested
                )
            ]
        )
        item.setData(0, ROLE_NODE_TYPE, NODE_LINK)
        item.setData(0, ROLE_NAME, name)
        item.setData(0, ROLE_DEEPLINK, deeplink)
        item.setFlags(
            Qt.ItemFlag.ItemIsEnabled
            | Qt.ItemFlag.ItemIsSelectable
            | Qt.ItemFlag.ItemIsDragEnabled
        )
        return item

    @staticmethod
    def node_from_item(item):
        if FavoritesTree.is_folder(item):
            children = []
            for index in range(item.childCount()):
                child = item.child(index)
                if not FavoritesTree.is_link(child):
                    continue
                deeplink = child.data(0, ROLE_DEEPLINK)
                if deeplink:
                    children.append(
                        make_link_node(child.data(0, ROLE_NAME), deeplink)
                    )

            return {
                "type": NODE_FOLDER,
                "name": item.data(0, ROLE_NAME) or item.text(0),
                "expanded": item.isExpanded() or item.childCount() == 0,
                "children": children,
            }

        return make_link_node(
            item.data(0, ROLE_NAME), item.data(0, ROLE_DEEPLINK) or ""
        )

    def collect_favorites(self):
        root = self.favorites_tree.invisibleRootItem()
        return [
            self.node_from_item(root.child(index))
            for index in range(root.childCount())
        ]

    def persist_favorites(self):
        self.update_favorite_labels()
        self.data["favorites"] = self.collect_favorites()
        self.data["version"] = 2
        save_data(self.data)

    def on_favorite_expansion_changed(self, item):
        if self._loading_favorites:
            return
        if not self.favorites_tree.is_folder(item):
            return
        self.persist_favorites()

    def update_favorite_labels(self):
        root = self.favorites_tree.invisibleRootItem()
        for index in range(root.childCount()):
            item = root.child(index)
            if self.favorites_tree.is_folder(item):
                for child_index in range(item.childCount()):
                    child = item.child(child_index)
                    if self.favorites_tree.is_link(child):
                        self.set_link_label(child, nested=True)
            elif self.favorites_tree.is_link(item):
                self.set_link_label(item, nested=False)

    def set_link_label(self, item, nested):
        name = item.data(0, ROLE_NAME) or item.data(0, ROLE_DEEPLINK) or ""
        deeplink = item.data(0, ROLE_DEEPLINK) or ""
        item.setText(
            0,
            self.format_favorite(
                {"name": name, "deeplink": deeplink}, nested=nested
            ),
        )

    def create_folder(self):
        name, ok = QInputDialog.getText(self, "Новая папка", "Название папки:")
        if not ok or not name.strip():
            return

        node = {"type": NODE_FOLDER, "name": name.strip(), "children": []}
        item = self.make_tree_item(node)
        self.favorites_tree.insert_folder_item(item)
        self._loading_favorites = True
        try:
            item.setExpanded(True)
        finally:
            self._loading_favorites = False
        self.favorites_tree.setCurrentItem(item)
        self.favorites_tree.scrollToItem(item)
        self.persist_favorites()

    def add_to_favorites(self):
        deeplink = self.deeplink_input.text().strip()
        if not deeplink:
            return

        name, ok = QInputDialog.getText(self, "Название", "Введите название:")
        if not ok or not name.strip():
            return

        node = make_link_node(name, deeplink)
        item = self.make_tree_item(node)
        self.favorites_tree.addTopLevelItem(item)
        self.favorites_tree.setCurrentItem(item)
        self.favorites_tree.scrollToItem(item)
        self.persist_favorites()

    def rename_favorite(self):
        item = self.favorites_tree.currentItem()
        if item is None:
            return

        old_name = item.data(0, ROLE_NAME) or item.text(0)
        new_name, ok = QInputDialog.getText(
            self, "Переименовать", "Новое название:", text=old_name
        )
        if not ok or not new_name.strip():
            return

        new_name = new_name.strip()
        item.setData(0, ROLE_NAME, new_name)

        if self.favorites_tree.is_folder(item):
            item.setText(0, new_name)
        else:
            self.set_link_label(item, nested=item.parent() is not None)

        self.persist_favorites()

    def delete_favorite(self):
        item = self.favorites_tree.currentItem()
        if item is None:
            return

        name = item.data(0, ROLE_NAME) or item.text(0)

        if self.favorites_tree.is_folder(item):
            count = item.childCount()
            text = f"Удалить папку:\n\n{name}?"
            if count:
                text += f"\n\nВместе со ссылками внутри: {count}"
        else:
            text = f"Удалить избранное:\n\n{name}?"

        reply = QMessageBox.question(
            self,
            "Удалить",
            text,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        parent = item.parent()
        if parent is not None:
            parent.removeChild(item)
        else:
            index = self.favorites_tree.indexOfTopLevelItem(item)
            if index >= 0:
                self.favorites_tree.takeTopLevelItem(index)

        self.persist_favorites()

    def clear_favorite(self):
        if not self.favorites_tree.topLevelItemCount():
            return

        reply = QMessageBox.question(
            self,
            "Удалить",
            "Удалить все диплинки и папки из избранного?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )

        if reply == QMessageBox.StandardButton.Yes:
            self.favorites_tree.clear()
            self.persist_favorites()

    def show_favorites_menu(self, pos):
        item = self.favorites_tree.itemAt(pos)
        menu = QMenu(self)

        if item is None:
            menu.addAction("Новая папка", self.create_folder)
        else:
            self.favorites_tree.setCurrentItem(item)

            if self.favorites_tree.is_link(item):
                menu.addAction(
                    "Запустить", lambda: self.launch_from_favorite(item)
                )
                menu.addSeparator()

            menu.addAction("Переименовать", self.rename_favorite)
            menu.addAction("Удалить", self.delete_favorite)

        menu.exec(self.favorites_tree.viewport().mapToGlobal(pos))

    def clear_history(self):
        if not self.data["history"]:
            return

        reply = QMessageBox.question(
            self,
            "Очистить историю",
            "Вы уверены, что хотите очистить историю?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )

        if reply == QMessageBox.StandardButton.Yes:
            self.data["history"].clear()
            self.history_list.clear()
            save_data(self.data)

    def fill_from_history(self, item):
        self.deeplink_input.setText(item.text())

    def launch_from_history(self, item):
        self.deeplink_input.setText(item.text())
        self.launch()

    def launch_from_favorite(self, item):
        if not self.favorites_tree.is_link(item):
            return
        deeplink = item.data(0, ROLE_DEEPLINK)
        if not deeplink:
            return
        self.deeplink_input.setText(deeplink)
        self.launch()

    def fill_from_favorite(self, item):
        if self.favorites_tree.is_folder(item):
            item.setExpanded(not item.isExpanded())
            return
        if not self.favorites_tree.is_link(item):
            return
        deeplink = item.data(0, ROLE_DEEPLINK)
        if deeplink:
            self.deeplink_input.setText(deeplink)

    @staticmethod
    def format_favorite(fav, nested=False):
        prefix = NESTED_LINK_PREFIX if nested else ""
        return f"{prefix}{fav['name']}  →  {fav['deeplink']}"

    @staticmethod
    def format_device(device):
        return f"{device['serial']} | {device['model']} | Android {device['android']}"

    def export_deeplinks(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Экспорт диплинков", "deeplinks.json", "JSON files (*.json)"
        )

        if not path:
            return

        export_data = {
            "version": 2,
            "history": self.data.get("history", []),
            "favorites": self.collect_favorites(),
        }

        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка экспорта", str(e))
            return

        QMessageBox.information(self, "Экспорт", "Диплинки успешно экспортированы")

    def import_deeplinks(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Импорт диплинков", "", "JSON files (*.json)"
        )

        if not path:
            return

        try:
            with open(path, "r", encoding="utf-8") as f:
                imported = json.load(f)
        except Exception as e:
            QMessageBox.critical(
                self, "Ошибка импорта", f"Не удалось прочитать файл:\n{e}"
            )
            return

        if not isinstance(imported, dict) or "favorites" not in imported:
            QMessageBox.critical(self, "Ошибка", "Некорректный формат файла")
            return

        imported_favorites = normalize_favorites(imported.get("favorites", []))

        # --- merge favorites ---
        existing_links = set()
        existing_folders = {}
        root = self.favorites_tree.invisibleRootItem()

        for index in range(root.childCount()):
            item = root.child(index)
            if self.favorites_tree.is_folder(item):
                existing_folders[item.data(0, ROLE_NAME) or item.text(0)] = item
                for child_index in range(item.childCount()):
                    child = item.child(child_index)
                    if self.favorites_tree.is_link(child):
                        existing_links.add(
                            (
                                child.data(0, ROLE_NAME),
                                child.data(0, ROLE_DEEPLINK),
                            )
                        )
            elif self.favorites_tree.is_link(item):
                existing_links.add(
                    (item.data(0, ROLE_NAME), item.data(0, ROLE_DEEPLINK))
                )

        added_links = 0
        added_folders = 0

        for node in imported_favorites:
            if node["type"] == NODE_FOLDER:
                folder_item = existing_folders.get(node["name"])
                created = folder_item is None

                if created:
                    folder_item = self.make_tree_item(
                        {"type": NODE_FOLDER, "name": node["name"], "children": []}
                    )
                    self.favorites_tree.insert_folder_item(folder_item)
                    existing_folders[node["name"]] = folder_item
                    added_folders += 1

                for link in node.get("children", []):
                    key = (link["name"], link["deeplink"])
                    if key in existing_links:
                        continue
                    folder_item.addChild(self.make_tree_item(link, nested=True))
                    existing_links.add(key)
                    added_links += 1

                if created:
                    self._loading_favorites = True
                    try:
                        folder_item.setExpanded(
                            bool(node.get("expanded", True))
                        )
                    finally:
                        self._loading_favorites = False
                continue

            key = (node["name"], node["deeplink"])
            if key in existing_links:
                continue

            self.favorites_tree.addTopLevelItem(self.make_tree_item(node))
            existing_links.add(key)
            added_links += 1

        self.favorites_tree.enforce_root_order()
        self.persist_favorites()

        # --- merge history ---
        added_history = 0
        for link in imported.get("history", []):
            if isinstance(link, str) and link not in self.data["history"]:
                self.data["history"].append(link)
                self.history_list.addItem(link)
                added_history += 1

        save_data(self.data)

        QMessageBox.information(
            self,
            "Импорт завершён",
            "Добавлено:\n"
            f"• Ссылок: {added_links}\n"
            f"• Папок: {added_folders}\n"
            f"• История: {added_history}",
        )


# ---------- Run ----------
def main():
    app = QApplication(sys.argv)
    if sys.platform.startswith("linux"):
        # Совпадает с именем packaging/linux/deeplink-runner.desktop:
        # нужно для сопоставления окна с .desktop и иконкой в меню/Wayland.
        app.setDesktopFileName("deeplink-runner")
    icon = app_icon()
    if not icon.isNull():
        app.setWindowIcon(icon)

    theme_mode = load_theme_mode()
    apply_theme(app, theme_mode)

    window = DeeplinkLauncher(theme_mode=theme_mode)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
