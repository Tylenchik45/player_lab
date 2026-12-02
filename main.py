"""Основной файл, из него запускаем программу"""

import sys
from PyQt5.QtWidgets import QApplication

# from src.ui.main_window import MainWindow - когда будет написан файл, раскомментировать
from src.core import errors


def main():
    """Точка запуска, включаем обработчик ошибок, запускаем основное окно приложения"""
    errors.install_excepthook()
    app = QApplication(sys.argv)
    app.setApplicationName('AudioPlayer')
    try:
        window = MainWindow()
    except Exception as exc:
        errors.report_error(None, exc, 'Ошибка запуска')
        return 1
    window.show()
    return app.exec_()


if __name__ == '__main__':
    sys.exit(main())
