#!/usr/bin/env python3

import sys
import kociemba
from collections import Counter

### MUST INSTALL KOCIEMBA FIRST
    #pip install kociemba

# Example cube faces represented as color names
# We will replace this
cube_faces = {
    'U': [['green', 'blue', 'red'],
          ['green', 'white', 'yellow'],
          ['white', 'green', 'blue']],
    'L': [['white', 'orange', 'blue'],
          ['yellow', 'orange', 'white'],
          ['green', 'white', 'yellow']],
    'F': [['orange', 'red', 'red'],
          ['red', 'green', 'blue'],
          ['orange', 'yellow', 'orange']],
    'R': [['yellow', 'blue', 'green'],
          ['orange', 'red', 'yellow'],
          ['yellow', 'green', 'red']],
    'B': [['yellow', 'white', 'red'],
          ['orange', 'blue', 'red'],
          ['white', 'red', 'white']],
    'D': [['green', 'green', 'blue'],
          ['orange', 'yellow', 'white'],
          ['orange', 'blue', 'blue']]

}

# Map color names to face identifiers
color_to_face = {
    'white': 'U',
    'red': 'R',
    'green': 'F',
    'yellow': 'D',
    'orange': 'L',
    'blue': 'B'
}

VALID_COLORS = set(color_to_face.keys())

def validate_cube_faces(faces):
    """Validate the cube faces for structure and color count."""
    # Check all 6 faces are present
    missing_faces = set(['U','R','F','D','L','B']) - set(faces.keys())
    if missing_faces:
        raise ValueError(f"Missing faces: {missing_faces}")

    color_counter = Counter()

    # Validate each face is 3x3 and all colors are valid
    for face, grid in faces.items():
        if len(grid) != 3:
            raise ValueError(f"Face {face} must have 3 rows, found {len(grid)}")
        for row in grid:
            if len(row) != 3:
                raise ValueError(f"Each row in face {face} must have 3 colors, found {len(row)}")
            for color in row:
                if color not in VALID_COLORS:
                    raise ValueError(f"Invalid color '{color}' found on face {face}")
                color_counter[color] += 1

    # Check color counts
    for color in VALID_COLORS:
        count = color_counter[color]
        if count != 9:
            raise ValueError(f"Color '{color}' appears {count} times (should be 9)")

    print("✅ Cube validation passed.")
    return True




# Convert the 6 face arrays into a single 54-character string
def cube_string_from_faces(faces):
    validate_cube_faces(faces)
    cube_string = ''
    for face in ['U', 'R', 'F', 'D', 'L', 'B']:
        for row in faces[face]:
            for color in row:
                cube_string += color_to_face[color]

### VALID CUBE STRING FOR TESTING
    #cube_string ='DUUBULDBFRBFRRULLLBRDFFFBLURDBFDFDRFRULBLUFDURRBLBDUDL'


    print("Cube string:", cube_string)
    #breakpoint()
    return cube_string

# Generate cube string
try:
    cube_string = cube_string_from_faces(cube_faces)
except ValueError as ve:
    print("Cube validation error:", ve)
    sys.exit(1)

# Solve the cube
try:
    solution = kociemba.solve(cube_string)
    print("Solution sequence:")
    print(solution)
except Exception as e:
    print("Error solving cube:", e)
