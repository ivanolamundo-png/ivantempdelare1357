# Windows click-and-keypress automator

Python library for capturing a window or screen, comparing pixels and images, and sending keyboard and mouse input. You write the script and the loop. Configuration files hold only minor settings.

The file to copy is **`automator.py`** at the repository root. Put that one file on your computer and import it. You do not need the rest of the package layout.

Pixel coordinates are **1-based**. The first pixel is `(1, 1)` at the top-left. `x` increases toward the right and `y` increases toward the bottom.

This repository was unit-tested on Ubuntu. Live Win32 window capture, screen capture, and `SendInput` were **not** run on Windows in that environment.

## Install on Windows

Use Python 3.10 or newer. From the repository root:

```bat
py -3 -m pip install -r requirements.txt
```

`requirements.txt` installs NumPy and Pillow. Capture and input use the Win32 API through `ctypes`. The process enables DPI awareness so coordinates follow physical pixels.

Copy `automator.py` into the folder with your script, or keep that folder on `PYTHONPATH`, so this import works:

```python
from automator import (
    getwindowimage,
    getscreenimage,
    discardimage,
    cropimage,
    imagegetwidth,
    imagegetheight,
    getpixel,
    imagesearch,
    imagesearchfindmostsimilar,
    loadimage,
    saveimage,
    loadsavedimages,
    loadsettings,
    presskey,
    mouseclick,
    dragdrop,
    randomdelay,
    movemousebezier,
)
```

## Run on Windows

Save a needle, then run the short example. Edit `scripts/example.py` or write your own script for the real loop and cases.

```bat
py -3 scripts\save_capture.py --title "Notepad" --crop 10 10 32 32 --out saved_images\ok_button.png
py -3 scripts\example.py
py -3 screen_center_colors.py
```

`screen_center_colors.py` is the one file to copy for the screen crop program. It contains every function from `automator.py` plus the runnable body, and it does not import `automator.py` or any other local file. The file is ordered as BEGINNING, MAIN LOOP, then FUNCTIONS, and `SCRIPT_VERSION` is near the top. Running it does the BEGINNING screen action: capture the screen, crop the centered half (25% removed from each side), show a Windows message box with the RGB of the crop's first pixel `(1, 1)` and last pixel `(width, height)`, then discard the images. If capture or another step fails, the error is shown in a message box. The box is opened as a topmost foreground window. The main loop is a skeleton until config files exist.

`configs/example.json` starts with `"dry_run": true`, so the example searches and skips the click. Set `"dry_run": false` after the window title and needle match your app.

Capture a screen instead of a window:

```bat
py -3 scripts\save_capture.py --screen --out saved_images\screen.png
```

## Import path

```python
from automator import (
    cropimage,
    discardimage,
    dragdrop,
    getpixel,
    getscreenimage,
    getwindowimage,
    imagegetheight,
    imagegetwidth,
    imagesearch,
    imagesearchfindmostsimilar,
    keydown,
    keyup,
    loadimage,
    loadsavedimages,
    loadsettings,
    mouseclick,
    mousedown,
    movemouse,
    movemousebezier,
    mouseup,
    presskey,
    randomdelay,
    saveimage,
    DelayQueue,
)
```

A minimal script:

```python
from automator import discardimage, getwindowimage, imagesearch, loadimage, mouseclick

frame = getwindowimage("Notepad")
needle = loadimage("saved_images/ok_button.png")
try:
    matches = imagesearch(frame, needle, maxfindingstobreak=1)
    if matches:
        x, y = matches[1].split(",")
        mouseclick("left", int(x), int(y), coordspace="window")
finally:
    discardimage(frame)
    discardimage(needle)
```

## Image functions

### `getwindowimage(windowdata=None)`

Capture one window client area into memory. `windowdata` may be:

- `None`: the foreground window
- a title string
- an `hwnd` integer
- a dict with `title`, `title_contains`, `hwnd`, or `foreground`

Returns an image. Window mouse coordinates later use this capture's client origin.

### `getscreenimage(windowdata=None)`

Capture a screen into memory. The argument is a screen identity:

- `None` or `"primary"`: primary monitor
- integer `1`, `2`, ...: 1-based monitor index
- dict with `monitor`, or with `left`, `top`, `width`, `height`
- dict with `"virtual": true`: the virtual desktop

### `discardimage(image)`

Release memory from `getwindowimage`, `getscreenimage`, `cropimage`, and loads. Using a discarded image raises an error.

### `cropimage(image, startx, starty, sizex, sizey)`

Copy a region. `startx` and `starty` are 1-based. `sizex` and `sizey` are pixel counts. The copy is clamped to the source image.

### `imagegetwidth(image)` / `imagegetheight(image)`

Return the image width or height in pixels.

### `getpixel(image, x=None, y=None)`

Return the pixel as `"R,G,B"`. Omit both `x` and `y` to read `(1, 1)`.

### `saveimage(image, filepath)`

Write the image to disk. Returns the path.

### `loadimage(filepath)`

Load an image file into memory. If `filepath.json` exists, it is attached as related info.

### `saveimageinfo(filepath, info)` / `loadimageinfo(filepath)`

Write or read related info next to an image as `<image>.json`.

### `loadsavedimages(directory)`

Load every image in a folder into memory, keyed by file stem.

## `imagesearch`

```python
imagesearch(
    bigimage,
    smallimage,
    searchdirection=None,
    transbig=None,
    transsmall=None,
    maxbadpixels=0,
    variationR=0,
    variationG=0,
    variationB=0,
    maxvariationedpixels=None,
    bigimagesearchareastartx=None,
    bigimagesearchareastarty=None,
    bigimagesearchareaendx=None,
    bigimagesearchareaendy=None,
    maxfindingstobreak=None,
)
```

- `bigimage`: haystack
- `smallimage`: needle
- `searchdirection`: start corner and scan direction. Default `None` / `"topleft"` means top-left, left-to-right, then the next row down. Other values: `"topright"`, `"bottomleft"`, `"bottomright"`, `"topdown-leftright"`, `"topdown-rightleft"`, `"bottomup-leftright"`, `"bottomup-rightleft"`
- `transbig`: one color string or a table of haystack colors that match any needle color
- `transsmall`: one color string or a table of needle colors that match any haystack color
- `maxbadpixels`: allowed mismatching pixels, default `0`
- `variationR` / `variationG` / `variationB`: per-channel tolerance
- `maxvariationedpixels`: max needle pixels that may use variation. Default is every needle pixel when any variation is set
- search-area start/end `X`/`Y`: clamped to `1..width` and `1..height`. The needle must fit inside that area
- `maxfindingstobreak`: stop after this many stored matches

Returns a 1-based table of match origins, for example `{1: "15,15", 2: "35,45"}`. A match coordinate is the needle's top-left pixel in the haystack.

## `imagesearchfindmostsimilar`

```python
imagesearchfindmostsimilar(
    bigimage,
    smallimage,
    searchdirection=None,
    transbig=None,
    transsmall=None,
    minimalsimilaritytoinstantmatchPCT=None,
    bigimagesearchareastartx=None,
    bigimagesearchareastarty=None,
    bigimagesearchareaendx=None,
    bigimagesearchareaendy=None,
    maxfindingstobreak=None,
)
```

Same scan as `imagesearch`, but it keeps the candidate with the fewest bad pixels and returns one match, for example `{1: "15,15"}`.

- Transparent colors are ignored: they count as neither similarity nor mismatch
- Search stops early when similarity reaches `minimalsimilaritytoinstantmatchPCT`. For a 15×15 needle (225 pixels) and `10`, the first candidate with 23 matching pixels is enough
- `maxfindingstobreak` stops after that many candidates have been considered

## Keyboard and mouse

Mouse functions take `coordspace="screen"` or `"window"`. Window coordinates are 1-based client pixels from the last `getwindowimage` capture. Screen coordinates are 1-based pixels on the captured screen mapping used by the backend.

### `presskey(key, hold_ms=None)`

Press and release a key. `key` is a name such as `"enter"`, `"a"`, or `"f5"`. If `hold_ms` is omitted, the hold time is a short random delay.

### `keydown(key)` / `keyup(key)`

Hold or release a key.

### `chord(keys, hold_ms=None)`

Press several keys together, then release them in reverse order. `keys` is a sequence such as `["ctrl", "c"]`.

### `typetext(text, delay_min_ms=20, delay_max_ms=70)`

Type a string, with a random delay between characters.

### `movemouse(x, y, coordspace="screen")`

Move the cursor immediately to `(x, y)`.

### `movemousebezier(x, y, coordspace="screen", duration_ms=None, speed=None, arch=None, steps=None, jitter=0.6)`

Move along a cubic Bezier arch. Duration, arch, and step count are randomized when omitted. `speed` may be `"linear"`, `"easein"`, `"easeout"`, or `"easeinout"`. When `speed` is omitted, one of those is chosen at random. Per-step delays follow that curve so speed changes during the move. Returns the sampled path.

### `mouseclick(button="left", x=None, y=None, coordspace="screen", hold_ms=None)`

Click a mouse button. If `x` and `y` are given, the cursor moves there first. `button` is `"left"`, `"right"`, or `"middle"`.

### `mousedown(button="left")` / `mouseup(button="left")`

Press or release a mouse button at the current cursor position.

### `dragdrop(startx, starty, endx, endy, button="left", coordspace="screen", duration_ms=None)`

Move to the start point, hold the button, drag along a Bezier path to the end point, then release.

### `randomdelay(min_ms, max_ms=None)`

Sleep a random duration in milliseconds and return the chosen delay. If `max_ms` is omitted, sleep exactly `min_ms`.

Randomized timing is for motion on your own machine. The library does not hide the process, inject into other processes, or bypass detection.

## Delayed actions

`DelayQueue` is a helper for actions that are not instant. Your script sets the counter and later asks which payloads are due:

```python
from automator import DelayQueue, presskey

delays = DelayQueue()
delays.schedule(800, "enter")
# later, inside your loop:
for key in delays.pop_due():
    presskey(key)
```

- `DelayQueue(clock=None)`
- `schedule(delay_ms, payload)`
- `pop_due(now_ms=None)` returns payloads whose counters have expired
- `pending()` returns how many payloads are still waiting

## Settings files

`loadsettings(path)` reads one JSON file, or merges every `.json` file in a directory. Later files override earlier keys.

Allowed keys: `saved_images_dir`, `dry_run`, `coordspace`, `window_title`, `delay_min_ms`, `delay_max_ms`, `loop_interval_ms`, `maxbadpixels`, `variationR`, `variationG`, `variationB`, `maxvariationedpixels`, `minimalsimilaritytoinstantmatchPCT`.

Settings files cannot contain `cases`, `steps`, `loop`, or other compare/act definitions. Your script reads the values and decides what to do.

See `configs/example.json` and `scripts/example.py`.

## Tests on Ubuntu or Windows

```bat
py -3 -m pip install -r requirements.txt
py -3 -m unittest discover -s tests -t . -v
```

The tests build synthetic images in memory. They cover 1-based pixels, crop, discard, save/load, `imagesearch`, `imagesearchfindmostsimilar`, settings load, the delay queue, Bezier endpoints, and a capture/search/click path on the memory backend.

They do not open a real Windows desktop.

## What cannot run off Windows

These calls need a real Windows desktop unless a test injects the memory backend:

- `getwindowimage`
- `getscreenimage`
- `presskey`, `keydown`, `keyup`, `chord`, `typetext`
- `movemouse`, `movemousebezier`, `mouseclick`, `mousedown`, `mouseup`, `dragdrop`
- `randomdelay` uses the active backend clock; on the memory backend it records the delay and returns immediately

Image create/load/save, crop, pixels, search, settings, and `DelayQueue` run on Ubuntu.

## Layout

- `automator.py` — the library file to copy and import. It contains every automator function and the supporting code those functions need.
- `screen_center_colors.py` — one copyable file with every automator function plus the screen crop program. Running it does not import `automator.py`.
- `configs/example.json` minor settings only
- `scripts/example.py` short import example
- `scripts/save_capture.py` capture helper for building `saved_images/`
- `tests/` unit tests

## Gaps versus a full desktop run

- Win32 capture and input were not executed on the Ubuntu VM used to build this.
- `PrintWindow` can return a blank or partial image for some GPU-composited windows; the backend falls back to `BitBlt` of the window DC.
- Search walks candidate positions in Python/NumPy. Limit the search area for large captures.
- There is no OCR, window injection, or anti-detection layer.
