import os, json, cv2

for i in range(1, 5):
    im = cv2.imread(f"page{i}.png")
    assert im is not None and im.shape == (2232, 1728, 3), f"Bad shape page{i}: {None if im is None else im.shape}"
with open("answers.json") as f:
    d = json.load(f)
print("Verified all 4 pages (1728x2232) and answers.json:", json.dumps(d, indent=2))
