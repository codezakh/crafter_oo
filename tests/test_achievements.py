import pytest
from crafter_oo import objects
from crafter_oo.testing_helpers import (
    player_utils,
    world_utils,
    action_utils,
    assertion_utils,
    game_utils,
)


def test_player_achievements_persist_across_episodes(env_fixture):
    """Test that achievements persist when a new episode starts."""
    env = env_fixture
    player = env._player

    # Set an achievement
    player_utils.set_achievement(player, "collect_wood", 1)

    # Reset environment to start new episode
    env.reset()

    # Assert achievement persists
    assert player.achievements["collect_wood"] == 1


def test_achievement_unlock_collect_wood(env_fixture):
    """Test that collecting wood unlocks the collect_wood achievement."""
    env = env_fixture
    player = env._player
    world = env._world

    # Arrange
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))  # Face right
    world_utils.set_tile_material(world, (6, 5), "tree")
    player_utils.reset_achievements(player)

    # Act
    action_utils.perform_action(env, "do")

    # Assert
    assertion_utils.assert_achievement_unlocked(player, "collect_wood")


def test_achievement_unlock_collect_stone(env_fixture):
    """Test that collecting stone unlocks the collect_stone achievement."""
    env = env_fixture
    player = env._player
    world = env._world

    # Arrange
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))
    world_utils.set_tile_material(world, (6, 5), "stone")
    player_utils.set_player_inventory_item(
        player, "wood_pickaxe", 1
    )  # Need pickaxe to collect stone
    player_utils.reset_achievements(player)

    # Act
    action_utils.perform_action(env, "do")

    # Assert
    assertion_utils.assert_achievement_unlocked(player, "collect_stone")


def test_achievement_unlock_defeat_zombie(env_fixture):
    """Test that defeating a zombie unlocks the defeat_zombie achievement."""
    env = env_fixture
    player = env._player
    world = env._world

    # Arrange
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))
    zombie = world_utils.add_object_to_world(world, objects.Zombie, (6, 5), player)
    zombie.health = 1  # Set low health for easy defeat
    player_utils.reset_achievements(player)

    # Act
    action_utils.perform_action(env, "do")

    # Assert
    assertion_utils.assert_achievement_unlocked(player, "defeat_zombie")


def test_achievement_unlock_defeat_skeleton(env_fixture):
    """Test that defeating a skeleton unlocks the defeat_skeleton achievement."""
    env = env_fixture
    player = env._player
    world = env._world

    # Arrange
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))
    skeleton = world_utils.add_object_to_world(world, objects.Skeleton, (6, 5), player)
    skeleton.health = 1  # Set low health for easy defeat
    player_utils.reset_achievements(player)

    # Act
    action_utils.perform_action(env, "do")

    # Assert
    assertion_utils.assert_achievement_unlocked(player, "defeat_skeleton")


def test_achievement_unlock_eat_plant(env_fixture):
    """Test that eating a plant unlocks the eat_plant achievement."""
    env = env_fixture
    player = env._player
    world = env._world

    # Arrange
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))
    # Ensure target tile is empty
    world_utils.clear_objects_from_area(world, ((6, 5), (6, 5)))
    plant = objects.Plant(world, (6, 5))
    plant.grown = 301  # Make it ripe
    world.add(plant)
    player_utils.reset_achievements(player)

    # Act
    action_utils.perform_action(env, "do")

    # Assert
    assertion_utils.assert_achievement_unlocked(player, "eat_plant")


def test_achievement_unlock_make_wood_pickaxe(env_fixture):
    """Test that crafting a wood pickaxe unlocks the make_wood_pickaxe achievement."""
    env = env_fixture
    player = env._player
    world = env._world

    # Arrange
    player_utils.set_player_position(player, (5, 5))
    world_utils.set_tile_material(world, (5, 6), "table")  # Need table nearby
    player_utils.set_player_inventory_item(player, "wood", 1)
    player_utils.reset_achievements(player)

    # Act
    action_utils.perform_action(env, "make_wood_pickaxe")

    # Assert
    assertion_utils.assert_achievement_unlocked(player, "make_wood_pickaxe")


def test_achievement_unlock_make_stone_pickaxe(env_fixture):
    """Test that crafting a stone pickaxe unlocks the make_stone_pickaxe achievement."""
    env = env_fixture
    player = env._player
    world = env._world

    # Arrange
    player_utils.set_player_position(player, (5, 5))
    world_utils.set_tile_material(world, (5, 6), "table")
    player_utils.set_player_inventory_item(player, "wood", 3)
    player_utils.set_player_inventory_item(player, "stone", 2)
    player_utils.reset_achievements(player)

    # Act
    action_utils.perform_action(env, "make_stone_pickaxe")

    # Assert
    assertion_utils.assert_achievement_unlocked(player, "make_stone_pickaxe")


def test_achievement_unlock_make_iron_pickaxe(env_fixture):
    """Test that crafting an iron pickaxe unlocks the make_iron_pickaxe achievement."""
    env = env_fixture
    player = env._player
    world = env._world

    # Arrange
    player_utils.set_player_position(player, (5, 5))
    world_utils.set_tile_material(world, (5, 6), "table")
    world_utils.set_tile_material(world, (6, 5), "furnace")  # Need furnace nearby
    player_utils.set_player_inventory_item(player, "wood", 1)
    player_utils.set_player_inventory_item(player, "coal", 1)
    player_utils.set_player_inventory_item(player, "iron", 1)
    player_utils.reset_achievements(player)

    # Act
    action_utils.perform_action(env, "make_iron_pickaxe")

    # Assert
    assertion_utils.assert_achievement_unlocked(player, "make_iron_pickaxe")


def test_achievement_unlock_make_wood_sword(env_fixture):
    """Test that crafting a wood sword unlocks the make_wood_sword achievement."""
    env = env_fixture
    player = env._player
    world = env._world

    # Arrange
    player_utils.set_player_position(player, (5, 5))
    world_utils.set_tile_material(world, (5, 6), "table")
    player_utils.set_player_inventory_item(player, "wood", 2)
    player_utils.reset_achievements(player)

    # Act
    action_utils.perform_action(env, "make_wood_sword")

    # Assert
    assertion_utils.assert_achievement_unlocked(player, "make_wood_sword")


def test_achievement_unlock_make_stone_sword(env_fixture):
    """Test that crafting a stone sword unlocks the make_stone_sword achievement."""
    env = env_fixture
    player = env._player
    world = env._world

    # Arrange
    player_utils.set_player_position(player, (5, 5))
    world_utils.set_tile_material(world, (5, 6), "table")
    player_utils.set_player_inventory_item(player, "wood", 2)
    player_utils.set_player_inventory_item(player, "stone", 2)
    player_utils.reset_achievements(player)

    # Act
    action_utils.perform_action(env, "make_stone_sword")

    # Assert
    assertion_utils.assert_achievement_unlocked(player, "make_stone_sword")


def test_achievement_unlock_make_iron_sword(env_fixture):
    """Test that crafting an iron sword unlocks the make_iron_sword achievement."""
    env = env_fixture
    player = env._player
    world = env._world

    # Arrange
    player_utils.set_player_position(player, (5, 5))
    world_utils.set_tile_material(world, (5, 6), "table")
    world_utils.set_tile_material(world, (6, 5), "furnace")
    player_utils.set_player_inventory_item(player, "wood", 1)
    player_utils.set_player_inventory_item(player, "coal", 1)
    player_utils.set_player_inventory_item(player, "iron", 1)
    player_utils.reset_achievements(player)

    # Act
    action_utils.perform_action(env, "make_iron_sword")

    # Assert
    assertion_utils.assert_achievement_unlocked(player, "make_iron_sword")


def test_achievement_unlock_place_stone(env_fixture):
    """Test that placing stone unlocks the place_stone achievement."""
    env = env_fixture
    player = env._player
    world = env._world

    # Arrange
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))
    world_utils.set_tile_material(world, (6, 5), "grass")
    player_utils.set_player_inventory_item(player, "stone", 1)
    player_utils.reset_achievements(player)

    # Act
    action_utils.perform_action(env, "place_stone")

    # Assert
    assertion_utils.assert_achievement_unlocked(player, "place_stone")


def test_achievement_unlock_place_table(env_fixture):
    """Test that placing a table unlocks the place_table achievement."""
    env = env_fixture
    player = env._player
    world = env._world

    # Arrange
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))
    world_utils.set_tile_material(world, (6, 5), "grass")
    player_utils.set_player_inventory_item(player, "wood", 2)
    player_utils.reset_achievements(player)

    # Act
    action_utils.perform_action(env, "place_table")

    # Assert
    assertion_utils.assert_achievement_unlocked(player, "place_table")


def test_achievement_unlock_place_furnace(env_fixture):
    """Test that placing a furnace unlocks the place_furnace achievement."""
    env = env_fixture
    player = env._player
    world = env._world

    # Arrange
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))
    world_utils.set_tile_material(world, (6, 5), "grass")
    player_utils.set_player_inventory_item(player, "stone", 4)
    player_utils.reset_achievements(player)

    # Act
    action_utils.perform_action(env, "place_furnace")

    # Assert
    assertion_utils.assert_achievement_unlocked(player, "place_furnace")


def test_achievement_unlock_place_plant(env_fixture):
    """Test that placing a plant unlocks the place_plant achievement."""
    env = env_fixture
    player = env._player
    world = env._world

    # Arrange
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))
    world_utils.set_tile_material(world, (6, 5), "grass")
    player_utils.set_player_inventory_item(player, "sapling", 1)
    player_utils.reset_achievements(player)

    # Act
    action_utils.perform_action(env, "place_plant")

    # Assert
    assertion_utils.assert_achievement_unlocked(player, "place_plant")


def test_achievement_unlock_wake_up(env_fixture):
    """Test that waking up from sleep unlocks the wake_up achievement."""
    env = env_fixture
    player = env._player

    # Arrange
    player_utils.set_player_sleeping(player, True)
    player_utils.set_player_inventory_item(player, "energy", 8)  # One below max
    player_utils.set_player_inventory_item(player, "food", 1)  # Need food
    player_utils.set_player_inventory_item(player, "drink", 1)  # Need drink
    player_utils.set_player_internal_stat(
        player, "_fatigue", -10
    )  # To ensure energy gain
    player_utils.reset_achievements(player)

    # Act
    # Need to advance multiple steps to reach max energy
    for _ in range(10):  # Should be enough steps to reach max energy
        game_utils.advance_steps(env, 1, "noop")
        if not player.sleeping:
            break

    # Assert
    assertion_utils.assert_achievement_unlocked(player, "wake_up")
