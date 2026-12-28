---
name: tidy-folder
description: Sort a messy folder such as Downloads or the Desktop into subfolders by file type or by month, showing the plan first and keeping an undo log. Use this whenever someone wants files organized, sorted, cleaned up or decluttered, says their Downloads or Desktop is a mess, or wants duplicate files found, even if they don't mention a plan or undo.
---

# Tidy folder

Moving someone's files is easy to get wrong and hard to repair by hand. So this works in three steps: make a plan, let the person see it, then move. Every move is logged and can be undone.

The script never deletes, never overwrites, and only touches files directly inside the folder. Subfolders stay as they are, because people usually made them on purpose.

## 1. Make the plan

```
python scripts/tidy.py plan FOLDER --by type
```

Use `--by month` to sort by the date each file was last changed. The plan is saved as a JSON file and nothing has moved yet. The script refuses drive roots, the home folder itself and code projects.

Hidden files, shortcuts and unfinished downloads are left out.

## 2. Show it and adjust it

Give a short summary: how many files go to each folder, with a few examples. Point out anything that looks like it should stay.

The plan can be edited. Each entry has a `from` and a `to`, both relative to the folder. File types are a weak guide to what a person cares about, so improve the plan when the names tell you more: invoices together, or one trip's photos together. Remove an entry to leave that file where it is.

Wait for a yes before you go on.

## 3. Move, and undo if needed

```
python scripts/tidy.py apply PLAN.json
python scripts/tidy.py undo LOG.jsonl
```

`apply` skips any file that changed or disappeared since the plan was made, and prints where the log is. Tell the person where it is, so they can undo later.

## Duplicates

```
python scripts/tidy.py duplicates FOLDER
```

This lists files with exactly the same contents, including in subfolders. It only reports. Deleting is the person's decision: say which copy you'd keep and why, and let them choose.
