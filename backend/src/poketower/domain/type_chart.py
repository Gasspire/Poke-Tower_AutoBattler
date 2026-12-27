from collections.abc import Mapping, Sequence
from math import prod

from poketower.domain.pokemon_type import PokemonType


class TypeChart:
    """Effectiveness multipliers of attacking types against defending types."""

    def __init__(self, matchups: Mapping[str, Mapping[str, float]]) -> None:
        self._matchups = {attacker: dict(row) for attacker, row in matchups.items()}

    def effectiveness(
        self, attack_type: PokemonType, defender_types: Sequence[PokemonType]
    ) -> float:
        """Return the product of the attack's multipliers against each of the defender's types."""
        _validate_defender(defender_types)
        row = self._matchups[attack_type]
        return prod(row[defender_type] for defender_type in defender_types)


def _validate_defender(defender_types: Sequence[PokemonType]) -> None:
    is_valid = len(defender_types) in (1, 2) and len(set(defender_types)) == len(defender_types)
    if not is_valid:
        names = "/".join(defender_types) or "none"
        raise ValueError(f"A defender must have one or two distinct types, got: {names}")
