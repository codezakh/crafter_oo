import pytest
import numpy as np
from crafter_oo import objects

from crafter_oo.testing_helpers import (
    player_utils,
    world_utils,
    action_utils,
    assertion_utils,
    game_utils,
)


# Player Utilities Tests
def test_player_position_utils(env_fixture):
    """Test player position and facing utilities."""
    env = env_fixture
    player = env._player

    # Test position setting
    player_utils.set_player_position(player, (10, 10))
    assertion_utils.assert_player_position(player, (10, 10))

    # Test facing setting
    player_utils.set_player_facing(player, (1, 0))
    assertion_utils.assert_player_facing(player, (1, 0))


def test_player_inventory_utils(env_fixture):
    """Test player inventory manipulation utilities."""
    env = env_fixture
    player = env._player

    # Test setting inventory items
    player_utils.set_player_inventory_item(player, "wood", 5)
    assertion_utils.assert_inventory_item(player, "wood", 5)

    # Test clamping to max
    player_utils.set_player_inventory_item(player, "wood", 999)
    assert player.inventory["wood"] <= 64  # Assuming max wood is 64

    # Test clamping to min
    player_utils.set_player_inventory_item(player, "wood", -5)
    assertion_utils.assert_inventory_item(player, "wood", 0)

    # Test invalid item
    with pytest.raises(ValueError):
        player_utils.set_player_inventory_item(player, "invalid_item", 1)


def test_player_internal_stats(env_fixture):
    """Test player internal stats utilities."""
    env = env_fixture
    player = env._player

    # Test setting internal stats
    player_utils.set_player_internal_stat(player, "_hunger", 10)
    assertion_utils.assert_player_stat(player, "_hunger", 10)

    # Test invalid stat
    with pytest.raises(ValueError):
        player_utils.set_player_internal_stat(player, "_invalid_stat", 1)


def test_player_sleeping(env_fixture):
    """Test player sleeping status utilities."""
    env = env_fixture
    player = env._player

    # Test setting sleeping status
    player_utils.set_player_sleeping(player, True)
    assert player.sleeping is True

    player_utils.set_player_sleeping(player, False)
    assert player.sleeping is False


def test_achievement_utils(env_fixture):
    """Test achievement manipulation utilities."""
    env = env_fixture
    player = env._player

    # Test resetting achievements
    player_utils.reset_achievements(player)
    for achievement in player.achievements:
        assert player.achievements[achievement] == 0

    # Test setting specific achievement
    player_utils.set_achievement(player, "collect_wood", 3)
    assertion_utils.assert_achievement_unlocked(player, "collect_wood", 3)

    # Test invalid achievement
    with pytest.raises(ValueError):
        player_utils.set_achievement(player, "invalid_achievement", 1)


# World Utilities Tests
def test_tile_material_utils(env_fixture):
    """Test tile material manipulation utilities."""
    env = env_fixture
    world = env._world

    # Test setting tile material
    world_utils.set_tile_material(world, (5, 5), "grass")
    assertion_utils.assert_tile_material(world, (5, 5), "grass")

    # Test invalid material
    with pytest.raises(ValueError):
        world_utils.set_tile_material(world, (5, 5), "invalid_material")


def test_object_utils(env_fixture):
    """Test object manipulation utilities."""
    env = env_fixture
    world = env._world
    player = env._player

    # Test adding object
    cow = world_utils.add_object_to_world(world, objects.Cow, (5, 5))
    assertion_utils.assert_object_at_tile(world, (5, 5), objects.Cow)

    # Test removing object
    world_utils.remove_object_from_world(world, cow)
    assertion_utils.assert_object_at_tile(world, (5, 5), None)

    # Test clearing objects from area
    world_utils.add_object_to_world(world, objects.Cow, (5, 5))
    world_utils.add_object_to_world(world, objects.Cow, (6, 5))
    world_utils.clear_objects_from_area(world, ((4, 4), (7, 7)))
    assertion_utils.assert_object_at_tile(world, (5, 5), None)
    assertion_utils.assert_object_at_tile(world, (6, 5), None)

    # Test clearing specific object type
    world_utils.add_object_to_world(world, objects.Cow, (5, 5))
    world_utils.add_object_to_world(world, objects.Zombie, (6, 5), player)
    world_utils.clear_all_objects(world, objects.Cow)
    assertion_utils.assert_object_at_tile(world, (5, 5), None)
    assertion_utils.assert_object_at_tile(world, (6, 5), objects.Zombie)


def test_daylight_utils(env_fixture):
    """Test daylight manipulation utilities."""
    env = env_fixture
    world = env._world

    # Test setting daylight
    world_utils.set_daylight(world, 0.5)
    assert world.daylight == 0.5

    # Test clamping
    world_utils.set_daylight(world, 1.5)
    assert world.daylight == 1.0
    world_utils.set_daylight(world, -0.5)
    assert world.daylight == 0.0


# Action Utilities Tests
def test_action_utils(env_fixture):
    """Test action execution utilities."""
    env = env_fixture
    player = env._player

    # Test performing action
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (0, 0))
    world_utils.set_tile_material(env._world, (4, 5), "grass")

    obs, reward, done, info = action_utils.perform_action(env, "move_left")
    assert isinstance(obs, np.ndarray)
    assert isinstance(reward, (int, float))
    assert isinstance(done, bool)
    assert isinstance(info, dict)

    # Test invalid action
    with pytest.raises(ValueError):
        action_utils.perform_action(env, "invalid_action")


# Game Progression Utilities Tests
def test_game_progression_utils(env_fixture):
    """Test game progression utilities."""
    env = env_fixture

    # Test advance_steps
    player_utils.set_player_position(env._player, (5, 5))
    done = game_utils.advance_steps(env, 5)
    assert isinstance(done, bool)

    # Test advance_until_condition
    def condition(env):
        return env._player.pos[0] > 10

    success, steps = game_utils.advance_until_condition(
        env, condition, max_steps=100, action_name_str="move_right"
    )
    assert isinstance(success, bool)
    assert isinstance(steps, int)
    assert 0 <= steps <= 100


# Assertion Utilities Tests
def test_assertion_utils(env_fixture):
    """Test custom assertion utilities."""
    env = env_fixture
    player = env._player
    world = env._world

    # Test position assertion
    player_utils.set_player_position(player, (5, 5))
    assertion_utils.assert_player_position(player, (5, 5))
    with pytest.raises(AssertionError):
        assertion_utils.assert_player_position(player, (6, 6))

    # Test facing assertion
    player_utils.set_player_facing(player, (1, 0))
    assertion_utils.assert_player_facing(player, (1, 0))
    with pytest.raises(AssertionError):
        assertion_utils.assert_player_facing(player, (0, 1))

    # Test inventory assertion
    player_utils.set_player_inventory_item(player, "wood", 5)
    assertion_utils.assert_inventory_item(player, "wood", 5)
    with pytest.raises(AssertionError):
        assertion_utils.assert_inventory_item(player, "wood", 6)

    # Test achievement assertion
    player_utils.set_achievement(player, "collect_wood", 3)
    assertion_utils.assert_achievement_unlocked(player, "collect_wood", 3)
    with pytest.raises(AssertionError):
        assertion_utils.assert_achievement_unlocked(player, "collect_wood", 4)

    # Test tile material assertion
    world_utils.set_tile_material(world, (5, 5), "grass")
    assertion_utils.assert_tile_material(world, (5, 5), "grass")
    with pytest.raises(AssertionError):
        assertion_utils.assert_tile_material(world, (5, 5), "stone")

    # Test object assertion
    cow = world_utils.add_object_to_world(world, objects.Cow, (5, 5))
    assertion_utils.assert_object_at_tile(world, (5, 5), objects.Cow)
    with pytest.raises(AssertionError):
        assertion_utils.assert_object_at_tile(world, (5, 5), objects.Zombie)

    # Test entity health assertion
    assertion_utils.assert_entity_health(cow, cow.health)
    with pytest.raises(AssertionError):
        assertion_utils.assert_entity_health(cow, cow.health + 1)
