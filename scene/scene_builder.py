"""
Scene Builder — Sets up the PyBullet simulation world.
======================================================

What this does:
  1. Opens PyBullet with a GUI window
  2. Loads a ground plane
  3. Loads a table
  4. Loads the Franka Panda robot arm
  5. Creates colored cubes and spheres on the table
  6. Configures the camera so you get a nice view

All objects are registered in `self.objects` dict so the rest of
the pipeline can look them up by name (e.g. "red cube").
"""

import pybullet as p
import pybullet_data
import time

from scene.object_registry import ObjectRegistry


class SceneBuilder:
    """Builds and manages the PyBullet simulation scene."""

    def __init__(self):
        # Object registry — maps names like "red cube" to PyBullet IDs
        # This is a dedicated class (see object_registry.py)
        self.registry = ObjectRegistry()

        # PyBullet client handle
        self.client = None

        # Robot body ID (for future use)
        self.robot_id = None

    # ─────────────────────────────────────────────────────────────
    # PUBLIC API
    # ─────────────────────────────────────────────────────────────

    def build(self):
        """Build the entire scene. Call this once at startup."""
        self._connect()
        self._load_plane()
        self._load_table()
        self._load_robot()
        self._create_objects()
        self._setup_camera()

    # ─────────────────────────────────────────────────────────────
    # PRIVATE HELPERS — each one does exactly ONE thing
    # ─────────────────────────────────────────────────────────────

    def _connect(self):
        """Start PyBullet in GUI mode with reasonable defaults."""
        self.client = p.connect(p.GUI)

        # Tell PyBullet where its built-in models live (plane, table, etc.)
        p.setAdditionalSearchPath(pybullet_data.getDataPath())

        # Gravity pulls things down at 9.8 m/s²
        p.setGravity(0, 0, -9.81)

        # Slow down real-time so it doesn't spin too fast on your CPU
        p.setRealTimeSimulation(1)

    def _load_plane(self):
        """Load the infinite ground plane that everything sits on."""
        p.loadURDF("plane.urdf")

    def _load_table(self):
        """
        Load a table from PyBullet's built-in assets.
        The table is placed at the origin and scaled to a reasonable size.
        """
        table_id = p.loadURDF(
            "table/table.urdf",
            basePosition=[0.5, 0, 0],       # slightly in front of robot
            baseOrientation=p.getQuaternionFromEuler([0, 0, 0]),
            globalScaling=1.0,
        )
        return table_id

    def _load_robot(self):
        """
        Load the Franka Emika Panda robot arm.
        This is one of the most common research robot models
        and comes bundled with PyBullet.
        """
        self.robot_id = p.loadURDF(
            "franka_panda/panda.urdf",
            basePosition=[0, 0, 0.62],       # on top of table surface
            baseOrientation=p.getQuaternionFromEuler([0, 0, 0]),
            useFixedBase=True,               # bolted to the table
        )

    def _create_objects(self):
        """
        Create colored cubes and spheres on the table.

        Each object gets:
          - A collision shape (so physics works)
          - A visual shape (so you can see it)
          - A friendly name in self.objects

        Table surface is at roughly z ≈ 0.625, so objects sit at z ≈ 0.65+
        """
        # ── Define what objects to create ────────────────────────
        # Format: (name, shape, color_rgba, position_xyz)
        # Positions are spread out so you can clearly see each object
        object_specs = [
            ("red cube",     "cube",   [1.0, 0.0, 0.0, 1.0], [0.45,  0.25, 0.65]),
            ("blue sphere",  "sphere", [0.0, 0.3, 1.0, 1.0], [0.75,  0.25, 0.65]),
            ("green cube",   "cube",   [0.0, 0.85, 0.0, 1.0],[0.45, -0.25, 0.65]),
            ("yellow sphere","sphere", [1.0, 0.9, 0.0, 1.0], [0.75, -0.25, 0.65]),
        ]

        for name, shape, color, pos in object_specs:
            obj_id = self._create_single_object(shape, color, pos)
            self.registry.register(name, obj_id)

    def _create_single_object(self, shape_type, color_rgba, position):
        """
        Create ONE object in the simulation.

        Args:
            shape_type:  "cube" or "sphere"
            color_rgba:  [r, g, b, a] each 0.0-1.0
            position:    [x, y, z]

        Returns:
            int: PyBullet body ID
        """
        size = 0.05  # 5 cm — big enough to see clearly on the table

        if shape_type == "cube":
            # halfExtents means the cube goes ±size in each direction
            col_shape = p.createCollisionShape(
                p.GEOM_BOX,
                halfExtents=[size, size, size],
            )
            vis_shape = p.createVisualShape(
                p.GEOM_BOX,
                halfExtents=[size, size, size],
                rgbaColor=color_rgba,
            )
        elif shape_type == "sphere":
            col_shape = p.createCollisionShape(
                p.GEOM_SPHERE,
                radius=size,
            )
            vis_shape = p.createVisualShape(
                p.GEOM_SPHERE,
                radius=size,
                rgbaColor=color_rgba,
            )
        else:
            raise ValueError(f"Unknown shape: {shape_type}")

        # Create the actual body in the simulation
        body_id = p.createMultiBody(
            baseMass=0.1,                  # 100 grams
            baseCollisionShapeIndex=col_shape,
            baseVisualShapeIndex=vis_shape,
            basePosition=position,
        )

        return body_id

    def _setup_camera(self):
        """
        Point the camera at the table so you get a nice front-facing view.
        We use yaw=0 to look straight from the front, making left/right intuitive.
        """
        p.resetDebugVisualizerCamera(
            cameraDistance=1.6,        # slightly further away to see everything
            cameraYaw=0,              # 0 degrees = looking from +X towards origin (front-facing)
            cameraPitch=-40,          # slightly steeper top-down angle
            cameraTargetPosition=[0.5, 0, 0.6],  # look at the table center
        )

        # Draw world coordinate axes to help debug spatial logic
        origin = [0, 0, 0.62] # Draw at the base of the robot
        p.addUserDebugLine(origin, [0.3, 0, 0.62], [1, 0, 0], 3) # +X (Red)
        p.addUserDebugText("+X Axis", [0.35, 0, 0.62], textColorRGB=[1, 0, 0], textSize=1.5)
        
        p.addUserDebugLine(origin, [0, 0.3, 0.62], [0, 1, 0], 3) # +Y (Green)
        p.addUserDebugText("+Y Axis", [0, 0.35, 0.62], textColorRGB=[0, 1, 0], textSize=1.5)
        
        p.addUserDebugLine(origin, [0, 0, 0.9], [0, 0, 1], 3) # +Z (Blue)
        p.addUserDebugText("+Z Axis", [0, 0, 0.95], textColorRGB=[0, 0, 1], textSize=1.5)


# ─────────────────────────────────────────────────────────────────
# Quick test — run this file directly to just see the scene
# ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("[*] Building scene (standalone test)...")
    scene = SceneBuilder()
    scene.build()
    print("[OK] Scene ready! Close the PyBullet window or press Ctrl+C to exit.")
    print(f"   Objects: {scene.registry.list_names()}")

    # Keep simulation alive
    try:
        while True:
            time.sleep(1/240)
    except KeyboardInterrupt:
        p.disconnect()
        print("\nDone.")
