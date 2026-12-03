"""Главное окно аудиоплеера"""

import os

from PyQt5.QtCore import QSize, Qt
from PyQt5.QtGui import QGuiApplication
from PyQt5.QtWidgets import (QActionGroup, QFileDialog, QHBoxLayout, QLabel, QListWidget, QMainWindow, QMessageBox,
                             QPushButton, QSlider, QStyle, QVBoxLayout, QWidget)

from src.core.player import AudioPlayer
from src.core.playlist import Playlist
from src.ui.about_dialog import AboutDialog
from src.ui.settings_dialog import SettingsDialog
from src.core import errors
from src.core.settings import AppSettings


def format_time(milliseconds):
    """Вернуть время в формате mm:ss для плеера"""
    if milliseconds < 0:
        milliseconds = 0
    minutes, seconds = divmod(milliseconds // 1000, 60)
    return '{:02d}:{:02d}'.format(minutes, seconds)


class MainWindow(QMainWindow):
    """Главное окно приложения"""

    def __init__(self):
        super().__init__()
        self._settings = AppSettings()
        self._playlist = Playlist()
        self._player = AudioPlayer(self)
        self._user_seeking = False
        self._handling_media_error = False

        self.setWindowTitle('Аудиоплеер')
        self.setMinimumSize(AppSettings.MIN_WIDTH, AppSettings.MIN_HEIGHT)
        self._restore_window_size()

        self._build_ui()
        self._build_menu()
        self._connect_signals()
        self.statusBar().showMessage('Готово. Откройте аудиофайлы.')

    def _restore_window_size(self):
        """Восстановить размер окна из настроек"""
        width, height = self._settings.load_window_size()
        screen = QGuiApplication.primaryScreen().availableGeometry()
        self.resize(min(width, screen.width()), min(height, screen.height()))

    def _build_ui(self):
        """Создать центральную часть окна"""
        self._list = QListWidget(self)
        self._list.setToolTip('Двойной клик - воспроизведение. Можно перетаскивать файлы мышью.')

        # Слайдер времени трека
        self._label_current = QLabel('00:00')
        self._label_total = QLabel('00:00')
        self._slider_position = QSlider(Qt.Horizontal)
        self._slider_position.setRange(0, 0)

        # Создаем необходимые кнопки управления
        self._button_prev = QPushButton(self.style().standardIcon(QStyle.SP_MediaSkipBackward), '')
        self._button_play = QPushButton(self.style().standardIcon(QStyle.SP_MediaPlay), '')
        self._button_stop = QPushButton(self.style().standardIcon(QStyle.SP_MediaStop), '')
        self._button_next = QPushButton(self.style().standardIcon(QStyle.SP_MediaSkipForward), '')
        for button, tip in ((self._button_prev, 'Предыдущий'),
                            (self._button_play, 'Воспроизвести'),
                            (self._button_stop, 'Стоп'),
                            (self._button_next, 'Следующий')):
            button.setToolTip(tip)
            button.setIconSize(QSize(18, 18))

        # Сладер звука
        self._button_mute = QPushButton(self.style().standardIcon(QStyle.SP_MediaVolume), '')
        self._button_mute.setToolTip('Выключить звук')
        self._slider_volume = QSlider(Qt.Horizontal)
        self._slider_volume.setRange(0, 100)
        self._slider_volume.setFixedWidth(120)
        self._slider_volume.setValue(self._settings.load_volume())
        self._player.set_volume(self._slider_volume.value())
        self._label_volume = QLabel('{}%'.format(self._slider_volume.value()))

        # Создаем слайдер времени
        position_row = QHBoxLayout()
        position_row.addWidget(self._label_current)
        position_row.addWidget(self._slider_position, 1)
        position_row.addWidget(self._label_total)

        # Создаем элементы управления и слайдер звука
        controls_row = QHBoxLayout()
        for button in (self._button_prev, self._button_play,
                       self._button_stop, self._button_next):
            controls_row.addWidget(button)
        controls_row.addStretch(1)
        controls_row.addWidget(self._button_mute)
        controls_row.addWidget(self._slider_volume)
        controls_row.addWidget(self._label_volume)

        # Размещаем все созданное
        layout = QVBoxLayout()
        layout.addWidget(self._list, 1)
        layout.addLayout(position_row)
        layout.addLayout(controls_row)
        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)

    def _build_menu(self):
        """Создать меню: Файл, Воспроизведение, Вид, Справка"""
        self._actions = {}
        # Кнопки работы с файлами
        menu_file = self.menuBar().addMenu('Файл')
        action_open = menu_file.addAction('Открыть файлы…')
        action_open.setShortcut('Ctrl+O')
        action_open.triggered.connect(self._open_files)
        action_folder = menu_file.addAction('Открыть папку…')
        action_folder.setShortcut('Ctrl+Shift+O')
        action_folder.triggered.connect(self._open_folder)
        menu_file.addSeparator()
        action_clear = menu_file.addAction('Очистить плейлист')
        action_clear.triggered.connect(self._clear_playlist)
        menu_file.addSeparator()
        action_exit = menu_file.addAction('Выход')
        action_exit.setShortcut('Ctrl+Q')
        action_exit.triggered.connect(self.close)

        # Кнопки работы с воспроизведением трека
        menu_play = self.menuBar().addMenu('Воспроизведение')
        self._actions['play'] = menu_play.addAction('Воспроизвести/Пауза')
        self._actions['play'].setShortcut('Space')
        self._actions['play'].triggered.connect(self._play_pause)
        self._actions['stop'] = menu_play.addAction('Стоп')
        self._actions['stop'].setShortcut('Space')
        self._actions['stop'].triggered.connect(self._stop)
        self._actions['next'] = menu_play.addAction('Следующий')
        self._actions['next'].setShortcut('Ctrl+Right')
        self._actions['next'].triggered.connect(self._next_track)
        self._actions['prev'] = menu_play.addAction('Предыдущий')
        self._actions['prev'].setShortcut('Ctrl+Left')
        self._actions['prev'].triggered.connect(self._previous_track)
        menu_play.addSeparator()

        # Кнопки работы с режимами повтора
        menu_repeat = menu_play.addMenu('Повтор')
        group = QActionGroup(self)
        for title, mode in (('Без повтора', Playlist.REPEAT_NONE), ('Повтор трека', Playlist.REPEAT_ONE),
                            ('Повтор плейлиста', Playlist.REPEAT_ALL)):
            action = menu_repeat.addAction(title)
            action.setCheckable(True)
            action.setData(mode)
            action.setChecked(mode == Playlist.REPEAT_NONE)
            group.addAction(action)
        group.triggered.connect(self._on_repeat_triggered)

        # Кнопка работы с флагом перемешивания
        action_shuffle = menu_play.addAction('Перемешивание')
        action_shuffle.setCheckable(True)
        action_shuffle.toggled.connect(self._on_shuffle_toggled)

        # Кнопки из раздела Вид
        menu_view = self.menuBar().addMenu('Вид')
        action_settings = menu_view.addAction('Настройки окна…')
        action_settings.setShortcut('Ctrl+P')
        action_settings.triggered.connect(self._show_settings)
        action_statusbar = menu_view.addAction('Строка состояния')
        action_statusbar.setCheckable(True)
        action_statusbar.setChecked(True)
        action_statusbar.toggled.connect(self._toggle_statusbar)

        # Кнопки из раздела Справка
        menu_help = self.menuBar().addMenu('Справка')
        action_about = menu_help.addAction('О программе')
        action_about.setShortcut('F1')
        action_about.triggered.connect(self._show_about)

    def _connect_signals(self):
        """Связать сигналы виджетов и плеера со слотами окна"""
        self._list.itemDoubleClicked.connect(self._on_track_activated)
        self._button_play.clicked.connect(self._play_pause)
        self._button_stop.clicked.connect(self._stop)
        self._button_next.clicked.connect(self._next_track)
        self._button_prev.clicked.connect(self._previous_track)
        self._button_mute.clicked.connect(self._toggle_mute)
        self._slider_volume.valueChanged.connect(
            self._on_volume_changed)

        self._slider_position.sliderMoved.connect(
            self._on_slider_moved)
        self._player.state_changed.connect(self._on_state)
        self._player.position_changed.connect(self._on_position)
        self._player.duration_changed.connect(self._on_duration)
        self._player.finished.connect(self._on_finished)

    def _add_paths(self, paths):
        """Общая логика добавления файлов из диалога"""
        added, problems = self._playlist.add_paths(paths)
        for track in added:
            self._list.addItem(track.name)
        self.statusBar().showMessage('Добавлено треков: {}. Всего: {}.'.format(len(added), len(self._playlist)))
        if problems:
            QMessageBox.warning(self, 'Не все файлы добавлены', '\n'.join(problems))

    def _open_files(self):
        """Окно для выбора файлов"""
        try:
            filter_text = 'Аудиофайлы (*.mp3 *.wav *.ogg *.flac);;Все файлы (*)'
            paths, _ = QFileDialog.getOpenFileNames(self, 'Выберите аудиофайлы', self._settings.load_last_dir(),
                                                    filter_text)
            if paths:
                self._settings.save_last_dir(os.path.dirname(paths[0]))
                self._add_paths(paths)
        except Exception as exc:
            errors.report_error(self, exc)

    def _open_folder(self):
        """Окно выбора папки"""
        try:
            folder = QFileDialog.getExistingDirectory(self, 'Выберите папку с музыкой', self._settings.load_last_dir())
            if not folder:
                return
            self._settings.save_last_dir(folder)
            tracks = []
            for name in sorted(os.listdir(folder)):
                full = os.path.join(folder, name)
                ext = os.path.splitext(name)[1].lower()
                if os.path.isfile(full) and ext in Playlist.SUPPORTED_FORMATS:
                    tracks.append(full)
            if not tracks:
                QMessageBox.information(self, 'Папка пуста', 'В папке нет поддерживаемых аудиофайлов.')
                return
            self._add_paths(tracks)
        except Exception as exc:
            errors.report_error(self, exc)

    def _clear_playlist(self):
        """Очистка плейлиста"""
        try:
            self._player.stop()
            self._playlist.clear()
            self._list.clear()
            self._slider_position.setRange(0, 0)
            self._label_current.setText('00:00')
            self._label_total.setText('00:00')
            self.statusBar().showMessage('Плейлист очищен.')
        except Exception as exc:
            errors.report_error(self, exc)

    def _play_current(self):
        """Воспроизвести текущий трек"""
        track = self._playlist.current_track()
        if track is None:
            self.statusBar().showMessage('Трек не выбран.')
            return
        try:
            self._player.play_file(track.path)
        except FileNotFoundError as exc:
            self._mark_current_unavailable()
            errors.report_error(self, exc, 'Файл недоступен')
            return
        self._list.setCurrentRow(self._playlist.current_index())
        self.statusBar().showMessage('Воспроизведение: ' + track.name)

    def _play_pause(self):
        """Play-Pause"""
        try:
            state = self._player.state()
            if state == 'playing':
                self._player.pause()
            elif state == 'paused':
                self._player.resume()
            else:
                if len(self._playlist) == 0:
                    self.statusBar().showMessage('Плейлист пуст.')
                    return
                if self._playlist.current_index() < 0:
                    self._playlist.set_current(0)
                self._play_current()
        except Exception as exc:
            errors.report_error(self, exc)

    def _stop(self):
        """Стоп"""
        try:
            self._player.stop()
            self.statusBar().showMessage('Остановлено.')
        except Exception as exc:
            errors.report_error(self, exc)

    def _next_track(self):
        """Следующий: переход с учётом повтора и перемешивания"""
        try:
            index = self._playlist.next_index()
            if index is None:
                self._player.stop()
                self.statusBar().showMessage('Конец плейлиста.')
                return
            self._playlist.set_current(index)
            self._play_current()
        except Exception as exc:
            errors.report_error(self, exc)

    def _previous_track(self):
        """Предыдущий"""
        try:
            index = self._playlist.previous_index()
            if index is None:
                self.statusBar().showMessage('Начало плейлиста.')
                return
            self._playlist.set_current(index)
            self._play_current()
        except Exception as exc:
            errors.report_error(self, exc)

    def _on_track_activated(self, item):
        """Двойной клик по треку: выбрать и воспроизвести"""
        try:
            self._playlist.set_current(self._list.row(item))
            self._play_current()
        except Exception as exc:
            errors.report_error(self, exc)

    def _on_volume_changed(self, value):
        """Слайдер громкости: применить и сохранить значение."""
        try:
            self._player.set_volume(value)
            self._settings.save_volume(value)
            self._label_volume.setText('{}%'.format(value))
        except Exception as exc:
            errors.report_error(self, exc)

    def _toggle_mute(self):
        """Кнопка приглушения звука"""
        try:
            muted = not self._player.is_muted()
            self._player.set_muted(muted)
            icon = (QStyle.SP_MediaVolumeMuted if muted
                    else QStyle.SP_MediaVolume)
            self._button_mute.setIcon(
                self.style().standardIcon(icon))
            self._button_mute.setToolTip(
                'Включить звук' if muted else 'Выключить звук')
        except Exception as exc:
            errors.report_error(self, exc)

    def _on_repeat_triggered(self, action):
        """Повтор: сохранить выбранный режим"""
        self._playlist.repeat_mode = action.data()

    def _on_shuffle_toggled(self, checked):
        """Перемешивание: сохранить режим"""
        self._playlist.shuffle = checked

    def _toggle_statusbar(self, checked):
        """Вид -> Строка состояния"""
        self.statusBar().setVisible(checked)

    def _on_state(self, state):
        """Смена строки состояния и кнопки воспроизведения"""
        if state == 'playing':
            self._button_play.setIcon(self.style().standardIcon(QStyle.SP_MediaPause))
            self._button_play.setToolTip('Пауза')
        else:
            self._button_play.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
            self._button_play.setToolTip('Воспроизвести')
        titles = {'playing': 'Воспроизведение',
                  'paused': 'Пауза',
                  'stopped': 'Остановлено'}
        track = self._playlist.current_track()
        if track is not None and state != 'stopped':
            self.statusBar().showMessage('{}: {}'.format(titles.get(state, ''), track.name))
        else:
            self.statusBar().showMessage(titles.get(state, 'Готово'))

    def _on_position(self, milliseconds):
        """Обновление слайдера пока пользователь его не тянет"""
        if not self._user_seeking:
            self._slider_position.setValue(milliseconds)
            self._label_current.setText(format_time(milliseconds))

    def _on_duration(self, milliseconds):
        """Изменить диапазон слайдера по длительности трека"""
        self._slider_position.setRange(0, max(0, milliseconds))
        self._label_total.setText(format_time(milliseconds))

    def _on_finished(self):
        """Конец трека -> повтор, следующий или остановка"""
        try:
            if self._playlist.repeat_mode == Playlist.REPEAT_ONE:
                self._play_current()
                return
            index = self._playlist.next_index()
            if index is None:
                self._player.stop()
                self.statusBar().showMessage('Воспроизведение завершено.')
                return
            self._playlist.set_current(index)
            self._play_current()
        except Exception as exc:
            errors.report_error(self, exc)

    def _on_slider_moved(self, value):
        """Перемотка"""
        self._label_current.setText(format_time(value))
        self._player.set_position(self._slider_position.value())

    def _show_about(self):
        """Справка -> О программе"""
        try:
            AboutDialog(self).exec_()
        except Exception as exc:
            errors.report_error(self, exc)

    def _show_settings(self):
        """Вид -> Настройки окна"""
        try:
            dialog = SettingsDialog(self.width(), self.height(), self._settings, self)
            dialog.size_applied.connect(self._apply_window_size)
            dialog.exec_()
        except Exception as exc:
            errors.report_error(self, exc)

    def _apply_window_size(self, width, height):
        """Применить новый размер окна"""
        try:
            self.resize(width, height)
            self.statusBar().showMessage('Размер окна: {}×{}.'.format(width, height))
        except Exception as exc:
            errors.report_error(self, exc)

    def closeEvent(self, event):
        """Остановить плеер перед выходом"""
        try:
            if self._settings.load_remember_size():
                self._settings.save_window_size(self.width(),self.height())
            self._player.stop()
        except Exception as exc:
            errors.report_error(self, exc)
        finally:
            event.accept()
