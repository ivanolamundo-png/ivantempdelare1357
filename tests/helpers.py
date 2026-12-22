from __future__ import annotations

import numpy as np

from automator.image import image_from_rgb


def solid(width: int, height: int, color: tuple[int, int, int]):
    data = np.zeros((height, width, 3), dtype=np.uint8)
    data[:, :] = color
    return image_from_rgb(width, height, data)


def paint(image, x: int, y: int, color: tuple[int, int, int]) -> None:
    image.data[y - 1, x - 1] = color


def blit(haystack, needle, x: int, y: int) -> None:
    haystack.data[y - 1 : y - 1 + needle.height, x - 1 : x - 1 + needle.width] = needle.data
