# Development

## Setup

```sh
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -r requirements.txt
```

Editable install with the dev tools (`pytest`, `ruff`):

```sh
.venv/bin/python -m pip install -e ".[dev]"
```

## Running from source

```sh
./main.py                          # bundled sprite at 64 px
./main.py --size 32                # different icon size
./main.py icons.svg --size 64      # a different sprite file
./main.py --renderer resvg         # full SVG 1.1 (slower, higher fidelity)
```

`./main.py` re-executes itself with `.venv/bin/python` when that virtualenv
exists, so icons render with **resvg** instead of the reduced QtSvg fallback.
Starting via `.venv/bin/python main.py` (or an activated venv) works the same
way.

## Checks

```sh
.venv/bin/python -m pytest
.venv/bin/python -m ruff check .
.venv/bin/python -m ruff format --check .
```

CI runs the same three commands on Python 3.10, 3.14 and 3.15.

## Project structure

```
.
├── main.py                  # development entry point (adds src/, re-execs into .venv)
├── install.py               # cross-platform installer
├── pyproject.toml           # packaging + `spriteviewer` console script
├── requirements.txt         # runtime dependencies (PySide6, defusedxml, resvg-py)
├── spriteviewer.desktop     # desktop entry template (Linux)
├── docs/
│   ├── development.md
│   └── screenshot.png
└── src/
    └── spriteviewer/        # the package (PEP 517 src layout)
        ├── __init__.py      # package exports
        ├── __main__.py      # `python -m spriteviewer`
        ├── app.py           # installed entry point / CLI parsing
        ├── icon_store.py    # sprite parsing + SVG rendering (resvg/QtSvg)
        ├── main_window.py   # toolbar, tile view, context menu
        ├── icons.svg        # bundled sprite (package data)
        └── spriteviewer.svg # bundled app icon (package data)
```
