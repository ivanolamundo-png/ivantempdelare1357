import importlib.util
import unittest
from pathlib import Path

from automator import cropimage, discardimage, getpixel, imagegetheight, imagegetwidth
from tests.helpers import paint, solid

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "screen_center_colors.py"


def load_script():
    spec = importlib.util.spec_from_file_location("screen_center_colors", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class ScreenCenterCropTests(unittest.TestCase):
    def test_centered_half_crop_uses_one_based_edges(self):
        script = load_script()
        startx, starty, sizex, sizey = script.center_crop_box(100, 80)
        self.assertEqual((startx, starty, sizex, sizey), (26, 21, 50, 40))

        image = solid(100, 80, (1, 1, 1))
        paint(image, 26, 21, (10, 20, 30))
        paint(image, 75, 60, (40, 50, 60))
        crop = cropimage(image, startx, starty, sizex, sizey)
        try:
            self.assertEqual(imagegetwidth(crop), 50)
            self.assertEqual(imagegetheight(crop), 40)
            self.assertEqual(getpixel(crop, 1, 1), "10,20,30")
            self.assertEqual(getpixel(crop, 50, 40), "40,50,60")
        finally:
            discardimage(crop)
            discardimage(image)


if __name__ == "__main__":
    unittest.main()
