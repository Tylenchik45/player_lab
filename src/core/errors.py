"""
Обработка ошибок без завершения приложения
Это тоже было вытащено из моего очень старого проекта. Добавил самодельное исключение для формата файла и комментарии
"""

import sys
from PyQt5.QtWidgets import QApplication, QMessageBox


class UnsupportedFormatError(Exception):
    """Файл имеет неподдерживаемый аудиоформат!"""


# Список ожидаемых ошибок, UnsupportedFormatError - самодельное исключение
EXPECTED_ERRORS = (FileNotFoundError, PermissionError, IndexError, UnsupportedFormatError)


def report_error(parent, exc, title='Ошибка'):
    """Показать диалог с ошибкой"""
    text = str(exc)
    # Если ошибка известная, ничего страшного. Иначе вызываем окно критической неполадки
    if isinstance(exc, EXPECTED_ERRORS):
        QMessageBox.warning(parent, title, text)
    else:
        QMessageBox.critical(parent, 'Непредвиденная ошибка',
                             'Произошла внутренняя ошибка. Работа приложения продолжается.\n\n' + text)


def _excepthook(exc_type, exc_value, exc_traceback):
    """Перехватить неперехваченное исключение, не завершая программу"""
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return
    if QApplication.instance() is not None:
        QMessageBox.critical(None, 'Непредвиденная ошибка',
                             'Произошла внутренняя ошибка. Работа приложения продолжается.\n\n{}'.format(exc_value))


def install_excepthook():
    """Установить глобальный перехватчик исключений"""
    sys.excepthook = _excepthook
