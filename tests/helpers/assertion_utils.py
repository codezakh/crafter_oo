import numpy as np


def assert_player_position(player_obj, expected_pos_tuple, msg=""):
    """Assert that the player is at the expected position.

    Args:
        player_obj: The player object (env._player)
        expected_pos_tuple: (x, y) tuple of expected coordinates
        msg: Optional message to include in assertion error
    """
    actual_pos = tuple(player_obj.pos)
    assert (
        actual_pos == expected_pos_tuple
    ), f"Player position mismatch. Expected: {expected_pos_tuple}, Got: {actual_pos}. {msg}"


def assert_player_facing(player_obj, expected_facing_tuple, msg=""):
    """Assert that the player is facing the expected direction.

    Args:
        player_obj: The player object (env._player)
        expected_facing_tuple: (dx, dy) tuple of expected facing
        msg: Optional message to include in assertion error
    """
    actual_facing = tuple(player_obj.facing)
    assert (
        actual_facing == expected_facing_tuple
    ), f"Player facing mismatch. Expected: {expected_facing_tuple}, Got: {actual_facing}. {msg}"


def assert_inventory_item(player_obj, item_name, expected_quantity, msg=""):
    """Assert that the player has the expected quantity of an item.

    Args:
        player_obj: The player object (env._player)
        item_name: Name of the item to check
        expected_quantity: Expected quantity
        msg: Optional message to include in assertion error
    """
    actual_quantity = player_obj.inventory[item_name]
    assert (
        actual_quantity == expected_quantity
    ), f"Inventory item '{item_name}' quantity mismatch. Expected: {expected_quantity}, Got: {actual_quantity}. {msg}"


def assert_achievement_unlocked(player_obj, achievement_name, min_count=1, msg=""):
    """Assert that an achievement has been unlocked at least min_count times.

    Args:
        player_obj: The player object (env._player)
        achievement_name: Name of the achievement to check
        min_count: Minimum expected count (default: 1)
        msg: Optional message to include in assertion error
    """
    actual_count = player_obj.achievements[achievement_name]
    assert (
        actual_count >= min_count
    ), f"Achievement '{achievement_name}' count too low. Expected >= {min_count}, Got: {actual_count}. {msg}"


def assert_player_stat(player_obj, stat_name, expected_value, msg=""):
    """Assert that a player stat (health, energy, or internal stat) has the expected value.

    Args:
        player_obj: The player object (env._player)
        stat_name: Name of the stat to check
        expected_value: Expected value
        msg: Optional message to include in assertion error
    """
    if stat_name.startswith("_"):
        actual_value = getattr(player_obj, stat_name)
    else:
        actual_value = player_obj.inventory[stat_name]
    assert (
        actual_value == expected_value
    ), f"Player stat '{stat_name}' mismatch. Expected: {expected_value}, Got: {actual_value}. {msg}"


def assert_tile_material(world_obj, pos_tuple, expected_material_name, msg=""):
    """Assert that a tile has the expected material.

    Args:
        world_obj: The world object (env._world)
        pos_tuple: (x, y) tuple of coordinates to check
        expected_material_name: Expected material name
        msg: Optional message to include in assertion error
    """
    material, _ = world_obj[pos_tuple]
    assert (
        material == expected_material_name
    ), f"Tile material mismatch at {pos_tuple}. Expected: {expected_material_name}, Got: {material}. {msg}"


def assert_object_at_tile(world_obj, pos_tuple, expected_obj_class_or_None, msg=""):
    """Assert that a tile has the expected object (or no object).

    Args:
        world_obj: The world object (env._world)
        pos_tuple: (x, y) tuple of coordinates to check
        expected_obj_class_or_None: Expected object class or None for no object
        msg: Optional message to include in assertion error
    """
    _, obj = world_obj[pos_tuple]
    if expected_obj_class_or_None is None:
        assert obj is None, f"Expected no object at {pos_tuple}, but found one. {msg}"
    else:
        assert isinstance(
            obj, expected_obj_class_or_None
        ), f"Object type mismatch at {pos_tuple}. Expected: {expected_obj_class_or_None.__name__}, Got: {type(obj).__name__}. {msg}"


def assert_entity_health(entity_obj, expected_health, msg=""):
    """Assert that an entity (mob, plant, etc.) has the expected health.

    Args:
        entity_obj: The entity object to check
        expected_health: Expected health value
        msg: Optional message to include in assertion error
    """
    actual_health = entity_obj.health
    assert (
        actual_health == expected_health
    ), f"Entity health mismatch. Expected: {expected_health}, Got: {actual_health}. {msg}"
