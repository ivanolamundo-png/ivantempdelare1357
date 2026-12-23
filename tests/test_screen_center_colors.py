import importlib.util
import unittest
from pathlib import Path

import numpy as np

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "screen_center_colors.py"


def load_script():
    spec = importlib.util.spec_from_file_location("screen_center_colors", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class ScreenCenterCropTests(unittest.TestCase):
    def test_script_does_not_import_automator(self):
        source = SCRIPT.read_text(encoding="utf-8")
        for line in source.splitlines():
            stripped = line.strip()
            self.assertFalse(stripped.startswith("import automator"))
            self.assertFalse(stripped.startswith("from automator"))

    def test_centered_half_crop_uses_one_based_edges(self):
        script = load_script()
        startx, starty, sizex, sizey = script.center_crop_box(100, 80)
        self.assertEqual((startx, starty, sizex, sizey), (26, 21, 50, 40))

        data = np.zeros((80, 100, 3), dtype=np.uint8)
        data[:, :] = (1, 1, 1)
        data[20, 25] = (10, 20, 30)
        data[59, 74] = (40, 50, 60)
        image = script.ScreenImage(100, 80, data)
        crop = script.cropimage(image, startx, starty, sizex, sizey)
        try:
            self.assertEqual(script.imagegetwidth(crop), 50)
            self.assertEqual(script.imagegetheight(crop), 40)
            self.assertEqual(script.getpixel(crop, 1, 1), "10,20,30")
            self.assertEqual(script.getpixel(crop, 50, 40), "40,50,60")
        finally:
            script.discardimage(crop)
            script.discardimage(image)
        self.assertTrue(crop.discarded)
        self.assertTrue(image.discarded)


if __name__ == "__main__":
    unittest.main()
