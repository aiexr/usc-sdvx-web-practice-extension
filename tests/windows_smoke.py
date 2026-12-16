"""Windows-only integration with the original release and a silent fixture."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from fixture import create

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from native import stock


def smoke(exe):
    with tempfile.TemporaryDirectory(prefix="USC Test ") as name:
        session = Path(name).resolve()
        chart = create(session / "source")
        begin, end = stock.boundaries(chart.read_bytes(), 3, 4)
        assert (begin, end) == (2600, 4600)
        staged, keyboard = stock.prepare(exe.parent, session, chart)
        game = subprocess.Popen([str(exe), "-notitle", "-gamedir=" + str(session)], cwd=session)
        try:
            result = stock.navigate(game, session, staged, begin, end, keyboard)
            assert result == {"ok": True}, result
            stock.wait_event(game, session, "loop 2", 40)
            print("Confirmed two stock USC practice loops")
        finally:
            if game.poll() is None:
                game.terminate()
                game.wait(timeout=10)
            for log in (session / "practice.events", *exe.parent.glob("log*.txt"), *session.glob("log*.txt")):
                if log.exists():
                    print(log.name, log.read_text(errors="replace")[-2600:])
            print("exit", game.returncode)


if __name__ == "__main__":
    assert os.name == "nt"
    smoke(Path(sys.argv[1]).resolve())
