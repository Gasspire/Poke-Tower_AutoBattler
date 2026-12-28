from poketower.domain.pokemon_type import PokemonType


def test_pokemon_type_has_exactly_the_15_types_of_the_game() -> None:
    # Arrange
    expected = [
        "Normal",
        "Fire",
        "Water",
        "Electric",
        "Grass",
        "Ice",
        "Fighting",
        "Poison",
        "Ground",
        "Flying",
        "Psychic",
        "Bug",
        "Rock",
        "Ghost",
        "Dragon",
    ]

    # Act
    values = [pokemon_type.value for pokemon_type in PokemonType]

    # Assert
    assert values == expected
