#!/usr/bin/env python3

import os
import cv2
import numpy as np

def detect_and_crop_cube(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edged = cv2.Canny(blurred, 50, 150)

    contours, _ = cv2.findContours(edged.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)

    for cnt in contours:
        approx = cv2.approxPolyDP(cnt, 0.02 * cv2.arcLength(cnt, True), True)
        if len(approx) == 4:
            x, y, w, h = cv2.boundingRect(approx)
            aspect_ratio = w / float(h)
            if 0.8 < aspect_ratio < 1.2:
                return image[y:y+h, x:x+w]

    return image  # fallback

def extract_cube_colors(image_folder='./images'):
    cube_colors = {}
    image_files = [f for f in os.listdir(image_folder) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]

    for image_file in image_files:
        image_path = os.path.join(image_folder, image_file)
        img = cv2.imread(image_path)

        if img is None:
            print(f"Warning: Could not read image {image_file}")
            continue

        cube_img = detect_and_crop_cube(img)
        height, width, _ = cube_img.shape
        cell_height = height // 3
        cell_width = width // 3

        grid_colors = []
        for row in range(3):
            row_colors = []
            for col in range(3):
                y_start = row * cell_height
                y_end = (row + 1) * cell_height
                x_start = col * cell_width
                x_end = (col + 1) * cell_width

                cell = cube_img[y_start:y_end, x_start:x_end]
                avg_color = cv2.mean(cell)[:3]
                avg_color_rgb = tuple(int(c) for c in avg_color[::-1])
                row_colors.append(avg_color_rgb)
            grid_colors.append(row_colors)

        cube_colors[image_file] = grid_colors

    return cube_colors

# Run and print results
cube_color_layout = extract_cube_colors('./images')
for image_name, color_grid in cube_color_layout.items():
    print(f"{image_name}:")
    for row in color_grid:
        print(row)
    print()
