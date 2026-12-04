"""Темы приложения в цветах VS Code Dark+ / Light+."""

import math
from string import Template

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPalette, QPen, QPixmap
from PySide6.QtWidgets import QApplication

DARK_COLORS = {
    "bg": "#1e1e1e",  # редактор
    "sidebar": "#252526",  # боковая панель
    "panel": "#2d2d30",
    "input": "#3c3c3c",
    "border": "#3c3c3c",
    "border_light": "#454545",
    "fg": "#cccccc",
    "fg_bright": "#e7e7e7",
    "fg_muted": "#9d9d9d",
    "accent": "#007acc",  # status bar / focus
    "button": "#0e639c",
    "button_hover": "#1177bb",
    "button_pressed": "#0a4d7a",
    "button_hover_bg": "#3a3d41",
    "selection": "#094771",
    "hover": "#2a2d2e",
    "scrollbar": "#424242",
    "scrollbar_hover": "#4f4f4f",
    "danger": "#f48771",
    "danger_hover_bg": "#4b2a2a",
    "danger_hover_border": "#6b3333",
    "disabled_fg": "#6b6b6b",
    "status_fg": "#ffffff",
    "on_accent": "#ffffff",
}

LIGHT_COLORS = {
    "bg": "#ffffff",  # редактор
    "sidebar": "#f3f3f3",  # боковая панель
    "panel": "#e7e7e7",
    "input": "#ffffff",
    "border": "#cecece",
    "border_light": "#b0b0b0",
    "fg": "#1f1f1f",
    "fg_bright": "#000000",
    "fg_muted": "#6f6f6f",
    "accent": "#007acc",
    "button": "#007acc",
    "button_hover": "#0062a3",
    "button_pressed": "#005a9e",
    "button_hover_bg": "#e5e5e5",
    "selection": "#0060c0",
    "hover": "#e8e8e8",
    "scrollbar": "#c1c1c1",
    "scrollbar_hover": "#a8a8a8",
    "danger": "#cd3131",
    "danger_hover_bg": "#fde7e9",
    "danger_hover_border": "#f0b8bc",
    "disabled_fg": "#a0a0a0",
    "status_fg": "#ffffff",
    "on_accent": "#ffffff",
}

THEMES = {
    "dark": DARK_COLORS,
    "light": LIGHT_COLORS,
}

_QSS_TEMPLATE = Template(
    """
QWidget {
    background-color: $bg;
    color: $fg;
    font-family: "Segoe UI", "Noto Sans", "DejaVu Sans", sans-serif;
    font-size: 13px;
}

QMainWindow, QDialog {
    background-color: $bg;
}

QLabel {
    background: transparent;
}

QLabel#appTitle {
    color: $fg_bright;
    font-size: 19px;
    font-weight: 600;
}

QLabel#mutedLabel {
    color: $fg_muted;
}

QGroupBox {
    background-color: $sidebar;
    border: 1px solid $border;
    border-radius: 4px;
    margin-top: 16px;
    padding: 10px 8px 8px 8px;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 10px;
    padding: 0 4px;
    color: $fg_muted;
    background-color: $bg;
    font-weight: 600;
}

QPushButton {
    background-color: $input;
    border: 1px solid $border;
    border-radius: 3px;
    padding: 6px 14px;
    min-height: 18px;
}

QPushButton:hover {
    background-color: $button_hover_bg;
    border-color: $border_light;
}

QPushButton:pressed {
    background-color: $panel;
}

QPushButton:disabled {
    color: $disabled_fg;
    background-color: $panel;
    border-color: $border;
}

QPushButton#primaryButton {
    background-color: $button;
    border: 1px solid $button;
    color: $on_accent;
    font-weight: 600;
}

QPushButton#primaryButton:hover {
    background-color: $button_hover;
    border-color: $button_hover;
}

QPushButton#primaryButton:pressed {
    background-color: $button_pressed;
}

QPushButton#dangerButton {
    color: $danger;
}

QPushButton#dangerButton:hover {
    background-color: $danger_hover_bg;
    border-color: $danger_hover_border;
}

QLineEdit, QComboBox {
    background-color: $input;
    border: 1px solid $border;
    border-radius: 3px;
    padding: 6px 8px;
    selection-background-color: $selection;
    selection-color: $on_accent;
}

QLineEdit:focus, QComboBox:focus {
    border: 1px solid $accent;
}

QLineEdit:disabled, QComboBox:disabled {
    color: $fg_muted;
}

QLineEdit#deeplinkInput {
    font-family: "Cascadia Mono", "Consolas", "DejaVu Sans Mono", monospace;
    padding: 8px;
}

QComboBox::drop-down {
    border: none;
    width: 22px;
}

QComboBox QAbstractItemView {
    background-color: $panel;
    border: 1px solid $border_light;
    selection-background-color: $selection;
    selection-color: $on_accent;
    outline: 0;
}

QListWidget {
    background-color: $sidebar;
    border: 1px solid $border;
    border-radius: 3px;
    padding: 4px;
    outline: 0;
}

QListWidget::item {
    padding: 5px 6px;
    border-radius: 3px;
}

QListWidget::item:hover {
    background-color: $hover;
}

QListWidget::item:selected {
    background-color: $selection;
    color: $on_accent;
}

QTreeWidget {
    background-color: $sidebar;
    border: 1px solid $border;
    border-radius: 3px;
    padding: 4px;
    outline: 0;
    show-decoration-selected: 1;
}

QTreeWidget::item {
    padding: 4px 2px;
    border-radius: 3px;
}

QTreeWidget::item:hover {
    background-color: $hover;
}

QTreeWidget::item:selected {
    background-color: $selection;
    color: $on_accent;
}

QTreeWidget::branch {
    background: transparent;
}

QScrollBar:vertical {
    background: transparent;
    width: 12px;
    margin: 0;
}

QScrollBar::handle:vertical {
    background: $scrollbar;
    min-height: 24px;
    border-radius: 5px;
    margin: 2px;
}

QScrollBar::handle:vertical:hover {
    background: $scrollbar_hover;
}

QScrollBar:horizontal {
    background: transparent;
    height: 12px;
    margin: 0;
}

QScrollBar::handle:horizontal {
    background: $scrollbar;
    min-width: 24px;
    border-radius: 5px;
    margin: 2px;
}

QScrollBar::handle:horizontal:hover {
    background: $scrollbar_hover;
}

QScrollBar::add-line, QScrollBar::sub-line {
    width: 0;
    height: 0;
}

QScrollBar::add-page, QScrollBar::sub-page {
    background: transparent;
}

QToolTip {
    background-color: $sidebar;
    color: $fg;
    border: 1px solid $border_light;
    padding: 4px 6px;
}

QMenu {
    background-color: $sidebar;
    border: 1px solid $border_light;
    padding: 4px;
}

QMenu::item {
    padding: 5px 24px 5px 12px;
    border-radius: 3px;
}

QMenu::item:selected {
    background-color: $selection;
    color: $on_accent;
}

QStatusBar {
    background-color: $accent;
    color: $status_fg;
}

QStatusBar::item {
    border: none;
}

QStatusBar QLabel {
    color: $status_fg;
    background: transparent;
}

QToolButton#themeButton {
    background: transparent;
    border: none;
    border-radius: 3px;
    padding: 2px;
}

QToolButton#themeButton:hover {
    background-color: rgba(255, 255, 255, 0.18);
}

QToolButton#themeButton:pressed {
    background-color: rgba(255, 255, 255, 0.28);
}
"""
)

_QSS_BY_MODE = {
    mode: _QSS_TEMPLATE.substitute(colors) for mode, colors in THEMES.items()
}


def _build_palette(colors) -> QPalette:
    palette = QPalette()
    bg = QColor(colors["bg"])
    sidebar = QColor(colors["sidebar"])
    fg = QColor(colors["fg"])
    muted = QColor(colors["fg_muted"])
    accent = QColor(colors["accent"])
    selection = QColor(colors["selection"])
    on_accent = QColor(colors["on_accent"])

    palette.setColor(QPalette.ColorRole.Window, bg)
    palette.setColor(QPalette.ColorRole.WindowText, fg)
    palette.setColor(QPalette.ColorRole.Base, QColor(colors["input"]))
    palette.setColor(QPalette.ColorRole.AlternateBase, sidebar)
    palette.setColor(QPalette.ColorRole.ToolTipBase, sidebar)
    palette.setColor(QPalette.ColorRole.ToolTipText, fg)
    palette.setColor(QPalette.ColorRole.Text, fg)
    palette.setColor(QPalette.ColorRole.Button, QColor(colors["input"]))
    palette.setColor(QPalette.ColorRole.ButtonText, fg)
    palette.setColor(QPalette.ColorRole.BrightText, on_accent)
    palette.setColor(QPalette.ColorRole.Link, accent)
    palette.setColor(QPalette.ColorRole.Highlight, selection)
    palette.setColor(QPalette.ColorRole.HighlightedText, on_accent)
    palette.setColor(QPalette.ColorRole.PlaceholderText, muted)

    for role in (
        QPalette.ColorRole.WindowText,
        QPalette.ColorRole.Text,
        QPalette.ColorRole.ButtonText,
    ):
        palette.setColor(
            QPalette.ColorGroup.Disabled, role, QColor(colors["disabled_fg"])
        )

    return palette


def theme_icon(kind: str, size: int = 32, color: str = "#ffffff") -> QIcon:
    """Рисует иконку солнца или луны для переключателя темы."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(color))

    center = size / 2

    if kind == "sun":
        painter.drawEllipse(QPointF(center, center), size * 0.15, size * 0.15)

        pen = QPen(
            QColor(color),
            max(1.5, size * 0.07),
            Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap,
        )
        painter.setPen(pen)

        for angle in range(0, 360, 45):
            radians = math.radians(angle)
            inner = size * 0.25
            outer = size * 0.36
            painter.drawLine(
                QPointF(
                    center + math.cos(radians) * inner,
                    center + math.sin(radians) * inner,
                ),
                QPointF(
                    center + math.cos(radians) * outer,
                    center + math.sin(radians) * outer,
                ),
            )
    else:
        painter.drawEllipse(
            QPointF(center - size * 0.04, center), size * 0.30, size * 0.30
        )
        painter.setCompositionMode(
            QPainter.CompositionMode.CompositionMode_Clear
        )
        painter.drawEllipse(
            QPointF(center + size * 0.14, center - size * 0.10),
            size * 0.28,
            size * 0.28,
        )

    painter.end()
    return QIcon(pixmap)


def apply_theme(app: QApplication, mode: str = "dark") -> None:
    """Применяет Fusion-стиль, палитру и QSS выбранной темы."""
    colors = THEMES.get(mode, DARK_COLORS)

    app.setStyle("Fusion")
    app.setPalette(_build_palette(colors))
    app.setStyleSheet(_QSS_BY_MODE.get(mode, _QSS_BY_MODE["dark"]))
