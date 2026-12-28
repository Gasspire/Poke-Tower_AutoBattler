import json
from importlib.resources import files

from poketower.domain.type_chart import TypeChart


def load_type_chart() -> TypeChart:
    """Build the game's type chart from the packaged JSON file."""
    text = files("poketower.data").joinpath("type_chart.json").read_text(encoding="utf-8")
    return TypeChart(json.loads(text))
