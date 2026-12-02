"""Функционал плейлиста"""

import os
import random


class Track:
    """Один аудиофайл плейлиста"""
    def __init__(self, path):
        self.path = os.path.abspath(path)
        self.name = os.path.basename(path)


class Playlist:
    """Плейлист (набор аудиофайлов) со всеми соответствующими функциями"""

    # Поддерживаемые значения + флаги повтора
    SUPPORTED_FORMATS = ('.mp3', '.wav', '.ogg')
    REPEAT_NONE = 'none'
    REPEAT_ONE = 'one'
    REPEAT_ALL = 'all'

    def __init__(self):
        # Инициализация, начальное состояние плейлиста
        self._tracks = []
        self._current = -1
        self.repeat_mode = self.REPEAT_NONE
        self.shuffle = False

    def __len__(self):
        """Длина плейлиста"""
        return len(self._tracks)

    def tracks(self):
        """Возвращает список треков"""
        return list(self._tracks)

    def current_index(self):
        """Индекс текущего трека (-1, если трек не выбран)"""
        return self._current

    def current_track(self):
        """Текущий трек или None"""
        if 0 <= self._current < len(self._tracks):
            return self._tracks[self._current]
        return None

    def set_current(self, index):
        """Выбрать текущий трек. IndexError при неверном индексе"""
        if not 0 <= index < len(self._tracks):
            raise IndexError('Некорректный индекс трека: {}'.format(index))
        self._current = index

    def add_paths(self, paths):
        """Добавить файлы"""
        # Нужно получить список файлов и список проблем, тоже идея из старого проекта переписал
        added = []
        problems = []
        # Список уже известных треков
        known = {track.path for track in self._tracks}
        for path in paths:
            full = os.path.abspath(path)
            name = os.path.basename(path)
            # Проверяем формат, существование, наличие в плейлисте
            ext = os.path.splitext(full)[1].lower()
            if ext not in self.SUPPORTED_FORMATS:
                problems.append(name + ': неподдерживаемый формат ')
            elif not os.path.isfile(full):
                problems.append(name + ': файл не найден')
            elif full in known:
                problems.append(name + ': уже в плейлисте')
            else:
                track = Track(full)
                self._tracks.append(track)
                known.add(full)
                added.append(track)
        return added, problems

    def clear(self):
        """Очистить плейлист"""
        self._tracks = []
        self._current = -1

    def _random_other(self):
        """Случайный индекс, отличный от текущего"""
        rand_track = [i for i in range(len(self._tracks))
                      if i != self._current]
        return random.choice(rand_track)

    def next_index(self):
        """Индекс следующего трека или None (конец без повтора)"""
        if not self._tracks:
            return None
        # Если треки перемешиваются случайно
        if self.shuffle and len(self._tracks) > 1:
            return self._random_other()

        next_track = self._current + 1
        if next_track < len(self._tracks):
            return next_track
        if self.repeat_mode == self.REPEAT_ALL:
            return 0
        return None

    def previous_index(self):
        """Индекс предыдущего трека или None."""
        if not self._tracks:
            return None
        # Если треки перемешиваются случайно
        if self.shuffle and len(self._tracks) > 1:
            return self._random_other()

        prev_track = self._current - 1
        if prev_track >= 0:
            return prev_track
        if self.repeat_mode == self.REPEAT_ALL:
            return len(self._tracks) - 1
        return None
