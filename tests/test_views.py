import numpy as np
import pytest
from crafter_oo import constants
from crafter_oo import objects
from crafter_oo.testing_helpers import (
    player_utils,
    world_utils,
    action_utils,
    assertion_utils,
    game_utils,
)


def test_local_view_renders_correctly(env_fixture):
    """Test that LocalView creates a centered grid around the player."""
    env = env_fixture
    player = env._player
    world = env._world
    local_view = env._local_view
    unit = np.array(env._size) // env._view

    # Calculate actual grid size accounting for item view rows
    item_rows = int(np.ceil(len(constants.items) / env._view[0]))
    actual_grid = np.array([env._view[0], env._view[1] - item_rows])

    # Set up a known world configuration
    player_utils.set_player_position(player, (5, 5))
    world_utils.set_tile_material(world, (5, 5), "grass")  # Player's tile
    world_utils.set_tile_material(world, (6, 5), "stone")  # Adjacent tile

    # Render the view
    rendered_view = local_view(player, unit)

    # Check dimensions
    expected_shape = tuple(actual_grid * unit) + (3,)
    assert rendered_view.shape == expected_shape
    assert rendered_view.size > 0  # Ensure view is not empty


def test_local_view_daylight_effects(env_fixture):
    """Test that LocalView applies daylight effects correctly."""
    env = env_fixture
    player = env._player
    world = env._world
    local_view = env._local_view
    unit = np.array(env._size) // env._view

    # Set up a known world configuration
    player_utils.set_player_position(player, (5, 5))
    world_utils.set_tile_material(world, (5, 5), "grass")

    # Test with low daylight
    world.daylight = 0.1
    dark_view = local_view(player, unit)

    # Test with high daylight
    world.daylight = 0.9
    bright_view = local_view(player, unit)

    # The dark view should be darker than the bright view
    # We can't check exact colors, but we can verify the average brightness
    assert np.mean(dark_view) < np.mean(bright_view)


def test_item_view_renders_inventory(env_fixture):
    """Test that ItemView renders inventory items correctly."""
    env = env_fixture
    player = env._player
    item_view = env._item_view
    unit = np.array(env._size) // env._view

    # Set up inventory with some items
    player_utils.set_player_inventory_item(player, "wood", 5)
    player_utils.set_player_inventory_item(player, "stone", 3)

    # Render the view
    rendered_view = item_view(player.inventory, unit)

    # Check dimensions
    item_rows = int(np.ceil(len(env._player.inventory) / env._view[0]))
    expected_shape = (env._view[0] * unit[0], item_rows * unit[1], 3)
    assert rendered_view.shape == expected_shape
    assert rendered_view.dtype == np.uint8

    # Verify the view is not empty
    assert not np.all(rendered_view == 0)  # 0 is the default background color


def test_semantic_view_encodes_materials_and_objects(env_fixture):
    """Test that SemanticView correctly encodes materials and objects."""
    env = env_fixture
    world = env._world
    sem_view = env._sem_view

    # Set up a known world configuration
    world_utils.set_tile_material(world, (5, 5), "grass")
    world_utils.set_tile_material(world, (6, 5), "stone")

    # Add some objects
    cow = world_utils.add_object_to_world(world, objects.Cow, (7, 5))
    zombie = world_utils.add_object_to_world(world, objects.Zombie, (8, 5), env._player)

    # Get semantic view
    semantic_matrix = sem_view()

    # Check dimensions
    assert semantic_matrix.shape == world._mat_map.shape
    assert semantic_matrix.dtype == np.uint8

    # Check material encoding
    assert semantic_matrix[5, 5] == world._mat_ids["grass"]
    assert semantic_matrix[6, 5] == world._mat_ids["stone"]

    # Check object encoding
    assert semantic_matrix[7, 5] == sem_view._obj_ids[objects.Cow]
    assert semantic_matrix[8, 5] == sem_view._obj_ids[objects.Zombie]


def test_semantic_view_updates_on_object_removal(env_fixture):
    """Test that SemanticView updates when objects are removed."""
    env = env_fixture
    world = env._world
    sem_view = env._sem_view

    # Add an object
    cow = world_utils.add_object_to_world(world, objects.Cow, (5, 5))

    # Get initial semantic view
    initial_matrix = sem_view()
    assert initial_matrix[5, 5] == sem_view._obj_ids[objects.Cow]

    # Remove the object
    world.remove(cow)

    # Get updated semantic view
    updated_matrix = sem_view()
    assert (
        updated_matrix[5, 5] == world._mat_ids[world[5, 5][0]]
    )  # Should show material ID
