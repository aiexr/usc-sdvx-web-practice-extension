"""One Chromium native messaging request per process. Only local KSH files."""
import json
import mmap
import os
from pathlib import Path
import struct
import subprocess
import sys
import unicodedata

MISSING = "Could not find chart in USC."
DIFFICULTIES = {
    "NOV": "light", "ADV": "challenge", "EXH": "extended",
    "MXM": "infinite", "INF": "infinite", "GRV": "infinite",
    "HVN": "infinite", "VVD": "infinite", "XCD": "infinite",
}


def valid(msg):
    return (isinstance(msg, dict) and msg.get("action") == "play"
            and isinstance(msg.get("focus", False), bool)
            and all(type(msg.get(k)) is int for k in ("start", "end", "level"))
            and 1 <= msg["start"] <= msg["end"] <= 9999 and 1 <= msg["level"] <= 99
            and all(isinstance(msg.get(k), str) and 0 < len(msg[k].strip()) <= 512
                    for k in ("title", "artist", "difficulty", "song"))
            and msg["song"].isascii() and msg["song"].isdecimal()
            and msg["difficulty"] in DIFFICULTIES)


def normalize(text):
    return "".join(unicodedata.normalize("NFKC", text).casefold().split())


def header(path):
    with path.open("rb") as f:
        raw, separator, _ = f.read(8192).partition(b"\n--")
    if not separator:
        return {}
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp932", errors="replace")
    values = {}
    for line in text.splitlines():
        key, sep, value = line.partition("=")
        if sep:
            values[key.strip()] = value.strip()
    return values


def find_chart(root, msg):
    exact = set()
    title, artist = normalize(msg["title"]), normalize(msg["artist"])
    diff = msg["difficulty"]
    accepted = {DIFFICULTIES[diff], diff.lower()}
    if diff == "MXM":
        accepted.add("maximum")
    for directory, _, files in os.walk(root):
        for name in files:
            if not name.lower().endswith(".ksh"):
                continue
            try:
                path = (Path(directory) / name).resolve()
                if root not in path.parents or not path.is_file():
                    continue
                meta = header(path)
                if (normalize(meta.get("title", "")) == title
                        and normalize(meta.get("artist", "")) == artist
                        and int(meta.get("level", "0")) == msg["level"]
                        and meta.get("difficulty", "").lower() in accepted):
                    exact.add(path)
            except (OSError, ValueError, RuntimeError):
                continue
    if len(exact) > 1:
        # Some KSH sets use 'infinite' for multiple top difficulties.
        by_name = [p for p in exact if p.stem.lower() == diff.lower()]
        if len(by_name) == 1:
            return by_name[0]
        raise ValueError("Multiple matching charts in USC. Choose a narrower songs folder.")
    return next(iter(exact), None)


def supports_practice(executable):
    if not executable.is_file() or not executable.stat().st_size:
        return False
    with executable.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        return data.find(b"-practice-measures=") >= 0


def play(msg, config, respond=None):
    if not valid(msg):
        return {"error": "Invalid practice request."}
    root = Path(config["songs"]).resolve()
    if not root.is_dir():
        return {"error": "USC songs folder unavailable. Run the installer again."}
    try:
        path = find_chart(root, msg)
    except ValueError as exc:
        return {"error": str(exc)}
    if not path:
        return {"error": MISSING}
    with path.open("rb") as chart:
        # One separator ends the header. Each following one completes a measure.
        count = sum(line.strip() == b"--" for line in chart) - 1
    if msg["end"] > count:
        return {"error": "The installed chart does not contain that measure range."}
    executable = Path(config["usc"]).resolve()
    if config.get("mode") == "stock" and os.name == "nt" and respond is not None:
        # Source installs run under python -I. Only import the installed sibling.
        if not getattr(sys, "frozen", False):
            sys.path.insert(0, str(Path(__file__).resolve().parent))
        import stock
        try:
            return stock.run(executable, path, msg["start"], msg["end"], respond, focus=msg.get("focus", False))
        except stock.PracticeError as error:
            return {"error": str(error)}
        except stock.sqlite3.Error:
            return {"error": "USC could not load the temporary practice database."}
    if not supports_practice(executable):
        return {"error": "Select the practice-enabled USC build in the installer."}
    settings = {"creationflags": subprocess.DETACHED_PROCESS} if os.name == "nt" else {"start_new_session": True}
    command = [str(executable), str(path), f"-practice-measures={msg['start']}:{msg['end']}"]
    subprocess.Popen(command, cwd=executable.parent, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **settings)
    return {"ok": True}


def main():
    if os.name == "nt":
        import msvcrt
        for stream in (sys.stdin, sys.stdout):
            msvcrt.setmode(stream.fileno(), os.O_BINARY)

    sent = False

    def respond(result):
        nonlocal sent
        if not sent:
            data = json.dumps(result).encode()
            sys.stdout.buffer.write(struct.pack("=I", len(data)) + data)
            sys.stdout.buffer.flush()
            sent = True

    try:
        length, = struct.unpack("=I", sys.stdin.buffer.read(4))
        if not 0 < length <= 16384:
            raise ValueError
        data = sys.stdin.buffer.read(length)
        if len(data) != length:
            raise ValueError
        msg = json.loads(data)
        folder = Path.home() / ".usc-practice" if getattr(sys, "frozen", False) else Path(__file__).parent
        config = json.loads((folder / "config.json").read_text(encoding="utf8"))
        result = play(msg, config, respond)
    except (ValueError, KeyError, OSError, struct.error, TypeError):
        result = {"error": "USC helper failed. Check the local installation."}
    if result is not None:
        respond(result)


if __name__ == "__main__":
    main()
