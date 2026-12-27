import sys
import cv2
import numpy as np

def make_black_white(image):
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

# ksize: size of Gaussian kernel (x, y) (increase for bigger blur)
# sigma_x: standard deviation in x direction
def make_gaussian_blurred(image, ksize=(5, 5), sigma_x=0):
    return cv2.GaussianBlur(image, ksize, sigma_x)

# threshold_1: if below this value, discarded
# threshold_2: if above this value, definitely edge
# if between threshold_1 and threshold_2, considered edge only if connected to strong edge (above threshold_2).
def make_detect_edges(image, ksize=(5, 5), sigma_x=0, threshold_1=50, threshold_2=150):
    image = make_black_white(image)
    image = make_gaussian_blurred(image, ksize, sigma_x)
    return cv2.Canny(image, threshold_1, threshold_2)

def crop_cube(image, ksize=(5, 5), sigma_x=0, threshold_1=50, threshold_2=150):
    image = make_detect_edges(image, ksize, sigma_x, threshold_1, threshold_2)
    contours, _ = cv2.findContours(image.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)
    
    for cnt in contours:
        approx = cv2.approxPolyDP(cnt, 0.02 * cv2.arcLength(cnt, True), True)
        if len(approx) == 4:
            x, y, w, h = cv2.boundingRect(approx)
            aspect_ratio = w / float(h)
            if 0.8 < aspect_ratio < 1.2:
                return image[y:y+h, x:x+w]

    print('Failed to find and crop cube in image given.')
    return image