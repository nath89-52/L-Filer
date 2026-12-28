# L-Filer

[🇬🇧 English](README.md) | [🇫🇷 Français](README.fr.md)

**A modular, customizable, open-source file management environment.**

L-Filer is a desktop application designed to bring file management tools together in a single interface. Its architecture is based on independent modules: each one can be enabled, disabled, and developed separately.

The project targets Windows and Linux and focuses on a local, native, customizable experience.

## Features

- **Modular architecture** — features are organized into independent modules.
- **Customizable interface** — choose and organize your modules, rearrange the sidebar, and pin your favorites.
- **Themes** — built-in themes and customization options for colors, typography, density, and zoom.
- **Per-module customization** — modules can adapt their appearance to the global theme or define their own visual settings.
- **Theme management** — save, import, and export themes, and optionally follow the system's light/dark mode.
- **Configurable shortcuts** — customize the available keyboard shortcuts.
- **Persistent preferences** — your interface and configuration choices are saved.
- **Optional animations** — disable them if you prefer a more minimal interface.

## Modules

L-Filer is designed to host various file-related tools, for example:

- duplicate file analysis and search;
- automatic file organization;
- backup and backup management.

The application provides an architecture for developing modules separately. The ideas above describe possible use cases and do not mean that every module is already included.

## Technologies

- Python 3.10+
- PySide6 / Qt
- [pytest](https://pytest.org/) for testing

## Development installation

<details>
<summary><h3>Windows:</h3></summary>

Requirements: Python 3.10 or later and Git.

```bash
winget install Python.Python.3.12
winget install Git.Git
```

```bash
cd $HOME\Documents
git clone https://github.com/nath89-52/L-Filer.git L-Filer
cd L-Filer
py -m venv .venv
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
.venv\Scripts\activate
pip install -e ".[dev]"
pytest
python -m l_filer
```
</details>

<details>
<summary><h3>Arch Linux:</h3></summary>

Requirements: Python 3.10 or later and Git.

```bash
sudo pacman -S --needed git python
```

```bash
cd ~/Documents
git clone https://github.com/nath89-52/L-Filer.git L-Filer
cd L-Filer
python -m venv .venv
source .venv/bin/activate.fish
pip install -e ".[dev]"
pytest
python -m l_filer
```
</details>

## Contributing

L-Filer is an open-source project under development. Contributions, module ideas, bug reports, and improvements are welcome.

Before proposing a major change, please open an issue to discuss the idea.

## License

The project's license will be specified here once the licensing decision has been finalized.
