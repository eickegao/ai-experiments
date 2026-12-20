import cv2
import numpy as np

img = cv2.imread("tray.png")
# Let's analyze color distribution of wooden tray vs paper/photo pieces
# Notice wooden tray has BGR around [75, 125, 175] -> R > G > B significantly!
# Wait: what if photo or doodle has brown/orange colors? Let's check wooden background uniformity or texture!
b, g, r = cv2.split(img)
# Check background patch at top-left 200x200 (let's verify if empty)
for name, patch in [("tl", img[:100, :100]), ("tr", img[:100, -100:]), ("bl", img[-100:, :100]), ("br", img[-100:, -100:])]:
    print(name, "mean:", patch.mean(axis=(0,1)), "std:", patch.std(axis=(0,1)))

# Let's inspect HSV and LAB or check how sharp piece edges/shadows are
hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
for name, patch in [("tl", hsv[:100, :100]), ("br", hsv[-100:, -100:])]:
    print(name, "hsv mean:", patch.mean(axis=(0,1)), "std:", patch.std(axis=(0,1)))
