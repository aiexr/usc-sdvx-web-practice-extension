"""Run the installed USC with a one-chart library and its built-in practice menu."""
from contextlib import contextmanager
import ctypes
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time


class PracticeError(Exception):
    pass


def boundaries(raw, first, last):
    """Convert inclusive KSH bars using USC's integer 240 ticks per quarter note."""
    blocks = re.split(rb"(?m)^--\r?$", raw)
    if len(blocks) < last + 2:
        raise PracticeError("The installed chart does not contain that measure range.")
    header = dict(line.split(b"=", 1) for line in blocks[0].removeprefix(b"\xef\xbb\xbf").splitlines()
                  if b"=" in line)
    try:
        bpm = float(header[b"t"].split(b"-")[0])
        ms = float(int(header.get(b"o", b"0")))
        num, den = 4, 4
        for index in range(1, last + 1):
            if index == first:
                begin = int(ms + 0.5)
            rows = blocks[index].splitlines()
            count = sum(row[4:5] == b"|" and row[7:8] == b"|" for row in rows)
            if not count:
                raise ValueError
            for row in rows:
                if row.startswith(b"t="):
                    bpm = float(row[2:])
                elif row.startswith(b"beat="):
                    num, den = map(int, row[5:].split(b"/"))
                elif row[4:5] == b"|" and row[7:8] == b"|":
                    ticks = 960 * num // den // count
                    if not (0 < bpm and num > 0 and den > 0 and ticks > 0):
                        raise ValueError
                    ms += ticks * 250 / bpm
        if not (-2**31 < begin < int(ms + 0.5) < 2**31):
            raise ValueError
        return begin, int(ms + 0.5)
    except (KeyError, ValueError, ArithmeticError) as error:
        raise PracticeError("Could not read the local KSH timing.") from error


# The scripts below run only in a scratch copy of the player's Default skin.
# Observe what USC actually displays before advancing the menu.
REPORT = """
local function report(message)
    local file = assert(io.open("practice.events", "a"))
    file:write(message, "\\n")
    file:close()
end
"""
HOOKS = {
    "songselect/songwheel.lua": """
local draw, ready = render, false
render = function(dt)
    draw(dt)
    if not ready and #songwheel.songs == 1 then
        ready = true
        report("song")
    end
end
""",
    "gamesettingsdialog.lua": """
local draw, last = render, ""
render = function(dt, visible)
    draw(dt, visible)
    if visible and SettingsDiag.tabs[1].name == "Main" and SettingsDiag.currentTab == 1 then
        local rows = SettingsDiag.tabs[1].settings
        local a = rows[1].name:match("%((%-?%d+)ms%)")
        local b = rows[2].name:match("%((%-?%d+)ms%)")
        local state = "menu " .. tostring(a) .. " " .. tostring(b) .. " " ..
            tostring(rows[3].value and rows[4].value) .. " " ..
            SettingsDiag.currentSetting .. " " .. rows[SettingsDiag.currentSetting].name
        if state ~= last then
            last = state
            report(state)
        end
    end
end
""",
    "gameplay.lua": """
local draw, finish = render, practice_end_run
local playing, startHeld = false, false
render = function(dt)
    draw(dt)
    local active = gameplay.practice_setup == false and gameplay.autoplay == false
    local start = game.GetButton(game.BUTTON_STA)
    if active and not playing then
        report("playing")
    elseif playing and not active then
        report("setup")
    elseif active and start and not startHeld and
            game.GetButton(game.BUTTON_FXL) and game.GetButton(game.BUTTON_FXR) then
        local request = io.open("practice.menu", "w")
        if request then request:close() end
    end
    playing, startHeld = active, start
end
practice_end_run = function(count, ...)
    if count <= 2 then report("loop " .. count) end
    return finish(count, ...)
end
""",
}


def preferences(runtime):
    # Leave the user's skin, database, profiles, online services and library untouched.
    settings = {}
    def load(path):
        if path.is_file():
            for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
                key, sep, value = line.partition("=")
                if sep:
                    settings[key.strip()] = value.strip()
    load(runtime / "Main.cfg")
    profile = settings.get("CurrentProfileName", "Main").strip('"')
    if profile != "Main" and profile and not re.search(r'[\\/:*?"<>|]', profile):
        load(runtime / "profiles" / (profile + ".cfg"))
    keep = ("HiSpeed", "ModSpeed", "SpeedMod", "GlobalOffset", "InputOffset", "LaserOffset",
            "PracticeLeadInTime", "MasterVolume", "FXVolume", "SlamVolume", "InvertLaserInput",
            "ButtonInputDevice", "LaserInputDevice", "ScreenWidth", "ScreenHeight", "VSync", "FPSTarget")
    cfg = {k:v for k,v in settings.items() if k in keep or k.startswith(("Key_", "Controller_", "Mouse_"))}
    cfg.update(ConfigVersion="2", CheckForUpdates="False", Key_BTSAlt="30",
               Key_BackAlt="41", PracticeSetupNavEnabled="False", ExitPlayMethod="Press")
    return cfg


def prepare_controller(session, cfg):
    plugin = Path(__file__).with_name("PracticeStart.dll")
    if not plugin.is_file():
        raise PracticeError("Install the Windows package with controller support.")
    try:
        button = int(cfg.get("Controller_BTS", "0"))
    except ValueError:
        button = -1
    if not 0 <= button <= 255:
        raise PracticeError("Bind Start in USC Settings > Input and save your settings.")
    (session / "LightPlugins").mkdir()
    shutil.copyfile(plugin, session / "LightPlugins" / plugin.name)
    cfg.update(UseLightPlugins="True", LightPlugin='"PracticeStart"')
    (session / "practice.button").write_text(str(button), encoding="ascii")


def prepare(runtime, session, chart):
    for name in ("skins/Default", "fonts", "audio"):
        shutil.copytree(runtime / name, session / name)
    for name, code in HOOKS.items():
        with (session / "skins/Default/scripts" / name).open("a", encoding="utf8") as script:
            script.write(REPORT + code)
    (session / "profiles").mkdir()
    cfg = preferences(runtime)
    keyboard = cfg.get("ButtonInputDevice", "Keyboard") == "Keyboard"
    if not keyboard:
        prepare_controller(session, cfg)
    # USC splits config on LF and only trims spaces. A CR changes enum names,
    # boolean values and the exact length of Controller_DeviceID on Windows.
    (session / "Main.cfg").write_bytes("".join(f"{k} = {v}\n" for k,v in cfg.items()).encode("utf8"))
    folder = session / "songs" / "selected"
    folder.mkdir(parents=True)
    # USC v0.6.0's Windows KSH reader expects CRLF. Only normalize the temporary copy.
    staged = folder / "selected.ksh"
    staged.write_bytes(chart.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    for path in chart.parent.iterdir():
        if (path.is_file() and path.resolve().parent == chart.parent and
                path.suffix.lower() in {".ogg", ".wav", ".mp3", ".flac", ".opus", ".png", ".jpg", ".jpeg", ".bmp"}):
            shutil.copyfile(path, folder / path.name)
    return staged, keyboard


def save_range(session, staged, begin, end):
    # Never open the installed maps.db. Require exactly the file we just staged.
    db = session / "maps.db"
    if not db.is_file():
        raise PracticeError("USC did not create the temporary song index.")
    connection = sqlite3.connect(db, timeout=3)
    try:
        with connection:
            charts = connection.execute("SELECT rowid, path FROM Charts").fetchall()
            if len(charts) != 1 or (session / charts[0][1]).resolve() != staged.resolve():
                raise PracticeError("USC did not select the requested chart.")
            if connection.execute("SELECT 1 FROM PracticeSetups").fetchone():
                raise PracticeError("Unexpected existing practice settings in the temporary library.")
            connection.execute("""INSERT INTO PracticeSetups
                (chart_id, setup_title, loop_success, loop_fail, range_begin, range_end,
                 fail_cond_type, fail_cond_value, playback_speed, inc_speed_on_success, inc_speed,
                 inc_streak, dec_speed_on_fail, dec_speed, min_playback_speed, max_rewind, max_rewind_measure)
                VALUES (?, 'Practice', 1, 1, ?, ?, 0, 0, 1.0, 0, 0.02, 1, 0, 0.02, 0.5, 0, 1)""",
                (charts[0][0], begin, end))
    finally:
        connection.close()


def game_window(game):
    """Identify only the visible SDL window owned by this practice session."""
    from ctypes import wintypes as w
    user = ctypes.WinDLL("user32", use_last_error=True)
    user.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]
    user.GetClassNameW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
    user.IsWindowVisible.argtypes = [w.HWND]
    windows = []

    @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def visit(hwnd, unused):
        owner = w.DWORD()
        user.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == game.pid and user.IsWindowVisible(hwnd):
            cls = ctypes.create_unicode_buffer(128)
            user.GetClassNameW(hwnd, cls, len(cls))
            if cls.value == "SDL_app":
                windows.append(hwnd)
        return True

    user.EnumWindows(visit, 0)
    if len(windows) != 1 or game.poll() is not None:
        raise PracticeError("Could not identify the USC window.")
    return user, windows[0]


def send_key(game, name):
    """Post only fixed menu shortcuts to our own USC SDL window. Never send global input."""
    from ctypes import wintypes as w
    user, hwnd = game_window(game)
    user.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
    vk, scan = {"refresh": (0x74, 0x3f), "practice": (0xc0, 0x29),
                "back": (0x1b, 0x01), "up": (0x26, 0x148), "start": (0x31, 0x02)}[name]
    for event, flags in ((0x100, 0), (0x101, 0xc0000000)):
        if not user.PostMessageW(hwnd, event, vk, flags | (scan << 16) | 1):
            raise PracticeError("USC rejected menu input. Run USC and the browser as the same user.")
        time.sleep(0.05)


def focus_game(game):
    """Request foreground once. Windows may keep another application active."""
    from ctypes import wintypes as w
    try:
        user, hwnd = game_window(game)
        user.GetForegroundWindow.restype = w.HWND
        user.IsIconic.argtypes = [w.HWND]
        user.ShowWindowAsync.argtypes = [w.HWND, w.INT]
        user.SetForegroundWindow.argtypes = [w.HWND]
        if user.IsIconic(hwnd):
            user.ShowWindowAsync(hwnd, 9)  # SW_RESTORE
        if user.GetForegroundWindow() != hwnd:
            user.SetForegroundWindow(hwnd)
        # Activation and restoration can complete on the game's next message pump.
        for _ in range(10):
            if user.GetForegroundWindow() == hwnd and not user.IsIconic(hwnd):
                return True
            time.sleep(0.025)
    except (OSError, PracticeError):
        pass
    return False


def wait_event(game, session, prefix, timeout=12):
    events = session / "practice.events"
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if game.poll() is not None:
            raise PracticeError("USC closed before practice started.")
        if events.exists():
            lines = events.read_text(encoding="utf8").splitlines()
            if lines and lines[-1].startswith("controller-error "):
                raise PracticeError(lines[-1].removeprefix("controller-error "))
            if lines and lines[-1].startswith(prefix):
                return lines[-1]
        time.sleep(0.05)
    raise PracticeError("USC did not confirm " + prefix.strip() + ". Check the Default skin and game version.")


def navigate(game, session, staged, begin, end, keyboard, *, focus=False):
    wait_event(game, session, "song", timeout=25)
    save_range(session, staged, begin, end)
    # F5 reloads the isolated database into USC's in-memory song wheel.
    send_key(game, "refresh")
    send_key(game, "practice")
    prefix = f"menu {begin} {end} true "
    if not wait_event(game, session, "menu ").startswith(prefix + "1 "):
        raise PracticeError("USC did not confirm the selected loop. Practice was cancelled.")
    send_key(game, "up")
    wait_event(game, session, prefix + "8 Exit", 3)
    send_key(game, "up")
    wait_event(game, session, prefix + "7 Start practice", 3)
    result = {"focused": focus_game(game)} if focus else {}
    if keyboard:
        send_key(game, "start")
    else:
        # The plugin reads the button number only after the menu was verified.
        (session / "practice.button").rename(session / "practice.start")
    wait_event(game, session, "playing")
    return {**result, "ok": True}


@contextmanager
def practice_slot():
    """The current helper owns its child. Another helper can only ask it to close."""
    import msvcrt
    folder = Path.home() / ".usc-practice"
    stop = folder / "replace.request"
    with (folder / "practice.lock").open("a+b") as lock:
        lock.seek(0)
        deadline = time.monotonic() + 10
        while True:
            try:
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError as exc:
                if time.monotonic() >= deadline:
                    raise PracticeError("Close your previous practice window and try again.") from exc
                stop.touch()
                time.sleep(0.1)
        stop.unlink(missing_ok=True)
        yield stop  # Closing the file releases the lock, including on a failed launch.


def serve_game(game, session, stop):
    menu = session / "practice.menu"
    while game.poll() is None:
        if stop.exists():
            from ctypes import wintypes as w
            user, hwnd = game_window(game)
            user.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
            user.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE for this child only
            try:
                game.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass  # The owner cleans up its child in run().
            return
        if menu.exists():
            try:
                menu.unlink()
            except PermissionError:
                # The game may still be closing the request file on Windows.
                time.sleep(0.05)
                continue
            send_key(game, "back")
        time.sleep(0.05)


def run(executable, chart, first, last, respond, *, focus=False):
    begin, end = boundaries(chart.read_bytes(), first, last)
    with tempfile.TemporaryDirectory(prefix="usc-practice-") as temp:
        session = Path(temp).resolve()
        staged, keyboard = prepare(executable.parent, session, chart)
        if getattr(sys, "frozen", False):
            # Keep the packaged Python runtime's DLL directory out of USC's search path.
            ctypes.WinDLL("kernel32").SetDllDirectoryW(None)
        with practice_slot() as stop:
            game = subprocess.Popen([str(executable), "-notitle", "-gamedir=" + str(session)],
                                    cwd=session, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                result = navigate(game, session, staged, begin, end, keyboard, focus=focus)
                respond(result)
                serve_game(game, session, stop)
            finally:
                if game.poll() is None:
                    game.terminate()
                    game.wait(timeout=5)
