import cv2
import numpy as np

img = cv2.imread("tray.png").astype(np.float32)
H, W, _ = img.shape
B, G, R = img[:,:,0], img[:,:,1], img[:,:,2]

# Inspect those white dots around y=500+460=960, x=500+360=860 in tray.png!
sub = img[500+445:500+475, 500+320:500+400]
sd1 = sub[:,:,1] - sub[:,:,0]
sd2 = sub[:,:,2] - sub[:,:,1]
salpha = (sd1 + sd2) / 98.0
serr = np.abs(50*sd1 - 48*sd2) / np.hypot(50, 48)
sB_a = sub[:,:,0] / np.maximum(salpha, 0.1)
print("At white dots (y=960,x=860):")
print("max serr:", serr.max(), "min salpha:", salpha.min(), "max sB_a:", sB_a.max(), "min sB_a:", sB_a.min())
# Print a few pixels where our previous rule triggered:
trig = (serr >= 2.2) | (salpha <= 0.60) | (salpha >= 1.03) | (sB_a <= 48) | (sB_a >= 125)
print("Triggered count:", trig.sum())
if trig.sum() > 0:
    pts = sub[trig]
    for p in pts[:10]:
        d1, d2 = p[1]-p[0], p[2]-p[1]
        al = (d1+d2)/98.0
        print("BGR:", p, "d1,d2:", d1, d2, "alpha:", round(al,3), "B/al:", round(p[0]/al, 1), "err:", round(abs(50*d1-48*d2)/69.31, 2))
