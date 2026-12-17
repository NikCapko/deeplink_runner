#!/usr/bin/env python3
"""Сборка Deeplink Runner через PyInstaller под текущую платформу.

PyInstaller не умеет кросс-компиляцию: скрипт нужно запускать на целевой ОС.
  macOS   -> dist/DeeplinkRunner.app       (или бинарник при --console)
  Windows -> dist/DeeplinkRunner.exe       (или папка при --onedir)
  Linux   -> dist/DeeplinkRunner           (или папка при --onedir)

Примеры:
  python build.py                    # сборка под текущую ОС, папка dist/
  python build.py --onefile          # один файл
  python build.py --zip              # дополнительно архив для раздачи
  python build.py --name MyApp --icon assets/icon.icns
"""

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENTRY = ROOT / "deeplink_runner_qt.py"
DEFAULT_NAME = "DeeplinkRunner"
DIST_DIR = ROOT / "dist"
WORK_DIR = ROOT / "build" / "pyinstaller"

# Иконки ищутся автоматически, если лежат в assets/ с ожидаемым расширением.
ICON_CANDIDATES = {
    "darwin": ("assets/icon.icns",),
    "win32": ("assets/icon.ico",),
    "linux": ("assets/icon.png",),
}


def parse_args():
    parser = argparse.ArgumentParser(
        description="Сборка Deeplink Runner через PyInstaller под текущую платформу.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--name",
        default=DEFAULT_NAME,
        help="имя исполняемого файла / .app-бандла",
    )
    parser.add_argument(
        "--onefile",
        action="store_true",
        help="собрать одним файлом (медленнее старт, зато один артефакт)",
    )
    parser.add_argument(
        "--windowed",
        dest="windowed",
        action="store_true",
        help="GUI-приложение без консольного окна (по умолчанию)",
    )
    parser.add_argument(
        "--console",
        dest="windowed",
        action="store_false",
        help="оставить консоль (удобно для отладки)",
    )
    parser.set_defaults(windowed=True)
    parser.add_argument(
        "--icon",
        default=None,
        help="путь к иконке (.icns/.ico/.png); по умолчанию ищется в assets/",
    )
    parser.add_argument(
        "--no-clean",
        dest="clean",
        action="store_false",
        help="не чистить кэш PyInstaller перед сборкой",
    )
    parser.set_defaults(clean=True)
    parser.add_argument(
        "--zip",
        action="store_true",
        help="упаковать результат в zip-архив в dist/",
    )
    parser.add_argument(
        "--install-deps",
        action="store_true",
        help="доустановить PyInstaller через pip, если его нет",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="только показать команду сборки, ничего не запускать",
    )
    return parser.parse_args()


def format_size(num_bytes):
    for unit in ("Б", "КБ", "МБ", "ГБ"):
        if num_bytes < 1024 or unit == "ГБ":
            return "%.1f %s" % (num_bytes, unit) if unit != "Б" else "%d Б" % num_bytes
        num_bytes /= 1024.0
    return str(num_bytes)


def path_size(path):
    if path.is_file():
        return path.stat().st_size
    total = 0
    for base, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += os.path.getsize(os.path.join(base, name))
            except OSError:
                pass
    return total


def find_icon(explicit):
    if explicit:
        icon = Path(explicit).expanduser()
        if not icon.is_absolute():
            icon = ROOT / icon
        if not icon.is_file():
            sys.exit("Иконка не найдена: %s" % icon)
        return icon
    for relative in ICON_CANDIDATES.get(sys.platform, ()):
        candidate = ROOT / relative
        if candidate.is_file():
            return candidate
    return None


def ensure_module(module, package, install_deps):
    try:
        __import__(module)
        return
    except ImportError:
        pass
    if not install_deps:
        sys.exit(
            "Не найден %s. Установите зависимости:\n"
            "  %s -m pip install -r requirements.txt %s\n"
            "или запустите скрипт с --install-deps."
            % (package, sys.executable, package)
        )
    subprocess.check_call([sys.executable, "-m", "pip", "install", package])


def build_command(args, icon):
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--name",
        args.name,
        "--distpath",
        str(DIST_DIR),
        "--workpath",
        str(WORK_DIR),
        "--specpath",
        str(WORK_DIR),
        "--onefile" if args.onefile else "--onedir",
        "--windowed" if args.windowed else "--console",
    ]
    if args.clean:
        cmd.append("--clean")
    if icon:
        cmd.extend(["--icon", str(icon)])
    # PNG нужен приложению в рантайме для иконки окна (resource_path).
    runtime_icon = ROOT / "assets" / "icon.png"
    if runtime_icon.is_file():
        cmd.extend(["--add-data", "%s%sassets" % (runtime_icon, os.pathsep)])
    if sys.platform == "darwin":
        cmd.extend(["--osx-bundle-identifier", "org.deeplinkrunner.app"])
    cmd.append(str(ENTRY))
    return cmd


def find_artifact(name, onefile):
    if sys.platform == "darwin":
        app = DIST_DIR / ("%s.app" % name)
        if app.exists():
            return app
    if onefile:
        if sys.platform == "win32":
            exe = DIST_DIR / ("%s.exe" % name)
            return exe if exe.exists() else None
        binary = DIST_DIR / name
        return binary if binary.exists() else None
    # --onedir: на Windows исполняемый файл лежит внутри папки.
    folder = DIST_DIR / name
    if not folder.is_dir():
        return None
    if sys.platform == "win32":
        exe = folder / ("%s.exe" % name)
        return folder if exe.exists() else None
    return folder


def print_platform_notes(artifact):
    print()
    if sys.platform == "darwin":
        print("macOS: бандл не подписан. Для распространения подпишите и")
        print("нотаризуйте его (codesign / notarytool), иначе Gatekeeper")
        print("будет ругаться при первом запуске.")
    elif sys.platform == "win32":
        print("Windows: без код-подписи возможен запрос SmartScreen.")
    else:
        print("Linux: при необходимости выдайте права на запуск:")
        if artifact and artifact.is_file():
            print("  chmod +x %s" % artifact)
        print("Установка бинарника, иконок и пункта меню в ~/.local:")
        print("  %s tools/install_linux.py" % sys.executable)


def make_zip(artifact, name):
    archive_base = DIST_DIR / ("%s-%s" % (name, sys.platform))
    archive = shutil.make_archive(
        str(archive_base), "zip", root_dir=str(artifact.parent), base_dir=artifact.name
    )
    return Path(archive)


def main():
    args = parse_args()

    if not ENTRY.is_file():
        sys.exit("Не найден входной файл: %s" % ENTRY)

    icon = find_icon(args.icon)

    if args.dry_run:
        print("Платформа:", platform.system())
        print("Иконка:", icon or "нет")
        print("Команда:")
        print("  " + " ".join(str(part) for part in build_command(args, icon)))
        return

    ensure_module("PySide6", "PySide6", args.install_deps)
    ensure_module("PyInstaller", "pyinstaller", args.install_deps)

    DIST_DIR.mkdir(parents=True, exist_ok=True)
    command = build_command(args, icon)

    print("Платформа: %s" % platform.system())
    print("Сборка: %s" % ("onefile" if args.onefile else "onedir"))
    print("Иконка: %s" % (icon or "нет"))
    print()

    result = subprocess.run(command)
    if result.returncode != 0:
        sys.exit("PyInstaller завершился с кодом %d" % result.returncode)

    artifact = find_artifact(args.name, args.onefile)
    if artifact is None:
        sys.exit("Сборка прошла, но артефакт не найден в %s" % DIST_DIR)

    print()
    print("Готово: %s (%s)" % (artifact, format_size(path_size(artifact))))

    if args.zip:
        archive = make_zip(artifact, args.name)
        print("Архив: %s (%s)" % (archive, format_size(path_size(archive))))

    print_platform_notes(artifact)


if __name__ == "__main__":
    main()
