"""Install a per-user, extension-specific native messaging host."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import sys
from host import supports_practice

NAME = "dev.sdvx.usc_practice"
SOURCE = Path(__file__).resolve().parent


def extension_id():
    manifest = json.loads((SOURCE.parent / "extension/manifest.json").read_text())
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
    if not supports_practice(usc) or not songs.is_dir():
        raise SystemExit("Specify the patched usc-game executable and an existing songs directory.")
    folder = Path.home() / ".usc-practice"
    folder.mkdir(mode=0o700, exist_ok=True)
    config = {"usc": str(usc.resolve()), "songs": str(songs.resolve())}
    (folder / "config.json").write_text(json.dumps(config), encoding="utf8")
    script = folder / "host.py"
    shutil.copyfile(SOURCE / "host.py", script)
    if os.name == "nt":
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
            product = {"chrome": r"Google\Chrome", "edge": r"Microsoft\Edge", "chromium": "Chromium"}[browser]
            key = "Software\\" + product + "\\NativeMessagingHosts\\" + NAME
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key) as registry:
                winreg.SetValueEx(registry, "", 0, winreg.REG_SZ, str(path))
        print(browser, path)
    print("Load unpacked:", SOURCE.parent / "extension", "\nExtension ID:", extension_id())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--usc", required=True, type=Path)
    parser.add_argument("--songs", required=True, type=Path)
    parser.add_argument("--browser", choices=["chrome", "edge", "chromium"], action="append")
    args = parser.parse_args()
    install(args.usc.expanduser(), args.songs.expanduser(), args.browser or ["chrome", "edge"])
