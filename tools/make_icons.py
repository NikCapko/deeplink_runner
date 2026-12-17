#!/usr/bin/env python3
"""Генерирует иконки приложения из assets/icon.svg.

Создаёт:
  assets/icon.png   1024x1024 — иконка окна
  assets/icon.icns  macOS (через iconutil, только на macOS)
  assets/icon.ico   Windows (многоразмерный, PNG-сжатие)
  assets/icons/hicolor/<size>/apps/deeplink-runner.png
                    набор для установки на Linux (тема иконок hicolor)

Запуск:
  python tools/make_icons.py
"""

import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

# Рендерим без окна и без дисплея.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QBuffer, QIODevice, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QImage, QPainter  # noqa: E402
from PySide6.QtSvg import QSvgRenderer  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SVG_PATH = ROOT / "assets" / "icon.svg"
PNG_PATH = ROOT / "assets" / "icon.png"
ICNS_PATH = ROOT / "assets" / "icon.icns"
ICO_PATH = ROOT / "assets" / "icon.ico"
HICOLOR_DIR = ROOT / "assets" / "icons" / "hicolor"

# Linux: имена совпадают с Icon= и именем файла .desktop из packaging/linux.
LINUX_ICON_NAME = "deeplink-runner"
LINUX_SIZES = (16, 22, 24, 32, 48, 64, 96, 128, 256, 512)

# macOS-иконки по гайдлайнам Apple занимают не весь холст 1024, а ~824 px.
MACOS_MARGIN_RATIO = 100 / 1024

ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)


def render(svg, size, margin_ratio=0.0):
    """Рендерит SVG в квадратное PNG-изображение нужного размера."""
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)

    margin = size * margin_ratio
    area = QRectF(margin, margin, size - 2 * margin, size - 2 * margin)

    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    svg.render(painter, area)
    painter.end()
    return image


def png_bytes(image):
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(buffer.data())


def write_ico(images, path):
    """Пишет многоразмерный .ico с PNG-кадрами (Vista+)."""
    frames = []
    for image in images:
        data = png_bytes(image)
        width, height = image.width(), image.height()
        frames.append((width, height, data))

    header = struct.pack("<HHH", 0, 1, len(frames))
    offset = len(header) + 16 * len(frames)
    entries = b""
    payload = b""

    for width, height, data in frames:
        entry = struct.pack(
            "<BBBBHHII",
            0 if width >= 256 else width,
            0 if height >= 256 else height,
            0,  # палитра не нужна
            0,  # reserved
            1,  # color planes
            32,  # bits per pixel
            len(data),
            offset,
        )
        entries += entry
        payload += data
        offset += len(data)

    with open(path, "wb") as f:
        f.write(header + entries + payload)


def write_icns(svg, path):
    if sys.platform != "darwin" or shutil.which("iconutil") is None:
        print("iconutil недоступен — .icns пропущен (нужен macOS)")
        return

    variants = [
        ("icon_16x16.png", 16),
        ("icon_16x16@2x.png", 32),
        ("icon_32x32.png", 32),
        ("icon_32x32@2x.png", 64),
        ("icon_128x128.png", 128),
        ("icon_128x128@2x.png", 256),
        ("icon_256x256.png", 256),
        ("icon_256x256@2x.png", 512),
        ("icon_512x512.png", 512),
        ("icon_512x512@2x.png", 1024),
    ]

    with tempfile.TemporaryDirectory() as tmp:
        iconset = Path(tmp) / "icon.iconset"
        iconset.mkdir()
        for name, size in variants:
            render(svg, size, MACOS_MARGIN_RATIO).save(str(iconset / name), "PNG")
        subprocess.run(
            ["iconutil", "-c", "icns", str(iconset), "-o", str(path)],
            check=True,
        )


def write_linux_icons(svg):
    """Раскладывает PNG по каталогам темы hicolor для установки на Linux."""
    for size in LINUX_SIZES:
        target = (
            HICOLOR_DIR
            / ("%dx%d" % (size, size))
            / "apps"
            / ("%s.png" % LINUX_ICON_NAME)
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        render(svg, size).save(str(target), "PNG")


def main():
    if not SVG_PATH.is_file():
        sys.exit(f"Не найден исходник иконки: {SVG_PATH}")

    svg = QSvgRenderer(str(SVG_PATH))
    if not svg.isValid():
        sys.exit(f"PySide6 не смог прочитать SVG: {SVG_PATH}")

    render(svg, 1024).save(str(PNG_PATH), "PNG")
    print(f"PNG:  {PNG_PATH}")

    write_ico([render(svg, size) for size in ICO_SIZES], ICO_PATH)
    print(f"ICO:  {ICO_PATH}")

    write_icns(svg, ICNS_PATH)
    if ICNS_PATH.is_file():
        print(f"ICNS: {ICNS_PATH}")

    write_linux_icons(svg)
    print(
        "Linux: %s (%s px)"
        % (HICOLOR_DIR, ", ".join(str(size) for size in LINUX_SIZES))
    )


if __name__ == "__main__":
    main()
