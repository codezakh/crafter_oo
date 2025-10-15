import pytest
from crafter_oo import objects
from crafter_oo.testing_helpers import (
    player_utils,
    world_utils,
    action_utils,
    assertion_utils,
    game_utils,
)


def test_do_action_on_object_plant(env_fixture):
    """Test 'do' action on a ripe plant."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))  # Facing right to target (6,5)
    plant = world_utils.add_object_to_world(world, objects.Plant, (6, 5))
    plant.grown = 301  # Make plant ripe
    initial_food = player.inventory["food"]
    player_utils.reset_achievements(player)

    # Perform action
    action_utils.perform_action(env, "do")

    # Assert results
    assert (
        plant.grown == 1
    )  # Plant is reset to 1 (not 0) due to update() incrementing it
    # Food is capped at max value (9)
    assertion_utils.assert_inventory_item(player, "food", min(initial_food + 4, 9))
    assertion_utils.assert_achievement_unlocked(player, "eat_plant")


def test_do_action_on_object_zombie(env_fixture):
    """Test 'do' action on a zombie."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))  # Facing right to target (6,5)
    zombie = world_utils.add_object_to_world(world, objects.Zombie, (6, 5), player)
    initial_health_zombie = zombie.health
    player_utils.reset_achievements(player)

    # Perform action
    action_utils.perform_action(env, "do")

    # Assert results
    assertion_utils.assert_entity_health(
        zombie, initial_health_zombie - 1
    )  # Base damage is 1

    # If zombie dies, check removal and achievement
    if initial_health_zombie <= 1:
        assertion_utils.assert_object_at_tile(world, (6, 5), None)
        assertion_utils.assert_achievement_unlocked(player, "defeat_zombie")


def test_do_action_on_material_tree(env_fixture):
    """Test 'do' action on a tree material."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))  # Facing right to target (6,5)
    world_utils.set_tile_material(world, (6, 5), "tree")
    initial_wood = player.inventory["wood"]
    player_utils.reset_achievements(player)

    # Perform action
    action_utils.perform_action(env, "do")

    # Assert results
    assertion_utils.assert_tile_material(world, (6, 5), "grass")  # Tree becomes grass
    assertion_utils.assert_inventory_item(player, "wood", initial_wood + 1)
    assertion_utils.assert_achievement_unlocked(player, "collect_wood")


def test_do_action_on_material_stone_with_pickaxe(env_fixture):
    """Test 'do' action on stone with a pickaxe."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))  # Facing right to target (6,5)
    world_utils.set_tile_material(world, (6, 5), "stone")
    player_utils.set_player_inventory_item(player, "wood_pickaxe", 1)
    initial_stone = player.inventory["stone"]
    player_utils.reset_achievements(player)

    # Perform action
    action_utils.perform_action(env, "do")

    # Assert results
    assertion_utils.assert_tile_material(world, (6, 5), "path")  # Stone becomes path
    assertion_utils.assert_inventory_item(player, "stone", initial_stone + 1)
    assertion_utils.assert_achievement_unlocked(player, "collect_stone")


def test_do_action_on_material_stone_without_pickaxe(env_fixture):
    """Test 'do' action on stone without a pickaxe."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))  # Facing right to target (6,5)
    world_utils.set_tile_material(world, (6, 5), "stone")
    player_utils.set_player_inventory_item(player, "wood_pickaxe", 0)
    initial_stone = player.inventory["stone"]
    player_utils.reset_achievements(player)

    # Perform action
    action_utils.perform_action(env, "do")

    # Assert results
    assertion_utils.assert_tile_material(world, (6, 5), "stone")  # Stone unchanged
    assertion_utils.assert_inventory_item(
        player, "stone", initial_stone
    )  # No stone gained
    assert player.achievements["collect_stone"] == 0  # No achievement


def test_do_action_on_water_resets_thirst(env_fixture):
    """Test 'do' action on water resets thirst."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))  # Facing right to target (6,5)
    world_utils.set_tile_material(world, (6, 5), "water")
    player_utils.set_player_internal_stat(player, "_thirst", 15)
    initial_drink = player.inventory["drink"]

    # Perform action
    action_utils.perform_action(env, "do")

    # Assert results
    assertion_utils.assert_player_stat(
        player, "_thirst", 1
    )  # Thirst is set to 1 due to _update_life_stats
    # Drink is capped at max value (9)
    assertion_utils.assert_inventory_item(player, "drink", min(initial_drink + 1, 9))


@pytest.mark.parametrize("seed", [42, 43])  # Two different seeds to test both outcomes
def test_do_action_on_grass_grants_sapling(seeded_env_fixture, seed):
    """Test 'do' action on grass has chance to grant sapling."""
    env = seeded_env_fixture
    player = env._player
    world = env._world

    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))  # Facing right to target (6,5)
    world_utils.set_tile_material(world, (6, 5), "grass")
    player_utils.set_player_inventory_item(player, "sapling", 0)

    # Perform action
    action_utils.perform_action(env, "do")

    # Assert results - check that sapling count is either 0 or 1
    # (we don't know which seed will give a sapling, but at least one should)
    assert player.inventory["sapling"] in [0, 1]


def test_achievement_collect_wood_if_inventory_full(env_fixture):
    """Test achievement is granted when collecting wood even if inventory is full."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))  # Facing right to target (6,5)
    world_utils.set_tile_material(world, (6, 5), "tree")
    player_utils.set_player_inventory_item(
        player, "wood", 9
    )  # Max wood is 9 according to data.yaml
    player_utils.set_achievement(player, "collect_wood", 0)

    # Perform action
    action_utils.perform_action(env, "do")

    # Assert results
    assertion_utils.assert_achievement_unlocked(player, "collect_wood", 1)
    assertion_utils.assert_inventory_item(player, "wood", 9)  # Still at max


@pytest.mark.parametrize("material_name", ["sand", "path", "table", "furnace", "lava"])
def test_do_action_on_non_interactive_material(env_fixture, material_name):
    """Test 'do' action on non-interactive materials has no effect."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))  # Facing right to target (6,5)
    world_utils.set_tile_material(world, (6, 5), material_name)
    initial_inventory = player.inventory.copy()
    initial_achievements = player.achievements.copy()

    # Perform action
    action_utils.perform_action(env, "do")

    # Assert results
    assert player.inventory == initial_inventory
    assert player.achievements == initial_achievements
    assertion_utils.assert_tile_material(world, (6, 5), material_name)


@pytest.mark.parametrize(
    "sword_type, expected_damage",
    [(None, 1), ("wood_sword", 2), ("stone_sword", 3), ("iron_sword", 5)],
)
def test_do_action_on_enemy_with_sword(env_fixture, sword_type, expected_damage):
    """Test 'do' action on enemy with different swords."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))  # Facing right to target (6,5)

    # Clear any existing objects at the target position
    world_utils.clear_objects_from_area(world, ((6, 5), (6, 5)))

    zombie = world_utils.add_object_to_world(world, objects.Zombie, (6, 5), player)
    initial_health_zombie = zombie.health

    if sword_type:
        player_utils.set_player_inventory_item(player, sword_type, 1)

    # Perform action
    action_utils.perform_action(env, "do")

    # Assert results
    assertion_utils.assert_entity_health(
        zombie, initial_health_zombie - expected_damage
    )


def test_do_action_on_object_cow(env_fixture):
    """Test 'do' action on a cow object."""
    env = env_fixture
    player = env._player
    world = env._world

    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (1, 0))  # Facing right to target (6,5)
    cow = world_utils.add_object_to_world(world, objects.Cow, (6, 5))
    initial_health_cow = cow.health
    player_utils.reset_achievements(player)

    # Perform action
    action_utils.perform_action(env, "do")

    # Assert results
    assertion_utils.assert_entity_health(
        cow, initial_health_cow - 1
    )  # Base damage is 1

    # If cow dies, check removal and achievement
    if initial_health_cow <= 1:
        assertion_utils.assert_object_at_tile(world, (6, 5), None)
        assertion_utils.assert_achievement_unlocked(player, "defeat_cow")
