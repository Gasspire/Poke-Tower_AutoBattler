import pytest
from pydantic import ValidationError

from poketower.api.schemas import Modifier
from poketower.domain.modifier import STATUS_TYPES, ModifierId
from poketower.domain.pokemon_type import PokemonType

UNTYPED_MODIFIERS = [
    ModifierId.EXTRA_COIN,
    ModifierId.CHEAP_REROLL,
    ModifierId.EXTRA_BENCH_SLOT,
    ModifierId.FREE_REROLL,
    ModifierId.EXTRA_SHOP_OFFER,
]


@pytest.mark.parametrize("pokemon_type", list(PokemonType))
def test_type_damage_accepts_every_type(pokemon_type: PokemonType) -> None:
    # Act
    modifier = Modifier(id=ModifierId.TYPE_DAMAGE, pokemon_type=pokemon_type)

    # Assert
    assert modifier.pokemon_type is pokemon_type


@pytest.mark.parametrize("pokemon_type", sorted(STATUS_TYPES))
def test_type_status_accepts_types_with_a_status_effect(pokemon_type: PokemonType) -> None:
    # Act
    modifier = Modifier(id=ModifierId.TYPE_STATUS, pokemon_type=pokemon_type)

    # Assert
    assert modifier.pokemon_type is pokemon_type


@pytest.mark.parametrize("pokemon_type", sorted(set(PokemonType) - STATUS_TYPES))
def test_type_status_rejects_types_without_a_status_effect(pokemon_type: PokemonType) -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match="has no status effect"):
        Modifier(id=ModifierId.TYPE_STATUS, pokemon_type=pokemon_type)


@pytest.mark.parametrize("modifier_id", [ModifierId.TYPE_DAMAGE, ModifierId.TYPE_STATUS])
def test_typed_modifiers_reject_a_missing_type(modifier_id: ModifierId) -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match="needs a Pokémon type"):
        Modifier(id=modifier_id, pokemon_type=None)


@pytest.mark.parametrize("modifier_id", UNTYPED_MODIFIERS)
def test_other_modifiers_accept_only_a_null_type(modifier_id: ModifierId) -> None:
    # Act
    modifier = Modifier(id=modifier_id, pokemon_type=None)

    # Assert
    assert modifier.pokemon_type is None
    with pytest.raises(ValidationError, match="does not take a Pokémon type"):
        Modifier(id=modifier_id, pokemon_type=PokemonType.FIRE)


def test_modifier_type_must_be_given_even_when_null() -> None:
    # Act
    with pytest.raises(ValidationError) as error:
        Modifier.model_validate({"id": "EXTRA_COIN"})

    # Assert
    [detail] = error.value.errors()
    assert detail["type"] == "missing"
    assert detail["loc"] == ("pokemon_type",)
