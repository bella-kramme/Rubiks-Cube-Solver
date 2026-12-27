#!/usr/bin/env python3
# encoding: utf-8
# Simple Camera Viewer using OpenCV

import cv2
import signal
import sys
import time  # To add timestamp to filenames if needed
import os

# Flag to control the loop
running = True

def shutdown(signum, frame):
    global running
    print("Shutting down...")
    running = False

# Register Ctrl+C signal handler
signal.signal(signal.SIGINT, shutdown)

def main():
    # Open the default camera (usually camera 0)
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("Error: Could not open camera.")
        sys.exit(1)

    print("Camera is running. Press 's' to save image, 'q' to quit, or Ctrl+C to stop.")

    while running:
        ret, frame = cap.read()
        if not ret:
            print("Failed to grab frame.")
            break

        cv2.imshow('Camera Feed', frame)

        key = cv2.waitKey(1) & 0xFF

        if key == ord('q'):
            break
        elif key == ord('s'):
            #Save 6 photos and name them accordingly
            save_dir = "./ProjectCode/images"  #Will change this in lab to diff path
            if not os.path.exists(save_dir):
                os.makedirs(save_dir)
            if 'img_count' not in locals():
                img_count = 1
            if img_count <= 6:
                filename = os.path.join(save_dir, f"image_{img_count}.jpg")
                cv2.imwrite(filename, frame)
                print(f"Image saved as {filename}")
                img_count += 1
            else:
                print("Already saved 6 images.")

    cap.release()
    cv2.destroyAllWindows()

if __name__ == '__main__':
    main()
