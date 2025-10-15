import pytest
from crafter_oo import objects
from crafter_oo.testing_helpers import (
    player_utils,
    world_utils,
    action_utils,
    assertion_utils,
    game_utils,
    random_utils,
)


def test_player_places_stone_successfully(env_fixture):
    """Test successful placement of stone."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))  # Facing right to target (6,5)
    world_utils.set_tile_material(world, (6, 5), "grass")  # Valid 'where' for stone
    player_utils.set_player_inventory_item(player, "stone", 1)
    initial_stone_inv = player.inventory["stone"]
    player_utils.reset_achievements(player)

    # Perform action
    action_utils.perform_action(env, "place_stone")

    # Assert results
    assertion_utils.assert_inventory_item(player, "stone", initial_stone_inv - 1)
    assertion_utils.assert_tile_material(world, (6, 5), "stone")
    assertion_utils.assert_achievement_unlocked(player, "place_stone")


def test_player_places_plant_successfully(env_fixture):
    """Test successful placement of plant."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))  # Facing right to target (6,5)
    world_utils.set_tile_material(world, (6, 5), "grass")  # Valid 'where' for plant
    player_utils.set_player_inventory_item(player, "sapling", 1)
    initial_sapling_inv = player.inventory["sapling"]
    player_utils.reset_achievements(player)

    # Perform action
    action_utils.perform_action(env, "place_plant")

    # Assert results
    assertion_utils.assert_inventory_item(player, "sapling", initial_sapling_inv - 1)
    assertion_utils.assert_object_at_tile(world, (6, 5), objects.Plant)
    assertion_utils.assert_achievement_unlocked(player, "place_plant")


def test_player_place_stone_fails_insufficient_resources(env_fixture):
    """Test placing stone fails when player has no stone."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))  # Facing right to target (6,5)
    world_utils.set_tile_material(world, (6, 5), "grass")
    player_utils.set_player_inventory_item(player, "stone", 0)
    initial_inventory = player.inventory.copy()
    initial_achievements = player.achievements.copy()

    # Perform action
    action_utils.perform_action(env, "place_stone")

    # Assert results
    assert player.inventory == initial_inventory
    assert player.achievements == initial_achievements
    assertion_utils.assert_tile_material(world, (6, 5), "grass")


def test_player_place_table_fails_bad_terrain(env_fixture):
    """Test placing table fails on invalid terrain (lava)."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))  # Facing right to target (6,5)
    world_utils.set_tile_material(world, (6, 5), "lava")  # Invalid terrain for table
    player_utils.set_player_inventory_item(player, "wood", 2)  # Required for table
    initial_inventory = player.inventory.copy()
    initial_achievements = player.achievements.copy()

    # Perform action
    action_utils.perform_action(env, "place_table")

    # Assert results
    assert player.inventory == initial_inventory
    assert player.achievements == initial_achievements
    assertion_utils.assert_tile_material(world, (6, 5), "lava")


def test_player_place_stone_fails_tile_occupied(env_fixture):
    """Test placing stone fails when target tile is occupied."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))  # Facing right to target (6,5)
    world_utils.set_tile_material(world, (6, 5), "grass")
    cow = world_utils.add_object_to_world(world, objects.Cow, (6, 5))
    player_utils.set_player_inventory_item(player, "stone", 1)
    initial_inventory = player.inventory.copy()
    initial_achievements = player.achievements.copy()

    # Control cow's random behavior to prevent movement
    # The cow's update() method calls self.random.uniform() < 0.5 to decide whether to move
    # Setting uniform_value=1.0 ensures the cow will not move
    cow.random = random_utils.DeterministicRandom(uniform_value=1.0)

    # Verify cow exists before placement attempt
    assertion_utils.assert_object_at_tile(world, (6, 5), objects.Cow)

    # Perform action
    action_utils.perform_action(env, "place_stone")

    # Assert results
    assert player.inventory == initial_inventory
    assert player.achievements == initial_achievements
    assertion_utils.assert_tile_material(world, (6, 5), "grass")
    assertion_utils.assert_object_at_tile(world, (6, 5), objects.Cow)
