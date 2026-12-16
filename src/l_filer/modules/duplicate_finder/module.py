from PySide6.QtWidgets import QWidget

from l_filer.core.module_interface import BaseModule, ModuleInfo

from .widget import DuplicateFinderWidget


class DuplicateFinderModule(BaseModule):
    info = ModuleInfo(
        id="duplicate_finder",
        name="Détecteur de doublons",
        version="0.1.0",
        description="Recherche des fichiers identiques ou des candidats dans plusieurs dossiers",
        icon="icon.svg",
    )

    def __init__(self) -> None:
        self._widget: DuplicateFinderWidget | None = None

    def create_widget(self) -> QWidget:
        self._widget = DuplicateFinderWidget()
        return self._widget

    def on_unload(self) -> None:
        if self._widget is not None:
            self._widget.shutdown()
            self._widget = None