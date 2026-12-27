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
