import pytest
from crafter_oo import objects
from crafter_oo.testing_helpers import (
    player_utils,
    world_utils,
    action_utils,
    assertion_utils,
    game_utils,
)


def test_player_facing_persists_on_non_movement_action(env_fixture):
    """Test that player's facing direction persists when performing non-movement actions."""
    env = env_fixture
    player = env._player

    # Set initial facing direction
    initial_facing = (-1, 0)
    player_utils.set_player_facing(player, initial_facing)

    # Perform a non-movement action (noop)
    action_utils.perform_action(env, "noop")

    # Assert facing direction remains unchanged
    assertion_utils.assert_player_facing(player, initial_facing)


def test_player_facing_determines_interaction_target(env_fixture):
    """Test that player's facing direction determines which tile is targeted for interaction."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up player position and facing
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))  # Facing right

    # Place a tree to the right of the player
    world_utils.set_tile_material(world, (6, 5), "tree")

    # Perform 'do' action
    action_utils.perform_action(env, "do")

    # Assert the tree was targeted (changed to grass)
    assertion_utils.assert_tile_material(world, (6, 5), "grass")

    # Reset and test different facing direction
    player_utils.set_player_facing(player, (0, 1))  # Facing down
    world_utils.set_tile_material(world, (5, 6), "tree")

    # Perform 'do' action again
    action_utils.perform_action(env, "do")

    # Assert the tree below was targeted instead
    assertion_utils.assert_tile_material(world, (5, 6), "grass")


def test_player_facing_affects_placement(env_fixture):
    """Test that player's facing direction determines where objects are placed."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up player position and facing
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))  # Facing right

    # Give player a stone to place
    player_utils.set_player_inventory_item(player, "stone", 1)

    # Ensure target tile is grass
    world_utils.set_tile_material(world, (6, 5), "grass")

    # Place stone
    action_utils.perform_action(env, "place_stone")

    # Assert stone was placed to the right
    assertion_utils.assert_tile_material(world, (6, 5), "stone")

    # Reset and test different facing direction
    player_utils.set_player_facing(player, (0, 1))  # Facing down
    player_utils.set_player_inventory_item(player, "stone", 1)
    world_utils.set_tile_material(world, (5, 6), "grass")

    # Place another stone
    action_utils.perform_action(env, "place_stone")

    # Assert stone was placed below
    assertion_utils.assert_tile_material(world, (5, 6), "stone")


def test_player_facing_affects_attack_direction(env_fixture):
    """Test that player's facing direction determines attack direction."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up player position and facing
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))  # Facing right

    # Place a zombie to the right
    zombie = world_utils.add_object_to_world(world, objects.Zombie, (6, 5), player)
    initial_zombie_health = zombie.health

    # Attack zombie
    action_utils.perform_action(env, "do")

    # Assert zombie was damaged
    assertion_utils.assert_entity_health(zombie, initial_zombie_health - 1)

    # Reset and test different facing direction
    player_utils.set_player_facing(player, (0, 1))  # Facing down
    zombie = world_utils.add_object_to_world(world, objects.Zombie, (5, 6), player)
    initial_zombie_health = zombie.health

    # Attack zombie
    action_utils.perform_action(env, "do")

    # Assert zombie below was damaged
    assertion_utils.assert_entity_health(zombie, initial_zombie_health - 1)
