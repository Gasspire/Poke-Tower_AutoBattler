"""The models exchanged between the API and the UI."""

from typing import Self

from pydantic import BaseModel, ConfigDict, model_validator

from poketower.domain.modifier import STATUS_TYPES, ModifierId
from poketower.domain.pokemon_type import PokemonType

_TYPED_MODIFIERS = frozenset({ModifierId.TYPE_DAMAGE, ModifierId.TYPE_STATUS})


class _Contract(BaseModel):
    """Base of every contract model: read-only, with all fields required in the output schema."""

    model_config = ConfigDict(frozen=True, json_schema_serialization_defaults_required=True)


class Modifier(_Contract):
    """A permanent modifier, with a Pokémon type only when its id needs one."""

    id: ModifierId
    pokemon_type: PokemonType | None

    @model_validator(mode="after")
    def _check_type_matches_id(self) -> Self:
        if self.id not in _TYPED_MODIFIERS:
            if self.pokemon_type is not None:
                raise ValueError(f"{self.id} does not take a Pokémon type")
            return self
        if self.pokemon_type is None:
            raise ValueError(f"{self.id} needs a Pokémon type")
        if self.id is ModifierId.TYPE_STATUS and self.pokemon_type not in STATUS_TYPES:
            raise ValueError(f"{self.pokemon_type} has no status effect")
        return self
