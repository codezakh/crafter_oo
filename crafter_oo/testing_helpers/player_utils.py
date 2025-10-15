import numpy as np
from crafter_oo import constants


def set_player_position(player_obj, pos_tuple):
    """Set the player's position to the specified coordinates.

    Args:
        player_obj: The player object (env._player)
        pos_tuple: (x, y) tuple of coordinates
    """
    player_obj.pos = np.array(pos_tuple)


def set_player_facing(player_obj, facing_tuple):
    """Set the player's facing direction.

    Args:
        player_obj: The player object (env._player)
        facing_tuple: (dx, dy) tuple representing direction
    """
    player_obj.facing = np.array(facing_tuple)


def set_player_inventory_item(player_obj, item_name, quantity):
    """Set the quantity of a specific item in the player's inventory.

    Args:
        player_obj: The player object (env._player)
        item_name: Name of the item to set
        quantity: Desired quantity (will be clamped to [0, max])

    Raises:
        ValueError: If item_name is not a valid inventory item
    """
    if item_name not in player_obj.inventory:
        raise ValueError(f"Unknown item: {item_name}")
    max_val = constants.items[item_name].get("max", float("inf"))
    player_obj.inventory[item_name] = max(0, min(quantity, max_val))


def set_player_internal_stat(player_obj, stat_name, value):
    """Set an internal player stat (_hunger, _thirst, _fatigue, _recover).

    Args:
        player_obj: The player object (env._player)
        stat_name: Name of the internal stat
        value: Desired value
    """
    if not hasattr(player_obj, stat_name):
        raise ValueError(f"Unknown internal stat: {stat_name}")
    setattr(player_obj, stat_name, value)


def set_player_sleeping(player_obj, is_sleeping):
    """Set the player's sleeping status.

    Args:
        player_obj: The player object (env._player)
        is_sleeping: Boolean indicating if player should be sleeping
    """
    player_obj.sleeping = bool(is_sleeping)


def reset_achievements(player_obj):
    """Reset all player achievements to 0."""
    for achievement in player_obj.achievements:
        player_obj.achievements[achievement] = 0


def set_achievement(player_obj, achievement_name, count):
    """Set a specific achievement count.

    Args:
        player_obj: The player object (env._player)
        achievement_name: Name of the achievement
        count: Desired count
    """
    if achievement_name not in player_obj.achievements:
        raise ValueError(f"Unknown achievement: {achievement_name}")
    player_obj.achievements[achievement_name] = count
