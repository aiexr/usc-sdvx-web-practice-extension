# USC Practice Loop reference

## What the helper does

- The toolbar grants access to the active tab. The extension reads the rendered measure labels and the selected song, difficulty, artist and level. Site changes can affect detection. Check the bounds and use manual entry if needed.
- The browser sends metadata, two measure numbers and the focus setting to the [Chrome](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging) or [Edge](https://learn.microsoft.com/en-us/microsoft-edge/extensions/developer-guide/native-messaging) native messaging host. Only local setup chooses the executable and library paths. Registration is per user for extension ID `mjmbiagmmmocnfhcilcmeecpibejldgb`.
- The helper computes the range from the local KSH offset, tempo events, meter and row counts. It launches USC with a temporary game directory containing a copy of the selected chart, adjacent media, Default skin, fonts, audio and relevant input and speed settings. The helper uses a temporary song index and practice settings. Your original scores and library database stay separate. The game can still write its normal log beside its executable.
- For native controller buttons, the helper places a small plugin in the temporary game directory. It uses USC’s LightPlugin interface and the game's SDL2 library to press and release your mapped Start button once. USC continues to read your controller directly. The helper waits for gameplay with both setup and autoplay off before confirming launch.
- Temporary skin callbacks report the song selection, displayed range and practice state. The helper posts a small fixed set of menu keys only to its own USC window. It checks both bounds and loop flags before starting. On normal game exit, the helper removes the temporary directory. Allow free space for the local copies.

## Troubleshooting

- **Could not find chart in USC.** Check that the selected songs folder contains the extracted `.ksh` file and its audio. Check the title, artist, difficulty and integer level against the website. Matching normalizes case, spacing and Unicode width. Ambiguous matches are rejected unless a unique difficulty filename resolves them.
- **USC helper unavailable. Run the local installer.** Run `USC-Practice.exe` again from the extracted folder under the same Windows account as the browser. Check that the extension ID on the browser's extensions page is `mjmbiagmmmocnfhcilcmeecpibejldgb`.
- **Controller not responding.** Connect the device before launch. Keep USC in the foreground while playing, since background windows can miss controller input. In your regular USC window, open **Settings → Input**, verify **Controller to use**, **Button input mode** and the **Start** binding, then exit USC to save. Select **Keyboard** for devices that send keystrokes.
- **The loop starts in the wrong place.** Check the two measure numbers and try typing them manually. The web chart and local KSH must use the same bar numbering. Alternate skins, viewer modifiers and per-chart database offsets are not carried into practice.

## Updating

- **Change your USC or songs folder.** Run `USC-Practice.exe` again and select both paths.
- **Update or move the package.** Close the practice window, extract the new package or move the whole folder, then run the helper again. If the folder stayed in place, reload the extension on the browser's extensions page. If it moved, remove the old extension and repeat the **Load unpacked** step from the new location.

## Development

To publish a Windows release, push a tag matching the version in `extension/manifest.json` (for example, `v0.4.1`). The workflow attaches the tested ZIP to the GitHub release after the Windows checks pass.

For controller support from source, first build `native/PracticeStart.dll` with the MSVC command and SDL2 headers in the [Windows workflow](../.github/workflows/windows.yml). For source-based Windows setup with Python 3.9+, run `py -3 native/install.py --usc "D:\USC\usc-game.exe" --songs "D:\USC\songs"` and load the repository's extension folder. The packaged Windows download uses an executable host and is recommended for end users.

On macOS, use the separate [patched USC build](../usc/practice.patch) with direct loop arguments. The [pinned upstream revision](https://github.com/Drewol/unnamed-sdvx-clone/tree/6c3a33f9c66460f13934df034dca7ae3f9a130f9) and its [license](../usc/LICENSE.md) apply to that build.

```sh
brew install cmake freetype libvorbis sdl2 libpng jpeg-turbo libarchive libiconv
python3 usc/build.py
python3 native/install.py --usc build/usc/bin/usc-game --songs "/absolute/path/to/songs"
```

### Verification

```sh
python3 -m unittest discover -s tests
node --test tests/measures.test.cjs
```

The Windows workflow checks a hash-pinned official USC executable with software OpenGL and a silent test chart. It also installs the packaged helper for the disposable runner and uses an isolated browser with a simulated song page. The toolbar callback is triggered programmatically with temporary permission for that origin. The tests check chart lookup, the actual USC dialog state and two loop completions.

For the optional live macOS test, install Playwright and run the following with a separate patched game copy.

```sh
npm install --no-save --no-package-lock playwright@1.66.0
npx playwright install chromium
node tests/live.cjs build/usc/bin/usc-game
```
