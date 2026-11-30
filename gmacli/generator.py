"""GMA-inspired generators. Standard library only; no printing or Rich imports.

Place the JSON files in data/ beside this module. Every file-backed function
accepts data_dir=Path(...), and every random function accepts rng=random.Random(...).
Files are loaded lazily, so a rune command does not generate or load NPC data.
Call clear_data_cache() after editing a JSON file in a long-running process.
"""

from __future__ import annotations

import copy
import json
import random
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
DICE_SIDES = (4, 6, 8, 10, 12, 20, 100)
DIFFICULTY_VALUES = tuple(range(1, 11))
DIFFICULTY_WEIGHTS = (1, 4, 10, 15, 20, 20, 15, 10, 4, 1)
ODDS = (("UNLIKELY", 25), ("EVEN", 50), ("LIKELY", 75))
SCATTER_FACES = (
    ("↑", "North"),
    ("↗", "North-East"),
    ("→", "East"),
    ("↘", "South-East"),
    ("↓", "South"),
    ("↙", "South-West"),
    ("←", "West"),
    ("↖", "North-West"),
    ("★", "Crit"),
    ("—", "Miss"),
)
TAG_SYMBOLS = (
    ("👑", "Power"),
    ("💀", "Death"),
    ("💰", "Wealth"),
    ("🔑", "Secret"),
    ("🏹", "Conflict"),
    ("🎭", "Deception"),
    ("📜", "Knowledge"),
    ("🌙", "Mystery"),
    ("🔥", "Danger"),
    ("💔", "Loss"),
    ("🐉", "Monster"),
    ("🌲", "Nature"),
)


@lru_cache(maxsize=64)
def _load_file(path: Path):
    try:
        with path.open(encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            f"Missing generator data: {path}. Put the bundled JSON files in "
            "data/ beside generator.py, or pass data_dir=your_data_directory."
        ) from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {path}: {exc}") from exc


def _load(filename, data_dir):
    return _load_file((Path(data_dir).expanduser() / filename).resolve())


def _pick(pool, rng=None):
    if not isinstance(pool, (list, tuple)) or not pool:
        raise ValueError("A generator pool must be a nonempty list or tuple.")
    source = rng if rng is not None else random
    # Selected objects may be modified by callers without changing the cache.
    return copy.deepcopy(source.choice(pool))


def clear_data_cache():
    """Reload JSON files on the next generation call."""
    _load_file.cache_clear()


def generate_verb(*, rng=None, data_dir=DATA_DIR):
    return _pick(_load("verbs.json", data_dir), rng)


def generate_adjective(*, rng=None, data_dir=DATA_DIR):
    return _pick(_load("adjectives.json", data_dir), rng)


def generate_noun(*, rng=None, data_dir=DATA_DIR):
    return _pick(_load("nouns.json", data_dir), rng)


def generate_words(*, rng=None, data_dir=DATA_DIR):
    return {
        "verb": generate_verb(rng=rng, data_dir=data_dir),
        "adjective": generate_adjective(rng=rng, data_dir=data_dir),
        "noun": generate_noun(rng=rng, data_dir=data_dir),
    }


def generate_names(*, rng=None, data_dir=DATA_DIR):
    pools = _load("names.json", data_dir)
    return {key: _pick(pools[key], rng) for key in ("male", "female", "neutral")}


def generate_traits(*, rng=None, data_dir=DATA_DIR):
    pools = _load("virtues_vices.json", data_dir)
    return {
        "virtue": _pick(pools["virtues"], rng),
        "vice": _pick(pools["vices"], rng),
    }


def generate_belonging(*, rng=None, data_dir=DATA_DIR):
    """Return one category with its entire examples list."""
    return _pick(_load("belongings.json", data_dir), rng)


def generate_senses(*, rng=None, data_dir=DATA_DIR):
    pools = _load("senses.json", data_dir)
    return {
        key: _pick(pools[key], rng) for key in ("see", "hear", "feel", "smell_taste")
    }


def generate_location(*, rng=None, data_dir=DATA_DIR):
    return _pick(_load("locations.json", data_dir), rng)


def generate_catalyst(*, rng=None, data_dir=DATA_DIR):
    return _pick(_load("catalysts.json", data_dir), rng)


def generate_rune(*, rng=None, data_dir=DATA_DIR):
    return _pick(_load("runes.json", data_dir), rng)


def generate_element(*, rng=None, data_dir=DATA_DIR):
    return _pick(_load("elements.json", data_dir), rng)


def roll_dice(sides=DICE_SIDES, count=1, *, rng=None):
    """Return {'d4': [roll], ...}; count controls rolls per die."""
    sides = tuple(sides)
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        raise ValueError("count must be a positive integer.")
    if any(isinstance(s, bool) or not isinstance(s, int) or s < 1 for s in sides):
        raise ValueError("Every die must have a positive integer number of sides.")
    if len(set(sides)) != len(sides):
        raise ValueError("Die sizes must be unique; use count for multiple rolls.")
    source = rng if rng is not None else random
    return {f"d{s}": [source.randint(1, s) for _ in range(count)] for s in sides}


def roll_difficulty(*, rng=None):
    source = rng if rng is not None else random
    return source.choices(DIFFICULTY_VALUES, weights=DIFFICULTY_WEIGHTS, k=1)[0]


def roll_scatter(*, rng=None):
    """Return (symbol, label). All ten results are equally likely."""
    return _pick(SCATTER_FACES, rng)


def ask_oracle(yes_chance, *, rng=None):
    """d100 oracle; the extreme fifth of each side gives Yes! or No!.

    At 25%: Yes! 1-5, Yes 6-25, No 26-85, No! 86-100.
    At 50%: Yes! 1-10, Yes 11-50, No 51-90, No! 91-100.
    At 75%: Yes! 1-15, Yes 16-75, No 76-95, No! 96-100.
    """
    if (
        isinstance(yes_chance, bool)
        or not isinstance(yes_chance, int)
        or not 0 <= yes_chance <= 100
    ):
        raise ValueError("yes_chance must be an integer between 0 and 100.")
    source = rng if rng is not None else random
    roll = source.randint(1, 100)
    if roll <= yes_chance:
        return "Yes!" if roll * 5 <= yes_chance else "Yes"
    no_chance = 100 - yes_chance
    return "No!" if (100 - roll) * 5 < no_chance else "No"


def roll_likely_odds(*, rng=None):
    """Return three (label, chance, answer) tuples using separate rolls."""
    return [(label, chance, ask_oracle(chance, rng=rng)) for label, chance in ODDS]


def roll_tags(count=3, *, rng=None):
    """Return distinct (emoji, label) tuples, not tag artwork."""
    if (
        isinstance(count, bool)
        or not isinstance(count, int)
        or not 1 <= count <= len(TAG_SYMBOLS)
    ):
        raise ValueError(f"count must be between 1 and {len(TAG_SYMBOLS)}.")
    source = rng if rng is not None else random
    return source.sample(TAG_SYMBOLS, count)


# Composite generators return exactly the data their matching renderers need.


def generate_npc(*, rng=None, data_dir=DATA_DIR):
    return {
        "names": generate_names(rng=rng, data_dir=data_dir),
        **generate_traits(rng=rng, data_dir=data_dir),
        "belonging": generate_belonging(rng=rng, data_dir=data_dir),
    }


def generate_scene(*, rng=None, data_dir=DATA_DIR):
    return {
        "location": generate_location(rng=rng, data_dir=data_dir),
        "catalyst": generate_catalyst(rng=rng, data_dir=data_dir),
        "tags": roll_tags(rng=rng),
        "senses": generate_senses(rng=rng, data_dir=data_dir),
    }


def generate_rolls(*, rng=None):
    return {
        "dice": roll_dice(rng=rng),
        "difficulty": roll_difficulty(rng=rng),
        "scatter": roll_scatter(rng=rng),
        "odds": roll_likely_odds(rng=rng),
    }


def generate_symbols(*, rng=None, data_dir=DATA_DIR):
    return {
        "rune": generate_rune(rng=rng, data_dir=data_dir),
        "element": generate_element(rng=rng, data_dir=data_dir),
    }


def generate_all(*, rng=None, data_dir=DATA_DIR):
    """Generate once; renderers never reroll these values."""
    return {
        "words": generate_words(rng=rng, data_dir=data_dir),
        "scene": generate_scene(rng=rng, data_dir=data_dir),
        "npc": generate_npc(rng=rng, data_dir=data_dir),
        "rolls": generate_rolls(rng=rng),
        "symbols": generate_symbols(rng=rng, data_dir=data_dir),
    }
