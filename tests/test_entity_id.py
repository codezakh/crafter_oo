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


def test_entity_id_assignment_on_world_add(env_fixture):
    """Test that objects get unique entity IDs when added to the world."""
    env = env_fixture
    world = env._world

    # Arrange: Create multiple objects
    cow1 = objects.Cow(world, (5, 5))
    cow2 = objects.Cow(world, (6, 5))
    zombie = objects.Zombie(world, (7, 5), env._player)

    # Act: Add objects to world
    world.add(cow1)
    world.add(cow2)
    world.add(zombie)

    # Assert: Each object has a unique, non-zero entity ID
    assert cow1.entity_id > 0
    assert cow2.entity_id > 0
    assert zombie.entity_id > 0
    assert cow1.entity_id != cow2.entity_id
    assert cow1.entity_id != zombie.entity_id
    assert cow2.entity_id != zombie.entity_id


def test_entity_id_persistence_through_movement(env_fixture):
    """Test that entity IDs remain the same when objects move."""
    env = env_fixture
    world = env._world

    # Arrange: Add a cow to the world
    cow = world_utils.add_object_to_world(world, objects.Cow, (5, 5))
    initial_id = cow.entity_id

    # Act: Move the cow to different positions
    world.move(cow, (6, 5))
    id_after_move1 = cow.entity_id

    world.move(cow, (7, 5))
    id_after_move2 = cow.entity_id

    # Assert: Entity ID remains the same throughout movement
    assert initial_id == id_after_move1
    assert initial_id == id_after_move2
    assert id_after_move1 == id_after_move2


def test_entity_id_uniqueness_across_object_types(env_fixture):
    """Test that different object types get unique entity IDs."""
    env = env_fixture
    world = env._world

    # Arrange: Create different types of objects
    cow = objects.Cow(world, (5, 5))
    zombie = objects.Zombie(world, (6, 5), env._player)
    skeleton = objects.Skeleton(world, (7, 5), env._player)
    plant = objects.Plant(world, (8, 5))
    fence = objects.Fence(world, (9, 5))

    # Act: Add all objects to world
    world.add(cow)
    world.add(zombie)
    world.add(skeleton)
    world.add(plant)
    world.add(fence)

    # Assert: All objects have unique entity IDs
    ids = [
        cow.entity_id,
        zombie.entity_id,
        skeleton.entity_id,
        plant.entity_id,
        fence.entity_id,
    ]
    assert len(set(ids)) == 5  # All IDs are unique
    assert all(id > 0 for id in ids)  # All IDs are positive
