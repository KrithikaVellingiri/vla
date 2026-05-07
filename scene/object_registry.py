"""
Object Registry — Central lookup for all objects in the scene.
==============================================================

WHY THIS EXISTS:
    The rest of the pipeline (parser, spatial logic, mover) needs to
    look up objects by name like "red cube" and get back their
    PyBullet body IDs. This module is that phone book.

HOW IT WORKS:
    It's just a dictionary: {"red cube": 5, "blue sphere": 6, ...}
    wrapped in a class so we can add helper methods later
    (fuzzy matching, aliases, etc.) without changing the rest of the code.

BEGINNER NOTE:
    A "body ID" is just an integer that PyBullet assigns when you
    create an object. You need it to query position, apply forces, etc.
"""

import pybullet as p


class ObjectRegistry:
    """
    Maps human-readable object names to PyBullet body IDs.

    Usage:
        registry = ObjectRegistry()
        registry.register("red cube", 5)
        body_id = registry.get("red cube")       # -> 5
        pos     = registry.get_position("red cube")  # -> (x, y, z)
    """

    def __init__(self):
        # The core data structure — that's it, just a dict
        self._objects = {}

    # ── Registration ─────────────────────────────────────────────

    def register(self, name, body_id):
        """
        Register an object with a human-readable name.

        Args:
            name:    str like "red cube"
            body_id: int — PyBullet body ID
        """
        self._objects[name.lower().strip()] = body_id

    def register_many(self, objects_dict):
        """
        Register multiple objects at once from a dict.

        Args:
            objects_dict: {"red cube": 5, "blue sphere": 6, ...}
        """
        for name, body_id in objects_dict.items():
            self.register(name, body_id)

    # ── Lookup ───────────────────────────────────────────────────

    def get(self, name):
        """
        Get the PyBullet body ID for an object name.

        Returns:
            int:  body ID if found
            None: if object name not registered
        """
        return self._objects.get(name.lower().strip())

    def get_position(self, name):
        """
        Get the current [x, y, z] position of a named object.

        Returns:
            tuple: (x, y, z) position
            None:  if object not found
        """
        body_id = self.get(name)
        if body_id is None:
            return None
        pos, _ = p.getBasePositionAndOrientation(body_id)
        return pos

    def exists(self, name):
        """Check if an object name is registered."""
        return name.lower().strip() in self._objects

    # ── Info ─────────────────────────────────────────────────────

    def list_names(self):
        """Return a list of all registered object names."""
        return list(self._objects.keys())

    def list_all(self):
        """
        Return a list of (name, body_id, position) for all objects.
        Useful for printing a status table.
        """
        result = []
        for name, body_id in self._objects.items():
            pos, _ = p.getBasePositionAndOrientation(body_id)
            result.append((name, body_id, pos))
        return result

    def __len__(self):
        return len(self._objects)

    def __contains__(self, name):
        return self.exists(name)

    def __repr__(self):
        return f"ObjectRegistry({self.list_names()})"
