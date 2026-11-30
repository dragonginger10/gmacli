"""Typer entry point for the GMA-inspired generator and renderer modules.

Examples (global options go BEFORE the subcommand):
    python cli.py                         # Full card
    python cli.py rune                    # Rune plus interpretation
    python cli.py npc                     # Names, virtue/vice, belonging
    python cli.py --plain --seed 42 scene
    python cli.py dice --count 2 --sides 6 --sides 20
    python cli.py --help

Keep generator.py, renderer.py, and data/ beside this file.
The app object is also suitable for a future console entry point: cli:app.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.text import Text

import gmacli.generator as gen
import gmacli.renderer as view

app = typer.Typer(
    name="gmacli",
    help="Generate a complete GM card or one section of it.",
    no_args_is_help=False,
    pretty_exceptions_enable=False,
)


@dataclass
class Settings:
    plain: bool = False
    no_color: bool = False
    data_dir: Path = gen.DATA_DIR
    rng: random.Random | None = None


def _run(settings, generate, render, *, uses_data=False):
    """Generate once, render once, print once; report expected data errors."""
    kwargs = {"rng": settings.rng}
    if uses_data:
        kwargs["data_dir"] = settings.data_dir
    try:
        data = generate(**kwargs)
        rendered = render(data, plain=settings.plain)
        Console(no_color=settings.no_color).print(rendered)
    except (OSError, ValueError, KeyError) as exc:
        Console(stderr=True, no_color=settings.no_color).print(
            Text(f"Error: {exc}", style="bold red")
        )
        raise typer.Exit(code=1) from None


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    plain: Annotated[
        bool,
        typer.Option("--plain", help="Use text labels instead of artwork and emoji."),
    ] = False,
    seed: Annotated[
        int | None,
        typer.Option(
            "--seed", help="Seed the random generator for reproducible results."
        ),
    ] = None,
    data_dir: Annotated[
        Path,
        typer.Option(
            "--data-dir",
            file_okay=False,
            dir_okay=True,
            help="Directory containing the JSON generator files.",
        ),
    ] = gen.DATA_DIR,
    no_color: Annotated[
        bool,
        typer.Option(
            "--no-color",
            help="Disable Rich colors; combine with --plain for text output.",
        ),
    ] = False,
):
    """Global options go before the subcommand. With no subcommand, show everything."""
    settings = Settings(
        plain=plain,
        no_color=no_color,
        data_dir=data_dir.expanduser().resolve(),
        rng=random.Random(seed),
    )
    ctx.obj = settings
    if ctx.invoked_subcommand is None:
        _run(settings, gen.generate_all, view.render_all, uses_data=True)


def _render_traits(data, *, plain=False):
    return view.render_traits(data["virtue"], data["vice"], plain=plain)


# Each tuple is (generator, renderer, needs JSON, help text).
COMMANDS = {
    "all": (gen.generate_all, view.render_all, True, "Show the complete GM card."),
    "rune": (
        gen.generate_rune,
        view.render_rune,
        True,
        "Show a rune and its interpretation.",
    ),
    "element": (
        gen.generate_element,
        view.render_element,
        True,
        "Show one of the four elements.",
    ),
    "npc": (
        gen.generate_npc,
        view.render_npc,
        True,
        "Show three names, virtue/vice, and a belonging.",
    ),
    "scene": (
        gen.generate_scene,
        view.render_scene,
        True,
        "Show location, catalyst, tags, and sensory lines.",
    ),
    "rolls": (
        gen.generate_rolls,
        view.render_rolls,
        False,
        "Show dice, difficulty, scatter, and likely odds.",
    ),
    "symbols": (
        gen.generate_symbols,
        view.render_symbols,
        True,
        "Show the rune and element together.",
    ),
    "words": (
        gen.generate_words,
        view.render_words,
        True,
        "Show a verb, adjective, and noun.",
    ),
    "names": (
        gen.generate_names,
        view.render_names,
        True,
        "Show male, female, and neutral names.",
    ),
    "traits": (gen.generate_traits, _render_traits, True, "Show a virtue and a vice."),
    "belonging": (
        gen.generate_belonging,
        view.render_belonging,
        True,
        "Show an item type with examples.",
    ),
    "senses": (
        gen.generate_senses,
        view.render_senses,
        True,
        "Show one line for each of the four senses.",
    ),
    "location": (gen.generate_location, view.render_location, True, "Show a location."),
    "catalyst": (
        gen.generate_catalyst,
        view.render_catalyst,
        True,
        "Show a leading event.",
    ),
    "difficulty": (
        gen.roll_difficulty,
        view.render_difficulty,
        False,
        "Roll a weighted difficulty from 1 to 10.",
    ),
    "scatter": (
        gen.roll_scatter,
        view.render_scatter,
        False,
        "Show an arrow direction, Crit, or Miss.",
    ),
    "odds": (
        gen.roll_likely_odds,
        view.render_likely_odds,
        False,
        "Ask three independent 25%, 50%, and 75% oracles.",
    ),
}


def _register(name, generate, render, uses_data, help_text):
    @app.command(name, help=help_text)
    def command(ctx: typer.Context):
        _run(ctx.obj, generate, render, uses_data=uses_data)


for _name, _spec in COMMANDS.items():
    _register(_name, *_spec)


@app.command("dice")
def dice_command(
    ctx: typer.Context,
    count: Annotated[
        int,
        typer.Option("--count", min=1, help="Number of rolls per die."),
    ] = 1,
    sides: Annotated[
        list[int] | None,
        typer.Option(
            "--sides",
            min=1,
            help="Die size; repeat for multiple sizes. Default: d4, d6, d8, d10, d12, d20, d100.",
        ),
    ] = None,
):
    """Roll all seven dice, or just the die sizes you select."""
    selected = gen.DICE_SIDES if sides is None else tuple(sides)
    _run(
        ctx.obj,
        lambda *, rng: gen.roll_dice(selected, count=count, rng=rng),
        view.render_dice,
    )


@app.command("tags")
def tags_command(
    ctx: typer.Context,
    count: Annotated[
        int,
        typer.Option("--count", min=1, max=12, help="Number of distinct tags to show."),
    ] = 3,
):
    """Show three distinct emoji tags by default."""
    _run(ctx.obj, lambda *, rng: gen.roll_tags(count, rng=rng), view.render_tags)
