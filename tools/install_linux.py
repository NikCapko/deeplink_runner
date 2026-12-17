#!/usr/bin/env python3
"""Устанавливает Deeplink Runner в домашний каталог пользователя (Linux).

Копирует бинарник из dist/ в ~/.local/bin, иконки hicolor —
в ~/.local/share/icons/hicolor, .desktop-файл —
в ~/.local/share/applications и обновляет кэши иконок и меню.

Примеры:
  python tools/install_linux.py                 # установить dist/DeeplinkRunner
  python tools/install_linux.py --app ~/bin/deeplink_runner_qt_linux
  python tools/install_linux.py --prefix /usr/local
  python tools/install_linux.py --uninstall
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST_DIR = ROOT / "dist"
DESKTOP_TEMPLATE = ROOT / "packaging" / "linux" / "deeplink-runner.desktop"
ICON_SOURCE = ROOT / "assets" / "icons" / "hicolor"
APP_ID = "deeplink-runner"


def parse_args():
    parser = argparse.ArgumentParser(
        description="Установка Deeplink Runner и иконок в каталоги пользователя.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--app",
        default=None,
        help="собранный бинарник или папка onedir (по умолчанию ищется в dist/)",
    )
    parser.add_argument(
        "--prefix",
        default="~/.local",
        help="префикс установки: бинарник в <prefix>/bin, данные в <prefix>/share",
    )
    parser.add_argument(
        "--uninstall",
        action="store_true",
        help="удалить ранее установленные файлы",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="только показать действия, ничего не менять",
    )
    return parser.parse_args()


def find_default_app():
    onefile = DIST_DIR / "DeeplinkRunner"
    if onefile.is_file():
        return onefile
    onedir = DIST_DIR / "DeeplinkRunner" / "DeeplinkRunner"
    if onedir.is_file():
        return onedir
    return None


def resolve_app(explicit):
    """Возвращает (исполняемый файл, папка onedir или None)."""
    if explicit:
        path = Path(explicit).expanduser()
    else:
        path = find_default_app()
        if path is None:
            sys.exit(
                "Не найден собранный бинарник в %s.\n"
                "Соберите приложение (python build.py) или укажите --app." % DIST_DIR
            )

    if path.is_dir():
        exe = path / path.name
        if not exe.is_file():
            sys.exit("В папке %s нет исполняемого файла %s" % (path, path.name))
        return exe, path

    if not path.is_file():
        sys.exit("Не найден файл: %s" % path)
    # onedir PyInstaller: dist/DeeplinkRunner/DeeplinkRunner
    if path.parent.name == path.name:
        return path, path.parent
    return path, None


def install_icons(share_dir, dry_run):
    if not ICON_SOURCE.is_dir():
        sys.exit(
            "Не найдены иконки для Linux: %s\n"
            "Сгенерируйте их: python tools/make_icons.py" % ICON_SOURCE
        )

    target_root = share_dir / "icons" / "hicolor"
    installed = 0
    for source in sorted(ICON_SOURCE.glob("*/apps/*.png")):
        relative = source.relative_to(ICON_SOURCE)
        target = target_root / relative
        print("  иконка: %s" % target)
        if not dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        installed += 1

    if installed == 0:
        sys.exit(
            "В %s нет PNG-файлов. Запустите: python tools/make_icons.py"
            % ICON_SOURCE
        )
    return target_root


def write_desktop_entry(share_dir, executable, dry_run):
    if not DESKTOP_TEMPLATE.is_file():
        sys.exit("Не найден шаблон .desktop: %s" % DESKTOP_TEMPLATE)

    # В Exec путь с пробелами заключается в кавычки, в TryExec — пишется как есть.
    quoted = '"%s"' % executable if " " in executable else executable
    lines = []
    for line in DESKTOP_TEMPLATE.read_text(encoding="utf-8").splitlines():
        key = line.split("=", 1)[0]
        if key == "Exec":
            line = "Exec=%s" % quoted
        elif key == "TryExec":
            line = "TryExec=%s" % executable
        lines.append(line)

    target = share_dir / "applications" / ("%s.desktop" % APP_ID)
    print("  меню:   %s" % target)
    if not dry_run:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("\n".join(lines) + "\n", encoding="utf-8")
        target.chmod(0o644)
    return target


def refresh_caches(share_dir, dry_run):
    icons_dir = share_dir / "icons" / "hicolor"
    applications_dir = share_dir / "applications"

    if shutil.which("gtk-update-icon-cache") and icons_dir.is_dir():
        print("  кэш иконок: gtk-update-icon-cache")
        if not dry_run:
            subprocess.run(
                ["gtk-update-icon-cache", "-f", "-t", str(icons_dir)],
                capture_output=True,
            )
    if shutil.which("update-desktop-database") and applications_dir.is_dir():
        print("  кэш меню:   update-desktop-database")
        if not dry_run:
            subprocess.run(
                ["update-desktop-database", str(applications_dir)],
                capture_output=True,
            )


def install(prefix, app, dry_run):
    exe, bundle = resolve_app(app)
    bin_dir = prefix / "bin"
    share_dir = prefix / "share"
    target_exe = bin_dir / APP_ID

    print("Установка Deeplink Runner:")
    if bundle is not None:
        target_dir = bin_dir / APP_ID
        print("  программа: %s/ (onedir)" % target_dir)
        if not dry_run:
            bin_dir.mkdir(parents=True, exist_ok=True)
            if target_dir.exists():
                shutil.rmtree(target_dir)
            shutil.copytree(bundle, target_dir)
            target_exe = target_dir / exe.name
            target_exe.chmod(target_exe.stat().st_mode | 0o111)
    else:
        print("  программа: %s" % target_exe)
        if not dry_run:
            bin_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(exe, target_exe)
            target_exe.chmod(target_exe.stat().st_mode | 0o111)

    executable = str(target_exe)
    install_icons(share_dir, dry_run)
    write_desktop_entry(share_dir, executable, dry_run)
    refresh_caches(share_dir, dry_run)

    if dry_run:
        print("\nDry-run: изменения не вносились.")
        return

    print("\nГотово.")
    path_dirs = os.environ.get("PATH", "").split(os.pathsep)
    if str(bin_dir) not in path_dirs:
        print("Добавьте %s в PATH, чтобы запускать из терминала:" % bin_dir)
        print('  export PATH="%s:$PATH"' % bin_dir)


def uninstall(prefix, dry_run):
    bin_dir = prefix / "bin"
    share_dir = prefix / "share"
    applications_dir = share_dir / "applications"
    icons_dir = share_dir / "icons" / "hicolor"

    targets = [bin_dir / APP_ID, applications_dir / ("%s.desktop" % APP_ID)]
    targets.extend(icons_dir.glob("*/apps/%s.png" % APP_ID))

    print("Удаление Deeplink Runner:")
    for target in targets:
        if not target.exists():
            continue
        print("  %s" % target)
        if not dry_run:
            if target.is_dir():
                shutil.rmtree(target)
            else:
                target.unlink()

    refresh_caches(share_dir, dry_run)
    if dry_run:
        print("\nDry-run: изменения не вносились.")
    else:
        print("\nГотово.")


def main():
    args = parse_args()
    prefix = Path(args.prefix).expanduser().resolve()
    if args.uninstall:
        uninstall(prefix, args.dry_run)
    else:
        install(prefix, args.app, args.dry_run)


if __name__ == "__main__":
    main()
