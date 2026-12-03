"""Настройки приложения"""

from PyQt5.QtCore import QSettings


class AppSettings:
    """Изменение/хранение настроек"""

    MIN_WIDTH = 480
    MIN_HEIGHT = 320
    DEFAULT_WIDTH = 900
    DEFAULT_HEIGHT = 600
    DEFAULT_VOLUME = 70

    def __init__(self):
        # QSettings позволит сохранять настройки после закрытия приложения
        self._store = QSettings('IlichevLab', 'AudioPlayerLab')

    def _read_int(self, key, default, minimum, maximum):
        raw = self._store.value(key, default)
        try:
            value = int(raw)
        except (TypeError, ValueError):
            return default
        return max(minimum, min(value, maximum))

    def load_window_size(self):
        """Вернуть сохранённый размер окна"""
        width = self._read_int('window/width', self.DEFAULT_WIDTH,
                               self.MIN_WIDTH, 10000)
        height = self._read_int('window/height', self.DEFAULT_HEIGHT,
                                self.MIN_HEIGHT, 10000)
        return width, height

    def save_window_size(self, width, height):
        """Сохранить размер окна."""
        self._store.setValue('window/width', int(width))
        self._store.setValue('window/height', int(height))

    def load_remember_size(self):
        """Флаг 'запоминать размер при выходе'"""
        raw = self._store.value('window/remember', True)
        if isinstance(raw, bool):
            return raw
        return str(raw).lower() in ('true', '1', 'yes')

    def save_remember_size(self, enabled):
        """Сохранить флаг запоминания размера."""
        self._store.setValue('window/remember', bool(enabled))

    def load_volume(self):
        """Вернуть громкость 0..100"""
        return self._read_int('player/volume', self.DEFAULT_VOLUME, 0, 100)

    def save_volume(self, volume):
        """Сохранить громкость."""
        self._store.setValue('player/volume', int(volume))

    def load_last_dir(self):
        """Вернуть последний каталог открытия файлов"""
        return str(self._store.value('files/last_dir', '') or '')

    def save_last_dir(self, path):
        """Сохранить каталог открытия файлов."""
        self._store.setValue('files/last_dir', path)
