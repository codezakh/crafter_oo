"""
State reconstruction utilities for Crafter.

This module provides utilities to reconstruct a complete game world
from an exported state, including handling object relationships.
"""

from typing import Dict, Optional, Any, TYPE_CHECKING
from collections import defaultdict
import itertools

from . import engine, objects, constants
from .state_export import (
    WorldState,
    PlayerState,
    ZombieState,
    SkeletonState,
    PlantState,
    ArrowState,
    CowState,
    FenceState,
)

if TYPE_CHECKING:
    from . import env


def reconstruct_world_from_state(
    state: WorldState,
) -> engine.World:
    """Reconstruct a complete game world from an exported state.

    This function handles:
    - Material reconstruction
    - Object creation and positioning
    - Object state restoration (health, inventory, etc.)
    - Object relationship restoration (player references)
    - Random state restoration

    Args:
        state: The exported world state
        chunk_size: Chunk size for the new world (default: (2, 2))

    Returns:
        A new World instance with the reconstructed state
    """
    # Create new world
    world = engine.World(
        area=state.size,
        materials=list(constants.materials),
        chunk_size=state.chunk_size,
    )

    # Set daylight
    world.daylight = state.daylight

    # Set random state
    world.set_random_state(state.random_state.get_state())

    # Reconstruct materials
    for x in range(state.size[0]):
        for y in range(state.size[1]):
            material = state.materials[x][y]
            if material is not None:
                world[(x, y)] = material

    # First pass: create player first (if exists)
    player_obj = None

    obj_map: dict[int, engine.GameObject] = {}

    # Find and create player first
    for obj_state in state.objects:
        if isinstance(obj_state, PlayerState):
            player_obj = _create_player_from_state(world, obj_state)
            if player_obj is not None:
                world.add(player_obj)
                obj_map[player_obj.entity_id] = player_obj
            break

    # Second pass: create all other objects with proper relationships
    for obj_state in state.objects:
        if isinstance(obj_state, PlayerState):
            continue  # Already created player

        obj = _create_object_from_state(world, obj_state, player_obj)
        if obj is not None:
            world.add(obj)
            obj_map[obj.entity_id] = obj

    # Set entity_id_counter
    world.entity_id_counter.set_state(state.entity_id_counter_state)

    # Set chunks
    world_chunks: dict[tuple[int, int, int, int], set[engine.GameObject]] = defaultdict(
        set
    )
    for chunk_state in state.chunks:
        world_chunks[chunk_state.chunk_key] = {
            obj_map[entity_id] for entity_id in chunk_state.objects
        }

    world._chunks = world_chunks

    # Set event bus
    world.event_bus = state.event_bus

    return world


def reconstruct_env_from_state(
    state: WorldState,
    area: tuple = (64, 64),
    view: tuple = (9, 9),
    size: tuple = (64, 64),
    reward: bool = True,
    length: int = 10000,
    seed: Optional[int] = None,
) -> "env.Env":
    """Reconstruct a complete environment from an exported state.

    This function creates a new environment and restores it to the exact state
    represented by the exported state, including step count and random state.

    Args:
        state: The exported world state
        area: World area size (default: (64, 64))
        view: View size (default: (9, 9))
        size: Observation size (default: (64, 64))
        reward: Whether to compute rewards (default: True)
        length: Maximum episode length (default: 10000)
        seed: Random seed (default: None)

    Returns:
        A new Env instance with the reconstructed state
    """
    from . import env

    # Create new environment
    env_instance = env.Env(
        area=area, view=view, size=size, reward=reward, length=length, seed=seed
    )

    # Reconstruct the world
    world = reconstruct_world_from_state(state)

    # Replace the environment's world
    env_instance._world = world

    # Set step count if available
    env_instance._step = state.step_count

    # Find and set the player reference
    for obj in world.objects:
        if isinstance(obj, objects.Player):
            env_instance._player = obj
            break

    # Set last health for reward calculation
    if env_instance._player:
        env_instance._last_health = env_instance._player.health

    # Initialize unlocked achievements set
    env_instance._unlocked = set()
    if env_instance._player:
        for achievement, count in env_instance._player.achievements.items():
            if count > 0:
                env_instance._unlocked.add(achievement)

    return env_instance


def _create_player_from_state(
    world: engine.World, player_state
) -> Optional[objects.Player]:
    """Create a player from its state representation.

    Args:
        world: The world to add the player to
        player_state: The player's state representation

    Returns:
        The created player, or None if creation failed
    """
    pos = (player_state.position.x, player_state.position.y)
    player = objects.Player(world, pos)
    _restore_player_state(player, player_state)
    return player


def _create_object_from_state(
    world: engine.World, obj_state, player_obj: Optional[objects.Player] = None
) -> Optional[engine.GameObject]:
    """Create an object from its state representation.

    Args:
        world: The world to add the object to
        obj_state: The object's state representation
        player_obj: Reference to the player (for zombies/skeletons)

    Returns:
        The created object, or None if creation failed
    """
    pos = (obj_state.position.x, obj_state.position.y)

    # Create object based on type
    if isinstance(obj_state, ZombieState):
        # Zombie requires player reference
        if player_obj is None:
            raise ValueError("Cannot create zombie without player reference")
        obj = objects.Zombie(world, pos, player_obj)
        obj.health = obj_state.health
        obj.cooldown = obj_state.cooldown
        obj.entity_id = obj_state.entity_id
        obj.removed = obj_state.removed
        return obj

    elif isinstance(obj_state, SkeletonState):
        # Skeleton requires player reference
        if player_obj is None:
            raise ValueError("Cannot create skeleton without player reference")
        obj = objects.Skeleton(world, pos, player_obj)
        obj.health = obj_state.health
        obj.reload = obj_state.reload
        obj.entity_id = obj_state.entity_id
        obj.removed = obj_state.removed
        return obj

    elif isinstance(obj_state, PlantState):
        # Plant
        obj = objects.Plant(world, pos)
        obj.health = obj_state.health
        obj.grown = obj_state.grown
        obj.entity_id = obj_state.entity_id
        obj.removed = obj_state.removed
        return obj

    elif isinstance(obj_state, ArrowState):
        # Arrow
        facing = (obj_state.facing.x, obj_state.facing.y)
        obj = objects.Arrow(world, pos, facing)
        obj.health = obj_state.health
        obj.entity_id = obj_state.entity_id
        obj.removed = obj_state.removed
        return obj

    elif isinstance(obj_state, CowState):
        # Cow
        obj = objects.Cow(world, pos)
        obj.health = obj_state.health
        obj.entity_id = obj_state.entity_id
        obj.removed = obj_state.removed
        return obj

    elif isinstance(obj_state, FenceState):
        # Fence
        obj = objects.Fence(world, pos)
        obj.health = obj_state.health
        obj.entity_id = obj_state.entity_id
        obj.removed = obj_state.removed
        return obj

    else:
        # Unknown type - fallback to Cow
        # obj = objects.Cow(world, pos)
        # obj.health = obj_state.health
        # return obj
        raise ValueError(f"Unknown object type: {type(obj_state)}")


def _restore_player_state(player: objects.Player, player_state) -> None:
    """Restore a player's complete state from its state representation.

    Args:
        player: The player object to restore
        player_state: The player's state representation
    """
    # Restore inventory
    for item, amount in player_state.inventory.model_dump().items():
        player.inventory[item] = amount

    # Restore basic properties
    player.health = player_state.health
    player.action = player_state.action
    player.sleeping = player_state.sleeping
    player._thirst = player_state.thirst
    player._hunger = player_state.hunger
    player._recover = player_state.recover
    player._fatigue = player_state.fatigue
    player._last_health = player_state.last_health

    # Restore facing direction
    player.facing = (player_state.facing.x, player_state.facing.y)

    # Restore achievements
    for achievement, value in player_state.achievements.model_dump().items():
        if value > 0:
            player.achievements[achievement] = value

    # Restore the entity_id
    player.entity_id = player_state.entity_id


def reconstruct_world_with_helpers(
    state: WorldState,
) -> engine.World:
    """Reconstruct a world using the helper utilities for better testing and validation.

    This version uses the helper utilities from tests.helpers to ensure
    proper state setting and provides better validation.

    Args:
        state: The exported world state
        chunk_size: Chunk size for the new world (default: (2, 2))

    Returns:
        A new World instance with the reconstructed state
    """
    try:
        from tests.helpers import world_utils
    except ImportError:
        # If helpers aren't available, fall back to basic reconstruction
        return reconstruct_world_from_state(state)

    # Create new world
    world = engine.World(
        area=state.size,
        materials=list(constants.materials),
        chunk_size=state.chunk_size,
    )

    # Set daylight
    world.daylight = state.daylight

    # Set random state
    world.set_random_state(state.random_state.get_state())

    # Reconstruct materials using helper
    for x in range(state.size[0]):
        for y in range(state.size[1]):
            material = state.materials[x][y]
            if material is not None:
                world_utils.set_tile_material(world, (x, y), material)

    # Reconstruct objects
    player_obj = None
    object_map: Dict[int, engine.GameObject] = {}

    for obj_state in state.objects:
        if isinstance(obj_state, PlayerState):
            # Player
            player_obj = world_utils.add_object_to_world(
                world, objects.Player, (obj_state.position.x, obj_state.position.y)
            )
            _restore_player_state_with_helpers(player_obj, obj_state)
            object_map[obj_state.entity_id] = player_obj

        elif isinstance(obj_state, ZombieState):
            # Zombie
            zombie_obj = world_utils.add_object_to_world(
                world,
                objects.Zombie,
                (obj_state.position.x, obj_state.position.y),
                player_obj,
            )
            zombie_obj.health = obj_state.health
            zombie_obj.cooldown = obj_state.cooldown
            object_map[obj_state.entity_id] = zombie_obj

        elif isinstance(obj_state, SkeletonState):
            # Skeleton
            skeleton_obj = world_utils.add_object_to_world(
                world,
                objects.Skeleton,
                (obj_state.position.x, obj_state.position.y),
                player_obj,
            )
            skeleton_obj.health = obj_state.health
            skeleton_obj.reload = obj_state.reload
            object_map[obj_state.entity_id] = skeleton_obj

        elif isinstance(obj_state, PlantState):
            # Plant
            plant_obj = world_utils.add_object_to_world(
                world, objects.Plant, (obj_state.position.x, obj_state.position.y)
            )
            plant_obj.health = obj_state.health
            plant_obj.grown = obj_state.grown
            object_map[obj_state.entity_id] = plant_obj

        elif isinstance(obj_state, ArrowState):
            # Arrow
            facing = (obj_state.facing.x, obj_state.facing.y)
            arrow_obj = world_utils.add_object_to_world(
                world,
                objects.Arrow,
                (obj_state.position.x, obj_state.position.y),
                facing,
            )
            arrow_obj.health = obj_state.health
            object_map[obj_state.entity_id] = arrow_obj

        else:
            # Cow or Fence
            if isinstance(obj_state, FenceState):
                obj = world_utils.add_object_to_world(
                    world, objects.Fence, (obj_state.position.x, obj_state.position.y)
                )
            else:
                obj = world_utils.add_object_to_world(
                    world, objects.Cow, (obj_state.position.x, obj_state.position.y)
                )
            obj.health = obj_state.health
            object_map[obj_state.entity_id] = obj

    return world


def _restore_player_state_with_helpers(player: objects.Player, player_state) -> None:
    """Restore player state using helper utilities.

    Args:
        player: The player object to restore
        player_state: The player's state representation
    """
    try:
        from tests.helpers import player_utils
    except ImportError:
        # Fall back to direct assignment
        _restore_player_state(player, player_state)
        return

    # Use helpers to set inventory
    for item, amount in player_state.inventory.model_dump().items():
        if amount > 0:
            player_utils.set_player_inventory_item(player, item, amount)

    # Set basic properties
    player.health = player_state.health
    player.action = player_state.action
    player_utils.set_player_sleeping(player, player_state.sleeping)

    # Set facing direction
    player_utils.set_player_facing(
        player, (player_state.facing.x, player_state.facing.y)
    )

    # Set achievements
    for achievement, value in player_state.achievements.model_dump().items():
        if value > 0:
            player_utils.set_achievement(player, achievement, value)


def validate_reconstruction(
    original_world: engine.World, reconstructed_world: engine.World
) -> Dict[str, Any]:
    """Validate that a reconstructed world matches the original.

    Args:
        original_world: The original world
        reconstructed_world: The reconstructed world

    Returns:
        Dictionary with validation results
    """
    results = {
        "materials_match": True,
        "object_count_match": True,
        "player_state_match": True,
        "object_positions_match": True,
        "random_state_match": True,
        "errors": [],
    }

    # Check materials
    for x in range(original_world.area[0]):
        for y in range(original_world.area[1]):
            orig_material, _ = original_world[(x, y)]
            recon_material, _ = reconstructed_world[(x, y)]
            if orig_material != recon_material:
                results["materials_match"] = False
                results["errors"].append(
                    f"Material mismatch at ({x}, {y}): {orig_material} != {recon_material}"
                )

    # Check object count
    if len(original_world.objects) != len(reconstructed_world.objects):
        results["object_count_match"] = False
        results["errors"].append(
            f"Object count mismatch: {len(original_world.objects)} != {len(reconstructed_world.objects)}"
        )

    # Check player state
    orig_player = next(
        (obj for obj in original_world.objects if isinstance(obj, objects.Player)), None
    )
    recon_player = next(
        (obj for obj in reconstructed_world.objects if isinstance(obj, objects.Player)),
        None,
    )

    if orig_player and recon_player:
        if orig_player.health != recon_player.health:
            results["player_state_match"] = False
            results["errors"].append(
                f"Player health mismatch: {orig_player.health} != {recon_player.health}"
            )

        if orig_player.inventory != recon_player.inventory:
            results["player_state_match"] = False
            results["errors"].append("Player inventory mismatch")

    # Check object positions
    orig_positions = [(type(obj), tuple(obj.pos)) for obj in original_world.objects]
    recon_positions = [
        (type(obj), tuple(obj.pos)) for obj in reconstructed_world.objects
    ]

    if set(orig_positions) != set(recon_positions):
        results["object_positions_match"] = False
        results["errors"].append("Object positions mismatch")

    # Check random state
    # Test that both random states generate the same sequence
    orig_randoms = [original_world.random.uniform() for _ in range(5)]
    recon_randoms = [reconstructed_world.random.uniform() for _ in range(5)]

    for orig, recon in zip(orig_randoms, recon_randoms):
        if abs(orig - recon) >= 1e-10:
            results["random_state_match"] = False
            results["errors"].append("Random state mismatch")
            break

    return results
