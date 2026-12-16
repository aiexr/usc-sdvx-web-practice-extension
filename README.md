# USC Practice Loop

Pick a range on [sdvx.dev](https://sdvx.dev/song/1824) and practice it in your existing Windows copy of USC. You'll need the song and matching KSH chart on disk. The extension never downloads music, charts or artwork.

## Windows x64 setup

1. Download **USC-Practice-Windows-x64** from the [latest successful Windows practice run](https://github.com/aiexr/usc-sdvx-web-practice-extension/actions/workflows/windows.yml). Extract the entire ZIP to a permanent folder. The helper includes its Python runtime.
2. Run **USC-Practice.exe**. Pick your existing **usc-game.exe** and then the root of your KSH songs library. Use the same Windows user as your browser. The helper is unsigned. No administrator access is needed.
3. Open `chrome://extensions` or `edge://extensions`, enable **Developer mode**, click **Load unpacked**, and select the extracted **extension** folder. Pin **USC Practice Loop**.
4. Keep the extracted folder in place. Run the helper again to change the USC or library location. Reload the extension after replacing its files.

The Windows target is [USC v0.6.0](https://github.com/Drewol/unnamed-sdvx-clone/releases/tag/v0.6.0) with its bundled Default skin available. The game itself is not included. No rebuild is required.

## Practice

1. Open a song, choose a difficulty and wait for the chart preview.
2. Click **USC Practice Loop** in the toolbar. Click the first and last measures on their labels or lanes. Drag to pan and use the viewer controls to zoom.
3. Check **Start** and **End**, then click **Play in USC**. Both measures are included. Click the same measure twice for a single bar. The fields also accept typed numbers.
4. Let the helper navigate the game window. With keyboard bindings, including controllers that emulate a keyboard, the loop starts automatically. If USC uses native controller input for buttons, press **Start** on the controller when prompted.
5. Keep the browser open during practice. Close the practice game window before opening a different loop. Escape closes the browser picker.

## What the helper does

- The toolbar grants access to the active tab. The extension reads the rendered measure labels and the selected song, difficulty, artist and level. Site changes can affect detection. Check the bounds and use manual entry if needed.
- The browser sends metadata and two measure numbers to the [Chrome](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging) or [Edge](https://learn.microsoft.com/en-us/microsoft-edge/extensions/developer-guide/native-messaging) native messaging host. Only local setup chooses the executable and library paths. Registration is per user for extension ID `mjmbiagmmmocnfhcilcmeecpibejldgb`.
- The helper computes the range from the local KSH offset, tempo events, meter and row counts. It launches USC with a temporary game directory containing a copy of the selected chart, adjacent media, Default skin, fonts, audio and relevant input and speed settings. The helper uses a temporary song index and practice settings. Your original scores and library database stay separate. The game can still write its normal log beside its executable.
- Temporary skin callbacks report the song selection, displayed range and practice state. The helper posts a small fixed set of menu keys only to its own USC window. It checks both bounds and loop flags before starting. On normal game exit, the helper removes the temporary directory. Allow free space for the local copies.
- **Could not find chart in USC.** Check the configured folder, title, artist, difficulty and integer level. Matching normalizes case, spacing and Unicode width. Ambiguous matches are rejected unless a unique difficulty filename resolves them. Only loose KSH libraries are supported. Use songs with media alongside the chart and matching web and local bar numbers. Alternate skins, viewer modifiers and per-chart database offsets are not carried into practice.
- **Helper unavailable.** Run the extracted helper again and verify the extension ID above. To uninstall, remove the extension, remove the `dev.sdvx.usc_practice` registration under each browser's `NativeMessagingHosts` in the current user's registry, then remove `%USERPROFILE%\.usc-practice` and the extracted helper folder.

## Development

For source-based Windows setup with Python 3.9+, run `py -3 native/install.py --usc "D:\USC\usc-game.exe" --songs "D:\USC\songs"` and load the repository's extension folder. The packaged Windows download uses an executable host and is recommended for end users.

On macOS, use the separate [patched USC build](usc/practice.patch) with direct loop arguments. The [pinned upstream revision](https://github.com/Drewol/unnamed-sdvx-clone/tree/6c3a33f9c66460f13934df034dca7ae3f9a130f9) and its [license](usc/LICENSE.md) apply to that build.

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
