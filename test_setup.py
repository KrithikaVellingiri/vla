"""
VLA Project - Environment Setup Verification
=============================================
Run this script to confirm all dependencies are installed and working.
Usage: python test_setup.py
"""

import sys

def test_pybullet():
    """Verify PyBullet can initialize and load a plane."""
    print("[1/4] Testing PyBullet...")
    try:
        import pybullet as p
        import pybullet_data

        # Use DIRECT mode (no GUI window) for automated testing
        physics_client = p.connect(p.DIRECT)
        p.setAdditionalSearchPath(pybullet_data.getDataPath())
        plane_id = p.loadURDF("plane.urdf")

        assert plane_id is not None, "Failed to load plane URDF"
        print(f"       [OK] PyBullet connected (client={physics_client})")
        print(f"       [OK] Plane loaded (id={plane_id})")

        p.disconnect()
        print("       [OK] PyBullet disconnected cleanly")
        return True
    except ImportError:
        print("       [FAIL] PyBullet is NOT installed.")
        print("         -> It requires Microsoft Visual C++ Build Tools to compile on Windows.")
        print("         -> Install from: https://visualstudio.microsoft.com/visual-cpp-build-tools/")
        print("         -> Select 'Desktop development with C++', then run:")
        print("           pip install pybullet")
        return False
    except Exception as e:
        print(f"       [FAIL] PyBullet failed: {e}")
        return False


def test_spacy():
    """Verify spaCy loads the English model and processes text."""
    print("[2/4] Testing spaCy...")
    try:
        import spacy

        nlp = spacy.load("en_core_web_sm")
        doc = nlp("Pick up the red block and place it on the table.")

        tokens = [token.text for token in doc]
        entities = [(ent.text, ent.label_) for ent in doc.ents]

        assert len(tokens) > 0, "No tokens produced"
        print(f"       [OK] Model 'en_core_web_sm' loaded")
        print(f"       [OK] Tokens: {tokens[:6]}...")
        print(f"       [OK] Entities: {entities if entities else 'None (expected for this sentence)'}")
        return True
    except Exception as e:
        print(f"       [FAIL] spaCy failed: {e}")
        return False


def test_gradio():
    """Verify Gradio can create a basic interface (without launching)."""
    print("[3/4] Testing Gradio...")
    try:
        import gradio as gr

        def greet(name):
            return f"Hello, {name}! VLA environment is ready."

        demo = gr.Interface(
            fn=greet,
            inputs=gr.Textbox(label="Your Name"),
            outputs=gr.Textbox(label="Greeting"),
            title="VLA Setup Test",
        )

        assert demo is not None, "Failed to create Gradio interface"
        print("       [OK] Gradio interface created successfully")
        print("       [OK] To launch the UI, run: demo.launch()")
        return True
    except Exception as e:
        print(f"       [FAIL] Gradio failed: {e}")
        return False


def test_pillow():
    """Verify Pillow can create and manipulate an image."""
    print("[4/4] Testing Pillow...")
    try:
        from PIL import Image

        img = Image.new("RGB", (64, 64), color=(73, 109, 137))
        assert img.size == (64, 64), "Image size mismatch"
        print("       [OK] Pillow created a 64x64 test image")
        return True
    except Exception as e:
        print(f"       [FAIL] Pillow failed: {e}")
        return False


if __name__ == "__main__":
    print("=" * 55)
    print("  VLA Project - Setup Verification")
    print(f"  Python {sys.version.split()[0]}")
    print("=" * 55)
    print()

    results = {
        "PyBullet": test_pybullet(),
        "spaCy":    test_spacy(),
        "Gradio":   test_gradio(),
        "Pillow":   test_pillow(),
    }

    print()
    print("-" * 55)
    passed = sum(results.values())
    total = len(results)

    if passed == total:
        print(f"  [OK] ALL {total}/{total} TESTS PASSED")
        print("  Everything works correctly.")
    else:
        print(f"  [FAIL] {passed}/{total} tests passed")
        for name, ok in results.items():
            if not ok:
                print(f"    - {name} FAILED")
    print("-" * 55)
