from collections import Counter
from itertools import combinations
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


@pytest.mark.parametrize(
    ("attack", "defender", "expected"),
    [
        # Single type
        ("Water", "Fire", 2),
        ("Fire", "Water", 0.5),
        ("Normal", "Ghost", 0),
        ("Normal", "Fire", 1),
        # Dual type
        ("Electric", "Water/Flying", 4),
        ("Grass", "Water/Flying", 1),
        ("Grass", "Grass/Poison", 0.25),
        ("Electric", "Rock/Ground", 0),
        ("Ground", "Fire/Flying", 0),
        # Modern chart, not Gen I
        ("Ghost", "Psychic", 2),
        ("Bug", "Poison", 0.5),
        ("Poison", "Bug", 1),
        ("Ice", "Fire", 0.5),
    ],
)
def test_real_chart_gives_the_documented_effectiveness(
    attack: str, defender: str, expected: float
) -> None:
    # Arrange
    chart = load_type_chart()
    defender_types = [PokemonType(name) for name in defender.split("/")]

    # Act
    result = chart.effectiveness(PokemonType(attack), defender_types)

    # Assert
    assert result == expected


def test_order_of_the_defender_types_does_not_matter() -> None:
    # Arrange
    chart = load_type_chart()
    cases = [
        (attacker, first, second)
        for attacker in PokemonType
        for first, second in combinations(PokemonType, 2)
    ]

    # Act
    different = [
        (attacker, first, second)
        for attacker, first, second in cases
        if chart.effectiveness(attacker, (first, second))
        != chart.effectiveness(attacker, (second, first))
    ]

    # Assert
    assert len(cases) == 15 * 105
    assert different == []


def test_every_result_is_a_possible_effectiveness_value() -> None:
    # Arrange
    chart = load_type_chart()
    defenders = [*combinations(PokemonType, 1), *combinations(PokemonType, 2)]

    # Act
    results = {
        chart.effectiveness(attacker, defender)
        for attacker in PokemonType
        for defender in defenders
    }

    # Assert
    assert results == {0, 0.25, 0.5, 1, 2, 4}
