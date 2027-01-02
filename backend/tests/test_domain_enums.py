from enum import StrEnum

import pytest

from poketower.domain.battle import BattleWinner, EnemyType, Side, StatusEffect
from poketower.domain.modifier import STATUS_TYPES, ModifierId
from poketower.domain.pokemon_type import PokemonType


@pytest.mark.parametrize(
    ("enum", "expected"),
    [
        (Side, ["PLAYER", "ENEMY"]),
        (BattleWinner, ["PLAYER", "ENEMY", "DRAW"]),
        (EnemyType, ["TRAINER", "BOSS"]),
        (StatusEffect, ["BURN", "PARALYSIS", "POISON", "FREEZE", "CONFUSION", "SLEEP"]),
        (
            ModifierId,
            [
                "EXTRA_COIN",
                "CHEAP_REROLL",
                "EXTRA_BENCH_SLOT",
                "TYPE_DAMAGE_BOOST",
                "TYPE_STATUS_EFFECT",
                "FREE_REROLL",
                "EXTRA_SHOP_OFFER",
            ],
        ),
    ],
)
def test_enum_has_exact_names_and_values(enum: type[StrEnum], expected: list[str]) -> None:
    # Act
    members = [(member.name, member.value) for member in enum]

    # Assert
    assert members == [(name, name) for name in expected]


def test_status_types_are_the_six_types_with_a_status_effect() -> None:
    # Arrange
    expected = {
        PokemonType.FIRE,
        PokemonType.ELECTRIC,
        PokemonType.POISON,
        PokemonType.ICE,
        PokemonType.PSYCHIC,
        PokemonType.GRASS,
    }

    # Act / Assert
    assert expected == STATUS_TYPES
