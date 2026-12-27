#!/usr/bin/env python3
# encoding: utf-8
# Simple Camera Viewer using OpenCV

import cv2
import signal
import sys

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

    print("Camera is running. Press Ctrl+C to stop.")

    while running:
        ret, frame = cap.read()
        if not ret:
            print("Failed to grab frame.")
            break

        cv2.imshow('Camera Feed', frame)

        # Wait for 1ms and check if window was closed
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == '__main__':
    main()
