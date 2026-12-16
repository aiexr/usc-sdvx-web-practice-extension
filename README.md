# USC Practice Loop

Pick a range on [sdvx.dev](https://sdvx.dev/song/1824) and practice it in your existing Windows copy of USC. You'll need the song and matching KSH chart on disk. The extension never downloads music, charts or artwork.

## Windows x64 setup

Use Chrome or Edge and an existing [USC v0.6.0 installation](https://github.com/Drewol/unnamed-sdvx-clone/releases/tag/v0.6.0) with the bundled Default skin. You'll need an extracted song library with `.ksh` files and their audio. The Windows package includes the browser extension and its helper. You don't need to rebuild USC, install Python or run as administrator.

### 1. Download and extract the package

1. Sign in to GitHub with access to this private repository. Open [Windows practice builds](https://github.com/aiexr/usc-sdvx-web-practice-extension/actions/workflows/windows.yml) and select the latest successful run on `main`.
2. Under **Artifacts**, click **USC-Practice-Windows-x64** to download the ZIP.
3. Choose **Extract All** and pick a permanent folder, such as `D:\USC-Practice`. Keep `USC-Practice.exe` and the `extension` folder together. The helper is unsigned.

### 2. Connect your copy of USC

Double-click **USC-Practice.exe** as the Windows user who runs your browser. The helper opens two dialogs in order.

| Dialog | What to select | Example |
| --- | --- | --- |
| Choose your installed usc-game.exe | The game executable in your USC installation | `D:\USC\usc-game.exe` |
| Choose the folder containing your KSH songs | The folder containing all your song packs | `D:\USC\songs` |

When you see **Chrome and Edge are connected**, click **OK**. The helper saves those paths in `%USERPROFILE%\.usc-practice\config.json` and registers itself with both browsers for your Windows account. You can close setup. Your browser starts the helper automatically each time you click **Play in USC**.

### 3. Load the extension

1. Enter `chrome://extensions` in Chrome or `edge://extensions` in Edge.
2. Enable **Developer mode** and click **Load unpacked**.
3. Select the extracted folder containing `manifest.json`, for example `D:\USC-Practice\extension`.
4. Find **USC Practice Loop** in the browser's Extensions menu and pin it to the toolbar. Repeat this section in each browser you use.

## Try your first loop

1. On [sdvx.dev](https://sdvx.dev/song/1824), open a song you have installed, select the matching difficulty and wait for the chart preview.
2. Click **USC Practice Loop** in the toolbar. Click the label or lane for measure **03**, then **04**. Check that **Start** is **3** and **End** is **4**.
3. Optionally check **Focus USC after launch** to bring the game forward when the loop is ready. This Windows setting starts off and is saved in this browser. If Windows keeps another app in front, press **Alt+Tab** to switch to USC.
4. Click **Play in USC** and let the helper navigate the game menus. The helper activates **Start practice** for both keyboard and controller bindings. Wait for the launch confirmation before playing.
5. Confirm that USC plays both measures and returns to measure 3 after measure 4. Keep the browser open during practice. To change loops, choose another range and click **Play in USC** again. The helper closes its previous practice window before starting the next one. A separately launched copy of USC stays open.

To reopen practice setup while playing, hold **FX-L + FX-R** and tap **Start**. The two FX buttons alone are available for notes. In setup, USC can preview the chart automatically. Select **Start practice** to resume playing and scoring your own hits.

Both endpoints are included. Click the same measure twice to repeat a single bar, or type numbers into **Start** and **End**. Drag to pan, use the viewer controls to zoom and press **Escape** to close the picker.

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

## Update, move or uninstall

- **Change your USC or songs folder.** Run `USC-Practice.exe` again and select both paths.
- **Update or move the package.** Close the practice window, extract the new package or move the whole folder, then run the helper again. If the folder stayed in place, reload the extension on the browser's extensions page. If it moved, remove the old extension and repeat the **Load unpacked** step from the new location.
- **Uninstall.** Remove the extension from each browser. In Registry Editor, delete only the `dev.sdvx.usc_practice` subkey under each of the following locations. Then remove `%USERPROFILE%\.usc-practice` and the extracted practice package folder.
  - `HKEY_CURRENT_USER\Software\Google\Chrome\NativeMessagingHosts`
  - `HKEY_CURRENT_USER\Software\Microsoft\Edge\NativeMessagingHosts`

## Development

For controller support from source, first build `native/PracticeStart.dll` with the MinGW command and SDL2 headers in the [Windows workflow](.github/workflows/windows.yml). For source-based Windows setup with Python 3.9+, run `py -3 native/install.py --usc "D:\USC\usc-game.exe" --songs "D:\USC\songs"` and load the repository's extension folder. The packaged Windows download uses an executable host and is recommended for end users.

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
