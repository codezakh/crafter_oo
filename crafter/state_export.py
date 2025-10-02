"""
Game state export utilities for Crafter.

This module provides Pydantic models to represent the complete game state
and utilities to export the state from a live game instance.
"""

from typing import (
    Dict,
    List,
    Optional,
    Tuple,
    Union,
    Any,
    cast,
    Literal,
    Annotated,
    TypeVar,
    Type,
)
import numpy as np
from pydantic import BaseModel, Field
import pickle
import base64
from functools import cached_property
from typing_extensions import assert_never

from . import objects
from . import engine


class Position(BaseModel):
    """Represents a 2D position in the game world."""

    x: int
    y: int

    def __add__(self, other: "Position | np.ndarray | tuple[int, int]") -> "Position":
        if isinstance(other, Position):
            return Position(x=self.x + other.x, y=self.y + other.y)
        elif isinstance(other, np.ndarray):
            return Position(x=self.x + int(other[0]), y=self.y + int(other[1]))
        elif isinstance(other, tuple):
            return Position(x=self.x + other[0], y=self.y + other[1])
        else:
            raise ValueError(f"Cannot add {type(other)} to Position")

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, Position):
            return False
        return self.x == other.x and self.y == other.y

    def distance(self, other: "Position") -> int:
        """Calculate the Manhattan distance between two positions."""
        return abs(self.x - other.x) + abs(self.y - other.y)


class Inventory(BaseModel):
    """Represents an object's inventory."""

    health: int = 0
    food: int = 0
    drink: int = 0
    energy: int = 0
    sapling: int = 0
    wood: int = 0
    stone: int = 0
    coal: int = 0
    iron: int = 0
    diamond: int = 0
    wood_pickaxe: int = 0
    stone_pickaxe: int = 0
    iron_pickaxe: int = 0
    wood_sword: int = 0
    stone_sword: int = 0
    iron_sword: int = 0


class Achievements(BaseModel):
    """Represents player achievement progress."""

    collect_coal: int = 0
    collect_diamond: int = 0
    collect_drink: int = 0
    collect_iron: int = 0
    collect_sapling: int = 0
    collect_stone: int = 0
    collect_wood: int = 0
    defeat_skeleton: int = 0
    defeat_zombie: int = 0
    eat_cow: int = 0
    eat_plant: int = 0
    make_iron_pickaxe: int = 0
    make_iron_sword: int = 0
    make_stone_pickaxe: int = 0
    make_stone_sword: int = 0
    make_wood_pickaxe: int = 0
    make_wood_sword: int = 0
    place_furnace: int = 0
    place_plant: int = 0
    place_stone: int = 0
    place_table: int = 0
    wake_up: int = 0


class BaseObjectState(BaseModel):
    """Base class for all game object states."""

    entity_id: int
    position: Position
    health: int
    name: Literal["base"] = "base"
    removed: bool = False

    def distance(self, pos: Position) -> int:
        """Calculate the Manhattan distance between two objects."""
        return abs(self.position.x - pos.x) + abs(self.position.y - pos.y)

    def toward(self, target: Position, long_axis: bool = True) -> np.ndarray:
        """Calculate the direction to move towards a position.

        Args:
            target: The position to move towards
            long_axis: Whether to prefer movement along the longer axis

        Returns:
            np.ndarray: The direction to move towards the target
        """
        offset = target.x - self.position.x, target.y - self.position.y
        dists = np.abs(offset)
        if dists[0] > dists[1] if long_axis else dists[0] <= dists[1]:
            return np.array((np.sign(offset[0]), 0))
        else:
            return np.array((0, np.sign(offset[1])))


BaseObjectStateT = TypeVar("BaseObjectStateT", bound=BaseObjectState)


class PlayerState(BaseObjectState):
    """Represents the player's state."""

    facing: Position
    action: str
    sleeping: bool
    achievements: Achievements
    inventory: Inventory
    thirst: float
    hunger: float
    fatigue: float
    recover: float
    last_health: int
    name: Literal["player"] = "player"


class CowState(BaseObjectState):
    """Represents a cow's state."""

    name: Literal["cow"] = "cow"


class ZombieState(BaseObjectState):
    """Represents a zombie's state."""

    cooldown: int
    name: Literal["zombie"] = "zombie"


class SkeletonState(BaseObjectState):
    """Represents a skeleton's state."""

    reload: int
    name: Literal["skeleton"] = "skeleton"


class ArrowState(BaseObjectState):
    """Represents an arrow's state."""

    facing: Position
    name: Literal["arrow"] = "arrow"


class PlantState(BaseObjectState):
    """Represents a plant's state."""

    grown: int
    ripe: bool
    name: Literal["plant"] = "plant"


class FenceState(BaseObjectState):
    """Represents a fence's state."""

    name: Literal["fence"] = "fence"


class ChunkState(BaseModel):
    """Represents a chunk's state."""

    chunk_key: Tuple[int, int, int, int]
    objects: List[int]


class WorldState(BaseModel):
    """Represents the complete game world state."""

    size: Tuple[int, int]
    chunk_size: Tuple[int, int]
    view: Tuple[int, int]  # Controls the range around which objects will be updated
    daylight: float
    objects: List[
        Annotated[
            Union[
                PlayerState,
                CowState,
                ZombieState,
                SkeletonState,
                ArrowState,
                PlantState,
                FenceState,
            ],
            Field(discriminator="name"),
        ]
    ]
    entity_id_counter_state: int
    chunks: List[ChunkState]
    player: PlayerState
    materials: List[List[Optional[str]]] = Field(repr=False)  # 2D grid of materials
    step_count: int = Field(default=0, description="Current step count in the episode")
    serialized_random_state: str = Field(
        description="Base64 encoded pickle of numpy RandomState",
        repr=False,
    )
    event_bus: list[str] = Field(
        default_factory=list, description="Event bus", repr=False
    )

    @property
    def update_range(self) -> int:
        """The range around the player that will be updated on game ticks."""
        return 2 * max(self.view)

    def get_objects_in_update_range(
        self,
    ) -> list[
        Union[
            PlayerState,
            CowState,
            ZombieState,
            SkeletonState,
            ArrowState,
            PlantState,
            FenceState,
        ]
    ]:
        """Return all objects in the update range."""
        objects_in_range: list[
            Union[
                PlayerState,
                CowState,
                ZombieState,
                SkeletonState,
                ArrowState,
                PlantState,
                FenceState,
            ]
        ] = []
        for obj in self.objects:
            if obj.distance(self.player.position) <= self.update_range:
                objects_in_range.append(obj)
        return objects_in_range

    def get_object_of_type_in_update_range(
        self, obj_type: Type[BaseObjectStateT]
    ) -> list[BaseObjectStateT]:
        """Return all objects of a given type in the update range."""
        return [
            obj
            for obj in self.get_objects_in_update_range()
            if isinstance(obj, obj_type)
        ]

    def get_tile(self, pos: Position) -> tuple[
        Optional[str],
        Optional[
            Union[
                PlayerState,
                CowState,
                ZombieState,
                SkeletonState,
                ArrowState,
                PlantState,
                FenceState,
            ]
        ],
    ]:
        """Get the material and object occupying a tile in the world."""
        try:
            material = self.materials[pos.x][pos.y]
        except IndexError:
            # We need to handle this gracefully because laws can check
            # arbitrary tiles
            material = None
        for obj in self.objects:
            if obj.position == pos:
                return material, obj
        return material, None

    def set_tile_material(self, pos: Position, material: str) -> None:
        """Set the material of a tile in the world."""
        self.materials[pos.x][pos.y] = material

    def set_material(self, x: int, y: int, material: str) -> None:
        """Set the material of a tile in the world."""
        self.set_tile_material(Position(x=x, y=y), material)

    def get_target_tile(self) -> tuple[Optional[str], Optional[BaseObjectState]]:
        """Get the tile targeted by the player."""
        return self.get_tile(self.player.position + self.player.facing)

    def set_facing_material(self, material: str) -> None:
        """Set the material the player is facing."""
        target_position = self.player.position + self.player.facing
        self.set_tile_material(target_position, material)

    def adjacent_to_player(
        self,
        entity: Union[
            PlayerState,
            CowState,
            ZombieState,
            SkeletonState,
            ArrowState,
            PlantState,
            FenceState,
        ],
    ) -> bool:
        """Check if an entity is adjacent to the player."""
        return entity.position.distance(self.player.position) <= 1

    def move_object(
        self,
        obj: BaseObjectState,
        direction: np.ndarray | Literal["left", "right", "up", "down"],
        walkable_materials: set[str],
    ) -> bool:
        """Move an object in the world."""
        match direction:
            case np.ndarray():
                displacement = direction
            case "left":
                displacement = np.array((-1, 0))
            case "right":
                displacement = np.array((1, 0))
            case "up":
                displacement = np.array((0, -1))
            case "down":
                displacement = np.array((0, 1))
            case _:
                assert_never(direction)

        material, occupant = self.get_tile(obj.position + displacement)
        if material not in walkable_materials:
            return False
        if occupant is not None:
            return False
        # Check whether the new position is in the world
        new_position = obj.position + displacement
        if (
            new_position.x < 0
            or new_position.x >= self.size[0]
            or new_position.y < 0
            or new_position.y >= self.size[1]
        ):
            return False
        obj.position = new_position
        return True

    def remove_object(self, entity_id: int) -> None:
        """Remove an object from the world."""
        self.objects = [obj for obj in self.objects if obj.entity_id != entity_id]

        # Also remove the object from the chunk state
        for chunk in self.chunks:
            if entity_id in chunk.objects:
                chunk.objects.remove(entity_id)

    @cached_property
    def random_state(self) -> np.random.RandomState:
        """Deserialize the random state."""
        state_bytes = base64.b64decode(self.serialized_random_state)
        return pickle.loads(state_bytes)

    def random_direction(
        self, direction_distribution: Optional[tuple[float, float, float, float]] = None
    ) -> Literal["left", "right", "up", "down"]:
        """Generate a random direction."""
        if direction_distribution is None:
            direction_distribution = (0.25, 0.25, 0.25, 0.25)
        return self.random_state.choice(
            ["left", "right", "up", "down"], p=direction_distribution
        )

    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, WorldState):
            return False

        # Compare all fields except serialized_random_state
        return (
            self.size == other.size
            and self.chunk_size == other.chunk_size
            and self.daylight == other.daylight
            and self.materials == other.materials
            and sorted(self.objects, key=lambda x: x.entity_id)
            == sorted(other.objects, key=lambda x: x.entity_id)
            and self.step_count == other.step_count
            and self.player == other.player
            and self.entity_id_counter_state == other.entity_id_counter_state
        )


def _position_from_numpy(pos: np.ndarray) -> Position:
    """Convert numpy position to Position model."""
    return Position(x=int(pos[0]), y=int(pos[1]))


def _inventory_from_dict(inv: Dict[str, int]) -> Inventory:
    """Convert inventory dict to Inventory model."""
    return Inventory(**{k: inv.get(k, 0) for k in Inventory.model_fields.keys()})


def _achievements_from_dict(ach: Dict[str, int]) -> Achievements:
    """Convert achievements dict to Achievements model."""
    return Achievements(**{k: ach.get(k, 0) for k in Achievements.model_fields.keys()})


def _export_object_state(obj: engine.GameObject) -> Union[
    PlayerState,
    CowState,
    ZombieState,
    SkeletonState,
    ArrowState,
    PlantState,
    FenceState,
]:
    """Export a game object to its state representation."""
    # Cast to Object to access specific attributes
    game_obj = cast(objects.Object, obj)

    base_state = {
        "entity_id": game_obj.entity_id,
        "position": _position_from_numpy(game_obj.pos),
        "health": game_obj.health,
        "inventory": _inventory_from_dict(game_obj.inventory),
    }

    if isinstance(game_obj, objects.Player):
        return PlayerState(
            **base_state,
            facing=_position_from_numpy(np.array(game_obj.facing)),
            action=game_obj.action,
            sleeping=game_obj.sleeping,
            achievements=_achievements_from_dict(game_obj.achievements),
            thirst=game_obj._thirst,
            hunger=game_obj._hunger,
            fatigue=game_obj._fatigue,
            recover=game_obj._recover,
            last_health=game_obj._last_health,
        )
    elif isinstance(game_obj, objects.Cow):
        return CowState(**base_state)
    elif isinstance(game_obj, objects.Zombie):
        return ZombieState(**base_state, cooldown=game_obj.cooldown)
    elif isinstance(game_obj, objects.Skeleton):
        return SkeletonState(**base_state, reload=game_obj.reload)
    elif isinstance(game_obj, objects.Arrow):
        return ArrowState(
            **base_state,
            facing=_position_from_numpy(game_obj.facing),
        )
    elif isinstance(game_obj, objects.Plant):
        return PlantState(
            **base_state,
            grown=game_obj.grown,
            ripe=game_obj.ripe,
        )
    elif isinstance(game_obj, objects.Fence):
        return FenceState(**base_state)
    else:
        raise ValueError(f"Unknown object type: {type(game_obj)}")


def _serialize_random_state(random_state: np.random.RandomState) -> str:
    """Serialize numpy RandomState to base64 string."""
    state_bytes = pickle.dumps(random_state)
    return base64.b64encode(state_bytes).decode("ascii")


def export_world_state(
    world: engine.World, view: Tuple[int, int], step_count: int = 0
) -> WorldState:
    """Export the complete world state from a live game.

    Args:
        world: The game world to export
        view: The range around which objects will be updated
        step_count: Current step count in the episode (default: 0)

    Returns:
        WorldState containing the complete game state
    """
    # Export materials grid
    materials = []
    for x in range(world.area[0]):
        row = []
        for y in range(world.area[1]):
            material, _ = world[(x, y)]
            row.append(material)
        materials.append(row)

    # Export all objects
    object_states = []

    player_state: Optional[PlayerState] = None

    for obj in world.objects:
        if obj.removed:
            continue

        obj_state = _export_object_state(obj)
        object_states.append(obj_state)

        if isinstance(obj, objects.Player):
            player_state = cast(PlayerState, obj_state)

    if player_state is None:
        raise ValueError("No player found in world state")

    # Export random state
    serialized_random_state = _serialize_random_state(world.random)

    chunks: List[ChunkState] = []
    for chunk_key, objs in world.chunks.items():
        chunks.append(
            ChunkState(chunk_key=chunk_key, objects=[obj.entity_id for obj in objs])
        )

    return WorldState(
        size=world.area,
        daylight=world.daylight,
        materials=materials,
        objects=object_states,
        player=player_state,
        step_count=step_count,
        serialized_random_state=serialized_random_state,
        chunk_size=world._chunk_size,
        view=view,
        entity_id_counter_state=world.entity_id_counter.get_state(),
        chunks=chunks,
        event_bus=world.event_bus,
    )


def export_world_state_to_dict(
    world: engine.World, view: Tuple[int, int], step_count: int = 0
) -> Dict[str, Any]:
    """Export world state as a dictionary for JSON serialization.

    Args:
        world: The game world to export
        step_count: Current step count in the episode (default: 0)

    Returns:
        Dictionary representation of the world state
    """
    state = export_world_state(world, view=view, step_count=step_count)
    return state.model_dump()


def export_world_state_to_json(
    world: engine.World, view: Tuple[int, int], step_count: int = 0, **kwargs
) -> str:
    """Export world state as a JSON string.

    Args:
        world: The game world to export
        step_count: Current step count in the episode (default: 0)
        **kwargs: Additional arguments to pass to model_dump_json

    Returns:
        JSON string representation of the world state
    """
    state = export_world_state(world, view=view, step_count=step_count)
    return state.model_dump_json(**kwargs)
