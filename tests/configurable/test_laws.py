import pytest
from crafter_oo.functional_env import initial_state
from crafter_oo.state_export import Position, WorldState, ZombieState, CowState
from crafter_oo.configurable import (
    MovementLaw,
    DieOnLavaLaw,
    PlayerMoved,
    PlayerDied,
    PlayerAttackLaw,
    MonsterDied,
    MonsterDamaged,
    ZombieUpdateLaw,
    ZombieGaveChase,
    ZombieAttackedPlayer,
    CollectMaterialLaw,
    PlayerCollectedMaterial,
    UpdateLifeStatsLaw,
    LifeStatsUpdated,
    CowMovementLaw,
    CowMoved,
)
import rich
from crafter_oo import constants as crafter_constants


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


def test_zombie_update_law():
    state = initial_state()

    # Remove all objects from the world
    state.objects = []

    # Put a zombie on the left of the player, 3 tiles away
    state.objects.append(
        ZombieState(
            entity_id=17,
            position=Position(x=state.player.position.x - 3, y=state.player.position.y),
            health=1,
            cooldown=0,
        )
    )

    # Make the player face the zombie
    state.player.facing = Position(x=-1, y=0)

    zombie_update_law = ZombieUpdateLaw(
        max_chase_distance=4,
        chase_player_probability=1.0,
        chase_along_long_axis_probability=1.0,
    )

    state, event = zombie_update_law.apply(state, "")

    assert isinstance(event, ZombieGaveChase)

    # Now the zombie should be 2 tiles away, and one more movement will put
    # it in attack range and it should attack the player.
    state, event = zombie_update_law.apply(state, "")

    assert isinstance(event, ZombieAttackedPlayer)


def test_collect_material_law():
    state = initial_state()

    collect_material_law = CollectMaterialLaw()

    # Put a tree on the left of the player
    state.materials[state.player.position.x - 1][state.player.position.y] = "tree"

    # Make the player face the tree
    state.player.facing = Position(x=-1, y=0)

    state, event = collect_material_law.apply(state, "do")

    assert isinstance(event, PlayerCollectedMaterial)

    assert state.player.inventory.wood == 1


def test_life_stats_update_law():
    state = initial_state()

    life_stats_update_law = UpdateLifeStatsLaw()

    state, event = life_stats_update_law.apply(state, "")

    assert isinstance(event, LifeStatsUpdated)


def test_cow_movement_law():
    state = initial_state()

    # Remove all objects from the world
    state.objects = []

    # Put a cow on the left of the player
    state.objects.append(
        CowState(
            entity_id=17,
            position=Position(x=state.player.position.x - 1, y=state.player.position.y),
            health=1,
        )
    )

    cow_movement_law = CowMovementLaw(
        move_probability=1.0,
        move_direction_distribution=(1.0, 0.0, 0.0, 0.0),
    )

    state, event = cow_movement_law.apply(state, "")

    assert isinstance(event, CowMoved)

    # Check that the cow is now 2 tiles away from the player
    assert state.objects[0].distance(state.player.position) == 2
