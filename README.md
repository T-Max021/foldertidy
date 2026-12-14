# foldertidy

![tests](https://github.com/T-Max021/foldertidy/actions/workflows/tests.yml/badge.svg)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)

**Sort a messy folder (like Downloads) into neat subfolders in one command, and undo it just as fast.**

No installs beyond Python. No internet. No dependencies.

```text
Downloads/                         Downloads/
  holiday.jpg                        Images/holiday.jpg
  invoice.pdf          ------->            Documents/invoice.pdf
  song.mp3                           Audio/song.mp3
  setup.exe                          Installers/setup.exe
  data.csv                           Spreadsheets/data.csv
```

## Features
- **By type** (Images, Videos, Documents, Archives, Code, ...) or **by month** (`2026-12/`)
- **Dry run**: see the plan before anything moves
- **Undo**: every run is logged, `--undo` puts files back exactly where they were
- **Never overwrites**: name clashes become `photo (1).jpg`
- **Leaves hidden files and subfolders alone**
- **Your own categories** with a small JSON file

## Install
```bash
pip install git+https://github.com/T-Max021/foldertidy
```
Or just download `foldertidy.py` and run it with Python.

## Usage
```bash
foldertidy ~/Downloads --dry-run   # preview
foldertidy ~/Downloads             # sort by type
foldertidy ~/Downloads --by date   # sort into YYYY-MM folders
foldertidy ~/Downloads --undo      # reverse the last run
```

### Custom categories
`rules.json`:
```json
{ "Design": ["psd", "fig", "ai"], "Books": ["epub", "mobi"] }
```
```bash
foldertidy ~/Downloads --config rules.json
```
Files that match no rule go to `Other/`.

## Run the tests
```bash
python -m unittest -v
```

## License
MIT
