"""Диалог настройки размеров окна."""

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QSpinBox, QVBoxLayout)

from src.core import errors
from src.core.settings import AppSettings

PRESETS = (
    ('800 x 600', 800, 600),
    ('1024 x 768', 1024, 768),
    ('1280 x 720', 1280, 720),
)


class SettingsDialog(QDialog):
    """Позволяет задать ширину/высоту окна и флаг запоминания."""

    size_applied = pyqtSignal(int, int)

    def __init__(self, width, height, settings, parent=None):
        super().__init__(parent)
        self._settings = settings
        self._updating = False
        self.setWindowTitle('Настройки окна')

        # Получаем размер экрана пользователя
        screen = QGuiApplication.primaryScreen().availableGeometry()
        self._spin_width = QSpinBox(self)
        self._spin_width.setRange(AppSettings.MIN_WIDTH, screen.width())
        self._spin_width.setValue(min(width, screen.width()))
        self._spin_height = QSpinBox(self)
        self._spin_height.setRange(AppSettings.MIN_HEIGHT,screen.height())
        self._spin_height.setValue(min(height, screen.height()))

        self._combo = QComboBox(self)
        self._combo.addItem('Пользовательский')
        for name, _, _ in PRESETS:
            self._combo.addItem(name)
        self._combo.addItem('По размеру экрана')

        self._remember = QCheckBox('Запоминать размер при выходе', self)
        self._remember.setChecked(settings.load_remember_size())

        form = QFormLayout()
        form.addRow('Ширина, пикс:', self._spin_width)
        form.addRow('Высота, пикс:', self._spin_height)
        form.addRow('Пресет:', self._combo)
        form.addRow('', self._remember)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel | QDialogButtonBox.Apply, self)
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.Apply).clicked.connect(self._on_apply)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

        self._combo.currentIndexChanged.connect(self._on_preset)
        self._spin_width.valueChanged.connect(self._on_spin_changed)
        self._spin_height.valueChanged.connect(self._on_spin_changed)

    def _on_preset(self, index):
        """Подставить размеры выбранного пресета в спинбоксы"""
        if index == 0:
            return
        screen = QGuiApplication.primaryScreen().availableGeometry()
        if index == len(PRESETS) + 1:
            width, height = screen.width(), screen.height()
        else:
            _, width, height = PRESETS[index - 1]

        self._updating = True
        self._spin_width.setValue(width)
        self._spin_height.setValue(height)
        self._updating = False

    def _on_spin_changed(self, _value):
        """Ручной ввод размера переводит пресет в 'Пользовательский'"""
        if not self._updating:
            self._combo.setCurrentIndex(0)

    def _apply(self):
        """Сохранить флаг и сообщить окну новые размеры."""
        try:
            self._settings.save_remember_size(self._remember.isChecked())
            self.size_applied.emit(self._spin_width.value(), self._spin_height.value())
        except Exception as exc:
            errors.report_error(self, exc)

    def _on_apply(self):
        """Кнопка Применить. Применить без закрытия диалога."""
        self._apply()

    def _on_accept(self):
        """Кнопка OK. Применить и закрыть диалог."""
        self._apply()
        self.accept()
