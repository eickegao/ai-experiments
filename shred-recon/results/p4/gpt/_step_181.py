from common import *
p=np.load('inverted.npy')[0];cv2.imwrite('edge.png',cv2.resize(p[1880:1930,224:1504],(1280,300),interpolation=cv2.INTER_NEAREST));print(np.load('index.npy')[0,6])