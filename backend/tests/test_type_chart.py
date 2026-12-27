import pytest

from poketower.domain.pokemon_type import PokemonType
from poketower.domain.type_chart import TypeChart


def neutral_matchups() -> dict[str, dict[str, float]]:
    """Build a complete chart where every matchup is x1."""
    return {
        attacker.value: {defender.value: 1 for defender in PokemonType} for attacker in PokemonType
    }


def test_effectiveness_against_a_single_type_uses_the_attacker_row() -> None:
    # Arrange
    matchups = neutral_matchups()
    matchups["Water"]["Fire"] = 2
    chart = TypeChart(matchups)

    # Act
    water_vs_fire = chart.effectiveness(PokemonType.WATER, (PokemonType.FIRE,))
    fire_vs_water = chart.effectiveness(PokemonType.FIRE, (PokemonType.WATER,))

    # Assert
    assert water_vs_fire == 2
    assert fire_vs_water == 1


def test_changing_the_source_data_does_not_change_the_chart() -> None:
    # Arrange
    matchups = neutral_matchups()
    chart = TypeChart(matchups)

    # Act
    matchups["Water"]["Fire"] = 2

    # Assert
    assert chart.effectiveness(PokemonType.WATER, (PokemonType.FIRE,)) == 1


@pytest.mark.parametrize(("flying_multiplier", "expected"), [(2, 4), (0, 0)])
def test_effectiveness_against_a_dual_type_multiplies_the_matchups(
    flying_multiplier: float, expected: float
) -> None:
    # Arrange
    matchups = neutral_matchups()
    matchups["Electric"]["Water"] = 2
    matchups["Electric"]["Flying"] = flying_multiplier
    chart = TypeChart(matchups)

    # Act
    result = chart.effectiveness(PokemonType.ELECTRIC, (PokemonType.WATER, PokemonType.FLYING))

    # Assert
    assert result == expected


@pytest.mark.parametrize(
    "defender_types",
    [
        (),
        (PokemonType.WATER, PokemonType.FLYING, PokemonType.ROCK),
        (PokemonType.ROCK, PokemonType.ROCK),
    ],
    ids=["no types", "three types", "same type twice"],
)
def test_effectiveness_rejects_an_invalid_defender(
    defender_types: tuple[PokemonType, ...],
) -> None:
    # Arrange
    chart = TypeChart(neutral_matchups())

    # Act / Assert
    with pytest.raises(ValueError, match="defender"):
        chart.effectiveness(PokemonType.WATER, defender_types)


def test_chart_rejects_a_missing_attacking_type() -> None:
    # Arrange
    matchups = neutral_matchups()
    del matchups["Water"]

    # Act / Assert
    with pytest.raises(ValueError, match="Missing attacking type: Water"):
        TypeChart(matchups)


def test_chart_rejects_a_missing_defending_type() -> None:
    # Arrange
    matchups = neutral_matchups()
    del matchups["Water"]["Fire"]

    # Act / Assert
    with pytest.raises(ValueError, match="Missing matchup: Water -> Fire"):
        TypeChart(matchups)


def test_chart_rejects_an_unknown_attacking_type() -> None:
    # Arrange
    matchups = neutral_matchups()
    matchups["Steel"] = dict(matchups["Water"])

    # Act / Assert
    with pytest.raises(ValueError, match="Unknown attacking type: Steel"):
        TypeChart(matchups)


def test_chart_rejects_an_unknown_defending_type() -> None:
    # Arrange
    matchups = neutral_matchups()
    matchups["Water"]["Steel"] = 1

    # Act / Assert
    with pytest.raises(ValueError, match="Unknown matchup: Water -> Steel"):
        TypeChart(matchups)


@pytest.mark.parametrize("multiplier", [4, 0.25, -1, 3])
def test_chart_rejects_an_invalid_multiplier(multiplier: float) -> None:
    # Arrange
    matchups = neutral_matchups()
    matchups["Water"]["Fire"] = multiplier

    # Act / Assert
    with pytest.raises(ValueError, match="Water -> Fire"):
        TypeChart(matchups)
