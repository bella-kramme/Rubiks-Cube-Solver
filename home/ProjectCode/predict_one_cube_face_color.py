# Written by Bella Kramme 11/3/25
"""
Function predict_cube_face_color crops given image with crop_cube, crops into 9 individual 
squares, & loads a trained color classifier pickle produced by 
train_color_classifier.py with predict_square_color to predict the colors of 
each cropped square, & returns a 3x3 array containing predicted color of each
square.

This will require importing some of the training environment in trainingEnv into ProjectCode.
"""

from pathlib import Path
import cv2
import numpy as np
import pickle
from train_color_classifier import extract_features

# Hardcoded defaults — change these to your desired paths
IMAGE_PATH = Path("1.png")  # <-- change this to the image you want
MODEL_PATH = Path("color_classifier.pkl")  # <-- change this to your model pickle

def crop_cube(image):
    """Detect the bounding box of the colorful cube region using saturation."""
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    s = hsv[:, :, 1]
    _, sat_mask = cv2.threshold(s, 60, 255, cv2.THRESH_BINARY)
    kernel = np.ones((5, 5), np.uint8)
    sat_mask = cv2.morphologyEx(sat_mask, cv2.MORPH_CLOSE, kernel, iterations=3)
    contours, _ = cv2.findContours(sat_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    largest = max(contours, key=cv2.contourArea)
    x, y, w, h = cv2.boundingRect(largest)
    return image[y:y+h, x:x+w]

def split_into_grid(image, grid_size=3):
    h, w, _ = image.shape
    cell_h, cell_w = h // grid_size, w // grid_size
    squares = []
    for r in range(grid_size):
        for c in range(grid_size):
            y1, y2 = r * cell_h, (r + 1) * cell_h
            x1, x2 = c * cell_w, (c + 1) * cell_w
            crop = image[y1:y2, x1:x2]
            squares.append(((r, c), crop))
   # for i in range(9):
   #     cv2.imwrite(f'img_{i}.png', squares[i][0])
    return squares

def predict_square_color(image, model_path: Path = MODEL_PATH):
    """
    Predict the color of a single square. `image` may be:
      - a numpy array (loaded image in BGR), or
      - a Path or string pointing to an image file.
    model_path is the pickle path to the trained classifier.
    """
    # Allow image to be a filename
    # if isinstance(image, (str, Path)):
    #     image = cv2.imread(str(image))
    #     if image is None:
    #         raise FileNotFoundError(f"Could not load image: {image}")

    model_path = Path(model_path).expanduser().resolve()
    if not model_path.exists():
        raise FileNotFoundError(f"Model pickle not found: {model_path}")

    with open(model_path, "rb") as f:
        pipeline = pickle.load(f)

    features = extract_features(image).reshape(1, -1)
    prediction = pipeline.predict(features)[0]
    return prediction

def predict_cube_face_color(image_input, model_path: Path = MODEL_PATH):
    """
    Takes either a path to an image file or an already-loaded image (numpy array).
    Finds the cube crop, splits into 9 squares, predicts each square's color using the model,
    and returns a 3x3 list of predicted colors (rows, then columns).
    """
    # Load image if path provided
    if isinstance(image_input, (str, Path)):
        image_input = cv2.imread(str(image_input))
        if image_input is None:
            raise FileNotFoundError(f"Could not load image: {image_input}")

    image = crop_cube(image_input)
    if image is None:
        raise RuntimeError("Could not detect cube region in the image.")

    square_colors = [[''] for _ in range(3)]  # placeholder fix, will replace properly below
    # Proper 3x3 initialization (avoid shallow copy issue)
    square_colors = [['' for _ in range(3)] for _ in range(3)]

    square_imgs = split_into_grid(image)
    for (r, c), crop in square_imgs:
        square_colors[r][c] = predict_square_color(crop, model_path=model_path)

    #print(square_colors)
    return square_colors

if __name__ == "__main__":
    # If IMAGE_PATH is directory, process every img
    # Example usage when running the script directly.
    # Change IMAGE_PATH above to the image you want to test.

    # create absolute path for eventual check if directory
    IMAGE_PATH = IMAGE_PATH.expanduser().resolve()
    # creating paths in directory for iteration
    if IMAGE_PATH.is_dir():     # if provided path is directory..
       image_files = (p for p in IMAGE_PATH.iterdir()   # iterate over directory to make names uniform
                      if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
       for img_path in image_files: # looping over files within directory
           try:
               result = predict_cube_face_color(img_path, model_path=MODEL_PATH) # run classifier on each photo in directory
               print(f"\n{img_path.name}:")
               for row in result:
                   print(row)
           except Exception as e:
               print(f"Error processing {img_path.name}: {e}")
    else:       # left existing code in place to handle single image path
        result = predict_cube_face_color(IMAGE_PATH, model_path=MODEL_PATH)
        print("Predicted 3x3 colors:")
        for row in result:
            print(row)