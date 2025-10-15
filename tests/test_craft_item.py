import pytest
from crafter_oo import objects
from crafter_oo.testing_helpers import (
    player_utils,
    world_utils,
    action_utils,
    assertion_utils,
    game_utils,
)


def test_player_crafts_wood_pickaxe_successfully(env_fixture):
    """Test crafting a wood pickaxe with required resources and table nearby."""
    env = env_fixture
    player = env._player
    world = env._world

    # Arrange
    player_utils.set_player_position(player, (5, 5))
    world_utils.set_tile_material(world, (5, 6), "table")  # table nearby
    player_utils.set_player_inventory_item(player, "wood", 1)  # uses wood:1
    initial_wood_inv = player.inventory["wood"]
    player_utils.set_player_inventory_item(player, "wood_pickaxe", 0)
    player_utils.reset_achievements(player)

    # Act
    action_utils.perform_action(env, "make_wood_pickaxe")

    # Assert
    assertion_utils.assert_inventory_item(player, "wood", initial_wood_inv - 1)
    assertion_utils.assert_inventory_item(player, "wood_pickaxe", 1)  # gives 1
    assertion_utils.assert_achievement_unlocked(player, "make_wood_pickaxe")


def test_player_crafts_iron_pickaxe_successfully(env_fixture):
    """Test crafting an iron pickaxe with required resources and both table and furnace nearby."""
    env = env_fixture
    player = env._player
    world = env._world

    # Arrange
    player_utils.set_player_position(player, (5, 5))
    world_utils.set_tile_material(world, (5, 6), "table")
    world_utils.set_tile_material(world, (6, 5), "furnace")
    # Set all required resources
    player_utils.set_player_inventory_item(player, "wood", 1)
    player_utils.set_player_inventory_item(player, "coal", 1)
    player_utils.set_player_inventory_item(player, "iron", 1)
    initial_wood_inv = player.inventory["wood"]
    initial_coal_inv = player.inventory["coal"]
    initial_iron_inv = player.inventory["iron"]
    player_utils.set_player_inventory_item(player, "iron_pickaxe", 0)
    player_utils.reset_achievements(player)

    # Act
    action_utils.perform_action(env, "make_iron_pickaxe")

    # Assert
    assertion_utils.assert_inventory_item(player, "wood", initial_wood_inv - 1)
    assertion_utils.assert_inventory_item(player, "coal", initial_coal_inv - 1)
    assertion_utils.assert_inventory_item(player, "iron", initial_iron_inv - 1)
    assertion_utils.assert_inventory_item(player, "iron_pickaxe", 1)
    assertion_utils.assert_achievement_unlocked(player, "make_iron_pickaxe")


def test_player_craft_wood_pickaxe_fails_insufficient_resources(env_fixture):
    """Test crafting fails when player has insufficient resources."""
    env = env_fixture
    player = env._player
    world = env._world

    # Arrange
    player_utils.set_player_position(player, (5, 5))
    world_utils.set_tile_material(world, (5, 6), "table")
    player_utils.set_player_inventory_item(player, "wood", 0)  # no wood
    initial_wood_inv = player.inventory["wood"]
    initial_wood_pickaxe = player.inventory["wood_pickaxe"]
    player_utils.reset_achievements(player)

    # Act
    action_utils.perform_action(env, "make_wood_pickaxe")

    # Assert
    assertion_utils.assert_inventory_item(player, "wood", initial_wood_inv)
    assertion_utils.assert_inventory_item(player, "wood_pickaxe", initial_wood_pickaxe)
    assertion_utils.assert_achievement_unlocked(player, "make_wood_pickaxe", 0)


def test_player_craft_wood_pickaxe_fails_no_table_nearby(env_fixture):
    """Test crafting fails when no table is nearby."""
    env = env_fixture
    player = env._player
    world = env._world

    # Arrange
    player_utils.set_player_position(player, (5, 5))
    # Set all surrounding tiles to grass (no table)
    for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
        world_utils.set_tile_material(world, (5 + dx, 5 + dy), "grass")
    player_utils.set_player_inventory_item(player, "wood", 1)
    initial_wood_inv = player.inventory["wood"]
    initial_wood_pickaxe = player.inventory["wood_pickaxe"]
    player_utils.reset_achievements(player)

    # Act
    action_utils.perform_action(env, "make_wood_pickaxe")

    # Assert
    assertion_utils.assert_inventory_item(player, "wood", initial_wood_inv)
    assertion_utils.assert_inventory_item(player, "wood_pickaxe", initial_wood_pickaxe)
    assertion_utils.assert_achievement_unlocked(player, "make_wood_pickaxe", 0)


def test_player_craft_iron_pickaxe_fails_no_furnace_nearby(env_fixture):
    """Test crafting iron pickaxe fails when no furnace is nearby."""
    env = env_fixture
    player = env._player
    world = env._world

    # Arrange
    player_utils.set_player_position(player, (5, 5))
    world_utils.set_tile_material(world, (5, 6), "table")  # table but no furnace
    # Set all required resources
    player_utils.set_player_inventory_item(player, "wood", 1)
    player_utils.set_player_inventory_item(player, "coal", 1)
    player_utils.set_player_inventory_item(player, "iron", 1)
    initial_wood_inv = player.inventory["wood"]
    initial_coal_inv = player.inventory["coal"]
    initial_iron_inv = player.inventory["iron"]
    initial_iron_pickaxe = player.inventory["iron_pickaxe"]
    player_utils.reset_achievements(player)

    # Act
    action_utils.perform_action(env, "make_iron_pickaxe")

    # Assert
    assertion_utils.assert_inventory_item(player, "wood", initial_wood_inv)
    assertion_utils.assert_inventory_item(player, "coal", initial_coal_inv)
    assertion_utils.assert_inventory_item(player, "iron", initial_iron_inv)
    assertion_utils.assert_inventory_item(player, "iron_pickaxe", initial_iron_pickaxe)
    assertion_utils.assert_achievement_unlocked(player, "make_iron_pickaxe", 0)
