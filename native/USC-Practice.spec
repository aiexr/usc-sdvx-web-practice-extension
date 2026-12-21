"""Build the one-file Windows helper using the installed Microsoft runtimes."""
from pathlib import PureWindowsPath

from PyInstaller.archive.readers import CArchiveReader


analysis = Analysis(
    ["install.py"],
    pathex=[SPECPATH],
    hiddenimports=["stock"],
    binaries=[("PracticeStart.dll", ".")],
)

# PyInstaller discovers the runner's Windows SDK and Visual C++ DLLs transitively.
runtime_prefixes = ("api-ms-win-", "ext-ms-win-", "ucrtbase", "vcruntime", "msvcp", "concrt")
bundled = [
    entry for entry in analysis.binaries
    if not PureWindowsPath(entry[0]).name.lower().startswith(runtime_prefixes)
]
exe = EXE(PYZ(analysis.pure), analysis.scripts, bundled, analysis.datas,
          name="USC-Practice", console=True, upx=False)

# Check the finished archive too, including DLLs collected as data. Review any
# new library and its redistribution terms before adding it to this list.
approved = {
    "practicestart.dll", "python312.dll", "libcrypto-3.dll", "libffi-8.dll",
    "sqlite3.dll", "tcl86t.dll", "tk86t.dll", "zlib1.dll",
}
dlls = {name.lower() for name in CArchiveReader(exe.name).toc if name.lower().endswith(".dll")}
if dlls - approved:
    raise SystemExit(f"Unreviewed DLLs in USC-Practice.exe: {sorted(dlls - approved)}")
if "practicestart.dll" not in dlls:
    raise SystemExit("PracticeStart.dll is missing from USC-Practice.exe")
print("Packaged DLLs:", sorted(dlls))
