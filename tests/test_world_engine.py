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


def test_world_add_object_updates_maps(env_fixture):
    """Test that adding an object to the world updates both _obj_map and _chunks."""
    env = env_fixture
    world = env._world

    # Arrange: Create a cow object
    obj_pos = (5, 5)
    cow = objects.Cow(world, obj_pos)

    # Act: Add the object to the world
    world.add(cow)

    # Assert: Check that _obj_map and _chunks are updated correctly
    assert world._obj_map[obj_pos] > 0  # Object ID should be positive
    assert (
        cow in world._chunks[world.chunk_key(obj_pos)]
    )  # Object should be in correct chunk


def test_world_remove_object_updates_maps(env_fixture):
    """Test that removing an object from the world updates both _obj_map and _chunks."""
    env = env_fixture
    world = env._world

    # Arrange: Add a cow to the world
    obj_pos = (5, 5)
    cow = world_utils.add_object_to_world(world, objects.Cow, obj_pos)

    # Act: Remove the object from the world
    world.remove(cow)

    # Assert: Check that _obj_map and _chunks are updated correctly
    assert world._obj_map[obj_pos] == 0  # Position should be cleared in _obj_map
    assert (
        cow not in world._chunks[world.chunk_key(obj_pos)]
    )  # Object should be removed from chunk
    assert cow.removed is True  # Object should be marked as removed


def test_world_move_object_updates_maps(env_fixture):
    """Test that moving an object updates both _obj_map and _chunks correctly."""
    env = env_fixture
    world = env._world

    # Arrange: Add a cow to the world
    initial_pos = (5, 5)
    new_pos = (6, 5)
    cow = world_utils.add_object_to_world(world, objects.Cow, initial_pos)
    initial_obj_id = world._obj_map[initial_pos]
    old_chunk = world.chunk_key(initial_pos)
    new_chunk = world.chunk_key(new_pos)

    # Act: Move the object
    world.move(cow, new_pos)

    # Assert: Check that _obj_map and _chunks are updated correctly
    assert world._obj_map[initial_pos] == 0  # Old position should be cleared
    assert (
        world._obj_map[new_pos] == initial_obj_id
    )  # New position should have same object ID
    if old_chunk != new_chunk:
        assert cow not in world._chunks[old_chunk]
        assert cow in world._chunks[new_chunk]
    else:
        assert cow in world._chunks[old_chunk]
    assert tuple(cow.pos) == new_pos  # Object's position should be updated


def test_world_material_set_get(env_fixture):
    """Test that setting and getting materials works correctly."""
    env = env_fixture
    world = env._world

    # Arrange: Set up test positions and materials
    pos = (5, 5)
    test_materials = ["grass", "stone", "water", "sand"]

    for material in test_materials:
        # Act: Set material
        world_utils.set_tile_material(world, pos, material)

        # Assert: Get material matches what was set
        assert world._mat_map[pos] == world._mat_ids[material]
        assert (
            world._mat_map[pos] == world._mat_ids[world._mat_names[world._mat_map[pos]]]
        )


def test_world_chunk_key_calculation(env_fixture):
    """Test that chunk_key correctly calculates chunk coordinates."""
    env = env_fixture
    world = env._world

    # Test some positions and their expected chunk keys
    test_cases = [
        ((0, 0), (0, 12, 0, 12)),
        ((11, 11), (0, 12, 0, 12)),
        ((12, 12), (12, 24, 12, 24)),
        ((15, 15), (12, 24, 12, 24)),
        ((16, 16), (12, 24, 12, 24)),
        ((-1, -1), (-12, 0, -12, 0)),
        ((32, 32), (24, 36, 24, 36)),
    ]

    for pos, expected_chunk in test_cases:
        assert (
            world.chunk_key(pos) == expected_chunk
        ), f"Chunk key for {pos} should be {expected_chunk}"


def test_world_nearby_objects_and_materials(env_fixture):
    """Test that nearby returns correct objects and materials within distance."""
    env = env_fixture
    world = env._world

    # Arrange: Set up a test area with different materials and objects
    center_pos = (5, 5)
    distance = 1

    # Set materials in a 3x3 grid around center
    for x in range(4, 7):
        for y in range(4, 7):
            if (x, y) == center_pos:
                world_utils.set_tile_material(world, (x, y), "grass")
            else:
                world_utils.set_tile_material(world, (x, y), "stone")

    # Add objects around center
    cow = world_utils.add_object_to_world(world, objects.Cow, (4, 5))
    zombie = world_utils.add_object_to_world(world, objects.Zombie, (6, 5), env._player)

    # Act: Get nearby objects and materials
    materials, objs = world.nearby(center_pos, distance)

    # Assert: Check that we get the correct materials and objects
    assert "grass" in materials
    assert "stone" in materials
    assert cow in objs
    assert zombie in objs
    assert len(materials) == 2  # Only grass and stone
    assert len(objs) == 2  # Only cow and zombie
