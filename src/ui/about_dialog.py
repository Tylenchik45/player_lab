"""Диалог 'О программе'"""

from PyQt5.QtWidgets import QDialog, QLabel, QPushButton, QVBoxLayout


class AboutDialog(QDialog):
    """Краткая информация о приложении"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('О программе')
        self.setMinimumWidth(340)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel('<b>Аудиоплеер</b>, версия 1.0'))
        layout.addWidget(QLabel('Лабораторная работа.'))
        layout.addWidget(QLabel('Воспроизведение аудиофайлов: mp3, wav, ogg.'))
        layout.addWidget(QLabel('Язык: Python3'))
        layout.addWidget(QLabel('Автор: Ильичёв Борис, ИДБ-25-12'))
        button = QPushButton('Закрыть')
        button.clicked.connect(self.accept)
        layout.addWidget(button)
