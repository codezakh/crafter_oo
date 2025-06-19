import pytest
import numpy as np
from crafter import objects
from tests.helpers import (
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


def test_entity_id_zero_when_removed(env_fixture):
    """Test that entity ID becomes 0 when object is removed from world."""
    env = env_fixture
    world = env._world

    # Arrange: Add a cow to the world
    cow = world_utils.add_object_to_world(world, objects.Cow, (5, 5))
    initial_id = cow.entity_id
    assert initial_id > 0

    # Act: Remove the cow
    world.remove(cow)

    # Assert: Entity ID becomes 0 after removal
    assert cow.entity_id == 0


def test_entity_id_zero_before_world_add(env_fixture):
    """Test that entity ID is 0 before object is added to world."""
    env = env_fixture
    world = env._world

    # Arrange: Create a cow but don't add it to world
    cow = objects.Cow(world, (5, 5))

    # Assert: Entity ID is 0 before being added to world
    assert cow.entity_id == 0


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


def test_entity_id_sequential_assignment(env_fixture):
    """Test that entity IDs are assigned sequentially."""
    env = env_fixture
    world = env._world

    # Arrange: Clear all objects and start fresh
    world_utils.clear_all_objects(world)

    # Get the current length of _objects list to know where we'll start
    current_length = len(world._objects)

    # Act: Add objects one by one
    cow1 = world_utils.add_object_to_world(world, objects.Cow, (5, 5))
    cow2 = world_utils.add_object_to_world(world, objects.Cow, (6, 5))
    cow3 = world_utils.add_object_to_world(world, objects.Cow, (7, 5))

    # Assert: IDs are sequential starting from the current length
    expected_start = current_length
    assert cow1.entity_id == expected_start
    assert cow2.entity_id == expected_start + 1
    assert cow3.entity_id == expected_start + 2


def test_entity_id_after_removal_and_readdition(env_fixture):
    """Test that removed objects get new IDs when readded."""
    env = env_fixture
    world = env._world

    # Arrange: Add and remove a cow
    cow = world_utils.add_object_to_world(world, objects.Cow, (5, 5))
    initial_id = cow.entity_id
    world.remove(cow)

    # Act: Add the same cow object back to a different position
    cow.pos = np.array((6, 5))
    cow.removed = False
    world.add(cow)

    # Assert: The cow gets a new entity ID
    new_id = cow.entity_id
    assert new_id != initial_id
    assert new_id > 0


def test_entity_id_tracking_multiple_objects(env_fixture):
    """Test tracking multiple objects by their entity IDs."""
    env = env_fixture
    world = env._world

    # Arrange: Add multiple objects and track them by ID
    cow1 = world_utils.add_object_to_world(world, objects.Cow, (5, 5))
    cow2 = world_utils.add_object_to_world(world, objects.Cow, (6, 5))
    zombie = world_utils.add_object_to_world(world, objects.Zombie, (7, 5), env._player)

    # Create a tracking dictionary
    tracked_objects = {
        cow1.entity_id: cow1,
        cow2.entity_id: cow2,
        zombie.entity_id: zombie,
    }

    # Act: Move objects around
    world.move(cow1, (8, 5))
    world.move(zombie, (9, 5))

    # Assert: Can still access objects by their entity IDs
    assert tracked_objects[cow1.entity_id] is cow1
    assert tracked_objects[cow2.entity_id] is cow2
    assert tracked_objects[zombie.entity_id] is zombie

    # Verify positions changed but IDs didn't
    assert tuple(cow1.pos) == (8, 5)
    assert tuple(zombie.pos) == (9, 5)


def test_entity_id_robustness_to_errors(env_fixture):
    """Test that entity_id property handles edge cases gracefully."""
    env = env_fixture
    world = env._world

    # Arrange: Create an object with invalid position
    cow = objects.Cow(world, (999, 999))  # Position outside world bounds

    # Act & Assert: Should return 0 for invalid position
    assert cow.entity_id == 0

    # Test with removed object
    cow.removed = True
    assert cow.entity_id == 0


def test_entity_id_with_player(env_fixture):
    """Test that the player also has an entity ID."""
    env = env_fixture
    player = env._player

    # Assert: Player has a valid entity ID
    assert player.entity_id > 0

    # Act: Move player
    initial_id = player.entity_id
    player.move((1, 0))  # Move right

    # Assert: Player's entity ID remains the same
    assert player.entity_id == initial_id


def test_entity_id_after_world_reset(env_fixture):
    """Test entity ID behavior after world reset."""
    env = env_fixture
    world = env._world

    # Arrange: Add some objects
    cow = world_utils.add_object_to_world(world, objects.Cow, (5, 5))
    initial_id = cow.entity_id

    # Act: Reset the world
    world.reset()

    # Assert: Object should have ID 0 since it's no longer in the world
    # Note: world.reset() doesn't mark objects as removed, it just clears the world
    # So we check that the entity_id returns 0 since the object is no longer tracked
    assert cow.entity_id == 0


def test_entity_id_with_arrow_projectiles(env_fixture):
    """Test entity ID with arrow projectiles that move and get removed."""
    env = env_fixture
    world = env._world
    player = env._player

    # Arrange: Add a skeleton that will shoot arrows
    skeleton = world_utils.add_object_to_world(world, objects.Skeleton, (5, 5), player)

    # Move player close to skeleton to trigger shooting
    player_utils.set_player_position(player, (5, 6))

    # Act: Advance steps to make skeleton shoot
    game_utils.advance_steps(env, 10, "noop")

    # Find any arrows that were created
    arrows = [obj for obj in world.objects if isinstance(obj, objects.Arrow)]

    if arrows:
        arrow = arrows[0]
        arrow_id = arrow.entity_id

        # Assert: Arrow has a valid entity ID
        assert arrow_id > 0

        # Act: Wait for arrow to hit something or go out of bounds
        game_utils.advance_steps(env, 20, "noop")

        # Assert: Arrow should be removed and have ID 0
        assert arrow.removed is True
        assert arrow.entity_id == 0
