from crafter_oo import constants, objects


def set_tile_material(world_obj, pos_tuple, material_name_str):
    """Set the material of a specific tile.

    Args:
        world_obj: The world object (env._world)
        pos_tuple: (x, y) tuple of coordinates
        material_name_str: Name of the material to set

    Raises:
        ValueError: If material_name_str is not a valid material
    """
    if (
        material_name_str not in world_obj._mat_ids
        and material_name_str not in constants.materials
    ):
        raise ValueError(f"Unknown material: {material_name_str}")
    world_obj[pos_tuple] = material_name_str


def add_object_to_world(world_obj, obj_class, pos_tuple, *args):
    """Add a new object to the world at specified coordinates.

    Args:
        world_obj: The world object (env._world)
        obj_class: Class of object to create (e.g., objects.Cow)
        pos_tuple: (x, y) tuple of coordinates
        *args: Additional arguments for object constructor

    Returns:
        The newly created object instance
    """
    new_obj = obj_class(world_obj, pos_tuple, *args)
    world_obj.add(new_obj)
    return new_obj


def remove_object_from_world(world_obj, obj):
    """Remove an object from the world.

    Args:
        world_obj: The world object (env._world)
        obj: The object instance to remove
    """
    world_obj.remove(obj)


def clear_objects_from_area(world_obj, area_bounds, obj_type=None):
    """Remove all objects (or specific type) from an area.

    Args:
        world_obj: The world object (env._world)
        area_bounds: ((min_x, min_y), (max_x, max_y)) tuple defining area
        obj_type: Optional class to filter objects by type
    """
    (min_x, min_y), (max_x, max_y) = area_bounds
    to_remove = []

    for obj in world_obj._objects:
        if obj is None or obj.removed:
            continue
        x, y = obj.pos
        if min_x <= x <= max_x and min_y <= y <= max_y:
            if obj_type is None or isinstance(obj, obj_type):
                to_remove.append(obj)

    for obj in to_remove:
        world_obj.remove(obj)


def clear_all_objects(world_obj, obj_type=None):
    """Remove all objects (or specific type) from the entire world.

    Args:
        world_obj: The world object (env._world)
        obj_type: Optional class to filter objects by type
    """
    to_remove = []
    for obj in world_obj._objects:
        if obj is None or obj.removed:
            continue
        if obj_type is None or isinstance(obj, obj_type):
            to_remove.append(obj)

    for obj in to_remove:
        world_obj.remove(obj)


def set_daylight(world_obj, level):
    """Set the world's daylight level.

    Args:
        world_obj: The world object (env._world)
        level: Daylight level (0.0 to 1.0)
    """
    world_obj.daylight = max(0.0, min(1.0, float(level)))
