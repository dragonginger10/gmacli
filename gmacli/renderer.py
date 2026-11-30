"""Composable Rich renderers for generator.py's results.

Every public render_* function returns a renderable: it never prints or rolls.
Use Console().print(render_all(generate_all())), or print a single section.
plain=True replaces emoji, rune/element art, and Unicode separators with text.
Rich still controls color; use Console(no_color=True) when you want no colors.
"""

from __future__ import annotations

from rich import box
from rich.align import Align
from rich.cells import cell_len
from rich.console import Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

ELEMENT_STYLES = {
    "Air": "bold white",
    "Fire": "bold red",
    "Earth": "bold green",
    "Water": "bold blue",
}
ANSWER_STYLES = {
    "Yes!": "bold bright_green",
    "Yes": "green",
    "No": "red",
    "No!": "bold bright_red",
}
SENSE_LABELS = {
    "see": "SEE",
    "hear": "HEAR",
    "feel": "FEEL",
    "smell_taste": "SMELL/TASTE",
}
SENSE_ICONS = {"see": "👀", "hear": "👂", "feel": "✋", "smell_taste": "👃"}
DICE_ORDER = ("d4", "d6", "d8", "d10", "d12", "d20", "d100")


def _center(text, style=""):
    # Center the block, not each artwork line. Text treats data literally,
    # so brackets in data can never accidentally become Rich markup.
    return Align.center(Text(str(text), style=style, justify="left"))


def _sections(*sections):
    """Separate sections with one blank line."""
    items = []
    for section in sections:
        if items:
            items.append(Text(""))
        items.append(section)
    return Group(*items)


class _LabeledRow:
    def __init__(self, labels, values, header_styles, value_styles):
        self.labels = tuple(labels)
        self.values = tuple(str(value) for value in values)
        self.header_styles = tuple(header_styles)
        self.value_styles = tuple(value_styles)
        if not self.labels or len(self.labels) != len(self.values):
            raise ValueError("A labeled row needs matching nonempty labels and values.")
        if len(self.header_styles) != len(self.labels) or len(self.value_styles) != len(
            self.labels
        ):
            raise ValueError("Each column needs a header style and a value style.")

    def __rich_console__(self, console, options):
        min_column = max(8, max(cell_len(label) for label in self.labels))
        if options.max_width < len(self.labels) * (min_column + 2):
            # Keep all information visible instead of truncating narrow columns.
            yield Group(
                *(
                    Group(_center(label, hs), _center(value, vs))
                    for label, value, hs, vs in zip(
                        self.labels, self.values, self.header_styles, self.value_styles
                    )
                )
            )
            return
        table = Table(box=None, expand=True, padding=(0, 1))
        for label, style in zip(self.labels, self.header_styles):
            table.add_column(
                label, justify="center", ratio=1, header_style=style, overflow="fold"
            )
        table.add_row(
            *(
                Text(value, style=style, justify="center", overflow="fold")
                for value, style in zip(self.values, self.value_styles)
            )
        )
        yield table


def labeled_row(labels, values, header_style="bold cyan", value_style="bold"):
    labels = tuple(labels)
    return _LabeledRow(
        labels, values, [header_style] * len(labels), [value_style] * len(labels)
    )


class _SideBySide:
    def __init__(self, left, right, min_width=52):
        self.left, self.right, self.min_width = left, right, min_width

    def __rich_console__(self, console, options):
        if options.max_width < self.min_width:
            yield _sections(self.left, self.right)
            return
        table = Table.grid(expand=True, padding=(0, 2))
        table.add_column(ratio=1, vertical="middle")
        table.add_column(ratio=1, vertical="middle")
        table.add_row(self.left, self.right)
        yield table


class _Artwork:
    def __init__(self, item, style, plain):
        self.item, self.style, self.plain = item, style, plain

    def __rich_console__(self, console, options):
        name = self.item["name"]
        if self.plain:
            yield _center(name, self.style)
            return
        art = self.item.get("art")
        if art:
            if max(cell_len(line) for line in art) > options.max_width:
                # A name is better than cropped or wrapped rune art.
                yield _center(name, self.style)
                return
            heading = "\n".join(art)
        else:
            heading = self.item.get("symbol", name)
        yield Align.center(
            Text(heading, style=self.style, justify="left", no_wrap=True)
        )
        if heading != name:
            yield _center(name, self.style)


# Individual story and character sections.


def render_words(words, *, plain=False):
    return labeled_row(
        ("VERB", "ADJECTIVE", "NOUN"),
        (words["verb"], words["adjective"], words["noun"]),
    )


def render_names(names, *, plain=False):
    return labeled_row(
        ("MALE", "FEMALE", "NEUTRAL"),
        (names["male"], names["female"], names["neutral"]),
        "bold green",
    )


def render_traits(virtue, vice, *, plain=False):
    return _LabeledRow(
        ("VIRTUE", "VICE"),
        (virtue, vice),
        ("bold green", "bold red"),
        ("green", "red"),
    )


def render_belonging(belonging, *, plain=False):
    dash = " - " if plain else " — "
    separator = " / " if plain else " · "
    text = Text.assemble(
        (belonging["type"], "bold"),
        (dash, "dim"),
        (separator.join(belonging["examples"]), "dim italic"),
    )
    text.justify = "center"
    return Group(_center("BELONGING", "bold blue"), Align.center(text))


def render_senses(sensory, *, plain=False):
    labels = SENSE_LABELS if plain else SENSE_ICONS
    table = Table.grid(padding=(0, 2))
    table.add_column(no_wrap=True)
    table.add_column(overflow="fold")
    for key, label in labels.items():
        table.add_row(
            Text(label, style="bold magenta"), Text(sensory[key], overflow="fold")
        )
    return Align.center(table)


def render_location(location, *, plain=False):
    return labeled_row(("LOCATION",), (location,), "bold yellow")


def render_catalyst(catalyst, *, plain=False):
    return labeled_row(("CATALYST",), (catalyst,), "bold red", "italic")


def render_tags(tags, *, plain=False, show_names=False):
    """Three emoji in a line by default; labels are optional."""
    if plain:
        values = [label for _, label in tags]
    elif show_names:
        values = [f"{icon} {label}" for icon, label in tags]
    else:
        values = [icon for icon, _ in tags]
    text = Text("     ".join(values), style="bold", justify="center")
    return Align.center(text)


# Individual numeric/oracle sections.


def render_dice(dice, *, plain=False):
    ordered = [die for die in DICE_ORDER if die in dice]
    ordered.extend(die for die in dice if die not in DICE_ORDER)
    if not ordered:
        return _center("No dice selected.", "dim")
    values = [", ".join(str(roll) for roll in dice[die]) for die in ordered]
    return labeled_row(ordered, values, "bold yellow", "")


def render_difficulty(difficulty, *, plain=False):
    return _center(f"Difficulty: {difficulty} / 10", "bold yellow")


def render_scatter(scatter, *, plain=False):
    symbol, label = scatter
    result = label if plain else f"{symbol} {label}"
    return _center(f"Scatter: {result}", "bold magenta")


def render_likely_odds(odds, *, plain=False):
    odds = tuple(odds)
    return _LabeledRow(
        [f"{label} {chance}%" for label, chance, _ in odds],
        [answer for _, _, answer in odds],
        ["bold"] * len(odds),
        [ANSWER_STYLES[answer] for _, _, answer in odds],
    )


# Symbol sections: the full layout shares one interpretation below both drawings.


def render_rune_heading(rune, *, plain=False):
    return _Artwork(rune, "bold cyan", plain)


def render_rune_interpretation(rune, *, plain=False):
    return Align.center(
        Panel(
            Text(rune["interpretation"]),
            title=Text(
                f"{rune['name']} — Interpretation"
                if not plain
                else f"{rune['name']} - Interpretation"
            ),
            border_style="cyan",
            box=box.ASCII if plain else box.ROUNDED,
            padding=(1, 2),
            width=72,
        )
    )


def render_rune(rune, *, plain=False):
    return _sections(
        render_rune_heading(rune, plain=plain),
        render_rune_interpretation(rune, plain=plain),
    )


def render_element(element, *, plain=False):
    return _Artwork(element, ELEMENT_STYLES.get(element["name"], "bold"), plain)


# Composite sections for subcommands or the complete card.


def render_npc(npc, *, plain=False):
    return _sections(
        render_names(npc["names"], plain=plain),
        render_traits(npc["virtue"], npc["vice"], plain=plain),
        render_belonging(npc["belonging"], plain=plain),
    )


def render_scene(scene, *, plain=False):
    row = _LabeledRow(
        ("LOCATION", "CATALYST"),
        (scene["location"], scene["catalyst"]),
        ("bold yellow", "bold red"),
        ("bold", "italic"),
    )
    return _sections(
        row,
        render_tags(scene["tags"], plain=plain),
        render_senses(scene["senses"], plain=plain),
    )


def render_rolls(rolls, *, plain=False):
    return _sections(
        render_dice(rolls["dice"], plain=plain),
        _SideBySide(
            render_difficulty(rolls["difficulty"], plain=plain),
            render_scatter(rolls["scatter"], plain=plain),
        ),
        render_likely_odds(rolls["odds"], plain=plain),
    )


def render_symbols(symbols, *, plain=False):
    return _sections(
        _SideBySide(
            render_rune_heading(symbols["rune"], plain=plain),
            render_element(symbols["element"], plain=plain),
        ),
        render_rune_interpretation(symbols["rune"], plain=plain),
    )


def render_all(card, *, plain=False):
    """Full layout: words, scene, NPC, dice/oracles, rune + element."""
    return _sections(
        render_words(card["words"], plain=plain),
        render_scene(card["scene"], plain=plain),
        render_npc(card["npc"], plain=plain),
        render_rolls(card["rolls"], plain=plain),
        render_symbols(card["symbols"], plain=plain),
    )
