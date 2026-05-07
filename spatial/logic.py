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
OFFSET = 0.2

# Camera yaw angle (must match scene_builder.py _setup_camera)
# If you change the camera angle there, update this too.
CAMERA_YAW_DEGREES = 45

# Precompute the rotation factors from the camera yaw.
# These convert "viewer left/right" into world X/Y offsets.
# cos(45) = sin(45) = ~0.707
_cos = round(math.cos(math.radians(CAMERA_YAW_DEGREES)), 4)  # 0.7071
_sin = round(math.sin(math.radians(CAMERA_YAW_DEGREES)), 4)  # 0.7071


# ─────────────────────────────────────────────────────────────────
# DIRECTION TABLES
# ─────────────────────────────────────────────────────────────────
# Each entry is (dx_multiplier, dy_multiplier) — multiply by OFFSET
# to get the actual displacement from the reference object.

WORLD_DIRECTIONS = {
    #                    dx    dy
    # "left" = +Y axis in PyBullet
    "left":        ( 0.0,  1.0),
    "right":       ( 0.0, -1.0),
    "forward":     ( 1.0,  0.0),
    "behind":      (-1.0,  0.0),
}

VIEWER_DIRECTIONS = {
    #                    dx      dy
    # "left on screen" = toward (-X, +Y) in world coords
    "left":        (-_sin,  _cos),    # (-0.707, +0.707)
    "right":       ( _sin, -_cos),    # (+0.707, -0.707)
    "forward":     (-_cos, -_sin),    # (-0.707, -0.707) — into the screen
    "behind":      ( _cos,  _sin),    # (+0.707, +0.707) — toward camera
}


# ─────────────────────────────────────────────────────────────────
# HELPER FUNCTIONS — one per spatial relation
# ─────────────────────────────────────────────────────────────────

def _get_direction(relation, mode):
    """
    Look up the (dx, dy) multipliers for a given relation and mode.

    Args:
        relation: normalized relation key like "left", "right", etc.
        mode:     "viewer" or "world"

    Returns:
        (dx, dy) tuple, or None if not found
    """
    table = VIEWER_DIRECTIONS if mode == "viewer" else WORLD_DIRECTIONS
    return table.get(relation)


def compute_left_position(ref_pos, mode):
    """Place object to the LEFT of reference."""
    dx, dy = _get_direction("left", mode)
    return [ref_pos[0] + dx * OFFSET, ref_pos[1] + dy * OFFSET, ref_pos[2]]


def compute_right_position(ref_pos, mode):
    """Place object to the RIGHT of reference."""
    dx, dy = _get_direction("right", mode)
    return [ref_pos[0] + dx * OFFSET, ref_pos[1] + dy * OFFSET, ref_pos[2]]


def compute_front_position(ref_pos, mode):
    """Place object IN FRONT OF reference (away from viewer / +X in world)."""
    dx, dy = _get_direction("forward", mode)
    return [ref_pos[0] + dx * OFFSET, ref_pos[1] + dy * OFFSET, ref_pos[2]]


def compute_behind_position(ref_pos, mode):
    """Place object BEHIND reference (toward viewer / -X in world)."""
    dx, dy = _get_direction("behind", mode)
    return [ref_pos[0] + dx * OFFSET, ref_pos[1] + dy * OFFSET, ref_pos[2]]


def compute_above_position(ref_pos, mode):
    """Place object ABOVE reference. Same in both modes (Z is always up)."""
    return [ref_pos[0], ref_pos[1], ref_pos[2] + OFFSET]


def compute_below_position(ref_pos, mode):
    """Place object BELOW reference, clamped to table surface."""
    new_z = max(ref_pos[2] - OFFSET, 0.65)
    return [ref_pos[0], ref_pos[1], new_z]


def compute_near_position(ref_pos, mode):
    """Place object NEAR reference (diagonally offset)."""
    dx, dy = _get_direction("right", mode)  # use "right" direction for diagonal
    return [
        ref_pos[0] + dx * OFFSET * 0.7,
        ref_pos[1] + dy * OFFSET * 0.7,
        ref_pos[2],
    ]


# ─────────────────────────────────────────────────────────────────
# MAIN PUBLIC FUNCTION
# ─────────────────────────────────────────────────────────────────

# Map from relation strings (as produced by the parser) to helper functions
_RELATION_MAP = {
    "left of":           compute_left_position,
    "to the left of":    compute_left_position,
    "right of":          compute_right_position,
    "to the right of":   compute_right_position,
    "in front of":       compute_front_position,
    "behind":            compute_behind_position,
    "above":             compute_above_position,
    "on top of":         compute_above_position,
    "on":                compute_above_position,
    "below":             compute_below_position,
    "near":              compute_near_position,
    "next to":           compute_near_position,
}


def compute_target_position(reference_pos, relation, mode="viewer"):
    """
    Compute where an object should be placed relative to a reference.

    Args:
        reference_pos: (x, y, z) tuple/list — current position of reference
        relation:      str — spatial relation from the parser
        mode:          "viewer" or "world" — which reference frame to use

    Returns:
        list: [x, y, z] target position
    """
    helper = _RELATION_MAP.get(relation)

    if helper is not None:
        return helper(reference_pos, mode)

    # Fallback — unknown relation
    print(f"   [WARN] Unknown relation '{relation}', placing nearby.")
    return [reference_pos[0] + OFFSET, reference_pos[1], reference_pos[2]]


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
        print("  " + "-" * 48)
        for rel in test_relations:
            target = compute_target_position(ref, rel, mode=test_mode)
            print(f"    {rel:18s} -> ({target[0]:.3f}, {target[1]:.3f}, {target[2]:.3f})")
        print("  " + "-" * 48)
