# tidy-folder

[![Tests](https://github.com/one-zzzz/tidy-folder/actions/workflows/tests.yml/badge.svg)](https://github.com/one-zzzz/tidy-folder/actions/workflows/tests.yml)

A skill for [Claude](https://claude.com). Sort a messy folder with a plan you see first and an undo.

> "Clean up my Downloads"

Sorting files automatically is scary, because a mistake is hard to repair by hand. This skill shows its plan before anything moves, and can put everything back.

## Example

```
$ python scripts/tidy.py plan Downloads
    3  Pictures
    2  Documents
    1  Spreadsheets
    1  Archives
    1  Installers
    1  Music
Nothing has moved yet. Plan saved to tidy-plan.json

$ python scripts/tidy.py apply tidy-plan.json
Moved 9 files.
To undo: python tidy.py undo "Downloads\.tidy-log-20261229-001610.jsonl"

$ python scripts/tidy.py undo Downloads/.tidy-log-20261229-001610.jsonl
Put back 9 files.
```

## What it won't do

- Delete a file
- Overwrite a file
- Touch your subfolders, hidden files, shortcuts or unfinished downloads
- Run on a whole drive, your home folder or a code project

It can also sort by month and list files that are exact copies of each other.

## Install

**Claude Code, as a plugin:**

```
/plugin marketplace add one-zzzz/claude-skills
/plugin install tidy-folder@one-zzzz-skills
```

**Claude Code, by hand:**

```
git clone https://github.com/one-zzzz/tidy-folder ~/.claude/skills/tidy-folder
```

**Claude app:** download this repository as a zip and upload it where you manage your skills.

It needs Python 3.10 or newer, and no other packages.

## Tests

```
python -m unittest discover tests
```

## License

[MIT](LICENSE)
