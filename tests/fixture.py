"""Generate a silent local test chart. No chart or audio from the site is used."""
import sys
import wave
from pathlib import Path


def create(folder):
    folder.mkdir(parents=True, exist_ok=True)
    with wave.open(str(folder / "silence.wav"), "wb") as track:
        track.setparams((2, 2, 44100, 0, "NONE", ""))
        track.writeframes(bytes(4 * 44100 * 18))
    chart = folder / "test.ksh"
    rows = "1000|00|--\n0000|00|--\n0010|00|--\n0000|00|--\n--\n"
    chart.write_bytes((
        "title=Star☆Beat\nartist=PandaBoY feat.ななひら\nlevel=18\ndifficulty=infinite\n"
        "t=120\no=100\nm=silence.wav\nver=171\n--\n"
        + rows.replace("0010", "t=240\n0010") + rows * 10).replace("\n", "\r\n").encode("utf-8-sig"))
    return chart


if __name__ == "__main__":
    print(create(Path(sys.argv[1])))
