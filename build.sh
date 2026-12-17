#!/bin/bash

rm -rf build dist *.spec
pyinstaller --onefile --windowed deeplink_runner_qt.py
cp dist/deeplink_runner_qt /home/nikolay/bin/deeplink_runner_qt_linux
rm -rf build dist *.spec
