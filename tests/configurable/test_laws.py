import pytest
from crafter.functional_env import initial_state
from crafter.state_export import Position, WorldState, ZombieState
from crafter.configurable.laws import (
    MovementLaw,
    DieOnLavaLaw,
    PlayerMoved,
    PlayerDied,
    PlayerAttackLaw,
    MonsterDied,
    MonsterDamaged,
)
import rich


def test_movement_law():
    state = initial_state()
    law = MovementLaw()
    next_state, event = law.apply(state, "move_left")
    assert law.likelihood(state, "move_left", next_state) == 1.0
    assert isinstance(event, PlayerMoved)


def test_die_on_lava_law():
    state = initial_state()

    movement_law = MovementLaw()
    die_on_lava_law = DieOnLavaLaw()

    # Put lava on the left of the player
    state.materials[state.player.position.x - 1][state.player.position.y] = "lava"

    assert movement_law.scope(state, "move_left")
    state, event = movement_law.apply(state, "move_left")

    assert isinstance(event, PlayerMoved)

    assert die_on_lava_law.scope(state, "move_left")

    state, event = die_on_lava_law.apply(state, "move_left")

    assert isinstance(event, PlayerDied)

    assert state.player.health == 0


def test_attack_law():
    state = initial_state()

    # Remove all objects from the world
    state.objects = []

    # Put a zombie on the left of the player
    state.objects.append(
        ZombieState(
            entity_id=17,
            position=Position(x=state.player.position.x - 1, y=state.player.position.y),
            health=1,
            cooldown=0,
        )
    )

    # Make the player face the zombie
    state.player.facing = Position(x=-1, y=0)

    attack_law = PlayerAttackLaw()

    state, event = attack_law.apply(state, "do")

    assert isinstance(event, MonsterDied)

    # Check that the zombie is removed from the world
    assert len(state.objects) == 0
