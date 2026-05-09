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

# Relation-specific spacing (CRITICAL for visual clarity)
RELATION_DISTANCES = {
    "left of": 0.14,
    "to the left of": 0.14,
    "right of": 0.14,
    "to the right of": 0.14,
    "in front of": 0.18,
    "behind": 0.18,
    "above": 0.18,
    "on top of": 0.18,
    "on": 0.18,
    "below": 0.18,
    "near": 0.14,
    "next to": 0.14
}

DEFAULT_DISTANCE = 0.25 # Fallback

# Table safe boundaries
TABLE_X_MIN = 0.15
TABLE_X_MAX = 0.85
TABLE_Y_MIN = -0.45
TABLE_Y_MAX = 0.45

# Robot exclusion zone (Robot base is at x=0, y=0)
# Reduced from 0.30 to 0.15 to prevent aggressively rejecting valid targets near the center.
ROBOT_SAFE_RADIUS = 0.15

# Default object height
DEFAULT_OBJECT_Z = 0.65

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

    # 3. GET RELATION-SPECIFIC DISTANCE
    distance = RELATION_DISTANCES.get(relation, DEFAULT_DISTANCE)

    # 4. COMPUTE TARGET (PRESERVING PERFECT AXIS ALIGNMENT)
    target_x = reference_pos[0]
    target_y = reference_pos[1]
    target_z = reference_pos[2]
    
    if relation == "below":
        # Clamped to table surface
        target_z = max(target_z - distance, DEFAULT_OBJECT_Z)
    else:
        # Strict axis modifications to prevent diagonal drift
        if dx != 0:
            target_x += dx * distance
        if dy != 0:
            target_y += dy * distance
        if dz != 0:
            target_z += dz * distance
            
    target = [target_x, target_y, target_z]
    
    # 5. DEBUG LOGGING (Before any clamping or overlap correction)
    print("\n   [Reference]")
    print(f"   x={reference_pos[0]:.3f} y={reference_pos[1]:.3f}")
    print("\n   [Relation]")
    print(f"   {relation}")
    print("\n   [Distance]")
    print(f"   {distance:.3f}")
    print("\n   [Computed Target]")
    print(f"   x={target[0]:.3f} y={target[1]:.3f}")
        
    # Format mapping string for debug logging
    x_str = f"{'+x' if dx>0 else '-x'}" if dx != 0 else ""
    y_str = f"{'+y' if dy>0 else '-y'}" if dy != 0 else ""
    z_str = f"{'+z' if dz>0 else '-z'}" if dz != 0 else ""
    mapping_str = " ".join(filter(None, [x_str, y_str, z_str]))
    if not mapping_str: mapping_str = "none"

    return target, mapping_str


# ─────────────────────────────────────────────────────────────────
# VALIDATION HELPERS
# ─────────────────────────────────────────────────────────────────

def is_within_bounds(pos):
    """Check if the position is within the safe table boundaries."""
    return (TABLE_X_MIN <= pos[0] <= TABLE_X_MAX) and \
           (TABLE_Y_MIN <= pos[1] <= TABLE_Y_MAX)

def is_outside_robot_zone(pos):
    """Check if the position is safely away from the robot base."""
    dist = math.sqrt(pos[0]**2 + pos[1]**2)
    return dist >= ROBOT_SAFE_RADIUS

def clamp_to_bounds(pos):
    """Clamp the target position to ensure it stays within safe table bounds."""
    x = max(TABLE_X_MIN, min(TABLE_X_MAX, pos[0]))
    y = max(TABLE_Y_MIN, min(TABLE_Y_MAX, pos[1]))
    return [x, y, pos[2]]

def is_position_occupied(pos, all_positions, min_dist=0.15):
    """Check if a position is too close to other objects."""
    for other_pos in all_positions:
        dist = math.sqrt((pos[0] - other_pos[0])**2 + (pos[1] - other_pos[1])**2)
        if dist < min_dist:
            return True
    return False

def has_enough_space(pos, all_positions):
    """Placeholder for future advanced space-constraint checking."""
    return not is_position_occupied(pos, all_positions)


def is_target_valid(target_pos, all_positions, min_dist=0.15):
    """
    Validates if a target position is completely safe to place an object.
    Checks table boundaries, robot exclusion zone, and object overlap.
    Returns: (bool, str) -> (is_valid, reason)
    """
    if not is_within_bounds(target_pos):
        return False, "Target is outside safe table bounds."
        
    if not is_outside_robot_zone(target_pos):
        return False, "Target is within the robot exclusion zone."
        
    if is_position_occupied(target_pos, all_positions, min_dist):
        return False, "Target is too close to another object."
        
    return True, "Valid position."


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
