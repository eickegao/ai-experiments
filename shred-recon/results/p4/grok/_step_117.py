import numpy as np
from PIL import Image
import pytesseract
im = Image.open('asm_a.png')
im2 = im.rotate(180)
im2.save('asm_a_rot.png')
im3 = Image.open('asm_b.png').rotate(180)
im3.save('asm_b_rot.png')
print('OCR a:', pytesseract.image_to_string(im, config='--psm 6'))
print('OCR a rot:', pytesseract.image_to_string(im2, config='--psm 6'))
print('OCR b:', pytesseract.image_to_string(Image.open('asm_b.png'), config='--psm 6'))
print('OCR b rot:', pytesseract.image_to_string(im3, config='--psm 6'))
