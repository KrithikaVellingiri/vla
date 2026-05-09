"""
Object Mover — Animates an object to a target position.
========================================================

This is the simplest possible "action" module.
Instead of doing real robotic grasping + IK + motion planning,
we directly slide the object to its target position using
PyBullet's resetBasePositionAndOrientation.

This gives us a VISIBLE result immediately, which is the whole
point of Layer 1 (make it real).

Later we can replace this with:
  - Inverse kinematics to compute joint angles
  - Grip → lift → move → place sequence
  - Collision-aware motion planning
"""

import pybullet as p
import time
import math

def move_object(body_id, target_pos, steps=60):
    """
    Smoothly slide an object from its current position to target_pos.
    Slightly raises the object in an arc during movement to avoid colliding
    with other objects on the table.

    Instead of teleporting, we interpolate over `steps` frames
    so you actually SEE the object move across the table.

    Args:
        body_id:    PyBullet body ID of the object to move
        target_pos: [x, y, z] where to move it
        steps:      Number of interpolation steps (more = slower/smoother)
    """
    # Get current position and orientation
    current_pos, current_orn = p.getBasePositionAndOrientation(body_id)

    for i in range(steps):
        # t goes from 0.0 to 1.0
        t = (i + 1) / steps

        # Parabolic arc for Z: max height at t=0.5
        # math.sin(t * math.pi) goes from 0 -> 1 -> 0
        arc_height = 0.1 * math.sin(t * math.pi)

        # Linear interpolation: lerp(start, end, t) + lift arc
        interp_pos = [
            current_pos[0] + (target_pos[0] - current_pos[0]) * t,
            current_pos[1] + (target_pos[1] - current_pos[1]) * t,
            current_pos[2] + (target_pos[2] - current_pos[2]) * t + arc_height,
        ]

        # Set the object's new position (keep same orientation)
        p.resetBasePositionAndOrientation(body_id, interp_pos, current_orn)

        # Small delay so the animation is visible
        # 1/240 ≈ 4ms per frame → ~250ms total for 60 steps
        time.sleep(1 / 240)

    # MOST IMPORTANT FIX: 
    # Force the exact final position to prevent any physics drift/settling
    p.resetBasePositionAndOrientation(body_id, target_pos, current_orn)


# ─────────────────────────────────────────────────────────────────
# Quick self-test (requires a running PyBullet session)
# ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import pybullet_data

    # Boot a quick scene
    p.connect(p.GUI)
    p.setAdditionalSearchPath(pybullet_data.getDataPath())
    p.loadURDF("plane.urdf")
    p.setGravity(0, 0, -9.81)
    p.setRealTimeSimulation(1)

    # Create a test cube
    col = p.createCollisionShape(p.GEOM_BOX, halfExtents=[0.03, 0.03, 0.03])
    vis = p.createVisualShape(p.GEOM_BOX, halfExtents=[0.03, 0.03, 0.03],
                              rgbaColor=[1, 0, 0, 1])
    cube = p.createMultiBody(baseMass=0.1, baseCollisionShapeIndex=col,
                             baseVisualShapeIndex=vis, basePosition=[0, 0, 0.1])

    print("Moving cube to the right...")
    move_object(cube, [0.3, 0, 0.1], steps=120)

    print("Moving cube up and left...")
    move_object(cube, [0.0, 0.3, 0.3], steps=120)

    print("Done! Close window to exit.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        p.disconnect()
