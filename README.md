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

**Claude Code:** run this, then start a new session.

```
git clone https://github.com/one-zzzz/tidy-folder "$HOME/.claude/skills/tidy-folder"
```

**Claude app:** download [tidy-folder.zip](https://github.com/one-zzzz/tidy-folder/releases/latest/download/tidy-folder.zip) and upload it where you manage your skills.

It needs Python 3.10 or newer, and no other packages.

## More skills

- [repo-privacy-check](https://github.com/one-zzzz/repo-privacy-check): find leaked keys and emails in a git repository
- [subtitle-fix](https://github.com/one-zzzz/subtitle-fix): fix late, drifting or broken .srt subtitles
- [pixel-avatar](https://github.com/one-zzzz/pixel-avatar): draw pixel-art profile pictures
- [find-an-issue](https://github.com/one-zzzz/find-an-issue): find open source issues nobody has taken

## Tests

```
python -m unittest discover tests
```

## License

[MIT](LICENSE)
