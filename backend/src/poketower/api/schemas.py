"""The models exchanged between the API and the UI."""

from enum import StrEnum
from itertools import pairwise
from typing import Annotated, Literal, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from poketower.domain.battle import BattleWinner, EnemyType, Side, StatusEffect
from poketower.domain.modifier import STATUS_TYPES, ModifierId
from poketower.domain.pokemon_type import PokemonType

_Count = Annotated[int, Field(ge=0)]
_NonEmptyStr = Annotated[str, Field(min_length=1)]
# The upper limit is the largest integer that JavaScript reads exactly.
_Seed = Annotated[int, Field(ge=0, le=2**53 - 1)]
_MAX_LIVES = 3
_LAST_FLOOR = 50
_FLOORS_PER_BOSS = 10
_Lives = Annotated[int, Field(ge=0, le=_MAX_LIVES)]
_MaxHp = Annotated[int, Field(ge=1)]
_Slot = Annotated[int, Field(ge=0, le=5)]


def _check_effectiveness(value: float) -> float:
    if value not in (0, 0.25, 0.5, 1, 2, 4):
        raise ValueError("effectiveness must be 0, 0.25, 0.5, 1, 2 or 4")
    return value


# Literal does not allow floats, so the values are checked here and added to the schema by hand.
_Effectiveness = Annotated[
    float,
    AfterValidator(_check_effectiveness),
    Field(json_schema_extra={"enum": [0, 0.25, 0.5, 1, 2, 4]}),
]


class RunScreen(StrEnum):
    """The screen the player is on."""

    LINEUP = "LINEUP"
    BOSS_BENCH_OVERFLOW = "BOSS_BENCH_OVERFLOW"
    BOSS_REWARD = "BOSS_REWARD"
    VICTORY = "VICTORY"
    GAME_OVER = "GAME_OVER"


# The screens shown after a boss, while the run is still on its floor.
_BOSS_SCREENS = (RunScreen.BOSS_BENCH_OVERFLOW, RunScreen.BOSS_REWARD)


def _check_lives_match_screen(lives: int, screen: RunScreen) -> None:
    if (lives == 0) != (screen is RunScreen.GAME_OVER):
        raise ValueError("lives must be 0 on GAME_OVER and only there")


class RewardKind(StrEnum):
    """The three kinds of card proposed after a boss."""

    LIFE = "LIFE"
    STATUS = "STATUS"
    MODIFIER = "MODIFIER"


class _Contract(BaseModel):
    """Base of every contract model: read-only, with all fields required in the output schema."""

    model_config = ConfigDict(frozen=True, json_schema_serialization_defaults_required=True)


class _Request(_Contract):
    """Base of every request: an unknown field is an error, so a typo fails at once."""

    model_config = ConfigDict(extra="forbid")


class Modifier(_Contract):
    """A permanent modifier, with a Pokémon type only when its id needs one.

    TYPE_DAMAGE_BOOST has no type while it is a card: the player chooses it when picking the card.
    """

    id: ModifierId
    pokemon_type: PokemonType | None

    @model_validator(mode="after")
    def _check_type_matches_id(self) -> Self:
        match self.id:
            case ModifierId.TYPE_DAMAGE_BOOST:
                pass
            case ModifierId.TYPE_STATUS_EFFECT:
                if self.pokemon_type is None:
                    raise ValueError(f"{self.id} needs a Pokémon type")
                if self.pokemon_type not in STATUS_TYPES:
                    raise ValueError(f"{self.pokemon_type} has no status effect")
            case _:
                if self.pokemon_type is not None:
                    raise ValueError(f"{self.id} does not take a Pokémon type")
        return self


def _without_chosen_type(modifier: Modifier) -> Modifier:
    """Return the modifier as it appears on a card, where TYPE_DAMAGE_BOOST has no type yet."""
    if modifier.id is ModifierId.TYPE_DAMAGE_BOOST:
        return Modifier(id=modifier.id, pokemon_type=None)
    return modifier


class BossReward(_Contract):
    """One of the cards proposed after a boss."""

    index: Annotated[int, Field(ge=0, le=2)]
    kind: RewardKind
    available: bool
    modifier: Modifier | None

    @model_validator(mode="after")
    def _check_modifier_matches_kind(self) -> Self:
        modifier_id = self.modifier.id if self.modifier else None
        match self.kind:
            case RewardKind.LIFE:
                if modifier_id is not None:
                    raise ValueError("a LIFE reward has no modifier")
            case RewardKind.STATUS:
                if modifier_id is not ModifierId.TYPE_STATUS_EFFECT:
                    raise ValueError("a STATUS reward needs a TYPE_STATUS_EFFECT modifier")
            case RewardKind.MODIFIER:
                if modifier_id in (None, ModifierId.TYPE_STATUS_EFFECT):
                    raise ValueError("a MODIFIER reward needs a generic modifier")
                if self.modifier and self.modifier.pokemon_type is not None:
                    raise ValueError("the player chooses the type of a TYPE_DAMAGE_BOOST card")
        return self


class EnemySlot(_Contract):
    """One Pokémon of the enemy team."""

    species_id: _NonEmptyStr
    is_shiny: bool


class NextEnemy(_Contract):
    """The enemy team of the current floor, with null for the empty slots."""

    type: EnemyType
    slots: Annotated[list[EnemySlot | None], Field(min_length=6, max_length=6)]

    @model_validator(mode="after")
    def _check_team_is_not_empty(self) -> Self:
        if not any(self.slots):
            raise ValueError("an enemy team needs at least one Pokémon")
        return self

    @model_validator(mode="after")
    def _check_boss_fills_every_slot(self) -> Self:
        if self.type is not EnemyType.BOSS:
            return self
        species = {slot.species_id if slot else None for slot in self.slots}
        if None in species:
            raise ValueError("a boss occupies all 6 slots")
        if len(species) > 1:
            raise ValueError("a boss has the same species in every slot")
        return self


class LineupUnit(_Contract):
    """One Pokémon of the player's team."""

    uid: _NonEmptyStr
    species_id: _NonEmptyStr
    is_shiny: bool
    pending_evolution: bool


class BenchStack(_Contract):
    """Identical copies that share one bench slot."""

    stack_id: _NonEmptyStr
    species_id: _NonEmptyStr
    is_shiny: bool
    uids: Annotated[list[_NonEmptyStr], Field(min_length=1)]
    pending_evolution: bool

    @model_validator(mode="after")
    def _check_uids_are_distinct(self) -> Self:
        if len(set(self.uids)) != len(self.uids):
            raise ValueError("uids must be distinct")
        return self


class ShopOffer(_Contract):
    """One Pokémon for sale in the store."""

    index: Annotated[int, Field(ge=0, le=3)]
    species_id: _NonEmptyStr
    cost: Annotated[int, Field(ge=1)]
    sold: bool


class RunStats(_Contract):
    """The totals of the run, shown when it ends."""

    battles_won: _Count
    battles_lost: _Count
    rerolls_used: _Count
    merges_done: _Count


class RunState(_Contract):
    """What the player may see of a run. The engine keeps its own full state."""

    id: _NonEmptyStr
    trainer_name: _NonEmptyStr
    screen: RunScreen
    stage: Annotated[int, Field(ge=1, le=5)]
    seed: _Seed
    floor: Annotated[int, Field(ge=1, le=_LAST_FLOOR)]
    lives: _Lives
    coins: _Count
    win_streak: _Count
    max_tier: Annotated[int, Field(ge=2, le=5)]
    active_lineup_slots: Annotated[int, Field(ge=3, le=6)]
    bench_capacity: Annotated[int, Field(ge=4)]
    lineup: list[LineupUnit | None]
    bench: list[BenchStack]
    modifiers: list[Modifier]
    shop_offers: list[ShopOffer]
    reroll_cost: _Count
    shop_locked: bool
    next_enemy: NextEnemy | None
    defeated_bosses: list[_NonEmptyStr]
    pending_boss_rewards: list[BossReward]
    stats: RunStats

    @model_validator(mode="after")
    def _check_team_sizes(self) -> Self:
        if len(self.lineup) != self.active_lineup_slots:
            raise ValueError("lineup must have one entry per active slot")
        if len(self.bench) > self.bench_capacity:
            raise ValueError("bench has more stacks than its capacity")
        return self

    @model_validator(mode="after")
    def _check_uids_are_distinct(self) -> Self:
        uids = [unit.uid for unit in self.lineup if unit]
        uids += [uid for stack in self.bench for uid in stack.uids]
        if len(set(uids)) != len(uids):
            raise ValueError("uids must be distinct across lineup and bench")
        return self

    @model_validator(mode="after")
    def _check_bench_stacks(self) -> Self:
        if len({stack.stack_id for stack in self.bench}) != len(self.bench):
            raise ValueError("stack ids must be distinct")
        # Shiny copies never merge again, so they do not have to share a stack.
        mergeable = [stack.species_id for stack in self.bench if not stack.is_shiny]
        if len(set(mergeable)) != len(mergeable):
            raise ValueError("identical copies must share one bench stack")
        return self

    @model_validator(mode="after")
    def _check_shop_offers(self) -> Self:
        has_extra_offer = any(
            modifier.id is ModifierId.EXTRA_SHOP_OFFER for modifier in self.modifiers
        )
        max_offers = 4 if has_extra_offer else 3
        if len(self.shop_offers) > max_offers:
            raise ValueError(f"at most {max_offers} store offers are allowed")
        if len({offer.index for offer in self.shop_offers}) != len(self.shop_offers):
            raise ValueError("store offers must have distinct indexes")
        if len({offer.species_id for offer in self.shop_offers}) != len(self.shop_offers):
            raise ValueError("store offers must have distinct species")
        if any(offer.index >= max_offers for offer in self.shop_offers):
            raise ValueError(f"store offer indexes must be below {max_offers}")
        return self

    @model_validator(mode="after")
    def _check_screen(self) -> Self:
        _check_lives_match_screen(self.lives, self.screen)
        if self.next_enemy is None and self.screen is RunScreen.LINEUP:
            raise ValueError(f"next_enemy is required on {self.screen}")
        if self.next_enemy is not None and self.screen in _BOSS_SCREENS:
            raise ValueError(f"next_enemy must be null on {self.screen}")
        has_free_slot = len(self.bench) < self.bench_capacity
        if self.screen is RunScreen.BOSS_BENCH_OVERFLOW and has_free_slot:
            raise ValueError("BOSS_BENCH_OVERFLOW needs a full bench")
        return self

    @model_validator(mode="after")
    def _check_floor(self) -> Self:
        if self.screen is RunScreen.VICTORY and self.floor != _LAST_FLOOR:
            raise ValueError(f"VICTORY is only possible on floor {_LAST_FLOOR}")
        is_boss_floor = self.floor % _FLOORS_PER_BOSS == 0
        # Beating the last boss ends the run, so that floor never shows a boss screen.
        has_boss_screen = is_boss_floor and self.floor != _LAST_FLOOR
        if self.screen in _BOSS_SCREENS and not has_boss_screen:
            raise ValueError(f"{self.screen} is only possible on floors 10, 20, 30 and 40")
        if self.screen is RunScreen.LINEUP and self.next_enemy:
            expected = EnemyType.BOSS if is_boss_floor else EnemyType.TRAINER
            if self.next_enemy.type is not expected:
                raise ValueError(f"floor {self.floor} needs a {expected} enemy")
        return self

    @model_validator(mode="after")
    def _check_reward_set(self) -> Self:
        rewards = self.pending_boss_rewards
        if not rewards:
            if self.screen is RunScreen.BOSS_REWARD:
                raise ValueError("rewards are required on BOSS_REWARD")
            return self
        if self.screen not in _BOSS_SCREENS:
            raise ValueError(f"rewards are not allowed on {self.screen}")
        if sorted(reward.index for reward in rewards) != [0, 1, 2]:
            raise ValueError("rewards must have indexes 0, 1 and 2")
        if {reward.kind for reward in rewards} != set(RewardKind):
            raise ValueError("rewards must have one card of each kind")
        return self

    @model_validator(mode="after")
    def _check_reward_availability(self) -> Self:
        for reward in self.pending_boss_rewards:
            expected = reward.kind is not RewardKind.LIFE or self.lives < _MAX_LIVES
            if reward.available is not expected:
                raise ValueError(f"the {reward.kind} reward has the wrong availability")
        return self

    @model_validator(mode="after")
    def _check_modifiers_never_repeat(self) -> Self:
        owned = {_without_chosen_type(modifier) for modifier in self.modifiers}
        if len(owned) != len(self.modifiers):
            raise ValueError("modifiers must be distinct")
        if any(reward.modifier in owned for reward in self.pending_boss_rewards):
            raise ValueError("a reward repeats an owned modifier")
        return self

    @model_validator(mode="after")
    def _check_owned_damage_has_a_type(self) -> Self:
        for modifier in self.modifiers:
            if modifier.id is ModifierId.TYPE_DAMAGE_BOOST and modifier.pokemon_type is None:
                raise ValueError("an owned TYPE_DAMAGE_BOOST modifier needs a type")
        return self


class NewRunRequest(_Request):
    """Start a run. Without a seed, the server chooses one."""

    trainer_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    starter: Literal["bulbasaur", "charmander", "squirtle"]
    seed: _Seed | None = None


class BuyRequest(_Request):
    """Buy one of the store offers."""

    offer_index: Annotated[int, Field(ge=0, le=3)]


class LineupRequest(_Request):
    """Replace the whole team. Units left out go to the bench."""

    lineup: Annotated[list[_NonEmptyStr | None], Field(min_length=3, max_length=6)]

    @model_validator(mode="after")
    def _check_uids_are_distinct(self) -> Self:
        uids = [uid for uid in self.lineup if uid is not None]
        if len(set(uids)) != len(uids):
            raise ValueError("uids must be distinct")
        return self


class BossRewardRequest(_Request):
    """Pick one of the cards. The type is only for the TYPE_DAMAGE_BOOST card."""

    reward_index: Annotated[int, Field(ge=0, le=2)]
    pokemon_type: PokemonType | None = None


class _Event(_Contract):
    """Base of every battle event. Each one adds its own `type`, used to tell events apart."""

    tick: _Count


class Attack(_Event):
    """A Pokémon attacks. Without a target slot, the hit goes straight to the bar of that side."""

    type: Literal["Attack"] = "Attack"
    side: Side
    slot: _Slot
    target_side: Side
    target_slot: _Slot | None
    move: _NonEmptyStr
    effectiveness: _Effectiveness
    damage: _Count
    target_hp: _Count

    @model_validator(mode="after")
    def _check_no_effect_deals_no_damage(self) -> Self:
        if self.effectiveness == 0 and self.damage > 0:
            raise ValueError("an attack with effectiveness 0 deals no damage")
        return self


class StatusApplied(_Event):
    """A Pokémon gets a status effect. The duration is null when not known in advance."""

    type: Literal["StatusApplied"] = "StatusApplied"
    side: Side
    slot: _Slot
    effect: StatusEffect
    duration_ticks: _Count | None


class DotTick(_Event):
    """A status effect deals damage to the bar of the affected Pokémon's side."""

    type: Literal["DotTick"] = "DotTick"
    side: Side
    slot: _Slot
    effect: Literal[StatusEffect.BURN, StatusEffect.POISON]
    damage: _Count
    target_hp: _Count


class SkippedTurn(_Event):
    """A Pokémon misses its attack because of a status effect."""

    type: Literal["SkippedTurn"] = "SkippedTurn"
    side: Side
    slot: _Slot
    effect: Literal[StatusEffect.PARALYSIS, StatusEffect.FREEZE, StatusEffect.SLEEP]


class BattleEnd(_Event):
    """The battle is over."""

    type: Literal["BattleEnd"] = "BattleEnd"
    winner: BattleWinner


BattleEvent = Annotated[
    Attack | StatusApplied | DotTick | SkippedTurn | BattleEnd, Field(discriminator="type")
]


class BattleResult(_Contract):
    """How a battle went, with every event in order so that the UI can replay it."""

    winner: BattleWinner
    ticks: _Count
    player_hp: _Count
    player_max_hp: _MaxHp
    enemy_hp: _Count
    enemy_max_hp: _MaxHp
    events: Annotated[list[BattleEvent], Field(min_length=1)]

    @model_validator(mode="after")
    def _check_event_order(self) -> Self:
        if any(later.tick < earlier.tick for earlier, later in pairwise(self.events)):
            raise ValueError("event ticks must not decrease")
        *others, last = self.events
        if not isinstance(last, BattleEnd):
            raise ValueError("the last event must be BattleEnd")
        if any(isinstance(event, BattleEnd) for event in others):
            raise ValueError("BattleEnd must appear only once")
        if last.winner is not self.winner:
            raise ValueError("BattleEnd must match the winner")
        if last.tick != self.ticks:
            raise ValueError("BattleEnd must match the ticks")
        return self

    @model_validator(mode="after")
    def _check_hp_within_maximum(self) -> Self:
        if self.player_hp > self.player_max_hp or self.enemy_hp > self.enemy_max_hp:
            raise ValueError("remaining HP must not exceed the maximum")
        return self

    @model_validator(mode="after")
    def _check_winner_matches_hp(self) -> Self:
        # Cross-multiplied, so the HP percentages are compared exactly.
        player_share = self.player_hp * self.enemy_max_hp
        enemy_share = self.enemy_hp * self.player_max_hp
        # The player also wins when both bars reach 0 on the same tick.
        if self.enemy_hp == 0 or player_share > enemy_share:
            expected = BattleWinner.PLAYER
        elif player_share < enemy_share:
            expected = BattleWinner.ENEMY
        else:
            expected = BattleWinner.DRAW
        if self.winner is not expected:
            raise ValueError(f"the winner must be {expected}")
        return self

    @model_validator(mode="after")
    def _check_events_match_the_bars(self) -> Self:
        bars = {Side.PLAYER: self.player_max_hp, Side.ENEMY: self.enemy_max_hp}
        for event in self.events:
            if not isinstance(event, Attack | DotTick):
                continue
            side = event.target_side if isinstance(event, Attack) else event.side
            bars[side] = max(0, bars[side] - event.damage)
            if event.target_hp != bars[side]:
                raise ValueError(f"target_hp must be {bars[side]} at tick {event.tick}")
            if bars[side] == 0 and event.tick != self.ticks:
                raise ValueError("the battle must end when a bar reaches 0")
        if bars != {Side.PLAYER: self.player_hp, Side.ENEMY: self.enemy_hp}:
            raise ValueError("remaining HP must match the events")
        return self


class BattleOutcome(_Contract):
    """What a battle changed in the run: coins, lives and the screen to show next."""

    battle: BattleResult
    coins_earned: _Count
    streak_bonus: _Count
    coins: _Count
    lives_lost: Annotated[int, Field(ge=0, le=1)]
    lives: _Lives
    next_screen: RunScreen

    @model_validator(mode="after")
    def _check_lives_lost(self) -> Self:
        expected = 0 if self.battle.winner is BattleWinner.PLAYER else 1
        if self.lives_lost != expected:
            raise ValueError(
                f"lives_lost must be {expected} when the winner is {self.battle.winner}"
            )
        return self

    @model_validator(mode="after")
    def _check_lives_before_the_battle(self) -> Self:
        if not 1 <= self.lives + self.lives_lost <= _MAX_LIVES:
            raise ValueError(f"lives before the battle must be 1 to {_MAX_LIVES}")
        return self

    @model_validator(mode="after")
    def _check_next_screen(self) -> Self:
        _check_lives_match_screen(self.lives, self.next_screen)
        is_victory = self.battle.winner is BattleWinner.PLAYER
        if not is_victory and self.next_screen not in (RunScreen.LINEUP, RunScreen.GAME_OVER):
            raise ValueError(f"{self.next_screen} is only possible after a victory")
        return self

    @model_validator(mode="after")
    def _check_coins(self) -> Self:
        if self.streak_bonus > 0 and self.battle.winner is not BattleWinner.PLAYER:
            raise ValueError("streak_bonus is only given after a victory")
        if self.streak_bonus > self.coins_earned:
            raise ValueError("streak_bonus must not exceed coins_earned")
        if self.coins_earned > self.coins:
            raise ValueError("coins_earned must not exceed coins")
        return self
