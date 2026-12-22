# Windows click-and-keypress automator

Python library and config-driven loop that captures a window or screen, compares pixels and images, and acts with the keyboard and mouse.

Pixel coordinates are **1-based**. The first pixel is `(1, 1)` at the top-left. `x` increases toward the right and `y` increases toward the bottom.

This repository was implemented and unit-tested on Ubuntu. Live Win32 window capture, screen capture, and `SendInput` were **not** run on Windows in that environment. Image search, crop, discard, config load, the delay queue, and the loop against an in-memory backend were tested here.

## What it does

Pre-start and loop, matching the project spec:

1. Read previously saved images into memory.
2. Read configuration files that describe cases and actions. Config can be reloaded while the script runs.
3. Loop:
   - Capture the window or screen into memory.
   - Compare images and pixels using script values and config values.
   - Act with mouse and keyboard from those results.
   - Actions that are not instant set a time counter and run when it expires.
4. Discard the loop image from memory.
5. Stop when `max_iterations` is reached, a `stop` action runs, config sets `"stop": true`, or you press Ctrl+C.

## Install on Windows

Use Python 3.10 or newer.

```bat
py -3 -m pip install -r requirements.txt
```

`requirements.txt` installs NumPy and Pillow. Capture and input use the Win32 API through `ctypes`; no extra input package is required.

The process enables DPI awareness so coordinates follow physical pixels.

## Run on Windows

From the repository root:

```bat
py -3 scripts\save_capture.py --title "Notepad" --out saved_images\capture.png
py -3 scripts\save_capture.py --title "Notepad" --crop 10 10 32 32 --out saved_images\ok_button.png
py -3 scripts\run_loop.py configs\example.json
```

`configs/example.json` starts with `"dry_run": true`, so clicks and keys are logged and skipped. Set `"dry_run": false` after the window title, saved needles, and coordinates match your app.

To capture a screen instead of a window:

```bat
py -3 scripts\save_capture.py --screen --out saved_images\screen.png
```

Stop a running loop with Ctrl+C.

## Image API

These names are the public functions:

| Function | Behavior |
| --- | --- |
| `getwindowimage(windowdata)` | Capture one window client area into memory |
| `getscreenimage(windowdata)` | Capture a screen. The argument is a screen identity: `None` / `"primary"`, a 1-based monitor index, or a dict with `monitor` or `left`, `top`, `width`, `height` |
| `discardimage(image)` | Release memory from captures, crops, and loads |
| `cropimage(image, startx, starty, sizex, sizey)` | Copy a 1-based region |
| `imagegetwidth(image)` / `imagegetheight(image)` | Pixel size |
| `getpixel(image, x, y)` | RGB string `"R,G,B"`. Omit both `x` and `y` to read `(1, 1)` |
| `saveimage` / `loadimage` | Write and read image files |
| `saveimageinfo` / `loadimageinfo` | Sidecar JSON next to an image (`file.png.json`) |
| `loadsavedimages(directory)` | Load every image in a folder, keyed by file stem |

`windowdata` for a window may be a title string, an `hwnd`, or a dict with `title`, `title_contains`, `hwnd`, or `foreground`.

Images stay in memory until `discardimage`. Using a discarded image raises an error.

### `imagesearch`

```text
imagesearch(bigimage, smallimage, searchdirection, transbig, transsmall,
            maxbadpixels, variationR, variationG, variationB, maxvariationedpixels,
            bigimagesearchareastartx, bigimagesearchareastarty,
            bigimagesearchareaendx, bigimagesearchareaendy, maxfindingstobreak)
```

- `bigimage` is the haystack, `smallimage` is the needle.
- Default `searchdirection` is top-left, left-to-right, then the next row down (`"topleft"`). Other values: `topright`, `bottomleft`, `bottomright`, and vertical scans such as `topdown-leftright`.
- `transbig`: one color string or a table of haystack colors that match any needle color.
- `transsmall`: one color string or a table of needle colors that match any haystack color.
- `maxbadpixels`: allowed mismatching pixels, default `0`.
- `variationR` / `variationG` / `variationB`: per-channel tolerance.
- `maxvariationedpixels`: max needle pixels that may use variation. Default is every needle pixel when any variation is set.
- Search-area start/end values are clamped to `1..width` and `1..height`. The needle must fit inside that area.
- `maxfindingstobreak`: stop after this many stored matches.
- Return value: a 1-based table of match origins, for example `{1: "15,15", 2: "35,45"}`.

A match coordinate is the needle's top-left pixel in the haystack.

### `imagesearchfindmostsimilar`

```text
imagesearchfindmostsimilar(bigimage, smallimage, searchdirection, transbig, transsmall,
                           minimalsimilaritytoinstantmatchPCT,
                           bigimagesearchareastartx, bigimagesearchareastarty,
                           bigimagesearchareaendx, bigimagesearchareaendy,
                           maxfindingstobreak)
```

Same scan as `imagesearch`, but it keeps the candidate with the fewest bad pixels and returns one match.

- Transparent colors are ignored: they count as neither similarity nor mismatch.
- Search stops early when similarity reaches `minimalsimilaritytoinstantmatchPCT`. For a 15×15 needle (225 pixels) and `10`, the first candidate with 23 matching pixels is enough (`23/225 >= 10%`).
- `maxfindingstobreak` stops after that many candidates have been considered.

## Input API

- `presskey`, `keydown`, `keyup`, `chord`, `typetext`
- `mouseclick`, `mousedown`, `mouseup`, `movemouse`
- `dragdrop`
- `randomdelay(min_ms, max_ms)`
- `movemousebezier`: cubic Bezier arch, randomized duration, and speed that changes during the move (`linear`, `easein`, `easeout`, `easeinout`)

Mouse functions take `coordspace="screen"` or `"window"`. Window coordinates are 1-based client pixels from the last `getwindowimage` capture.

Randomized timing is for human-like motion on your own machine. The library does not hide the process, inject into other processes, or bypass detection.

## Configuration format

Config is JSON. Pass one file or a directory of `.json` files. Directory files are loaded in sorted name order; `cases` and `steps` are concatenated.

```json
{
  "saved_images_dir": "saved_images",
  "reload_while_running": true,
  "dry_run": false,
  "coordspace": "window",
  "capture": { "mode": "window", "target": { "title_contains": "Notepad" } },
  "loop": { "interval_ms": [150, 350], "max_iterations": 0 },
  "cases": [
    {
      "name": "button",
      "when": { "type": "imagesearch", "needle": "saved:ok_button", "maxbadpixels": 4 },
      "then": [
        { "action": "click", "at": "match" },
        { "action": "schedule", "after_ms": 800, "then": [{ "action": "key", "key": "enter" }] }
      ]
    }
  ],
  "steps": [
    {
      "compare": { "type": "pixel", "x": 1, "y": 1, "color": "255,255,255", "variationR": 10 },
      "act": [{ "action": "log", "message": "origin pixel matched" }]
    }
  ]
}
```

Compare types: `always`, `pixel`, `imagesearch`, `imagesearchfindmostsimilar`, `all`, `any`.

Needle and haystack values: `"frame"` for the current capture, `"saved:name"` for a preloaded image, a file path, or a crop object.

Actions: `click`, `move`, `drag`, `key`, `keydown`, `keyup`, `chord`, `type`, `randomdelay`, `schedule`, `save`, `capture_save`, `log`, `stop`.

`schedule` starts a time counter. When it expires, the nested actions run, including on a later loop iteration.

See `configs/example.json` and `scripts/run_loop.py`.

## Tests on Ubuntu or Windows

```bat
py -3 -m pip install -r requirements.txt
py -3 -m unittest discover -s tests -t . -v
```

The tests build synthetic images in memory. They cover 1-based pixels, crop, discard, save/load, `imagesearch`, `imagesearchfindmostsimilar`, config load, the delay queue, Bezier endpoints, and one loop iteration on the memory backend.

They do not open a real Windows desktop.

## Layout

- `automator/` library, with Win32 calls isolated in `automator/backend/windows.py`
- `automator/backend/memory.py` in-memory backend used off Windows and in tests
- `configs/example.json` sample cases, steps, and a delayed action
- `scripts/run_loop.py` sample loop
- `scripts/save_capture.py` capture helper for building `saved_images/`
- `tests/` unit tests

## Gaps versus a full desktop run

- Win32 capture and input were not executed on the Ubuntu VM used to build this.
- `PrintWindow` can return a blank or partial image for some GPU-composited windows; the backend falls back to `BitBlt` of the window DC.
- Search walks candidate positions in Python/NumPy. Limit the search area for large captures.
- There is no OCR, window injection, or anti-detection layer.
