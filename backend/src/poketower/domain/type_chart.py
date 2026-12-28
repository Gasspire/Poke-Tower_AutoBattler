from collections.abc import Iterable, Mapping, Sequence
from math import prod

from poketower.domain.pokemon_type import PokemonType

_VALID_MULTIPLIERS = (0, 0.5, 1, 2)


class TypeChart:
    """Effectiveness multipliers of attacking types against defending types."""

    def __init__(self, matchups: Mapping[str, Mapping[str, float]]) -> None:
        _validate_types(matchups)
        _validate_multipliers(matchups)
        self._matchups = {attacker: dict(row) for attacker, row in matchups.items()}

    def effectiveness(
        self, attack_type: PokemonType, defender_types: Sequence[PokemonType]
    ) -> float:
        """Return the product of the attack's multipliers against each of the defender's types."""
        _validate_defender(defender_types)
        row = self._matchups[attack_type]
        return prod(row[defender_type] for defender_type in defender_types)


def _validate_types(matchups: Mapping[str, Mapping[str, float]]) -> None:
    _require_all_types(matchups, "attacking type: ")
    for attacker, row in matchups.items():
        _require_all_types(row, f"matchup: {attacker} -> ")


def _require_all_types(names: Iterable[str], label: str) -> None:
    """Check that names are exactly the 15 types; label introduces the type in the message."""
    found = set(names)
    expected = {pokemon_type.value for pokemon_type in PokemonType}
    if unknown := sorted(found - expected):
        raise ValueError(f"Unknown {label}{unknown[0]}")
    if missing := sorted(expected - found):
        raise ValueError(f"Missing {label}{missing[0]}")


def _validate_multipliers(matchups: Mapping[str, Mapping[str, float]]) -> None:
    for attacker, row in matchups.items():
        for defender, multiplier in row.items():
            if multiplier not in _VALID_MULTIPLIERS:
                raise ValueError(f"Invalid multiplier for {attacker} -> {defender}: {multiplier}")


def _validate_defender(defender_types: Sequence[PokemonType]) -> None:
    is_valid = len(defender_types) in (1, 2) and len(set(defender_types)) == len(defender_types)
    if not is_valid:
        names = "/".join(defender_types) or "none"
        raise ValueError(f"A defender must have one or two distinct types, got: {names}")
