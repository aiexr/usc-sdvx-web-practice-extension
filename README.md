# USC Practice Loop

Pick a range on [sdvx.dev](https://sdvx.dev/song/1824) and play it on repeat in desktop USC. You need a local copy of the matching song and KSH chart. The extension never downloads charts, artwork or music.

## Use it

1. Open a song, choose a difficulty and wait for the chart preview.
2. Click **USC Practice Loop** in your browser toolbar. Click the first and last measures on their labels or lanes. Drag to pan and use the viewer controls to zoom.
3. Check **Start** and **End**, then click **Play in USC**. Both measures are included. Click the same measure twice for a one-measure loop. The two fields also accept typed numbers.
4. USC opens a new game process. Its practice lead-in plays before the selected notes. Exit the game before starting a different loop. Escape closes the picker in the browser.

## Setup

The [desktop USC revision used here](https://github.com/Drewol/unnamed-sdvx-clone/tree/6c3a33f9c66460f13934df034dca7ae3f9a130f9) accepts a chart path but has no CLI option for the loop bounds. This project builds a separate copy with a [small patch](usc/practice.patch). Its [upstream license](usc/LICENSE.md) covers the upstream code. Keep the executable beside its runtime files. You can point the helper at an existing songs directory.

### 1. Build desktop USC

Run the following in the project root with Git and Python 3.9+ available. On macOS install the build dependencies first.

```sh
brew install cmake freetype libvorbis sdl2 libpng jpeg-turbo libarchive libiconv
python3 usc/build.py
python3 native/install.py --usc build/usc/bin/usc-game --songs "/absolute/path/to/songs"
```

For Windows x64 use a Visual Studio developer shell with C++ tools, CMake and a bootstrapped [vcpkg](https://github.com/microsoft/vcpkg) checkout. Set `VCPKG_ROOT` to that checkout. USC supplies the dependency manifest. The Windows instructions have not been verified on hardware.

```powershell
py -3 usc/build.py
py -3 native/install.py --usc .\build\usc\bin\usc-game.exe --songs "D:\USC\songs"
```

### 2. Load the extension

Open `chrome://extensions` or `edge://extensions`, enable **Developer mode**, choose **Load unpacked** and select the **extension** directory. Pin **USC Practice Loop**. Its ID should be `mjmbiagmmmocnfhcilcmeecpibejldgb`.

The installer registers the [Chrome](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging) and [Edge](https://learn.microsoft.com/en-us/microsoft-edge/extensions/developer-guide/native-messaging) native messaging host for the current user. Pass `--browser chrome` or `--browser edge` for just one browser. It copies the helper into `~/.usc-practice` and prints the manifest locations. Rerun it to change folders or update the helper. It requires the Python interpreter used for setup to stay installed.

## How it works

- Only a toolbar activation grants access to the current tab. The extension reads the viewer's rendered measure gutter, song title, artist, level and selected difficulty. A site layout change can affect detection. Check the displayed bounds before launching. If the image layout is unrecognized, enter the measure numbers manually.
- **Play in USC** sends metadata and two integers to a local helper. The browser cannot choose executable or file paths. The helper searches the configured directory recursively for matching KSH headers. Spaces, case and Unicode width are normalized. The integer part of the displayed level is used. Multiple top difficulties can use the same KSH difficulty code. Ambiguous matches are rejected unless a unique difficulty filename resolves them.
- A missing match shows **Could not find chart in USC.** Check the folder, title, artist, level and difficulty. Compressed libraries and non-KSH formats are unsupported. The local chart must use the same measure numbering as the page. Mirror and other viewer modifiers are not sent.
- The game receives `usc-game /path/to/chart.ksh -practice-measures=3:4`. The patch records KSH boundaries during USC's own tick conversion, including tempo changes and offsets. It starts practice at the start of bar 3, loops at the start of bar 5, and restarts after success or failure. The browser reports process launch. A subsequent game loading failure is visible in `log_usc-game.txt` beside the executable.

## Verification

```sh
python3 -m unittest discover -s tests
node --test tests/measures.test.cjs
```

For the optional macOS live test, install Playwright and run the following. It opens an isolated browser and a temporary desktop game using a synthetic silent chart. It gives a temporary copy of the extension access to the example origin to simulate the toolbar action. It checks the missing-chart response, the requested bounds and two restart records in a fresh game log.

```sh
npm install --no-save --no-package-lock playwright@1.66.0
npx playwright install chromium
node tests/live.cjs build/usc/bin/usc-game
```
