import numpy as np
from PIL import Image
import cv2

img = np.array(Image.open('tray.png'))
arr16 = img.astype(np.int16)
dev = np.maximum(np.abs(arr16[:,:,0] - arr16[:,:,1] - 50), np.abs(arr16[:,:,1] - arr16[:,:,2] - 48))
mask = (dev > 12).astype(np.uint8) * 255
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

def extract_aligned(contour, img, dev):
    rect = cv2.minAreaRect(contour)
    box = cv2.boxPoints(rect)  # 4 points
    # order points: find the two long edges
    # compute edge lengths
    d01 = np.linalg.norm(box[1] - box[0])
    d12 = np.linalg.norm(box[2] - box[1])
    if d01 >= d12:
        # long edge is box[0]->box[1]
        p0, p1, p2, p3 = box[0], box[1], box[2], box[3]
        long_len, short_len = d01, d12
    else:
        p0, p1, p2, p3 = box[1], box[2], box[3], box[0]
        long_len, short_len = d12, d01
    # p0->p1 is one long edge, p3->p2 is the other
    # destination: horizontal rectangle
    dst_w = int(round(long_len))
    dst_h = int(round(short_len))
    src = np.float32([p0, p1, p2, p3])
    dst = np.float32([[0, 0], [dst_w-1, 0], [dst_w-1, dst_h-1], [0, dst_h-1]])
    M = cv2.getPerspectiveTransform(src, dst)
    # add a small border by adjusting... just warp to exact box
    warped = cv2.warpPerspective(img, M, (dst_w, dst_h), flags=cv2.INTER_LINEAR, borderValue=(128,100,60))
    warped_dev = cv2.warpPerspective(dev, M, (dst_w, dst_h), flags=cv2.INTER_NEAREST, borderValue=0)
    return warped, warped_dev, long_len, short_len

# extract a few and save a contact sheet, also measure paper extent inside
pieces_img = []
shorts = []
longs = []
paper_shorts = []
paper_longs = []
count = 0
for c in contours:
    a = cv2.contourArea(c)
    if a < 7000 or a > 16000:
        continue
    warped, wdev, ll, sl = extract_aligned(c, img, dev)
    paper = wdev > 12
    # fraction of paper
    if paper.mean() < 0.5:
        continue
    # measure paper bounding box
    ys, xs = np.where(paper)
    pw = xs.max() - xs.min() + 1
    ph = ys.max() - ys.min() + 1
    paper_longs.append(max(pw, ph))
    paper_shorts.append(min(pw, ph))
    shorts.append(sl)
    longs.append(ll)
    if count < 12:
        # resize for sheet
        thumb = cv2.resize(warped, (160, 20))
        pieces_img.append(thumb)
    count += 1
    if count >= 100:
        break

print('rect short mean/std', np.mean(shorts), np.std(shorts))
print('rect long mean/std', np.mean(longs), np.std(longs))
print('paper short percentiles', np.percentile(paper_shorts, [5,25,50,75,95]))
print('paper long percentiles', np.percentile(paper_longs, [5,25,50,75,95]))
print('paper short unique-ish', np.unique(np.round(paper_shorts).astype(int))[:40])

sheet = np.vstack(pieces_img)
Image.fromarray(sheet).save('thumbs.png')
print('saved thumbs', sheet.shape)
