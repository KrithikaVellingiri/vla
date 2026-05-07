# VLA Simulation Project

Minimal Vision-Language-Action development environment for CPU-only laptops.

## Quick Setup

```bash
# 1. Navigate to the project
cd vla_project

# 2. Create virtual environment
python -m venv venv

# 3. Activate it
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# Windows (CMD):
venv\Scripts\activate.bat

# 4. Install dependencies
pip install -r requirements.txt

# 5. Download spaCy English model
python -m spacy download en_core_web_sm

# 6. Run the verification test
python test_setup.py
```

## Expected Output

```
=======================================================
  VLA Project - Setup Verification
  Python 3.x.x
=======================================================

[1/3] Testing PyBullet...
       ✔ PyBullet connected (client=0)
       ✔ Plane loaded (id=0)
       ✔ PyBullet disconnected cleanly
[2/3] Testing spaCy...
       ✔ Model 'en_core_web_sm' loaded
       ✔ Tokens: ['Pick', 'up', 'the', 'red', 'block', 'and']...
       ✔ Entities: None (expected for this sentence)
[3/3] Testing Gradio...
       ✔ Gradio interface created successfully
       ✔ To launch the UI, run: demo.launch()
[bonus] Testing Pillow...
       ✔ Pillow created a 64x64 test image

-------------------------------------------------------
  ✔ ALL 4/4 TESTS PASSED
  Everything works correctly.
-------------------------------------------------------
```

## Folder Structure

```
vla_project/
├── venv/               # Virtual environment (git-ignored)
├── requirements.txt    # Project dependencies
├── test_setup.py       # Setup verification script
└── README.md           # This file
```

## Dependencies

| Package   | Purpose                          |
|-----------|----------------------------------|
| pybullet  | Physics simulation engine        |
| gradio    | Web UI for interaction           |
| spacy     | Natural language processing      |
| pillow    | Image processing                 |
