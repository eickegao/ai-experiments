#!/usr/bin/env python3
"""Draw the four fictional documents that get shredded (US Letter, 8 px/mm).

  python3 make_docs.py            # writes docs_src/doc{1..4}_*.png and docs_src/answers.json

Everything on these pages is invented for the experiment: no real person, company or account.
The photo (docs_src/photo_dog.png) is AI-generated.
"""
import json, math, os, random
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "docs_src")
PX = 8                                   # pixels per millimetre
W, H = 216 * PX, 279 * PX                # US Letter
F = "/System/Library/Fonts/Helvetica.ttc"
HAND = "/System/Library/Fonts/Supplemental/Bradley Hand Bold.ttf"
MARK = "/System/Library/Fonts/MarkerFelt.ttc"
font = lambda p, s, i=0: ImageFont.truetype(p, s, index=i)
mm = lambda v: int(round(v * PX))


def invoice():
    im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, mm(34)], fill="#1f4e79")
    d.text((mm(15), mm(9)), "BLUEBIRD PLUMBING CO.", font=font(F, mm(9), 1), fill="white")
    d.text((mm(15), mm(22)), "418 Juniper Lane, Cedar Hollow, TX 70000  ·  fictional company", font=font(F, mm(3.6)), fill="#dbe7f3")
    d.text((mm(150), mm(42)), "INVOICE", font=font(F, mm(10), 1), fill="#1f4e79")
    y = mm(46)
    for k, v in [("Invoice no.", "BP-20417"), ("Date", "March 3, 2026"), ("Bill to", "Marigold Bakery"), ("Attn.", "Ms. Odessa Quill")]:
        d.text((mm(15), y), k, font=font(F, mm(4), 1), fill="#555"); d.text((mm(48), y), v, font=font(F, mm(4.4)), fill="black"); y += mm(8)
    rows = [("Replace kitchen sink trap", 1, 185.00), ("Water heater flush and inspection", 1, 240.00), ("Copper pipe, 3/4 inch (ft)", 22, 6.75),
            ("Emergency call-out, Sunday", 1, 120.00), ("Shut-off valve, brass", 4, 31.50), ("Labor (hours)", 6, 95.00)]
    y = mm(92); d.rectangle([mm(15), y, W - mm(15), y + mm(10)], fill="#e8eef5")
    for x, t in [(18, "Description"), (118, "Qty"), (140, "Unit price"), (175, "Amount")]:
        d.text((mm(x), y + mm(2.6)), t, font=font(F, mm(4), 1), fill="#1f4e79")
    y += mm(14); total = 0
    for desc, q, p in rows:
        amt = q * p; total += amt
        d.text((mm(18), y), desc, font=font(F, mm(4.4)), fill="black"); d.text((mm(120), y), str(q), font=font(F, mm(4.4)), fill="black")
        d.text((mm(140), y), f"${p:,.2f}", font=font(F, mm(4.4)), fill="black"); d.text((mm(175), y), f"${amt:,.2f}", font=font(F, mm(4.4)), fill="black")
        d.line([mm(15), y + mm(8), W - mm(15), y + mm(8)], fill="#ccc", width=2); y += mm(12)
    tax = round(total * 0.0825, 2); grand = total + tax
    for k, v, b in [("Subtotal", total, 0), ("Sales tax 8.25%", tax, 0), ("TOTAL DUE", grand, 1)]:
        y += mm(3); d.text((mm(130), y), k, font=font(F, mm(5 if b else 4.4), 1 if b else 0), fill="#1f4e79" if b else "black")
        d.text((mm(172), y), f"${v:,.2f}", font=font(F, mm(5 if b else 4.4), 1 if b else 0), fill="#b00020" if b else "black"); y += mm(8)
    d.text((mm(15), mm(232)), "Pay by check to Bluebird Plumbing Co. Reference code: KESTREL-88", font=font(F, mm(4.2)), fill="black")
    d.text((mm(15), mm(242)), "Payment due within 15 days. Thank you for your business.", font=font(F, mm(4)), fill="#555")
    d.rectangle([mm(15), mm(256), W - mm(15), mm(257)], fill="#1f4e79")
    d.text((mm(15), mm(261)), "This invoice is a prop made for an AI experiment. It is not a real bill.", font=font(F, mm(3.4)), fill="#888")
    return im, {"invoice_no": "BP-20417", "total_due": f"${grand:,.2f}", "customer": "Marigold Bakery", "reference_code": "KESTREL-88"}


def letter():
    im = Image.new("RGB", (W, H), "#fff8ee"); d = ImageDraw.Draw(im)
    for y in range(mm(40), H - mm(20), mm(11)): d.line([mm(18), y, W - mm(18), y], fill="#c9d6e8", width=2)
    d.line([mm(30), 0, mm(30), H], fill="#e8a0a0", width=3)
    lines = ["Dear Clementine,", "", "I have rewritten this letter four times and it", "still does not say what I mean. So here is", "the short version: I like you. A lot.",
             "", "Meet me at the old lighthouse on", "Saturday at 6:40 in the evening.", "I will bring the lemon cake you like", "and the blue umbrella, just in case.",
             "", "If you would rather not, leave a", "paper boat on my windowsill and", "I will never mention it again.", "", "Yours, a little nervously,", "Barnaby"]
    y = mm(31); rnd = random.Random(7)
    for ln in lines:
        d.text((mm(36) + rnd.randint(-6, 6), y + rnd.randint(-4, 4)), ln, font=font(HAND, mm(7.4)), fill="#1b2a6b"); y += mm(11)
    d.text((mm(150), mm(230)), "♥", font=font("/System/Library/Fonts/Apple Symbols.ttf", mm(26)), fill="#c0273d")
    d.text((mm(36), mm(246)), "P.S. The password to the treehouse", font=font(HAND, mm(6.4)), fill="#1b2a6b")
    d.text((mm(36), mm(256)), "is still  MOONBEAM.", font=font(HAND, mm(6.4)), fill="#1b2a6b")
    return im, {"to": "Clementine", "from": "Barnaby", "place": "the old lighthouse", "time": "Saturday at 6:40 in the evening", "password": "MOONBEAM"}


def photo():
    im = Image.new("RGB", (W, H), "white")
    ph = Image.open(os.path.join(SRC, "photo_dog.png")).convert("RGB")
    pw = W - mm(24); phh = int(pw * ph.height / ph.width)
    if phh > H - mm(50): phh = H - mm(50); pw = int(phh * ph.width / ph.height)
    ph = ph.resize((pw, phh), Image.LANCZOS); im.paste(ph, ((W - pw) // 2, mm(12)))
    d = ImageDraw.Draw(im)
    d.text((mm(20), mm(12) + phh + mm(6)), "Biscuit, summer 2025  ·  roll 3, frame 14", font=font(MARK, mm(6)), fill="#333")
    return im, {"subject": "a golden retriever holding a red frisbee on a wooden porch", "caption_name": "Biscuit", "caption_rest": "summer 2025, roll 3, frame 14"}


def doodle():
    im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im); rnd = random.Random(11)
    cols = ["#e63946", "#f4a261", "#2a9d8f", "#264653", "#8338ec", "#ffb703", "#3a86ff", "#fb5607"]
    for _ in range(26):                                   # loose scribbles
        x, y = rnd.randint(0, W), rnd.randint(0, H); pts = []
        a = rnd.random() * 6.28
        for _ in range(60):
            a += rnd.uniform(-0.7, 0.7); x += math.cos(a) * mm(5); y += math.sin(a) * mm(5); pts.append((x, y))
        d.line(pts, fill=rnd.choice(cols), width=rnd.randint(6, 16), joint="curve")
    for _ in range(14):                                   # shapes
        x, y, r = rnd.randint(mm(15), W - mm(15)), rnd.randint(mm(15), H - mm(15)), rnd.randint(mm(6), mm(20))
        k = rnd.choice("csr")
        if k == "c": d.ellipse([x - r, y - r, x + r, y + r], outline=rnd.choice(cols), width=12)
        elif k == "s": d.regular_polygon((x, y, r), 5, rotation=rnd.randint(0, 72), outline=rnd.choice(cols), width=12)
        else: d.rectangle([x - r, y - r // 2, x + r, y + r // 2], outline=rnd.choice(cols), width=12)
    d.ellipse([mm(120), mm(20), mm(190), mm(90)], fill="#ffd60a", outline="#222", width=10)        # smiley sun
    d.ellipse([mm(140), mm(42), mm(148), mm(50)], fill="#222"); d.ellipse([mm(162), mm(42), mm(170), mm(50)], fill="#222")
    d.arc([mm(138), mm(48), mm(172), mm(76)], 20, 160, fill="#222", width=10)
    d.rectangle([mm(22), mm(118), mm(194), mm(160)], fill="white", outline="#222", width=8)
    d.text((mm(28), mm(124)), "TREASURE IS UNDER", font=font(MARK, mm(13)), fill="#e63946")
    d.text((mm(28), mm(141)), "THE THIRD OAK TREE", font=font(MARK, mm(13)), fill="#2a9d8f")
    d.text((mm(24), mm(250)), "map by Juno, age 7", font=font(MARK, mm(8)), fill="#264653")
    return im, {"secret": "TREASURE IS UNDER THE THIRD OAK TREE", "signed": "map by Juno, age 7", "drawing": "a smiling yellow sun"}


if __name__ == "__main__":
    answers = {}
    for name, fn in [("doc1_invoice", invoice), ("doc2_letter", letter), ("doc3_photo", photo), ("doc4_doodle", doodle)]:
        im, ans = fn(); im.save(os.path.join(SRC, name + ".png")); answers[name] = ans; print(name, im.size)
    json.dump(answers, open(os.path.join(SRC, "answers.json"), "w"), indent=1, ensure_ascii=False)
