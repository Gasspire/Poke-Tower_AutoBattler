from collections.abc import Mapping, Sequence

from poketower.domain.pokemon_type import PokemonType


class TypeChart:
    """Effectiveness multipliers of attacking types against defending types."""

    def __init__(self, matchups: Mapping[str, Mapping[str, float]]) -> None:
        self._matchups = {attacker: dict(row) for attacker, row in matchups.items()}

    def effectiveness(
        self, attack_type: PokemonType, defender_types: Sequence[PokemonType]
    ) -> float:
        """Return the multiplier of an attack against a defender's types."""
        return self._matchups[attack_type][defender_types[0]]
