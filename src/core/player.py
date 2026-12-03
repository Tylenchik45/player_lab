"""Функционал плеера"""

import os
from PyQt5.QtCore import QObject, QUrl, pyqtSignal
from PyQt5.QtMultimedia import QMediaContent, QMediaPlayer


class AudioPlayer(QObject):
    """Класс на основе QMediaPlayer"""

    # Необходимые сигналы
    # qint64 - Qt тип, 64-бита. Если заменить на int - будет ошибка (Нельзя сжать qint64 в int)
    position_changed = pyqtSignal('qint64')
    duration_changed = pyqtSignal('qint64')
    state_changed = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    finished = pyqtSignal()

    # Состояния плеера
    _STATE_NAMES = {
        QMediaPlayer.StoppedState: 'stopped',
        QMediaPlayer.PlayingState: 'playing',
        QMediaPlayer.PausedState: 'paused',
    }

    # Потенциальные ошибки
    _ERROR_TEXTS = {
        QMediaPlayer.ResourceError: 'Не удалось открыть файл (повреждён или недоступен).',
        QMediaPlayer.FormatError: 'Формат файла не поддерживается системой.'
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self._media = QMediaPlayer(self)
        # Чаще обновляем позицию, чтобы слайдер двигался плавно.
        self._media.setNotifyInterval(100)
        self._media.positionChanged.connect(self.position_changed)
        self._media.durationChanged.connect(self.duration_changed)
        self._media.stateChanged.connect(self._on_state_changed)
        self._media.mediaStatusChanged.connect(self._on_media_status)
        self._media.error.connect(self._on_error)

    def state(self):
        """Текущее состояние: 'stopped', 'playing' или 'paused'"""
        return self._STATE_NAMES.get(self._media.state(), 'stopped')

    def play_file(self, path):
        """Начать воспроизведение файла"""
        # Если файл был удален
        if not os.path.isfile(path):
            raise FileNotFoundError('Файл не найден: ' + path)
        self._media.setMedia(QMediaContent(QUrl.fromLocalFile(path)))
        self._media.play()

    def pause(self):
        """Поставить воспроизведение на паузу"""
        self._media.pause()

    def resume(self):
        """Продолжить воспроизведение после паузы"""
        self._media.play()

    def stop(self):
        """Остановить воспроизведение"""
        self._media.stop()

    def set_position(self, milliseconds):
        """Перемотать на указанную позицию в миллисекундах"""
        self._media.setPosition(milliseconds)

    def set_volume(self, volume):
        """Установить громкость"""
        self._media.setVolume(max(0, min(100, volume)))

    def volume(self):
        """Текущая громкость"""
        return self._media.volume()

    def set_muted(self, muted):
        """Включить или выключить приглушение звука"""
        self._media.setMuted(muted)

    def is_muted(self):
        """Приглушён ли звук"""
        return self._media.isMuted()

    def _on_state_changed(self, state):
        """Перевести состояние Qt в строку и выдать сигнал об этом"""
        self.state_changed.emit(self._STATE_NAMES.get(state, 'stopped'))

    def _on_media_status(self, status):
        """Конец трека"""
        if status == QMediaPlayer.EndOfMedia:
            self.finished.emit()

    def _on_error(self, code):
        """Преобразовать код ошибки QMediaPlayer в текст"""
        if code == QMediaPlayer.NoError:
            return
        text = self._ERROR_TEXTS.get(code, 'Неизвестная ошибка медиа (код {}).'.format(code))
        self.error_occurred.emit(text)
