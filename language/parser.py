"""
Minimal Command Parser
======================

Parses natural-language commands like:
    "move red cube left of blue sphere"
    "move green cube behind yellow sphere"
    "put red cube in front of blue sphere"

Extracts three things:
    1. object   → the thing to move      (e.g. "red cube")
    2. relation → spatial relationship    (e.g. "left of")
    3. reference → the landmark object    (e.g. "blue sphere")

Strategy:
    Pure keyword matching — no ML, no spaCy (yet).
    We look for known spatial keywords and split around them.

    This is Layer 1 (make it work). We'll swap in spaCy parsing later.
"""

import re


# ── Known spatial relations ──────────────────────────────────────
# Order matters! "in front of" must be checked BEFORE "front of"
# so the longer phrase matches first.
RELATIONS = [
    "in front of",
    "infront of",
    "in front",
    "infront",
    "front of",
    "front",
    "to the left of",
    "to the right of",
    "on top of",
    "left of",
    "right of",
    "behind",
    "above",
    "below",
    "near",
    "next to",
    "on",
]

# ── Action verbs we recognize ───────────────────────────────────
VERBS = ["move", "put", "place", "push", "drag", "set", "slide"]


def parse_command(text):
    """
    Parse a movement command from natural language.

    Args:
        text: User input string, e.g. "move red cube left of blue sphere"

    Returns:
        tuple: (object_name, relation, reference_name)
               e.g. ("red cube", "left of", "blue sphere")
        None:  if the command can't be parsed

    Examples:
        >>> parse_command("move red cube left of blue sphere")
        ('red cube', 'left of', 'blue sphere')

        >>> parse_command("put green cube behind yellow sphere")
        ('green cube', 'behind', 'yellow sphere')

        >>> parse_command("hello world")  # not a valid command
        None
    """
    # Normalize: lowercase, strip extra whitespace
    text = text.lower().strip()
    text = re.sub(r'\s+', ' ', text)  # collapse multiple spaces

    # ── Step 1: Strip the action verb from the front ─────────────
    verb_found = False
    for verb in VERBS:
        if text.startswith(verb + " "):
            text = text[len(verb):].strip()
            verb_found = True
            break
        # Also handle "move the ..." pattern
        if text.startswith(verb + " the "):
            text = text[len(verb + " the"):].strip()
            verb_found = True
            break

    if not verb_found:
        # No recognized verb — can't parse
        return None

    # ── Step 2: Find which spatial relation is in the text ───────
    matched_relation = None
    split_pos = -1

    for relation in RELATIONS:
        # Look for the relation in the remaining text
        idx = text.find(relation)
        if idx != -1:
            matched_relation = relation
            split_pos = idx
            break

    if matched_relation is None:
        # No spatial relation found
        return None

    # Normalize front aliases to "in front of" so spatial logic matches
    normalized_relation = matched_relation
    if normalized_relation in ["infront of", "infront", "in front", "front of", "front"]:
        normalized_relation = "in front of"

    # ── Step 3: Split into object and reference ──────────────────
    # Everything before the relation = object name
    # Everything after the relation  = reference name
    object_name = text[:split_pos].strip()
    reference_name = text[split_pos + len(matched_relation):].strip()

    # Remove trailing/leading "the" from names
    object_name = _strip_article(object_name)
    reference_name = _strip_article(reference_name)

    # Validate — both parts must be non-empty
    if not object_name or not reference_name:
        return None

    return (object_name, normalized_relation, reference_name)


def _strip_article(name):
    """Remove leading 'the', 'a', 'an' from an object name."""
    for article in ["the ", "a ", "an "]:
        if name.startswith(article):
            name = name[len(article):]
    return name.strip()


# ─────────────────────────────────────────────────────────────────
# Quick self-test
# ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    test_cases = [
        "move red cube left of blue sphere",
        "put the green cube behind yellow sphere",
        "place red cube in front of green cube",
        "move blue sphere to the right of red cube",
        "move red cube near green cube",
        "move red cube on top of blue sphere",
        "hello world",           # should fail
        "move",                  # should fail
        "move red cube",         # should fail (no relation)
    ]

    print("Parser Test Results:")
    print("-" * 60)
    for cmd in test_cases:
        result = parse_command(cmd)
        status = "[OK]" if result else "[--]"
        print(f"  {status}  \"{cmd}\"")
        if result:
            print(f"       -> object='{result[0]}', relation='{result[1]}', ref='{result[2]}'")
    print("-" * 60)
