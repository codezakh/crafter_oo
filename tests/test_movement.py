import pytest
from crafter_oo import objects
from crafter_oo.testing_helpers import (
    player_utils,
    world_utils,
    action_utils,
    assertion_utils,
    game_utils,
)


def test_move_left_to_walkable_tile(env_fixture):
    """Test moving left to a walkable, empty tile."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (0, 0))
    world_utils.set_tile_material(world, (4, 5), "grass")

    # Perform action
    action_utils.perform_action(env, "move_left")

    # Assert results
    assertion_utils.assert_player_position(player, (4, 5))
    assertion_utils.assert_player_facing(player, (-1, 0))


def test_move_right_into_occupied_tile(env_fixture):
    """Test moving right into an occupied tile."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (0, 0))
    world_utils.set_tile_material(world, (6, 5), "grass")
    world_utils.add_object_to_world(world, objects.Cow, (6, 5))

    # Perform action
    action_utils.perform_action(env, "move_right")

    # Assert results
    assertion_utils.assert_player_position(player, (5, 5))  # Position unchanged
    assertion_utils.assert_player_facing(player, (1, 0))  # Facing updated


def test_move_up_into_unwalkable_tile(env_fixture):
    """Test moving up into an unwalkable tile."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (0, 0))
    world_utils.set_tile_material(world, (5, 4), "stone")

    # Perform action
    action_utils.perform_action(env, "move_up")

    # Assert results
    assertion_utils.assert_player_position(player, (5, 5))  # Position unchanged
    assertion_utils.assert_player_facing(player, (0, -1))  # Facing updated


def test_move_down_into_lava(env_fixture):
    """Test moving down into lava."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (0, 0))
    world_utils.set_tile_material(world, (5, 6), "lava")

    # Perform action
    action_utils.perform_action(env, "move_down")

    # Assert results
    assertion_utils.assert_player_position(player, (5, 6))  # Moved to lava
    assertion_utils.assert_player_facing(player, (0, 1))  # Facing updated
    assertion_utils.assert_player_stat(player, "health", 0)  # Health set to 0


@pytest.mark.parametrize("seeded_env_fixture", [42], indirect=True)
def test_facing_direction_before_movement(seeded_env_fixture):
    """Test that facing direction is set before movement."""
    env = seeded_env_fixture
    player = env._player

    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 1))  # Any previous facing

    # Perform action
    action_utils.perform_action(env, "move_left")

    # Assert results
    assertion_utils.assert_player_facing(player, (-1, 0))  # Facing set before movement
    assertion_utils.assert_player_position(player, (4, 5))  # Then moved
