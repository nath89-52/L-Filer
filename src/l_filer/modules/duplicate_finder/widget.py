from __future__ import annotations

import time
from pathlib import Path

from PySide6.QtCore import Qt, QThread, QUrl, QSize, Signal
from PySide6.QtGui import QPixmap, QMovie
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
    QComboBox,
)
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget

from l_filer.services.filesystem.duplicates import (
    DETECTION_MODES,
    DuplicateGroup,
    ScanCancelled,
    find_duplicates,
)
from l_filer.services.filesystem.trash import UnsafeSelection, trash_files


MODE_LABELS = {
    "hash": "Contenu (hash exact)",
    "name": "Nom du fichier",
    "size": "Taille",
    "name_size": "Nom + taille",
}
VIDEO_EXTENSIONS = {".mp4", ".mkv", ".webm", ".mov", ".avi", ".m4v", ".wmv", ".ogv"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tif", ".tiff", ".gif"}


def human_size(n: float) -> str:
    for unit in ("o", "Ko", "Mo", "Go", "To"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "o" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} Po"


class ScanThread(QThread):
    progress = Signal(str, int)
    done = Signal(object)
    cancelled = Signal()
    failed = Signal(str)

    def __init__(self, roots: list[Path], skip_hidden: bool, mode: str) -> None:
        super().__init__()
        self._roots = roots
        self._skip_hidden = skip_hidden
        self._mode = mode
        self._last_emit = 0.0

    def _on_progress(self, stage: str, count: int) -> None:
        now = time.monotonic()
        if now - self._last_emit > 0.1:
            self._last_emit = now
            self.progress.emit(stage, count)

    def run(self) -> None:
        try:
            result = find_duplicates(
                self._roots,
                skip_hidden=self._skip_hidden,
                mode=self._mode,
                should_cancel=self.isInterruptionRequested,
                on_progress=self._on_progress,
            )
        except ScanCancelled:
            self.cancelled.emit()
        except Exception as exc:  # noqa: BLE001 - frontière de thread
            self.failed.emit(repr(exc))
        else:
            self.done.emit(result)


class DuplicateFinderWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self._roots: list[Path] = [Path.home()]
        self._thread: ScanThread | None = None
        self._groups: list[DuplicateGroup] = []
        self._movie: QMovie | None = None

        self.roots_list = QListWidget()
        self._refresh_roots()
        self.add_folder_btn = QPushButton("Ajouter un dossier…")
        self.remove_folder_btn = QPushButton("Retirer")
        self.hidden_check = QCheckBox("Ignorer les fichiers cachés")
        self.hidden_check.setChecked(True)
        self.mode_combo = QComboBox()
        for mode in DETECTION_MODES:
            self.mode_combo.addItem(MODE_LABELS[mode], mode)
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        self.scan_btn = QPushButton("Scanner")
        self.cancel_btn = QPushButton("Annuler")
        self.cancel_btn.setEnabled(False)
        self.auto_btn = QPushButton("Cocher tout sauf le premier")
        self.auto_btn.setEnabled(False)
        self.trash_btn = QPushButton("Mettre à la corbeille")
        self.trash_btn.setEnabled(False)
        self.status = QLabel("Prêt")

        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Fichier", "Taille"])
        self.tree.setColumnWidth(0, 480)
        self.tree.currentItemChanged.connect(self._preview_item_changed)

        self.preview_title = QLabel("Aperçu")
        self.preview_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_area = QLabel("Sélectionne un fichier dans les résultats")
        self.preview_area.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_area.setMinimumSize(220, 180)
        self.preview_area.setWordWrap(True)
        self.preview_area.setStyleSheet("QLabel { background: palette(alternate-base); border-radius: 6px; }")
        self.video_widget = QVideoWidget()
        self.video_widget.setMinimumSize(220, 180)
        self.video_widget.hide()
        self.play_btn = QPushButton("Lecture")
        self.play_btn.setEnabled(False)
        self.media_player = QMediaPlayer(self)
        self.audio_output = QAudioOutput(self)
        self.media_player.setAudioOutput(self.audio_output)
        self.media_player.setVideoOutput(self.video_widget)
        self.play_btn.clicked.connect(self._toggle_video)

        preview = QWidget()
        preview_layout = QVBoxLayout(preview)
        preview_layout.addWidget(self.preview_title)
        preview_layout.addWidget(self.preview_area, 1)
        preview_layout.addWidget(self.video_widget, 1)
        preview_layout.addWidget(self.play_btn)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self.tree)
        splitter.addWidget(preview)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)

        roots_panel = QVBoxLayout()
        roots_panel.addWidget(QLabel("Dossiers à analyser"))
        roots_panel.addWidget(self.roots_list, 1)
        root_buttons = QHBoxLayout()
        root_buttons.addWidget(self.add_folder_btn)
        root_buttons.addWidget(self.remove_folder_btn)
        roots_panel.addLayout(root_buttons)
        roots_widget = QWidget()
        roots_widget.setLayout(roots_panel)
        roots_widget.setMaximumHeight(150)

        options = QHBoxLayout()
        options.addWidget(QLabel("Mode de détection :"))
        options.addWidget(self.mode_combo)
        options.addWidget(self.hidden_check)
        options.addStretch(1)
        options.addWidget(self.scan_btn)
        options.addWidget(self.cancel_btn)

        bottom = QHBoxLayout()
        bottom.addWidget(self.status, 1)
        bottom.addWidget(self.auto_btn)
        bottom.addWidget(self.trash_btn)

        layout = QVBoxLayout(self)
        layout.addWidget(roots_widget)
        layout.addLayout(options)
        layout.addWidget(splitter, 1)
        layout.addLayout(bottom)

        self.add_folder_btn.clicked.connect(self._add_folder)
        self.remove_folder_btn.clicked.connect(self._remove_folder)
        self.scan_btn.clicked.connect(self._start_scan)
        self.cancel_btn.clicked.connect(self._cancel_scan)
        self.auto_btn.clicked.connect(self._select_all_but_first)
        self.trash_btn.clicked.connect(self._trash_selected)
        QApplication.instance().aboutToQuit.connect(self.shutdown)

    def _on_mode_changed(self) -> None:
        if self._groups:
            self._groups = []
            self.tree.clear()
            self.status.setText("Mode modifié — relance un scan")
            self._set_scanning(False)

    def _refresh_roots(self) -> None:
        self.roots_list.clear()
        for root in self._roots:
            self.roots_list.addItem(QListWidgetItem(str(root)))

    def _add_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Ajouter un dossier", str(Path.home()))
        if folder:
            path = Path(folder).resolve()
            if path not in self._roots:
                self._roots.append(path)
                self._refresh_roots()

    def _remove_folder(self) -> None:
        row = self.roots_list.currentRow()
        if row >= 0:
            self._roots.pop(row)
            self._refresh_roots()

    def _set_scanning(self, scanning: bool) -> None:
        has_groups = bool(self._groups)
        for widget in (self.roots_list, self.add_folder_btn, self.remove_folder_btn,
                       self.hidden_check, self.mode_combo):
            widget.setEnabled(not scanning)
        self.scan_btn.setEnabled(not scanning and bool(self._roots))
        self.cancel_btn.setEnabled(scanning)
        result_mode = self._groups[0].mode if self._groups else self.mode_combo.currentData()
        safe_hash_mode = result_mode == "hash"
        self.auto_btn.setEnabled(not scanning and has_groups and safe_hash_mode)
        self.trash_btn.setEnabled(not scanning and has_groups)

    def _start_scan(self) -> None:
        if not self._roots:
            self.status.setText("Ajoute au moins un dossier")
            return
        self.media_player.stop()
        self.tree.clear()
        self._groups = []
        self.status.setText("Scan en cours…")
        self._set_scanning(True)
        self._thread = ScanThread(
            self._roots.copy(), self.hidden_check.isChecked(), self.mode_combo.currentData()
        )
        self._thread.progress.connect(lambda stage, n: self.status.setText(f"{stage}… {n or ''}"))
        self._thread.done.connect(self._on_done)
        self._thread.cancelled.connect(lambda: self._finish("Scan annulé"))
        self._thread.failed.connect(lambda msg: self._finish(f"Erreur : {msg}"))
        self._thread.start()

    def _cancel_scan(self) -> None:
        if self._thread is not None:
            self._thread.requestInterruption()

    def _finish(self, message: str) -> None:
        self.status.setText(message)
        self._set_scanning(False)

    def _on_done(self, result) -> None:
        self._groups = result.groups
        self._show_groups()
        wasted = sum(g.wasted for g in self._groups)
        mode = self.mode_combo.currentData()
        qualifier = "groupes candidats à vérifier" if mode != "hash" else "groupes de doublons"
        if mode == "hash":
            msg = f"{len(self._groups)} {qualifier}, {human_size(wasted)} récupérables"
        else:
            msg = f"{len(self._groups)} {qualifier}"
        if result.errors:
            msg += f" ({len(result.errors)} erreurs)"
        self._finish(msg)
        if mode != "hash" and self._groups:
            self.status.setToolTip(
                "Ces modes trouvent des fichiers candidats, pas nécessairement identiques. "
                "Vérifie chaque fichier avant de l'envoyer à la corbeille."
            )
        else:
            self.status.setToolTip("")

    def _show_groups(self) -> None:
        self.tree.clear()
        for group in self._groups:
            label = "candidats" if group.mode != "hash" else "fichiers identiques"
            group_size = (
                group.wasted if group.mode == "hash"
                else sum(group.file_sizes.get(p, group.size) for p in group.files)
            )
            parent = QTreeWidgetItem([f"{len(group.files)} {label}", human_size(group_size)])
            for path in group.files:
                try:
                    size = path.stat().st_size
                except OSError:
                    size = group.file_sizes.get(path, group.size)
                child = QTreeWidgetItem([str(path), human_size(size)])
                child.setData(0, Qt.ItemDataRole.UserRole, str(path))
                child.setFlags(child.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                child.setCheckState(0, Qt.CheckState.Unchecked)
                parent.addChild(child)
            self.tree.addTopLevelItem(parent)
            parent.setExpanded(True)

    def _clear_preview(self) -> None:
        self.media_player.stop()
        if self._movie is not None:
            self._movie.stop()
            self._movie.deleteLater()
            self._movie = None
        self.video_widget.hide()
        self.preview_area.show()
        self.preview_area.setPixmap(QPixmap())
        self.preview_area.setText("Aperçu indisponible")
        self.play_btn.setEnabled(False)
        self.play_btn.setText("Lecture")

    def _preview_item_changed(self, current, previous) -> None:
        if current is None or current.parent() is None:
            self._clear_preview()
            return
        raw_path = current.data(0, Qt.ItemDataRole.UserRole)
        if not raw_path:
            self._clear_preview()
            return
        path = Path(raw_path)
        self._clear_preview()
        self.preview_title.setText(path.name)
        suffix = path.suffix.lower()
        if suffix in VIDEO_EXTENSIONS:
            self.preview_area.hide()
            self.video_widget.show()
            self.media_player.setSource(QUrl.fromLocalFile(str(path)))
            self.play_btn.setEnabled(True)
            self.media_player.play()
            self.play_btn.setText("Pause")
        elif suffix == ".gif":
            movie = QMovie(str(path))
            if movie.isValid():
                movie.jumpToFrame(0)
                frame_size = movie.currentPixmap().size()
                if not frame_size.isEmpty():
                    movie.setScaledSize(
                        frame_size.scaled(
                            QSize(420, 320), Qt.AspectRatioMode.KeepAspectRatio
                        )
                    )
                self._movie = movie
                self.preview_area.setMovie(movie)
                movie.start()
            else:
                self.preview_area.setText("GIF illisible")
        elif suffix in IMAGE_EXTENSIONS:
            pixmap = QPixmap(str(path))
            if not pixmap.isNull():
                self.preview_area.setPixmap(
                    pixmap.scaled(420, 320, Qt.AspectRatioMode.KeepAspectRatio,
                                  Qt.TransformationMode.SmoothTransformation)
                )
            else:
                self.preview_area.setText("Image illisible")
        else:
            try:
                self.preview_area.setText(
                    f"{path.name}\n\n{human_size(path.stat().st_size)}\n\n"
                    f"Type : {suffix or 'inconnu'}"
                )
            except OSError:
                self.preview_area.setText("Fichier inaccessible")

    def _toggle_video(self) -> None:
        if self.media_player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.media_player.pause()
            self.play_btn.setText("Lecture")
        else:
            self.media_player.play()
            self.play_btn.setText("Pause")

    def _select_all_but_first(self) -> None:
        for i in range(self.tree.topLevelItemCount()):
            parent = self.tree.topLevelItem(i)
            for j in range(parent.childCount()):
                state = Qt.CheckState.Unchecked if j == 0 else Qt.CheckState.Checked
                parent.child(j).setCheckState(0, state)

    def _checked_paths(self) -> set[Path]:
        checked: set[Path] = set()
        for i in range(self.tree.topLevelItemCount()):
            parent = self.tree.topLevelItem(i)
            for j in range(parent.childCount()):
                child = parent.child(j)
                if child.checkState(0) == Qt.CheckState.Checked:
                    checked.add(Path(child.data(0, Qt.ItemDataRole.UserRole)))
        return checked

    def _trash_selected(self) -> None:
        selected = self._checked_paths()
        if not selected:
            self.status.setText("Aucun fichier coché")
            return
        warning = ""
        result_mode = self._groups[0].mode if self._groups else self.mode_combo.currentData()
        if result_mode != "hash":
            warning = (
                "\nAttention : ce mode repère des fichiers ayant un nom ou une taille "
                "similaire, pas forcément des contenus identiques. Vérifie bien ta sélection.\n"
            )
        answer = QMessageBox.question(
            self,
            "Confirmer",
            f"Envoyer {len(selected)} fichier(s) à la corbeille ?{warning}\n"
            "Ils pourront être restaurés depuis la corbeille.",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            result = trash_files(self._groups, selected)
        except UnsafeSelection as exc:
            QMessageBox.warning(self, "Sélection refusée", str(exc))
            return
        trashed = set(result.trashed)
        remaining = [
            DuplicateGroup(
                size=g.size,
                files=[p for p in g.files if p not in trashed],
                file_sizes={p: g.file_sizes.get(p, g.size) for p in g.files if p not in trashed},
                mode=g.mode,
            )
            for g in self._groups
        ]
        self._groups = [g for g in remaining if len(g.files) >= 2]
        self._show_groups()
        msg = f"{len(result.trashed)} fichier(s) envoyé(s) à la corbeille"
        if result.errors:
            msg += f", {len(result.errors)} erreur(s)"
        self._finish(msg)

    def shutdown(self) -> None:
        self.media_player.stop()
        if self._movie is not None:
            self._movie.stop()
        if self._thread is not None and self._thread.isRunning():
            self._thread.requestInterruption()
            self._thread.wait(3000)
