from typing import Any

import pytest
from pydantic import BaseModel, ValidationError

from poketower.api.schemas import BossRewardRequest, BuyRequest, LineupRequest, NewRunRequest
from poketower.domain.pokemon_type import PokemonType


def new_run_payload(**changes: Any) -> dict[str, Any]:
    """Build a valid new run payload without a seed, with the given fields changed."""
    return {"trainer_name": "Red", "starter": "bulbasaur"} | changes


@pytest.mark.parametrize("starter", ["bulbasaur", "charmander", "squirtle"])
def test_new_run_accepts_each_starter_without_a_seed(starter: str) -> None:
    # Act
    request = NewRunRequest.model_validate(new_run_payload(starter=starter))

    # Assert
    assert request.starter == starter
    assert request.seed is None


@pytest.mark.parametrize("seed", [None, 0, 2**53 - 1])
def test_new_run_accepts_a_seed(seed: int | None) -> None:
    # Act
    request = NewRunRequest.model_validate(new_run_payload(seed=seed))

    # Assert
    assert request.seed == seed


def test_new_run_removes_spaces_around_the_name() -> None:
    # Act
    request = NewRunRequest.model_validate(new_run_payload(trainer_name="  Red Ash "))

    # Assert
    assert request.trainer_name == "Red Ash"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("starter", "pikachu"),
        ("seed", -1),
        ("seed", 2**53),
        ("trainer_name", ""),
        ("trainer_name", "   "),
    ],
)
def test_new_run_rejects_an_invalid_value(field: str, value: int | str) -> None:
    # Act
    with pytest.raises(ValidationError) as error:
        NewRunRequest.model_validate(new_run_payload(**{field: value}))

    # Assert
    [detail] = error.value.errors()
    assert detail["loc"] == (field,)


@pytest.mark.parametrize("offer_index", [0, 3])
def test_buy_accepts_the_limits_of_the_index(offer_index: int) -> None:
    # Act
    request = BuyRequest(offer_index=offer_index)

    # Assert
    assert request.offer_index == offer_index


@pytest.mark.parametrize("offer_index", [-1, 4])
def test_buy_rejects_an_index_out_of_range(offer_index: int) -> None:
    # Act
    with pytest.raises(ValidationError) as error:
        BuyRequest(offer_index=offer_index)

    # Assert
    [detail] = error.value.errors()
    assert detail["loc"] == ("offer_index",)


@pytest.mark.parametrize(
    "lineup",
    [["u_01", None, "u_02"], ["u_01", "u_02", "u_03", "u_04", "u_05", "u_06"]],
    ids=["three-with-a-gap", "six"],
)
def test_lineup_accepts_three_to_six_entries(lineup: list[str | None]) -> None:
    # Act
    request = LineupRequest(lineup=lineup)

    # Assert
    assert request.lineup == lineup


@pytest.mark.parametrize(("size", "error_type"), [(2, "too_short"), (7, "too_long")])
def test_lineup_rejects_a_wrong_number_of_entries(size: int, error_type: str) -> None:
    # Act
    with pytest.raises(ValidationError) as error:
        LineupRequest(lineup=[f"u_{n}" for n in range(size)])

    # Assert
    [detail] = error.value.errors()
    assert detail["loc"] == ("lineup",)
    assert detail["type"] == error_type


def test_lineup_rejects_a_repeated_uid() -> None:
    # Act / Assert
    with pytest.raises(ValidationError, match="uids must be distinct"):
        LineupRequest(lineup=["u_01", None, "u_01"])


@pytest.mark.parametrize("reward_index", [0, 2])
def test_boss_reward_choice_accepts_the_limits_without_a_type(reward_index: int) -> None:
    # Act
    request = BossRewardRequest(reward_index=reward_index)

    # Assert
    assert request.reward_index == reward_index
    assert request.pokemon_type is None


@pytest.mark.parametrize("pokemon_type", list(PokemonType))
def test_boss_reward_choice_accepts_every_type(pokemon_type: PokemonType) -> None:
    # Act
    request = BossRewardRequest.model_validate(
        {"reward_index": 2, "pokemon_type": pokemon_type.value}
    )

    # Assert
    assert request.pokemon_type is pokemon_type


@pytest.mark.parametrize(
    ("field", "value"),
    [("reward_index", -1), ("reward_index", 3), ("pokemon_type", "Steel")],
)
def test_boss_reward_choice_rejects_an_invalid_value(field: str, value: int | str) -> None:
    # Act
    with pytest.raises(ValidationError) as error:
        BossRewardRequest.model_validate({"reward_index": 0} | {field: value})

    # Assert
    [detail] = error.value.errors()
    assert detail["loc"] == (field,)


@pytest.mark.parametrize(
    ("model", "payload"),
    [
        (NewRunRequest, new_run_payload()),
        (BuyRequest, {"offer_index": 0}),
        (LineupRequest, {"lineup": ["u_01", None, None]}),
        (BossRewardRequest, {"reward_index": 0}),
    ],
)
def test_requests_reject_an_unknown_field(model: type[BaseModel], payload: dict[str, Any]) -> None:
    # Act
    with pytest.raises(ValidationError) as error:
        model.model_validate(payload | {"unknown": 1})

    # Assert
    [detail] = error.value.errors()
    assert detail["loc"] == ("unknown",)
    assert detail["type"] == "extra_forbidden"


def test_lineup_request_rejects_an_empty_uid() -> None:
    # Act
    with pytest.raises(ValidationError) as error:
        LineupRequest.model_validate({"lineup": ["u_01", "", None]})

    # Assert
    assert "string_too_short" in [detail["type"] for detail in error.value.errors()]
