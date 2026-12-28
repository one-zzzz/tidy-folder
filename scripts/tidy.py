"""Sort a folder with a plan, a log and an undo.

Usage:
  python tidy.py plan FOLDER [--by type|month] [--out PLAN.json]
  python tidy.py apply PLAN.json
  python tidy.py undo LOG.jsonl
  python tidy.py duplicates FOLDER
"""
import argparse
import hashlib
import json
import os
import stat
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

TYPES = {
    "Pictures": "jpg jpeg png gif webp bmp tif tiff heic svg ico raw cr2 nef",
    "Videos": "mp4 mkv mov avi webm m4v wmv",
    "Music": "mp3 flac wav m4a ogg opus aac",
    "Documents": "pdf doc docx txt rtf odt md epub ppt pptx odp",
    "Spreadsheets": "xls xlsx csv tsv ods",
    "Archives": "zip rar 7z tar gz bz2 xz",
    "Installers": "exe msi msix appx dmg pkg deb rpm iso",
    "Code": "py js ts html css json xml yml yaml sql sh ps1 bat rs c cpp h java ipynb",
    "Fonts": "ttf otf woff woff2",
}
KIND = {ending: folder for folder, endings in TYPES.items() for ending in endings.split()}
LEAVE = {".lnk", ".url", ".part", ".crdownload", ".tmp", ".download", ".partial"}
PROJECT = {".git", "package.json", "Cargo.toml", "pyproject.toml", "go.mod"}


class Stop(Exception):
    pass


def folder_ok(folder):
    folder = Path(folder).expanduser().resolve()
    if not folder.is_dir():
        raise Stop(f"Not a folder: {folder}")
    if folder == Path(folder.anchor) or folder == Path.home().resolve():
        raise Stop("Refusing to tidy a whole drive or the home folder. Pick a folder inside it.")
    if any((folder / mark).exists() for mark in PROJECT):
        raise Stop("This looks like a code project. Moving its files would break it.")
    return folder


def hidden(entry):
    if entry.name.startswith(".") or entry.name.lower() in ("desktop.ini", "thumbs.db"):
        return True
    flags = getattr(entry.stat(follow_symlinks=False), "st_file_attributes", 0)
    return bool(flags & (getattr(stat, "FILE_ATTRIBUTE_HIDDEN", 2) | getattr(stat, "FILE_ATTRIBUTE_SYSTEM", 4)))


def free_name(target, taken):
    """A path that isn't used on disk or in this plan: 'a.txt', then 'a (2).txt'."""
    number, first = 2, target
    while target.exists() or str(target).lower() in taken:
        target = first.with_name(f"{first.stem} ({number}){first.suffix}")
        number += 1
    taken.add(str(target).lower())
    return target


def make_plan(folder, by):
    folder, moves, taken = folder_ok(folder), [], set()
    for entry in sorted(os.scandir(folder), key=lambda e: e.name.lower()):
        if entry.is_symlink() or not entry.is_file() or hidden(entry):
            continue
        path = Path(entry.path)
        if path.suffix.lower() in LEAVE:
            continue
        info = entry.stat()
        if by == "month":
            group = time.strftime("%Y-%m", time.localtime(info.st_mtime))
        else:
            group = KIND.get(path.suffix.lower().lstrip("."), "Other")
        target = free_name(folder / group / path.name, taken)
        moves.append({"from": path.name, "to": target.relative_to(folder).as_posix(),
                      "size": info.st_size, "changed": info.st_mtime_ns})
    return {"folder": str(folder), "moves": moves}


def inside(folder, relative):
    path = (folder / relative).resolve()
    if path == folder or folder not in path.parents:
        raise Stop(f"The plan points outside the folder: {relative}")
    return path


def apply_plan(plan):
    folder = folder_ok(plan["folder"])
    pairs = [(inside(folder, m["from"]), inside(folder, m["to"]), m) for m in plan["moves"]]
    log = folder / time.strftime(".tidy-log-%Y%m%d-%H%M%S.jsonl")
    done, skipped = 0, []
    with open(log, "x", encoding="utf-8") as out:
        def note(**what):
            out.write(json.dumps(what, ensure_ascii=False) + "\n")
            out.flush()
        note(folder=str(folder))
        for source, target, move in pairs:
            if not source.is_file():
                skipped.append((source.name, "it is gone"))
                continue
            info = source.stat()
            if ("size" in move and info.st_size != move["size"]) or ("changed" in move and info.st_mtime_ns != move["changed"]):
                skipped.append((source.name, "it changed after the plan was made"))
                continue
            if target.exists():
                skipped.append((source.name, "something with that name is already there"))
                continue
            new = [p for p in [target.parent, *target.parent.parents] if folder in p.parents and not p.exists()]
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                for made in reversed(new):
                    note(made=str(made.relative_to(folder)))
                # Logged before the move, so a crash in between can still be undone.
                note(source=str(source.relative_to(folder)), target=str(target.relative_to(folder)))
                os.rename(source, target)
                done += 1
            except OSError as problem:
                skipped.append((source.name, problem.strerror or str(problem)))
    return done, skipped, log


def undo(log):
    lines = [json.loads(line) for line in Path(log).read_text(encoding="utf-8").splitlines() if line.strip()]
    folder = Path(lines[0]["folder"]).resolve()
    done, skipped = 0, []
    for step in reversed(lines[1:]):
        if "made" in step:
            try:
                inside(folder, step["made"]).rmdir()  # only works when empty
            except OSError:
                pass
            continue
        source, target = inside(folder, step["source"]), inside(folder, step["target"])
        if not target.exists():
            if not source.exists():
                skipped.append((step["target"], "it is gone"))
        elif source.exists():
            skipped.append((step["target"], "its old place is taken"))
        else:
            try:
                source.parent.mkdir(parents=True, exist_ok=True)
                os.rename(target, source)
                done += 1
            except OSError as problem:
                skipped.append((step["target"], problem.strerror or str(problem)))
    return done, skipped


def duplicates(folder):
    folder = Path(folder).expanduser().resolve()
    if not folder.is_dir():
        raise Stop(f"Not a folder: {folder}")
    sizes, same = defaultdict(list), defaultdict(list)
    for top, _, files in os.walk(folder):
        for name in files:
            path = Path(top, name)
            try:
                if not path.is_symlink() and path.stat().st_size:
                    sizes[path.stat().st_size].append(path)
            except OSError:
                pass
    for size, paths in sizes.items():
        if len(paths) < 2:
            continue
        for path in paths:
            digest = hashlib.sha256()
            try:
                with open(path, "rb") as data:
                    while chunk := data.read(1 << 20):
                        digest.update(chunk)
            except OSError:
                continue
            same[size, digest.hexdigest()].append(path)
    return sorted(((size, sorted(paths)) for (size, _), paths in same.items() if len(paths) > 1), key=lambda g: -g[0])


def report(done, skipped, word):
    print(f"{word} {done} file{'s' if done != 1 else ''}.")
    for name, why in skipped:
        print(f"  Left alone: {name} ({why})")


def main(argv=None):
    ask = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    todo = ask.add_subparsers(dest="todo", required=True)
    one = todo.add_parser("plan")
    one.add_argument("folder")
    one.add_argument("--by", choices=("type", "month"), default="type")
    one.add_argument("--out", default="tidy-plan.json")
    todo.add_parser("apply").add_argument("plan")
    todo.add_parser("undo").add_argument("log")
    todo.add_parser("duplicates").add_argument("folder")
    args = ask.parse_args(argv)
    try:
        if args.todo == "plan":
            plan = make_plan(args.folder, args.by)
            Path(args.out).write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")
            for group, count in Counter(m["to"].split("/")[0] for m in plan["moves"]).most_common():
                print(f"{count:5}  {group}")
            print(f"Nothing has moved yet. Plan saved to {Path(args.out).resolve()}")
        elif args.todo == "apply":
            done, skipped, log = apply_plan(json.loads(Path(args.plan).read_text(encoding="utf-8")))
            report(done, skipped, "Moved")
            print(f"To undo: python tidy.py undo \"{log}\"")
        elif args.todo == "undo":
            report(*undo(args.log), "Put back")
        else:
            groups = duplicates(args.folder)
            for size, paths in groups:
                print(f"{size:,} bytes each:")
                for path in paths:
                    print(f"  {path}")
            print(f"{len(groups)} sets of identical files. Nothing was changed.")
    except (Stop, OSError, ValueError, KeyError) as problem:
        print(f"Stopped: {problem}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
