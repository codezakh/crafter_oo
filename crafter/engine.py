import collections
import itertools
import functools
import pathlib
from typing import Dict, List, Optional, Set, Tuple, Union, Any, Protocol
from typing_extensions import Self

import imageio.v3 as imageio
import numpy as np
from PIL import Image, ImageEnhance
from loguru import logger


class GameObject(Protocol):
    """Protocol defining the required attributes for game objects.

    Any object that can be added to the World must implement this protocol.
    """

    pos: np.ndarray  # Current position in the world
    removed: bool  # Whether the object has been removed from the world
    entity_id: int  # Unique identifier for the object

    def update(self) -> None:
        """Update the object's state."""
        pass


class AttrDict(dict):
    """Dictionary subclass that allows attribute access to dictionary keys.

    This allows accessing dictionary values using dot notation (e.g. dict.key)
    instead of bracket notation (e.g. dict['key']).
    """

    __getattr__ = dict.__getitem__


class staticproperty:
    """Property decorator that works on classes without requiring an instance.

    This allows defining class-level properties that can be accessed without
    instantiating the class.
    """

    def __init__(self, function):
        self.function = function

    def __get__(self, instance, owner=None):
        return self.function()


class EntityIdCounter:
    def __init__(self):
        self.current = 0
        self.step = 1

    def __iter__(self) -> Self:
        return self

    def __next__(self) -> int:
        value = self.current
        self.current += self.step
        return value

    def get_state(self):
        return self.current

    def set_state(self, state: int) -> None:
        self.current = state

    def reset(self) -> None:
        self.set_state(0)


class World:
    """Core game world class that manages the game state and objects.

    The World class is responsible for:
    - Managing the game grid and materials
    - Tracking and updating game objects
    - Handling object movement and interactions
    - Managing chunks for efficient object lookup

    Attributes:
        area (Tuple[int, int]): Size of the world grid (width, height)
        _chunk_size (Tuple[int, int]): Size of chunks for spatial partitioning
        _mat_names (Dict[int, Optional[str]]): Mapping of material IDs to names
        _mat_ids (Dict[Optional[str], int]): Mapping of material names to IDs
        daylight (float): Current daylight level (0.0 to 1.0)
    """

    def __init__(
        self, area: Tuple[int, int], materials: List[str], chunk_size: Tuple[int, int]
    ) -> None:
        """Initialize a new game world.

        Args:
            area: Size of the world grid (width, height)
            materials: List of material names that can exist in the world
            chunk_size: Size of chunks for spatial partitioning
        """
        self.area = area
        self._chunk_size = chunk_size
        self._mat_names: Dict[int, Optional[str]] = {
            i: x for i, x in enumerate([None] + materials)
        }
        self._mat_ids: Dict[Optional[str], int] = {
            x: i for i, x in enumerate([None] + materials)
        }
        self.entity_id_counter = EntityIdCounter()
        self.event_bus: list[str] = []
        self.reset()

    def reset(self, seed: Optional[int] = None) -> None:
        """Reset the world to its initial state.

        Args:
            seed: Optional random seed for reproducible world generation
        """
        self.random = np.random.RandomState(seed)
        self.daylight: float = 0.0
        self._chunks: collections.defaultdict[
            Tuple[int, int, int, int], Set[GameObject]
        ] = collections.defaultdict(set)
        self._objects: List[Optional[GameObject]] = [None]
        self._mat_map: np.ndarray = np.zeros(self.area, np.uint8)
        self._obj_map: np.ndarray = np.zeros(self.area, np.uint32)
        self.entity_id_counter.reset()
        self.event_bus = []

    def set_random_state(self, state: Dict[str, Any]) -> None:
        """Set the random state from a saved state.

        Args:
            state: Random state dictionary from numpy RandomState.get_state()
        """
        self.random.set_state(state)

    @property
    def objects(self) -> List[GameObject]:
        """Get a list of all active objects in the world.

        Returns:
            List of all non-None objects in the world
        """
        return [obj for obj in self._objects if obj]

    @property
    def chunks(self) -> Dict[Tuple[int, int, int, int], Set[GameObject]]:
        """Get a copy of the chunk mapping.

        Returns:
            Dictionary mapping chunk coordinates to sets of objects in those chunks
        """
        return self._chunks.copy()

    def add(self, obj: GameObject) -> None:
        """Add a new object to the world.

        Args:
            obj: Object to add to the world. Must have a 'pos' attribute.

        Raises:
            AssertionError: If the object's position is already occupied
        """
        assert hasattr(obj, "pos")
        obj.pos = np.array(obj.pos)
        assert self._obj_map[tuple(obj.pos)] == 0
        index = len(self._objects)
        self._objects.append(obj)
        self._obj_map[tuple(obj.pos)] = index
        self._chunks[self.chunk_key(obj.pos)].add(obj)

    def remove(self, obj: GameObject) -> None:
        """Remove an object from the world.

        Args:
            obj: Object to remove from the world
        """
        if obj.removed:
            return
        self._objects[self._obj_map[tuple(obj.pos)]] = None
        self._obj_map[tuple(obj.pos)] = 0
        self._chunks[self.chunk_key(obj.pos)].remove(obj)
        obj.removed = True

    def move(self, obj: GameObject, pos: np.ndarray) -> None:
        """Move an object to a new position in the world.

        Args:
            obj: Object to move
            pos: New position for the object

        Raises:
            AssertionError: If the target position is already occupied
        """
        if obj.removed:
            return
        pos = np.array(pos)
        assert self._obj_map[tuple(pos)] == 0
        index = self._obj_map[tuple(obj.pos)]
        self._obj_map[tuple(pos)] = index
        self._obj_map[tuple(obj.pos)] = 0
        old_chunk = self.chunk_key(obj.pos)
        new_chunk = self.chunk_key(pos)
        if old_chunk != new_chunk:
            self._chunks[old_chunk].remove(obj)
            self._chunks[new_chunk].add(obj)
        obj.pos = pos

    def __setitem__(self, pos: Tuple[int, int], material: Optional[str]) -> None:
        """Set the material at a given position.

        Args:
            pos: Position to set material at
            material: Material to set, or None for empty
        """
        if material not in self._mat_ids:
            id_ = len(self._mat_ids)
            self._mat_ids[material] = id_
        self._mat_map[tuple(pos)] = self._mat_ids[material]

    def __getitem__(
        self, pos: Tuple[int, int]
    ) -> Tuple[Optional[str], Optional[GameObject]]:
        """Get the material and object at a given position.

        Args:
            pos: Position to check

        Returns:
            Tuple of (material, object) at the position. Both may be None.
        """
        if not _inside((0, 0), pos, self.area):
            return None, None
        material = self._mat_names[self._mat_map[tuple(pos)]]
        obj = self._objects[self._obj_map[tuple(pos)]]
        return material, obj

    def nearby(
        self, pos: Tuple[int, int], distance: int
    ) -> Tuple[Tuple[Optional[str], ...], Set[GameObject]]:
        """Get all materials and objects within a given distance of a position.

        Args:
            pos: Center position to check around
            distance: Maximum distance to check

        Returns:
            Tuple of (materials, objects) within the distance
        """
        (x, y), d = pos, distance
        ids = set(
            self._mat_map[x - d : x + d + 1, y - d : y + d + 1].flatten().tolist()
        )
        materials = tuple(self._mat_names[x] for x in ids)
        indices = self._obj_map[x - d : x + d + 1, y - d : y + d + 1].flatten().tolist()
        objs = {self._objects[i] for i in indices if i > 0}
        return materials, objs

    def mask(
        self, xmin: int, xmax: int, ymin: int, ymax: int, material: str
    ) -> np.ndarray:
        """Get a boolean mask of where a material exists in a region.

        Args:
            xmin, xmax: X range to check
            ymin, ymax: Y range to check
            material: Material to check for

        Returns:
            Boolean numpy array where True indicates the material exists
        """
        region = self._mat_map[xmin:xmax, ymin:ymax]
        return region == self._mat_ids[material]

    def count(self, material: str) -> int:
        """Count how many cells contain a given material.

        Args:
            material: Material to count

        Returns:
            Number of cells containing the material
        """
        return (self._mat_map == self._mat_ids[material]).sum()

    def chunk_key(self, pos: np.ndarray) -> Tuple[int, int, int, int]:
        """Get the chunk coordinates that contain a position.

        Args:
            pos: Position to get chunk for

        Returns:
            Tuple of (xmin, xmax, ymin, ymax) defining the chunk
        """
        (x, y), (csx, csy) = pos, self._chunk_size
        xmin, ymin = (x // csx) * csx, (y // csy) * csy
        xmax = min(xmin + csx, self.area[0])
        ymax = min(ymin + csy, self.area[1])
        return (xmin, xmax, ymin, ymax)


class Textures:
    """Manages texture loading and caching for game objects.

    This class handles loading texture images from files and resizing them
    as needed for different object sizes.

    Attributes:
        _originals (Dict[str, np.ndarray]): Original loaded textures
        _textures (Dict[Tuple[str, Tuple[int, int]], np.ndarray]): Cached resized textures
    """

    def __init__(self, directory: pathlib.Path) -> None:
        """Initialize texture manager with a directory of texture files.

        Args:
            directory: Path to directory containing .png texture files
        """
        self._originals: Dict[str, np.ndarray] = {}
        self._textures: Dict[Tuple[str, Tuple[int, int]], np.ndarray] = {}
        for filename in pathlib.Path(directory).glob("*.png"):
            image = imageio.imread(filename.read_bytes())
            image = image.transpose((1, 0) + tuple(range(2, len(image.shape))))
            self._originals[filename.stem] = image
            self._textures[(filename.stem, image.shape[:2])] = image

    def get(self, name: Optional[str], size: Tuple[int, int]) -> np.ndarray:
        """Get a texture of the specified size, resizing if necessary.

        Args:
            name: Name of the texture to get, or None for 'unknown'
            size: Desired size of the texture (width, height)

        Returns:
            Texture image as a numpy array
        """
        if name is None:
            name = "unknown"
        size = int(size[0]), int(size[1])
        key = name, size
        if key not in self._textures:
            image = self._originals[name]
            image = Image.fromarray(image)
            size_list = list(size[::-1])
            image = image.resize(size_list, resample=Image.Resampling.NEAREST)
            image = np.array(image)
            self._textures[key] = image
        return self._textures[key]


class GlobalView:

    pass


class UncoverView:

    pass


class LocalView:

    def __init__(self, world, textures, grid):
        self._world = world
        self._textures = textures
        self._grid = np.array(grid)
        self._offset = self._grid // 2
        self._area = np.array(self._world.area)
        self._center = None

    def __call__(self, player, unit):
        self._unit = np.array(unit)
        self._center = np.array(player.pos)
        canvas = np.zeros(tuple(self._grid * unit) + (3,), np.uint8) + 127
        for x in range(self._grid[0]):
            for y in range(self._grid[1]):
                pos = self._center + np.array([x, y]) - self._offset
                if not _inside((0, 0), pos, self._area):
                    continue
                texture = self._textures.get(self._world[pos][0], unit)
                _draw(canvas, np.array([x, y]) * unit, texture)
        for obj in self._world.objects:
            pos = obj.pos - self._center + self._offset
            if not _inside((0, 0), pos, self._grid):
                continue
            texture = self._textures.get(obj.texture, unit)
            _draw_alpha(canvas, pos * unit, texture)
        canvas = self._light(canvas, self._world.daylight)
        if player.sleeping:
            canvas = self._sleep(canvas)
        # if player.health < 1:
        #   canvas = self._tint(canvas, (128, 0, 0), 0.6)
        return canvas

    def _light(self, canvas, daylight):
        night = canvas
        if daylight < 0.5:
            night = self._noise(night, 2 * (0.5 - daylight), 0.5)
        night = np.array(
            ImageEnhance.Color(Image.fromarray(night.astype(np.uint8))).enhance(0.4)
        )
        night = self._tint(night, (0, 16, 64), 0.5)
        return daylight * canvas + (1 - daylight) * night

    def _sleep(self, canvas):
        canvas = np.array(
            ImageEnhance.Color(Image.fromarray(canvas.astype(np.uint8))).enhance(0.0)
        )
        canvas = self._tint(canvas, (0, 0, 16), 0.5)
        return canvas

    def _tint(self, canvas, color, amount):
        color = np.array(color)
        return (1 - amount) * canvas + amount * color

    def _noise(self, canvas, amount, stddev):
        noise = self._world.random.uniform(32, 127, canvas.shape[:2])[..., None]
        mask = amount * self._vignette(canvas.shape, stddev)[..., None]
        return (1 - mask) * canvas + mask * noise

    @functools.lru_cache(10)
    def _vignette(self, shape, stddev):
        xs, ys = np.meshgrid(np.linspace(-1, 1, shape[0]), np.linspace(-1, 1, shape[1]))
        return 1 - np.exp(-0.5 * (xs**2 + ys**2) / (stddev**2)).T


class ItemView:

    def __init__(self, textures, grid):
        self._textures = textures
        self._grid = np.array(grid)

    def __call__(self, inventory, unit):
        unit = np.array(unit)
        canvas = np.zeros(tuple(self._grid * unit) + (3,), np.uint8)
        for index, (item, amount) in enumerate(inventory.items()):
            if amount < 1:
                continue
            self._item(canvas, index, item, unit)
            self._amount(canvas, index, amount, unit)
        return canvas

    def _item(self, canvas, index, item, unit):
        pos = index % self._grid[0], index // self._grid[0]
        pos = (pos * unit + 0.1 * unit).astype(np.int32)
        texture = self._textures.get(item, 0.8 * unit)
        _draw_alpha(canvas, pos, texture)

    def _amount(self, canvas, index, amount, unit):
        pos = index % self._grid[0], index // self._grid[0]
        pos = (pos * unit + 0.4 * unit).astype(np.int32)
        text = str(amount) if amount in list(range(10)) else "unknown"
        texture = self._textures.get(text, 0.6 * unit)
        _draw_alpha(canvas, pos, texture)


class SemanticView:

    def __init__(self, world, obj_types):
        self._world = world
        self._mat_ids = world._mat_ids.copy()
        self._obj_ids = {c: len(self._mat_ids) + i for i, c in enumerate(obj_types)}

    def __call__(self):
        canvas = self._world._mat_map.copy()
        for obj in self._world.objects:
            canvas[tuple(obj.pos)] = self._obj_ids[type(obj)]
        return canvas


def _inside(lhs, mid, rhs):
    return (lhs[0] <= mid[0] < rhs[0]) and (lhs[1] <= mid[1] < rhs[1])


def _draw(canvas, pos, texture):
    (x, y), (w, h) = pos, texture.shape[:2]
    if texture.shape[-1] == 4:
        texture = texture[..., :3]
    canvas[x : x + w, y : y + h] = texture


def _draw_alpha(canvas, pos, texture):
    (x, y), (w, h) = pos, texture.shape[:2]
    if texture.shape[-1] == 4:
        alpha = texture[..., 3:].astype(np.float32) / 255
        texture = texture[..., :3].astype(np.float32) / 255
        current = canvas[x : x + w, y : y + h].astype(np.float32) / 255
        blended = alpha * texture + (1 - alpha) * current
        texture = (255 * blended).astype(np.uint8)
    canvas[x : x + w, y : y + h] = texture
