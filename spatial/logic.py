"""
Spatial Logic — Computes where to place an object.
===================================================

REFERENCE FRAMES — What are they and why do they matter?
-------------------------------------------------------

A "reference frame" is simply the perspective from which you interpret
directions like "left", "right", "forward", and "behind."

Think of it this way:
  - You're standing in a room facing a table.
  - YOUR "left" is based on where YOU are facing.
  - But the TABLE's "left" depends on how the table is oriented.

In robotics, this is a fundamental concept:
  - A robot's "left" depends on which way it's facing
  - A camera's "left" depends on where the camera is pointed
  - The world's "left" is just a fixed axis (+Y in PyBullet)

They can all be DIFFERENT — and that's exactly the bug that confuses
beginners. You type "move cube left" expecting it to go left ON SCREEN,
but it goes left in WORLD COORDINATES which looks like a diagonal
movement on your screen (because the camera is rotated 45 degrees).

This module supports TWO reference frames:
  1. "viewer"  — directions match what you SEE on screen (intuitive)
  2. "world"   — directions follow raw PyBullet axes (technical)


COORDINATE SYSTEMS
------------------

PyBullet World Axes:
  X axis → positive = "forward" from origin
  Y axis → positive = "left" from origin
  Z axis → positive = "up"

Our Camera Setup (see scene_builder.py):
  yaw = 45 degrees → camera looks from the +X,+Y corner toward the table
  pitch = -35 degrees → angled slightly downward

Because the camera is rotated 45 degrees from the X axis, "left" on
your screen is NOT the same as "+Y in world coordinates". That's why
we need two modes.

Viewer Perspective (yaw=45 degrees):
  Screen Left   → world direction (-X, +Y)  i.e. diagonal
  Screen Right  → world direction (+X, -Y)  i.e. diagonal
  Into Screen   → world direction (-X, -Y)  i.e. toward origin
  Out of Screen → world direction (+X, +Y)  i.e. away from origin
"""

import math

# ─────────────────────────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────────────────────────

# How far to offset from the reference object (in meters)
# Increased to 0.25 for safer spacing to avoid collisions
SAFE_DISTANCE = 0.25

# ─────────────────────────────────────────────────────────────────
# ISOLATED MAPPING DICTIONARIES
# ─────────────────────────────────────────────────────────────────

VIEWER_MAP = {
    # Empirical Viewer-Frame Mappings:
    "left of":         (-1.0,  0.0,  0.0),
    "to the left of":  (-1.0,  0.0,  0.0),
    "right of":        ( 1.0,  0.0,  0.0),
    "to the right of": ( 1.0,  0.0,  0.0),
    "in front of":     ( 0.0, -1.0,  0.0),
    "behind":          ( 0.0,  1.0,  0.0),
    "above":           ( 0.0,  0.0,  1.0),
    "on top of":       ( 0.0,  0.0,  1.0),
    "on":              ( 0.0,  0.0,  1.0),
    "below":           ( 0.0,  0.0, -1.0),
    "near":            ( 0.7, -0.7,  0.0),
    "next to":         ( 0.7, -0.7,  0.0),
}

WORLD_MAP = {
    # PyBullet World Axes:
    # X axis -> positive = "forward"
    # Y axis -> positive = "left"
    "left of":         ( 0.0,  1.0,  0.0),
    "to the left of":  ( 0.0,  1.0,  0.0),
    "right of":        ( 0.0, -1.0,  0.0),
    "to the right of": ( 0.0, -1.0,  0.0),
    "in front of":     ( 1.0,  0.0,  0.0),
    "behind":          (-1.0,  0.0,  0.0),
    "above":           ( 0.0,  0.0,  1.0),
    "on top of":       ( 0.0,  0.0,  1.0),
    "on":              ( 0.0,  0.0,  1.0),
    "below":           ( 0.0,  0.0, -1.0),
    "near":            ( 0.7, -0.7,  0.0),
    "next to":         ( 0.7, -0.7,  0.0),
}


# ─────────────────────────────────────────────────────────────────
# MAIN PUBLIC FUNCTION
# ─────────────────────────────────────────────────────────────────

def compute_target_position(reference_pos, relation, mode="viewer"):
    """
    Compute where an object should be placed relative to a reference.

    Args:
        reference_pos: (x, y, z) tuple/list — current position of reference
        relation:      str — spatial relation from the parser
        mode:          "viewer" or "world" — which reference frame to use

    Returns:
        tuple: (target_position, mapping_str)
    """
    # 1. STRICT MODE ISOLATION
    if mode == "viewer":
        mapping = VIEWER_MAP
    else:
        mapping = WORLD_MAP

    # 2. RESOLVE RELATION DIRECTLY
    vec = mapping.get(relation)
    
    if vec is None:
        print(f"   [WARN] Unknown relation '{relation}', placing nearby (+X offset).")
        vec = (1.0, 0.0, 0.0)
        
    dx, dy, dz = vec

    # 3. COMPUTE TARGET
    if relation == "below":
        # Clamped to table surface
        target = [reference_pos[0], reference_pos[1], max(reference_pos[2] - SAFE_DISTANCE, 0.65)]
    else:
        target = [
            reference_pos[0] + dx * SAFE_DISTANCE,
            reference_pos[1] + dy * SAFE_DISTANCE,
            reference_pos[2] + dz * SAFE_DISTANCE
        ]
        
    # Format mapping string for debug logging
    x_str = f"{'+x' if dx>0 else '-x'}" if dx != 0 else ""
    y_str = f"{'+y' if dy>0 else '-y'}" if dy != 0 else ""
    z_str = f"{'+z' if dz>0 else '-z'}" if dz != 0 else ""
    mapping_str = " ".join(filter(None, [x_str, y_str, z_str]))
    if not mapping_str: mapping_str = "none"

    return target, mapping_str


def prevent_overlap(target_pos, all_positions, min_dist=0.15):
    """
    Ensure the target position doesn't directly overlap with another object.
    If it does, gently shift the position outward.
    """
    safe_pos = list(target_pos)
    valid = False
    
    attempts = 0
    while not valid and attempts < 10:
        valid = True
        for pos in all_positions:
            dist = math.sqrt((safe_pos[0] - pos[0])**2 + (safe_pos[1] - pos[1])**2)
            if dist < min_dist:
                safe_pos[0] += 0.05
                safe_pos[1] += 0.05
                valid = False
                break
        attempts += 1
        
    return safe_pos


# ─────────────────────────────────────────────────────────────────
# Quick self-test
# ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    ref = (0.5, 0.2, 0.65)
    test_relations = ["left of", "right of", "in front of", "behind",
                      "above", "below", "near"]

    for test_mode in ("viewer", "world"):
        print(f"\n  MODE: {test_mode.upper()}")
        print(f"  Reference: {ref}")
        print("  " + "-" * 58)
        for rel in test_relations:
            target, m_str = compute_target_position(ref, rel, mode=test_mode)
            print(f"    {rel:18s} -> ({target[0]:.3f}, {target[1]:.3f}, {target[2]:.3f}) [{m_str}]")
        print("  " + "-" * 58)
