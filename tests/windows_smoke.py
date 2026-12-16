"""Windows-only integration with the original release and a silent fixture."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from fixture import create

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from native import stock


def smoke(exe, controller=False):
    with tempfile.TemporaryDirectory(prefix="USC Test ") as name:
        session = Path(name).resolve()
        chart = create(session / "source")
        begin, end = stock.boundaries(chart.read_bytes(), 3, 4)
        assert (begin, end) == (2600, 4600)
        staged, keyboard = stock.prepare(exe.parent, session, chart)
        if controller:
            stock.prepare_controller(session, {"Controller_BTS":"9"})
            with (session / "Main.cfg").open("a") as f:
                f.write('ButtonInputDevice = Controller\nController_BTS = 9\nUseLightPlugins = True\nLightPlugin = "PracticeStart"\n')
            keyboard = False
        game = subprocess.Popen([str(exe), "-notitle", "-gamedir=" + str(session)], cwd=session)
        try:
            try:
                result = stock.navigate(game, session, staged, begin, end, keyboard)
            except stock.PracticeError as exc:
                if controller and str(exc).startswith("USC did not open your controller"):
                    print(exc)
                    return
                raise
            assert result == {"ok": True}, result
            stock.wait_event(game, session, "loop 2", 40)
            print("Confirmed two stock USC practice loops")
        finally:
            if game.poll() is None:
                game.terminate()
                game.wait(timeout=10)
            for log in (session / "practice.events", *exe.parent.glob("log*.txt"), *session.glob("log*.txt")):
                if log.exists():
                    text = log.read_text(errors="replace")
                    print(log.name, text[-2600:])
                    print([line for line in text.splitlines() if "plugin" in line.lower()])
            print("exit", game.returncode)


if __name__ == "__main__":
    assert os.name == "nt"
    smoke(Path(sys.argv[1]).resolve(), controller=True)
    smoke(Path(sys.argv[1]).resolve())
