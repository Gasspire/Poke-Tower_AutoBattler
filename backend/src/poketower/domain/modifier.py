from enum import StrEnum

from poketower.domain.pokemon_type import PokemonType


class ModifierId(StrEnum):
    """The permanent modifiers a player can own during a run."""

    EXTRA_COIN = "EXTRA_COIN"
    CHEAP_REROLL = "CHEAP_REROLL"
    EXTRA_BENCH_SLOT = "EXTRA_BENCH_SLOT"
    TYPE_DAMAGE_BOOST = "TYPE_DAMAGE_BOOST"
    TYPE_STATUS_EFFECT = "TYPE_STATUS_EFFECT"
    FREE_REROLL = "FREE_REROLL"
    EXTRA_SHOP_OFFER = "EXTRA_SHOP_OFFER"


# The types that have a status effect to unlock.
STATUS_TYPES: frozenset[PokemonType] = frozenset(
    {
        PokemonType.FIRE,
        PokemonType.ELECTRIC,
        PokemonType.POISON,
        PokemonType.ICE,
        PokemonType.PSYCHIC,
        PokemonType.GRASS,
    }
)
