import os
import json
from utils import Layer  # Assuming you have a Layer class defined

def find_next_untitled_json(folder):
    os.makedirs(folder, exist_ok=True)
    n = 1
    while True:
        path = os.path.join(folder, f"untitled_{n}.json")
        if not os.path.exists(path):
            return path
        n += 1

def serialize_layer(layer):
    # Serializes a Layer object for saving
    # Assumes layer has .name, .visible, .strokes, and .surface attributes
    # Only saves the strokes and visibility, not the pixel data
    return {
        "name": layer.name,
        "visible": layer.visible,
        "strokes": [serialize_stroke(s) for s in getattr(layer, "strokes", [])]
    }

def serialize_stroke(stroke):
    # Serializes a stroke (dict or object)
    # Should include color, size, points, mode, texture, etc.
    if isinstance(stroke, dict):
        return stroke
    # If stroke is a custom object, convert to dict
    return getattr(stroke, "__dict__", {})

def save_project_as_json(layers, active_layer_idx, folder="json"):
    """
    Save all layers and their strokes to a JSON file in the given folder as untitled_N.json.
    """
    path = find_next_untitled_json(folder)
    data = {
        "active_layer_idx": active_layer_idx,
        "layers": [serialize_layer(l) for l in layers]
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    return path

def load_project_from_json(filename, folder="json"):
    """Load layers and active layer index from a JSON file"""
    path = os.path.join(folder, filename)
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    # Reconstruct layers from the saved data
    layers = []
    for layer_data in data["layers"]:
        layer = Layer(layer_data["name"], (800, 600), layer_data["visible"])  # Adjust size as needed
        # Here you would reconstruct any strokes if you saved them
        layers.append(layer)
    
    return layers, data.get("active_layer_idx", 0)