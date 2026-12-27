from collections import Counter
from pathlib import Path

import pytest

from poketower.data.loader import load_type_chart
from poketower.domain.pokemon_type import PokemonType

DOCS_CHART = Path(__file__).resolve().parents[2] / "docs" / "game-design" / "type-chart.md"
MULTIPLIER_BY_SYMBOL = {"·": 1.0, "½": 0.5, "**2**": 2.0, "**0**": 0.0}


def documented_matchups() -> dict[tuple[PokemonType, PokemonType], float]:
    """Read the 15x15 table in the "Chart" section of the docs."""
    text = DOCS_CHART.read_text(encoding="utf-8")
    section = text.split("\n## Chart\n")[1].split("\n## ")[0]
    table = [line for line in section.splitlines() if line.startswith("|")]
    header, _separator, *rows = [
        [cell.strip() for cell in line.strip("|").split("|")] for line in table
    ]
    assert header[1:] == [defender.value[:3].upper() for defender in PokemonType]

    return {
        (PokemonType(name.strip("*")), defender): MULTIPLIER_BY_SYMBOL[symbol]
        for name, *symbols in rows
        for defender, symbol in zip(PokemonType, symbols, strict=True)
    }


def test_loaded_chart_matches_every_cell_of_the_docs() -> None:
    # Arrange
    expected = documented_matchups()

    # Act
    chart = load_type_chart()

    # Assert
    assert Counter(expected.values()) == {2: 37, 0.5: 40, 0: 5, 1: 143}
    actual = {
        (attacker, defender): chart.effectiveness(attacker, (defender,))
        for attacker, defender in expected
    }
    assert actual == expected


def test_loader_does_not_depend_on_the_working_directory(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # Arrange
    monkeypatch.chdir(tmp_path)

    # Act
    chart = load_type_chart()

    # Assert
    assert chart.effectiveness(PokemonType.WATER, (PokemonType.FIRE,)) == 2
