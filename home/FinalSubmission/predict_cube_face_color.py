# Written by Bella Kramme 11/3/25
# Contributor: Rory Welch 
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
import kociemba
import paramiko_two_arm_test
import subprocess




# Hardcoded defaults — change these to your desired paths
IMAGE_PATH = Path("rgb_out2")  # <-- change this to the image you want
MODEL_PATH = Path("ProjectCode/model/color_classifier.pkl")  # <-- change this to your model pickle

# Optional normalization to stabilize lighting at inference (off by default)
INFER_NORMALIZE = False

# dict for color mapping to kociemba str
COLOR_TO_FACE = {
    "white":  "U",  # Up
    "red":    "R",  # Right
    "green":  "F",  # Front
    "yellow": "D",  # Down
    "orange": "L",  # Left
    "blue":   "B"   # Back
}

FACE_ORDER = ['U', 'R', 'F', 'D', 'L', 'B']

kstring = [] # where the entire kociemba str will go
count = 0

# logic for flattening array into kociemba str
def arr2k(grid):
# list comp explanation: outer loop loops through rows in grid
# inner loop iterates through colors in row
    flat = [color for row in grid for color in row] 
# joining each row to output one kociemba str using mapped color values
    return "".join(COLOR_TO_FACE[c] for c in flat)

def detect_cube_region(image, return_debug=False):
    """
    Changed fallback box to account for differences in imgs taken as project progresses
    Changed a persisting issue where there was another call to BGR instead of RGB
    which impacted classification in some scenarios (line 243 as of writing this)
    """
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    s = hsv[:, :, 1]
    _, sat_mask = cv2.threshold(s, 60, 255, cv2.THRESH_BINARY)
    kernel = np.ones((5, 5), np.uint8)
    sat_mask = cv2.morphologyEx(sat_mask, cv2.MORPH_CLOSE, kernel, iterations=3)
    sat_mask[:8, :] = 0
    sat_mask[-8:, :] = 0
    sat_mask[:, :8] = 0
    sat_mask[:, -8:] = 0
    contours, _ = cv2.findContours(sat_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    dbg = {"mask": sat_mask, "picked": None, "reason": "no contours", "score": 0.0}
    if not contours:
        return (None, dbg) if return_debug else None

    img_h, img_w = image.shape[:2]
    total_area = float(img_w * img_h)
    best = (0, None, "no suitable contour")
    for c in contours:
        area = cv2.contourArea(c)
        if area < 200:
            continue
        x, y, w, h = cv2.boundingRect(c)
        margin = min(x, y, img_w - (x + w), img_h - (y + h))
        if margin <= 5:
            continue
        aspect = w / float(h)
        area_frac = area / total_area
        if not (0.01 <= area_frac <= 0.35):
            continue
        if not (0.7 <= aspect <= 1.3):
            continue
        aspect_score = max(0.0, 1.0 - abs(1.0 - aspect))
        size_score = area_frac
        score = aspect_score * size_score
        if score > best[0]:
            best = (score, (x, y, w, h), "ok")

    if best[1] is None:
        # if mask is very full, fall back to a centered square on mask centroid (fallback)
        mask_fraction = (sat_mask > 0).mean()
        if mask_fraction > 0.5:
            ys, xs = np.where(sat_mask > 0)
            if len(xs) and len(ys):
                x_min, x_max = xs.min(), xs.max()
                y_min, y_max = ys.min(), ys.max()
                cx_box = (x_min + x_max) // 2
                cy_box = (y_min + y_max) // 2
                mask_side = max(x_max - x_min + 1, y_max - y_min + 1)
                side = int(mask_side * 1.5)
                side = max(side, 160)
                side = min(side, int(0.9 * min(img_w, img_h)))
                x1 = cx_box - side // 2
                y1 = cy_box - side // 2
                x2 = x1 + side
                y2 = y1 + side
                margin = 10
                if x1 < margin:
                    x2 += margin - x1
                    x1 = margin
                if y1 < margin:
                    y2 += margin - y1
                    y1 = margin
                if x2 > img_w - margin:
                    shift = x2 - (img_w - margin)
                    x1 = max(margin, x1 - shift)
                    x2 = img_w - margin
                if y2 > img_h - margin:
                    shift = y2 - (img_h - margin)
                    y1 = max(margin, y1 - shift)
                    y2 = img_h - margin
                bbox = (x1, y1, x2 - x1, y2 - y1)
                dbg.update({"picked": bbox, "reason": "fallback_mask_bbox", "score": 0.0})
                return (bbox, dbg) if return_debug else bbox

        color_mask = cv2.inRange(hsv, (0, 120, 80), (179, 255, 255))
        white_mask = cv2.inRange(hsv, (0, 0, 180), (179, 60, 255))
        sticker_mask = cv2.bitwise_or(color_mask, white_mask)
        sticker_mask = cv2.morphologyEx(sticker_mask, cv2.MORPH_CLOSE, kernel, iterations=2)
        cts, _ = cv2.findContours(sticker_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        centers = []
        for c in cts:
            area = cv2.contourArea(c)
            if not (300 <= area <= 5000):
                continue
            x, y, w, h = cv2.boundingRect(c)
            M = cv2.moments(c)
            if M["m00"] == 0:
                continue
            cx, cy = int(M["m10"] / M["m00"]), int(M["m01"] / M["m00"])
            centers.append((cx, cy, w, h))

        if len(centers) >= 3:
            best_group = None
            for i, (cx, cy, w, h) in enumerate(centers):
                group = [(cx, cy, w, h)]
                for j, (cx2, cy2, w2, h2) in enumerate(centers):
                    if i == j:
                        continue
                    if (cx - cx2) ** 2 + (cy - cy2) ** 2 <= 80 ** 2:
                        group.append((cx2, cy2, w2, h2))
                if best_group is None or len(group) > len(best_group):
                    best_group = group

            if best_group and len(best_group) >= 3:
                xs = [g[0] for g in best_group]
                ys = [g[1] for g in best_group]
                cx_box = (min(xs) + max(xs)) // 2
                cy_box = (min(ys) + max(ys)) // 2
                span = max(
                    max(xs) - min(xs),
                    max(ys) - min(ys),
                    max(max(g[2], g[3]) for g in best_group),
                )
                margin = max(15, int(span * 0.35))
                side = max(span + 2 * margin, 150)
                vertical_bias = 0
                horizontal_bias = int(0.02 * side)
                x1 = cx_box - side // 2 + horizontal_bias
                y1 = cy_box - side // 2 - vertical_bias
                x2 = x1 + side
                y2 = y1 + side
                if x1 < 0:
                    x2 -= x1; x1 = 0
                if y1 < 0:
                    y2 -= y1; y1 = 0
                if x2 > img_w:
                    shift = x2 - img_w
                    x1 = max(0, x1 - shift)
                    x2 = img_w
                if y2 > img_h:
                    shift = y2 - img_h
                    y1 = max(0, y1 - shift)
                    y2 = img_h
                bbox = (x1, y1, x2 - x1, y2 - y1)
                dbg.update({"picked": bbox, "reason": "fallback_cluster", "score": 0.0})
                return (bbox, dbg) if return_debug else bbox

        largest = max(contours, key=cv2.contourArea)
        x, y, w, h = cv2.boundingRect(largest)
        side = min(w, h)
        cx, cy = x + w // 2, y + h // 2
        x1 = max(0, int(cx - side // 2))
        y1 = max(0, int(cy - side // 2))
        x2 = min(img_w, x1 + side)
        y2 = min(img_h, y1 + side)
        bbox = (x1, y1, x2 - x1, y2 - y1)
        dbg.update({"picked": bbox, "reason": "fallback_square", "score": 0.0})
        return (bbox, dbg) if return_debug else bbox

    dbg.update({"picked": best[1], "reason": best[2], "score": best[0]})
    return (best[1], dbg) if return_debug else best[1]

def crop_cube(image):
    """Crop cube using the same detector as the dataset script."""
    region = detect_cube_region(image, return_debug=False)
    if region is None:
        return None
    x, y, w, h = region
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
    return squares


def detect_stickers(image):
    """Detect sticker bounding boxes and centroids within a face crop."""
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    color_mask = cv2.inRange(hsv, (0, 120, 80), (179, 255, 255))
    white_mask = cv2.inRange(hsv, (0, 0, 180), (179, 60, 255))
    sticker_mask = cv2.bitwise_or(color_mask, white_mask)
    kernel = np.ones((3, 3), np.uint8)
    sticker_mask = cv2.morphologyEx(sticker_mask, cv2.MORPH_CLOSE, kernel, iterations=1)
    cts, _ = cv2.findContours(sticker_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    detections = []
    img_h, img_w = image.shape[:2]
    img_area = float(img_h * img_w)
    for c in cts:
        area = cv2.contourArea(c)
        if not (0.005 * img_area <= area <= 0.25 * img_area):
            continue
        x, y, w, h = cv2.boundingRect(c)
        aspect = w / float(h)
        if not (0.6 <= aspect <= 1.4):
            continue
        M = cv2.moments(c)
        if M["m00"] == 0:
            continue
        cx, cy = float(M["m10"] / M["m00"]), float(M["m01"] / M["m00"])
        detections.append({"bbox": (x, y, w, h), "center": (cx, cy)})
    return detections


def score_crop(crop):
    """Score a crop by sticker count and coverage."""
    det = detect_stickers(crop)
    if not det:
        return 0.0, det
    img_h, img_w = crop.shape[:2]
    xs_min = [d["bbox"][0] for d in det]
    xs_max = [d["bbox"][0] + d["bbox"][2] for d in det]
    ys_min = [d["bbox"][1] for d in det]
    ys_max = [d["bbox"][1] + d["bbox"][3] for d in det]
    minx, maxx = min(xs_min), max(xs_max)
    miny, maxy = min(ys_min), max(ys_max)
    coverage = ((maxx - minx) * (maxy - miny)) / float(img_w * img_h)
    score = len(det) + coverage  # simple combined score
    return score, det


def best_crop(image):
    """
    Try snapped and baseline crops, pick the one with higher sticker score.
    Returns the chosen crop and method name.
    """
    candidates = []
    for name, func in (("snap", crop_cube_snapped), ("baseline", crop_cube)):
        crop = func(image)
        if crop is None:
            continue
        score, det = score_crop(crop)
        candidates.append((score, name, crop, det))
    if not candidates:
        return None, None
    candidates.sort(key=lambda t: t[0], reverse=True)
    _, name, crop, det = candidates[0]
    return crop, name


def crop_cube_snapped(image, target_size=480, margin_frac=0.08):
    """
    Detect stickers inside the face crop, fit a square via clustered centers
    (k-means rows/cols), warp with a small margin, and resize. Falls back to
    the regular crop if detection is weak.
    """
    face = crop_cube(image)
    if face is None:
        return None

    detections = detect_stickers(face)
    if len(detections) < 5:
        return face

    centers = np.array([d["center"] for d in detections], dtype=np.float32)
    img_h, img_w = face.shape[:2]

    def cluster_axis(vals):
        data = vals.reshape(-1, 1).astype(np.float32)
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.01)
        _, labels, c = cv2.kmeans(data, 3, None, criteria, 10, cv2.KMEANS_PP_CENTERS)
        c = c.flatten()
        order = np.argsort(c)
        c = c[order]
        remap = {old: new for new, old in enumerate(order)}
        labels = np.array([remap[int(l)] for l in labels.flatten()])
        return labels, c

    row_labels, row_centers = cluster_axis(centers[:, 1])
    col_labels, col_centers = cluster_axis(centers[:, 0])

    # Build corners from min/max clustered centers
    src_pts = np.array([
        [col_centers[0], row_centers[0]],  # TL
        [col_centers[2], row_centers[0]],  # TR
        [col_centers[0], row_centers[2]],  # BL
        [col_centers[2], row_centers[2]],  # BR
    ], dtype=np.float32)

    side = target_size
    margin = int(side * margin_frac)
    dst_pts = np.array([
        [margin, margin],
        [side - margin, margin],
        [margin, side - margin],
        [side - margin, side - margin],
    ], dtype=np.float32)

    H, _ = cv2.findHomography(src_pts, dst_pts, method=0)
    if H is None:
        return face

    warped = cv2.warpPerspective(face, H, (side, side))
    return warped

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

    # Ensure RGB for feature extraction (model trained on RGB stats)
    if image is None or not hasattr(image, "shape"):
        raise ValueError("predict_square_color expected an image array.")
    # Optional normalization: only if explicitly enabled
    if INFER_NORMALIZE:
        img = image.astype(np.float32)
        mean_channels = img.reshape(-1, 3).mean(axis=0) + 1e-6
        gain = mean_channels.mean() / mean_channels
        img *= gain
        img = np.clip(img, 0, 255).astype(np.uint8)
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        v = hsv[:, :, 2]
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        hsv[:, :, 2] = clahe.apply(v)
        image = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    features = extract_features(image_rgb).reshape(1, -1)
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

    # Use the snapped crop so inference matches the dataset creation
    image = crop_cube_snapped(image_input)
    if image is None:
        raise RuntimeError("Could not detect cube region in the image.")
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
       image_files = sorted(
        p for p in IMAGE_PATH.iterdir()
        if p.suffix.lower() in (".jpg", ".jpeg", ".png") # sorting here now instead of in prediction loop
        )

       predicted_faces = {}  # dict to store each face by its identifier

       for img_path in image_files: # looping over files within directory
        result = predict_cube_face_color(img_path, model_path=MODEL_PATH) # predicting colors
        print(f"\n{img_path.name}:") # print img name (to optimize, maybe print which face side)
        
        for row in result:
            print(row)               # print results of color prediction
        
        center_color = result[1][1]
        face_id = COLOR_TO_FACE.get(center_color)

        predicted_faces[face_id] = arr2k(result) # flatten 3x3 to single line and change colors to vals accepted by kociemba
        #kstring.append(facestr) # add to where the rest of the kstring is located
        #print("face's Kociemba string:", facestr) # print end results not necessary after testing DELETE

    if len(predicted_faces) == 6:   # If len of list == 6, then join them into one value called cube_state
        cube_state = "".join(predicted_faces[face] for face in FACE_ORDER)
        print(f"\nCUBEEE STATEEEE: {cube_state}")
        try:
            solved = kociemba.solve(cube_state) # saving solved value
            print(f"\n Moveset to solve: {solved}") # return value
            subprocess.run(
                ["python3", "/home/ubuntu/ProjectCode/arm_movement_instructions.py", solved]
            )
        except Exception as e:
            print("Error solving cube:", e)

    else:
        print("Not all faces processed yet.")



'''
if __name__ == "__main__":
    # If IMAGE_PATH is directory, process every img
    # Example usage when running the script directly.
    # Change IMAGE_PATH above to the image you want to test.

    # create absolute path for eventual check if directory
    IMAGE_PATH = IMAGE_PATH.expanduser().resolve()
    # creating paths in directory for iteration
    if IMAGE_PATH.is_dir():
        image_files = sorted(
            p for p in IMAGE_PATH.iterdir()
            if p.suffix.lower() in (".jpg", ".jpeg", ".png")
        )
    else:
        print("Invalid image path, no directory found")
        exit()
    
    # Dictionary to store each face by its identifier
    predicted_faces = {}

    for img_path in image_files:
        result = predict_cube_face_color(img_path, model_path=MODEL_PATH)
        for row in result:
            print(row)
        center_color = result[1][1]
        face_id = COLOR_TO_FACE.get(center_color)

        if face_id is None:
            print("⚠ Unknown center color:", center_color)
            continue  # don’t crash — skip it

        predicted_faces[face_id] = arr2k(result)

        print("Face count:", len(predicted_faces), "/ 6")
    time.sleep(3)  # brief pause to process images
    if len(predicted_faces) == 6:
        cube_state = "".join(predicted_faces[face] for face in FACE_ORDER)

        print("Solving cube:", cube_state)

        solved = kociemba.solve(cube_state)

        subprocess.run(
            ["python3", "/home/ubuntu/ProjectCode/arm_movement_instructions.py", solved]
        )

    else:
        print("Not all faces processed yet.")
        #paramiko_two_arm_test.main()
        
        
        
        
'''

    
    
