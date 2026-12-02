"""
Основной файл, из него запускаем программу
Я ранее уже делал большую программу через PyQt5, этот кусок взят оттуда и чуть переделан на будущее
"""

import sys
from PyQt5.QtWidgets import QApplication

# Тут будет импорт пакетов


def main():
    """Точка запуска, включаем обработчик ошибок, запускаем основное окно приложения"""
    app = QApplication(sys.argv)
    app.setApplicationName('AudioPlayer')
    window = MainWindow()
    window.show()
    return app.exec_()


if __name__ == '__main__':
    sys.exit(main())
