"""Build a separate copy of desktop USC, with direct practice launch enabled."""
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
UPSTREAM = "https://github.com/Drewol/unnamed-sdvx-clone.git"
REVISION = "6c3a33f9c66460f13934df034dca7ae3f9a130f9"
BUILD = HERE.parent / "build"
SOURCE = BUILD / "usc"


def run(*args):
    subprocess.run(args, cwd=SOURCE, check=True)


def main():
    SOURCE.mkdir(parents=True, exist_ok=True)
    if not (SOURCE / ".git").exists():
        run("git", "init", "-q")
        run("git", "config", "core.autocrlf", "false")
    if subprocess.run(["git", "rev-parse", "--verify", "--quiet", "HEAD"], cwd=SOURCE).returncode:
        run("git", "fetch", "--depth=1", UPSTREAM, REVISION)
        run("git", "checkout", "--detach", "FETCH_HEAD")
    if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=SOURCE).decode().strip() != REVISION:
        raise SystemExit("Unexpected build/usc revision. Move it aside before building.")
    run("git", "submodule", "update", "--init", "--recursive", "--depth", "1", "--jobs", "4")
    patch = HERE / "practice.patch"
    if subprocess.run(["git", "apply", "--reverse", "--check", patch], cwd=SOURCE,
                      stderr=subprocess.DEVNULL).returncode:
        run("git", "apply", "--whitespace=nowarn", patch)

    options = ["-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_POLICY_VERSION_MINIMUM=3.5",
               "-DUSC_GNU_WERROR=Off"]
    cmake = ["cmake"]
    output = BUILD / "out"
    if sys.platform == "darwin":
        prefix = subprocess.check_output(["brew", "--prefix"]).decode().strip()
        # An Intel Python under Rosetta otherwise starts CMake in x86 mode
        # even when the libraries come from the Apple Silicon Homebrew prefix.
        if prefix == "/opt/homebrew":
            cmake = ["/usr/bin/arch", "-arm64", "cmake"]
            options.append("-DCMAKE_OSX_ARCHITECTURES=arm64")
            output = BUILD / "out-arm64"
        options.append("-DCMAKE_PREFIX_PATH=" + ";".join(
            f"{prefix}/opt/{lib}" for lib in ("libarchive", "libiconv", "jpeg-turbo")))
    if os.name == "nt":
        root = Path(os.environ["VCPKG_ROOT"])
        options += ["-A", "x64", "-DCMAKE_TOOLCHAIN_FILE=" + str(root / "scripts/buildsystems/vcpkg.cmake")]
    run(*cmake, "-B", output, *options)
    run(*cmake, "--build", output, "--target", "usc-game", "--config", "Release", "--parallel", "6")
    print("USC runtime:", SOURCE / "bin")


if __name__ == "__main__":
    main()
