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


def test_cow_can_move_randomly_across_seeds():
    """Test that a cow can move randomly when conditions allow."""
    # Test a few different seeds to ensure movement is possible
    seeds = [42, 123, 999]
    steps = 10
    moved_seeds = []

    for seed in seeds:
        from crafter.env import Env

        env = Env(seed=seed)
        env.reset()
        world = env._world
        player = env._player

        # First clear the area and set up grass tiles
        for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
            world_utils.set_tile_material(world, (5 + dx, 5 + dy), "grass")
            world_utils.clear_objects_from_area(
                world, ((5 + dx, 5 + dy), (5 + dx, 5 + dy))
            )

        # Then place player and cow
        player_utils.set_player_position(player, (5, 6))  # One tile away
        cow = world_utils.add_object_to_world(world, objects.Cow, (5, 5))
        initial_pos = tuple(cow.pos)

        moved = False
        for step in range(steps):
            game_utils.advance_steps(env, 1, "noop")
            if tuple(cow.pos) != initial_pos:
                moved = True
                break
        if moved:
            moved_seeds.append(seed)

    assert (
        moved_seeds
    ), f"Cow did not move for any tested seed in {steps} steps, but should move randomly for at least one."


def test_cow_removed_at_zero_health(env_fixture):
    """Test that a cow is removed from the world when its health reaches zero."""
    env = env_fixture
    world = env._world

    # Arrange: Place cow and set its health to 1
    cow = world_utils.add_object_to_world(world, objects.Cow, (5, 5))
    cow.health = 1

    # Act: Set health to 0 and advance step to trigger update
    cow.health = 0
    # Make sure cow is within player's view distance so its update is called
    player_utils.set_player_position(env._player, (5, 6))  # One tile away
    game_utils.advance_steps(env, 1, "noop")

    # Assert: Cow should be marked as removed and not present in the world
    assert cow.removed is True
    assertion_utils.assert_object_at_tile(world, (5, 5), None)


def test_cow_stays_in_place_when_surrounded(env_fixture):
    """Test that a cow cannot move when surrounded by non-walkable tiles."""
    env = env_fixture
    world = env._world

    # Arrange: Place cow and surround it with non-walkable tiles
    cow = world_utils.add_object_to_world(world, objects.Cow, (5, 5))
    initial_pos = tuple(cow.pos)

    # Surround cow with stone (non-walkable)
    for dx, dy in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
        world_utils.set_tile_material(world, (5 + dx, 5 + dy), "stone")

    # Act: Advance several steps to give multiple chances to move
    game_utils.advance_steps(env, 5, "noop")

    # Assert: Cow should remain in its initial position
    assert tuple(cow.pos) == initial_pos


def test_cow_cannot_move_into_occupied_tile(env_fixture):
    """Test that a cow cannot move into a tile occupied by another object."""
    env = env_fixture
    world = env._world

    # Arrange: Place cow and another cow in adjacent tile
    cow = world_utils.add_object_to_world(world, objects.Cow, (5, 5))
    initial_pos = tuple(cow.pos)

    # Place another cow in an adjacent tile
    world_utils.set_tile_material(world, (6, 5), "grass")
    world_utils.add_object_to_world(world, objects.Cow, (6, 5))

    # Act: Advance several steps to give multiple chances to move
    game_utils.advance_steps(env, 5, "noop")

    # Assert: First cow should not be in the position of the second cow
    assert tuple(cow.pos) != (6, 5)
