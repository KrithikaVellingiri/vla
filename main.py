"""
VLA Project - Main Entry Point (MVP v3 — Dual Spatial Modes)
=============================================================

Pipeline:
    User types command
         |
    Parser extracts (object, relation, reference)
         |
    Registry looks up PyBullet body IDs
         |
    Spatial logic computes target (using selected reference frame)
         |
    Mover slides the object visibly

New in v3:
    At startup you choose between:
      1. Viewer Perspective — "left" = left on YOUR screen
      2. World Coordinates  — "left" = +Y in PyBullet world axes

    You can also switch modes at runtime by typing "mode".

Usage:
    python main.py
"""

from scene.scene_builder import SceneBuilder
from language.parser import parse_command
from spatial.logic import compute_target_position
from action.mover import move_object
import pybullet as p


# ─────────────────────────────────────────────────────────────────
# MODE SELECTION
# ─────────────────────────────────────────────────────────────────

def choose_mode():
    """
    Ask the user which spatial reference frame to use.

    Returns:
        str: "viewer" or "world"
    """
    print("\n  Choose spatial mode:")
    print("  [1] Viewer Perspective  (left/right match what you see on screen)")
    print("  [2] World Coordinates   (left/right follow PyBullet X/Y axes)")
    print()

    while True:
        try:
            choice = input("  Enter 1 or 2 (default=1): ").strip()
        except (EOFError, KeyboardInterrupt):
            choice = "1"

        if choice in ("", "1"):
            return "viewer"
        elif choice == "2":
            return "world"
        else:
            print("  Please enter 1 or 2.")


def print_mode(mode):
    """Print the current spatial mode with a clear label."""
    if mode == "viewer":
        label = "VIEWER PERSPECTIVE (screen-relative)"
    else:
        label = "WORLD COORDINATES (PyBullet axes)"
    print(f"\n  [Spatial Mode] {label}")


# ─────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────

def main():
    # ==============================================================
    # STEP 1: Build the scene
    # ==============================================================
    print("\n" + "=" * 58)
    print("  VLA MVP v3 - Vision-Language-Action Simulator")
    print("=" * 58)
    print("\n[*] Building scene...")

    scene = SceneBuilder()
    scene.build()
    registry = scene.registry

    print("[OK] Scene ready! PyBullet window should be open.\n")

    # Print all objects and their positions
    print("-" * 58)
    print("  OBJECTS IN SCENE")
    print("-" * 58)
    for name, body_id, pos in registry.list_all():
        print(f"  {name:20s}  id={body_id}  pos=({pos[0]:.2f}, {pos[1]:.2f}, {pos[2]:.2f})")
    print("-" * 58)

    # ==============================================================
    # STEP 2: Choose spatial mode
    # ==============================================================
    spatial_mode = choose_mode()
    print_mode(spatial_mode)

    # ==============================================================
    # STEP 3: Interactive command loop
    # ==============================================================
    print("\nType a command. Examples:")
    print('  move red cube left of blue sphere')
    print('  put green cube behind yellow sphere')
    print('  place blue sphere in front of red cube')
    print()
    print('Special commands:')
    print('  "mode"  - switch spatial mode')
    print('  "quit"  - exit')
    print()

    while True:
        # --- Read input -------------------------------------------
        mode_tag = "V" if spatial_mode == "viewer" else "W"
        try:
            user_input = input(f"[{mode_tag}] CMD> ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "q"):
            break

        # --- MODE SWITCH ------------------------------------------
        if user_input.lower() == "mode":
            spatial_mode = choose_mode()
            print_mode(spatial_mode)
            continue

        # --- PARSE ------------------------------------------------
        parsed = parse_command(user_input)
        if parsed is None:
            print("[ERR] Could not parse. Try: move <object> <relation> <reference>")
            print(f"      Available objects: {registry.list_names()}\n")
            continue

        obj_name, relation, ref_name = parsed
        print(f"   Parsed  -> '{obj_name}' {relation} '{ref_name}'")
        print(f"   Mode    -> {spatial_mode}")

        # --- REGISTRY LOOKUP --------------------------------------
        obj_id = registry.get(obj_name)
        if obj_id is None:
            print(f"   [ERR] Object '{obj_name}' not found.")
            print(f"         Available: {registry.list_names()}\n")
            continue

        ref_id = registry.get(ref_name)
        if ref_id is None:
            print(f"   [ERR] Reference '{ref_name}' not found.")
            print(f"         Available: {registry.list_names()}\n")
            continue

        # --- SPATIAL REASONING (with mode!) -----------------------
        ref_pos = registry.get_position(ref_name)
        target_pos = compute_target_position(ref_pos, relation, mode=spatial_mode)
        print(f"   Target  -> ({target_pos[0]:.3f}, {target_pos[1]:.3f}, {target_pos[2]:.3f})")

        # --- MOVE OBJECT ------------------------------------------
        move_object(obj_id, target_pos, steps=120)
        print(f"   [OK] Moved '{obj_name}' {relation} '{ref_name}'!\n")

    # ==============================================================
    # CLEANUP
    # ==============================================================
    print("\nShutting down simulation...")
    p.disconnect()
    print("Done. Goodbye!")


if __name__ == "__main__":
    main()
