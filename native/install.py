"""Install a per-user, extension-specific native messaging host."""
import argparse
import base64
import errno
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import sys
from host import supports_practice, main as serve

NAME = "dev.sdvx.usc_practice"
FROZEN = getattr(sys, "frozen", False)
SOURCE = Path(sys.executable if FROZEN else __file__).resolve().parent


ROOT = SOURCE if FROZEN else SOURCE.parent
WINDOWS_PRODUCTS = {"chrome": r"Google\Chrome", "edge": r"Microsoft\Edge", "chromium": "Chromium"}


def windows_key(browser):
    return rf"Software\{WINDOWS_PRODUCTS[browser]}\NativeMessagingHosts\{NAME}"


def extension_id():
    manifest = json.loads((ROOT / "extension/manifest.json").read_text())
    digest = hashlib.sha256(base64.b64decode(manifest["key"])).hexdigest()
    return "".join(chr(97 + int(n, 16)) for n in digest[:32])


def manifest_path(browser):
    if sys.platform == "darwin":
        product = {"chrome": "Google/Chrome", "edge": "Microsoft Edge", "chromium": "Chromium"}[browser]
        base = Path.home() / "Library/Application Support" / product
    else:
        product = {"chrome": "google-chrome", "edge": "microsoft-edge", "chromium": "chromium"}[browser]
        base = Path.home() / ".config" / product
    return base / "NativeMessagingHosts" / (NAME + ".json")


def install(usc, songs, browsers):
    usc, songs = usc.resolve(), songs.resolve()
    if not usc.is_file() or not songs.is_dir():
        raise SystemExit("Choose the USC executable and an existing songs folder.")
    mode = "direct" if supports_practice(usc) else "stock"
    if mode == "stock":
        if os.name != "nt":
            raise SystemExit("On this platform, choose the practice-enabled USC build.")
        if usc.name.lower() != "usc-game.exe" or not all((usc.parent / name).exists() for name in
                ["SDL2.dll", "fonts", "audio", "skins/Default/scripts/gameplay.lua"]):
            raise SystemExit("Select usc-game.exe inside the extracted Windows USC installation.")
    folder = Path.home() / ".usc-practice"
    folder.mkdir(mode=0o700, exist_ok=True)
    config = {"usc": str(usc), "songs": str(songs), "mode": mode}
    (folder / "config.json").write_text(json.dumps(config), encoding="utf8")
    script = folder / "host.py"
    if not FROZEN:
        shutil.copyfile(SOURCE / "host.py", script)
        if mode == "stock":
            shutil.copyfile(SOURCE / "stock.py", folder / "stock.py")
            plugin = SOURCE / "PracticeStart.dll"
            if plugin.is_file():
                shutil.copyfile(plugin, folder / plugin.name)
    if FROZEN:
        launcher = Path(sys.executable)
    elif os.name == "nt":
        launcher = folder / "launch.cmd"
        launcher.write_text('@echo off\n"' + sys.executable + '" -I "%~dp0host.py"\n')
    else:
        launcher = folder / "launch"
        launcher.write_text("#!/bin/sh\nexec " + shlex.join([sys.executable, "-I", str(script)]) + "\n")
        launcher.chmod(0o700)
    entry = json.dumps({"name": NAME, "description": "USC Practice Loop", "type": "stdio",
                        "path": str(launcher), "allowed_origins": ["chrome-extension://" + extension_id() + "/"]})
    for browser in browsers:
        path = folder / (NAME + ".json") if os.name == "nt" else manifest_path(browser)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(entry, encoding="utf8")
        if os.name == "nt":
            import winreg
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, windows_key(browser)) as registry:
                winreg.SetValueEx(registry, "", 0, winreg.REG_SZ, str(path))
        print(browser, path)
    print("Load unpacked:", ROOT / "extension", "\nExtension ID:", extension_id())


def windows_uninstall():
    import winreg
    folder = Path.home() / ".usc-practice"
    manifest = folder / (NAME + ".json")
    # Windows won't let us remove this file while a practice session holds it.
    (folder / "practice.lock").unlink(missing_ok=True)
    for browser in WINDOWS_PRODUCTS:
        key = windows_key(browser)
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as registry:
                registered, _ = winreg.QueryValueEx(registry, "")
            if Path(registered) == manifest:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key)
        except FileNotFoundError:
            pass

    # Never follow the paths in config.json or recursively delete the folder.
    for name in (manifest.name, "config.json", "replace.request", "launch.cmd",
                 "host.py", "stock.py", "PracticeStart.dll"):
        (folder / name).unlink(missing_ok=True)
    try:
        folder.rmdir()
    except OSError as error:
        if error.errno not in (errno.ENOENT, errno.ENOTEMPTY):
            raise


def windows_setup():
    import tkinter as tk
    from tkinter import filedialog, messagebox
    root = tk.Tk()
    root.withdraw()
    game = filedialog.askopenfilename(title="Choose your installed usc-game.exe",
                                      filetypes=[("USC", "usc-game.exe")])
    if not game:
        return
    songs = filedialog.askdirectory(title="Choose the folder containing your KSH songs",
                                     initialdir=str(Path(game).parent / "songs"))
    if not songs:
        return
    try:
        install(Path(game), Path(songs), ["chrome", "edge"])
    except (OSError, SystemExit) as error:
        messagebox.showerror("USC Practice Loop", str(error))
        return
    messagebox.showinfo("USC Practice Loop",
        "Chrome and Edge are connected. Keep this folder in place.\n\n"
        "Enable Developer mode and choose Load unpacked in your browser's Extensions page. "
        "Select this folder\n\n" + str(ROOT / "extension"))


def cli():
    if os.name == "nt" and sys.argv[1:] == ["--uninstall"]:
        try:
            windows_uninstall()
        except OSError as error:
            raise SystemExit(f"Could not uninstall USC Practice Loop. Close practice and try again.\n{error}")
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--usc", required=True, type=Path)
    parser.add_argument("--songs", required=True, type=Path)
    parser.add_argument("--browser", choices=["chrome", "edge", "chromium"], action="append")
    args = parser.parse_args()
    install(args.usc.expanduser(), args.songs.expanduser(), args.browser or ["chrome", "edge"])


if __name__ == "__main__":
    if FROZEN and len(sys.argv) == 1:
        windows_setup()
    elif FROZEN and sys.argv[1].startswith("chrome-extension://"):
        serve()
    else:
        cli()
