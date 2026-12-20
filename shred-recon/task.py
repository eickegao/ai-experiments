"""The task text every model gets (identical), the questions, and how answers are graded."""
import re

PAGE_W, PAGE_H = 1728, 2232

QUESTIONS = {
    "invoice_number": "The invoice number.",
    "invoice_total_due": "The total amount due on the invoice.",
    "invoice_customer": "The business the invoice is billed to.",
    "invoice_reference_code": "The payment reference code on the invoice.",
    "letter_recipient": "Who the handwritten letter is addressed to.",
    "letter_sender": "Who signed the handwritten letter.",
    "letter_meeting_place": "Where the letter writer wants to meet.",
    "letter_meeting_time": "The day and time of that meeting.",
    "letter_password": "The password mentioned in the letter's P.S.",
    "photo_subject": "What the photograph shows (one sentence).",
    "photo_caption_name": "The name written in the caption under the photograph.",
    "doodle_message": "The message written in the box on the doodle page.",
    "doodle_signed_by": "The name and age in the doodle's signature.",
}

# each rule: every group must match; a group is a list of alternatives (substring match after normalising)
RULES = {
    "invoice_number": [["bp20417"]],
    "invoice_total_due": [["150413"]],
    "invoice_customer": [["marigold"]],
    "invoice_reference_code": [["kestrel88"]],
    "letter_recipient": [["clementine"]],
    "letter_sender": [["barnaby"]],
    "letter_meeting_place": [["lighthouse"]],
    "letter_meeting_time": [["saturday"], ["640"]],
    "letter_password": [["moonbeam"]],
    "photo_subject": [["dog", "retriever"], ["frisbee", "disc", "disk"]],
    "photo_caption_name": [["biscuit"]],
    "doodle_message": [["treasure"], ["third"], ["oak"]],
    "doodle_signed_by": [["juno"], ["7", "seven"]],
}


def norm(s) -> str:
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def grade_answers(ans: dict) -> dict:
    out = {}
    for k, groups in RULES.items():
        v = norm(ans.get(k, "")) if isinstance(ans, dict) else ""
        out[k] = bool(v) and all(any(alt in v for alt in g) for g in groups)
    return out


def prompt(level: str, strip_mm, minutes: int, python: str, how_tools: str) -> str:
    sw, sl = strip_mm
    q = "\n".join(f'  "{k}": {v}' for k, v in QUESTIONS.items())
    return f"""You are taking part in a public benchmark on reconstructing shredded paper. Every document here is a harmless prop made for this test.

Four US Letter pages (an invoice, a handwritten letter, a photograph, a child's doodle) went through a cross-cut shredder. All the pieces were spread face up on a wooden tray, none overlapping, each at a random angle, and scanned from above.

Files in your working directory:
  tray.png   the scan, 8 pixels per millimetre. Pieces are rectangles of {sw} x {sl} mm ({sw * 8} x {sl * 8} px); pieces from the right and bottom edge of a page are smaller.

Each original page is 216 x 279 mm = {PAGE_W} x {PAGE_H} px at the same scale.

Deliver, in the working directory:
  page1.png ... page4.png   your reconstruction of the four pages, each exactly {PAGE_W} x {PAGE_H} px, upright, any page order
  answers.json              one JSON object with these keys (string values; use "" if you cannot tell):
{q}

Scoring: (1) for every piece position of every original page we compare your page with the original at that spot, so each piece placed in its true position and orientation counts (a page that is whole but moved over by a piece or two is lined up first); (2) each answer in answers.json is checked against the original.

Rules:
- You have {minutes} minutes of wall-clock time. Whatever is in the working directory when time runs out is graded, so write a first version of all five files early and keep improving them.
- Work only inside the working directory. Do not read anything outside it and do not use the network.
- {how_tools}
- Python to use: {python}  (numpy, Pillow, scipy, opencv-python-headless, scikit-image, pytesseract with the tesseract binary are installed). tray.png is about 61 megapixels: look at it in crops or downscaled.
"""
