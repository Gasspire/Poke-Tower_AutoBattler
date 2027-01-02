from enum import StrEnum


class Side(StrEnum):
    """The two sides of a battle."""

    PLAYER = "PLAYER"
    ENEMY = "ENEMY"


class BattleWinner(StrEnum):
    """Who won a battle. A draw counts as a defeat for the player."""

    PLAYER = "PLAYER"
    ENEMY = "ENEMY"
    DRAW = "DRAW"


class EnemyType(StrEnum):
    """The kind of enemy team waiting on a floor."""

    TRAINER = "TRAINER"
    BOSS = "BOSS"


class StatusEffect(StrEnum):
    """The status effects unlocked by the per-type modifiers."""

    BURN = "BURN"
    PARALYSIS = "PARALYSIS"
    POISON = "POISON"
    FREEZE = "FREEZE"
    CONFUSION = "CONFUSION"
    SLEEP = "SLEEP"
