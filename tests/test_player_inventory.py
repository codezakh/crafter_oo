import pytest
from crafter_oo import objects, constants
from crafter_oo.testing_helpers import (
    player_utils,
    world_utils,
    action_utils,
    assertion_utils,
    game_utils,
)


def test_player_inventory_initial_values(env_fixture):
    """Test that player inventory starts with correct initial values."""
    env = env_fixture
    player = env._player

    # Check each item in inventory has correct initial value
    for item_name, item_data in constants.items.items():
        if item_name in player.inventory:  # Only check items that exist in inventory
            assertion_utils.assert_inventory_item(
                player, item_name, item_data["initial"]
            )


def test_player_inventory_clamped_after_update(env_fixture):
    """Test that inventory values are clamped to min/max after update."""
    env = env_fixture
    player = env._player

    # Set values beyond max and below min
    player_utils.set_player_inventory_item(
        player, "wood", 100
    )  # Assuming max is less than 100
    player_utils.set_player_inventory_item(player, "stone", -5)  # Below min of 0

    # Advance one step to trigger update
    game_utils.advance_steps(env, 1, "noop")

    # Check values are clamped
    assertion_utils.assert_inventory_item(player, "wood", 9)  # Max wood
    assertion_utils.assert_inventory_item(player, "stone", 0)  # Min stone


def test_player_health_bounded(env_fixture):
    """Test that health is properly bounded between 0 and max."""
    env = env_fixture
    player = env._player

    # Test max bound
    player_utils.set_player_inventory_item(player, "health", 100)  # Set above max
    game_utils.advance_steps(env, 1, "noop")
    assertion_utils.assert_inventory_item(player, "health", 9)  # Max health

    # Test min bound
    player_utils.set_player_inventory_item(player, "health", -5)  # Set below min
    game_utils.advance_steps(env, 1, "noop")
    assertion_utils.assert_inventory_item(player, "health", 0)  # Min health


def test_player_inventory_updates_on_collection(env_fixture):
    """Test that inventory updates correctly when collecting resources."""
    env = env_fixture
    player = env._player
    world = env._world

    # Setup: Place player next to a tree
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))  # Face right
    world_utils.set_tile_material(world, (6, 5), "tree")

    # Get initial wood count
    initial_wood = player.inventory["wood"]

    # Collect wood
    action_utils.perform_action(env, "do")

    # Check wood increased
    assertion_utils.assert_inventory_item(player, "wood", initial_wood + 1)


def test_player_inventory_updates_on_crafting(env_fixture):
    """Test that inventory updates correctly when crafting items."""
    env = env_fixture
    player = env._player
    world = env._world

    # Setup: Place player next to a table with required materials
    player_utils.set_player_position(player, (5, 5))
    world_utils.set_tile_material(world, (5, 6), "table")
    player_utils.set_player_inventory_item(player, "wood", 1)  # For wood pickaxe

    # Get initial counts
    initial_wood = player.inventory["wood"]
    initial_pickaxe = player.inventory.get("wood_pickaxe", 0)

    # Craft wood pickaxe
    action_utils.perform_action(env, "make_wood_pickaxe")

    # Check inventory updated
    assertion_utils.assert_inventory_item(player, "wood", initial_wood - 1)
    assertion_utils.assert_inventory_item(player, "wood_pickaxe", initial_pickaxe + 1)
