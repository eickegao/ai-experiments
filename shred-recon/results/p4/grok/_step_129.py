from PIL import Image
im = Image.open('lab_0_0.png').rotate(180)
im.save('lab_rot.png')
im2 = Image.open('lab_1_0.png').rotate(180)
im2.save('lab_10_rot.png')
print('ok')
