import numpy as np

from . import constants
from . import engine

import itertools
from loguru import logger

# entity_id_counter = itertools.count(1)


class Object:
    """Base class for all game objects.

    This class provides common functionality for all game objects including:
    - Position tracking and movement
    - Health management
    - Inventory system
    - Collision detection
    - Path finding helpers
    - Entity ID tracking

    Attributes:
        world (engine.World): Reference to the game world
        pos (np.ndarray): Current position in the world
        random (np.random.RandomState): Random number generator
        inventory (Dict[str, int]): Object's inventory of items
        removed (bool): Whether the object has been removed from the world
    """

    def __init__(self, world, pos):
        """Initialize a new game object.

        Args:
            world: The game world this object belongs to
            pos: Initial position in the world
        """
        self.world = world
        self.pos = np.array(pos)
        self.random = world.random
        self.inventory = {"health": 0}
        self.removed = False
        self.entity_id = next(self.world.entity_id_counter)
        self.world.event_bus.append(f"{self.__class__.__name__} created")

    # @property
    # def entity_id(self):
    #     """Get the unique entity ID for this object.

    #     The entity ID is the index of this object in the world's _objects list.
    #     This ID is guaranteed to be unique and persistent throughout the object's lifetime.
    #     Returns 0 if the object has been removed or is not yet added to the world.

    #     Returns:
    #         int: Unique entity ID, or 0 if object is not in world
    #     """
    #     if self.removed:
    #         return 0
    #     try:
    #         # Get the index from the object map at the object's position
    #         index = self.world._obj_map[tuple(self.pos)]
    #         # Verify this index actually points to this object
    #         if index > 0 and self.world._objects[index] is self:
    #             return index
    #         return 0
    #     except (IndexError, KeyError):
    #         return 0

    @property
    def texture(self):
        """Get the texture name for this object.

        Returns:
            str: Name of the texture to use for rendering

        Raises:
            NotImplementedError: Must be implemented by subclasses
        """
        raise NotImplementedError

    @property
    def walkable(self):
        """Get the list of materials this object can walk on.

        Returns:
            List[str]: List of material names this object can walk on
        """
        return constants.walkable

    @property
    def health(self):
        """Get the current health of this object.

        Returns:
            int: Current health value
        """
        return self.inventory["health"]

    @health.setter
    def health(self, value):
        """Set the health of this object.

        Args:
            value: New health value (will be clamped to >= 0)
        """
        self.inventory["health"] = max(0, value)

    @property
    def all_dirs(self):
        """Get all possible movement directions.

        Returns:
            Tuple[Tuple[int, int], ...]: Tuple of (dx, dy) movement vectors
        """
        return ((-1, 0), (+1, 0), (0, -1), (0, +1))

    def move(self, direction):
        """Move the object in a given direction if possible.

        Args:
            direction: (dx, dy) movement vector

        Returns:
            bool: True if movement was successful, False otherwise
        """
        direction = np.array(direction)
        target = self.pos + direction
        if self.is_free(target):
            self.world.move(self, target)
            return True
        return False

    def is_free(self, target, materials=None):
        """Check if a position is free for this object to move to.

        Args:
            target: Position to check
            materials: Optional list of materials to consider walkable

        Returns:
            bool: True if the position is free, False otherwise
        """
        materials = self.walkable if materials is None else materials
        material, obj = self.world[target]
        return obj is None and material in materials

    def distance(self, target):
        """Calculate Manhattan distance to a target.

        Args:
            target: Position or object to measure distance to

        Returns:
            int: Manhattan distance to target
        """
        if hasattr(target, "pos"):
            target = target.pos
        return np.abs(target - self.pos).sum()

    def toward(self, target, long_axis=True):
        """Get the direction to move toward a target.

        Args:
            target: Position or object to move toward
            long_axis: Whether to prefer movement along the longer axis

        Returns:
            np.ndarray: (dx, dy) movement vector toward target
        """
        if hasattr(target, "pos"):
            target = target.pos
        offset = target - self.pos
        dists = np.abs(offset)
        if dists[0] > dists[1] if long_axis else dists[0] <= dists[1]:
            return np.array((np.sign(offset[0]), 0))
        else:
            return np.array((0, np.sign(offset[1])))

    def random_dir(self):
        """Get a random movement direction.

        Returns:
            Tuple[int, int]: Random (dx, dy) movement vector
        """
        return self.all_dirs[self.random.randint(0, 4)]

    def __repr__(self):
        pos = tuple(int(x) for x in self.pos)
        return f"{self.__class__.__name__}(entity_id={self.entity_id}, pos={pos})"


class Player(Object):
    """Player character controlled by the user or AI.

    The player can:
    - Move around the world
    - Collect and use items
    - Craft new items
    - Place objects
    - Interact with other objects

    Attributes:
        facing (Tuple[int, int]): Current facing direction
        inventory (Dict[str, int]): Player's inventory
        achievements (Dict[str, int]): Achievement progress
        action (str): Current action being performed
        sleeping (bool): Whether the player is sleeping
        _last_health (int): Previous health value
        _hunger (float): Hunger level
        _thirst (float): Thirst level
        _fatigue (float): Fatigue level
        _recover (float): Health recovery progress
    """

    def __init__(self, world, pos):
        """Initialize a new player.

        Args:
            world: The game world
            pos: Starting position
        """
        super().__init__(world, pos)
        self.facing = (0, 1)
        self.inventory = {
            name: info["initial"] for name, info in constants.items.items()
        }
        self.achievements = {name: 0 for name in constants.achievements}
        self.action = "noop"
        self.sleeping = False
        self._last_health = self.health
        self._hunger = 0
        self._thirst = 0
        self._fatigue = 0
        self._recover = 0

    @property
    def texture(self):
        """Get the texture name based on facing direction and state.

        Returns:
            str: Name of the texture to use
        """
        if self.sleeping:
            return "player-sleep"

        x = self.facing[0]
        y = self.facing[1]
        match x, y:
            case -1, 0:
                return "player-left"
            case 1, 0:
                return "player-right"
            case 0, -1:
                return "player-up"
            case 0, 1:
                return "player-down"
            case _:
                raise ValueError(f"Invalid facing direction: {self.facing}")

    @property
    def walkable(self):
        """Get the list of materials the player can walk on.

        Returns:
            List[str]: List of walkable materials
        """
        return constants.walkable + ["lava"]

    def update(self):
        """Update player state based on current action and environment.

        This method:
        - Processes the current action
        - Updates life stats (hunger, thirst, fatigue)
        - Handles health regeneration/degeneration
        - Manages sleeping state
        """
        target = (self.pos[0] + self.facing[0], self.pos[1] + self.facing[1])
        material, obj = self.world[target]
        action = self.action
        if self.sleeping:
            if self.inventory["energy"] < constants.items["energy"]["max"]:
                action = "sleep"
            else:
                self.sleeping = False
                self.achievements["wake_up"] += 1
                self.world.event_bus.append(f"{self} woke up")
        if action == "noop":
            pass
        elif action.startswith("move_"):
            self._move(action[len("move_") :])
        elif action == "do" and obj:
            self._do_object(obj)
        elif action == "do":
            self._do_material(target, material)
        elif action == "sleep":
            if self.inventory["energy"] < constants.items["energy"]["max"]:
                self.sleeping = True
                self.world.event_bus.append(f"{self} is now sleeping")
        elif action.startswith("place_"):
            self._place(action[len("place_") :], target, material)
        elif action.startswith("make_"):
            self._make(action[len("make_") :])
        self._update_life_stats()
        self._degen_or_regen_health()
        for name, amount in self.inventory.items():
            if name in constants.items:
                maxmium = constants.items[name]["max"]
                self.inventory[name] = max(0, min(amount, maxmium))
        self._wake_up_when_hurt()

    def _update_life_stats(self):
        """Update hunger, thirst, and fatigue levels."""
        self._hunger += 0.5 if self.sleeping else 1
        if self._hunger > 25:
            self._hunger = 0
            self.inventory["food"] -= 1
        self._thirst += 0.5 if self.sleeping else 1
        if self._thirst > 20:
            self._thirst = 0
            self.inventory["drink"] -= 1
        if self.sleeping:
            self._fatigue = min(self._fatigue - 1, 0)
        else:
            self._fatigue += 1
        if self._fatigue < -10:
            self._fatigue = 0
            self.inventory["energy"] += 1
        if self._fatigue > 30:
            self._fatigue = 0
            self.inventory["energy"] -= 1

    def _degen_or_regen_health(self):
        """Update health based on necessities and recovery progress."""
        necessities = (
            self.inventory["food"] > 0,
            self.inventory["drink"] > 0,
            self.inventory["energy"] > 0 or self.sleeping,
        )
        if all(necessities):
            self._recover += 2 if self.sleeping else 1
        else:
            self._recover -= 0.5 if self.sleeping else 1
        if self._recover > 25:
            self._recover = 0
            self.health += 1
        if self._recover < -15:
            self._recover = 0
            self.health -= 1

    def _wake_up_when_hurt(self):
        """Wake up the player if they take damage."""
        if self.health < self._last_health:
            self.sleeping = False
            self.world.event_bus.append(f"{self} woke from hurt")
        self._last_health = self.health

    def _move(self, direction):
        """Move the player in a given direction.

        Args:
            direction: Direction to move ('left', 'right', 'up', 'down')
        """
        directions = dict(left=(-1, 0), right=(+1, 0), up=(0, -1), down=(0, +1))
        self.facing = directions[direction]
        self.move(self.facing)
        if self.world[self.pos][0] == "lava":
            self.health = 0

    def _do_object(self, obj):
        """Interact with an object.

        Args:
            obj: Object to interact with
        """
        damage = max(
            [
                1,
                self.inventory["wood_sword"] and 2,
                self.inventory["stone_sword"] and 3,
                self.inventory["iron_sword"] and 5,
            ]
        )
        if isinstance(obj, Plant):
            if obj.ripe:
                obj.grown = 0
                self.inventory["food"] += 4
                self.achievements["eat_plant"] += 1
        if isinstance(obj, Fence):
            self.world.remove(obj)
            self.inventory["fence"] += 1
            self.achievements["collect_fence"] += 1
        if isinstance(obj, Zombie):
            obj.health -= damage
            if obj.health <= 0:
                self.achievements["defeat_zombie"] += 1
        if isinstance(obj, Skeleton):
            obj.health -= damage
            if obj.health <= 0:
                self.achievements["defeat_skeleton"] += 1
        if isinstance(obj, Cow):
            obj.health -= damage
            if obj.health <= 0:
                self.inventory["food"] += 6
                self.achievements["eat_cow"] += 1
                self._hunger = 0

    def _do_material(self, target, material):
        """Interact with a material at a position.

        Args:
            target: Position of the material
            material: Material to interact with
        """
        if material == "water":
            self._thirst = 0
        info = constants.collect.get(material)
        if not info:
            return
        for name, amount in info["require"].items():
            if self.inventory[name] < amount:
                return
        self.world[target] = info["leaves"]
        if self.random.uniform() <= info.get("probability", 1):
            for name, amount in info["receive"].items():
                self.inventory[name] += amount
                self.achievements[f"collect_{name}"] += 1

    def _place(self, name, target, material):
        """Place an object or material at a position.

        Args:
            name: Name of object/material to place
            target: Position to place at
            material: Material at the target position
        """
        if self.world[target][1]:
            return
        info = constants.place[name]
        if material not in info["where"]:
            return
        if any(self.inventory[k] < v for k, v in info["uses"].items()):
            return
        for item, amount in info["uses"].items():
            self.inventory[item] -= amount
        if info["type"] == "material":
            self.world[target] = name
        elif info["type"] == "object":
            cls = {
                "fence": Fence,
                "plant": Plant,
            }[name]
            self.world.add(cls(self.world, target))
        self.achievements[f"place_{name}"] += 1

    def _make(self, name):
        """Craft a new item.

        Args:
            name: Name of item to craft
        """
        nearby, _ = self.world.nearby(self.pos, 1)
        info = constants.make[name]
        if not all(util in nearby for util in info["nearby"]):
            return
        if any(self.inventory[k] < v for k, v in info["uses"].items()):
            return
        for item, amount in info["uses"].items():
            self.inventory[item] -= amount
        self.inventory[name] += info["gives"]
        self.achievements[f"make_{name}"] += 1


class Cow(Object):
    """A passive animal that can be hunted for food.

    Attributes:
        health (int): Current health of the cow
    """

    def __init__(self, world, pos):
        """Initialize a new cow.

        Args:
            world: The game world
            pos: Starting position
        """
        super().__init__(world, pos)
        self.health = 3

    @property
    def texture(self):
        """Get the cow's texture name.

        Returns:
            str: Texture name
        """
        return "cow"

    def update(self):
        """Update cow state.

        Removes the cow if health reaches 0, otherwise moves randomly.
        """
        if self.health <= 0:
            self.world.remove(self)
            self.world.event_bus.append(f"{self} died")
        if self.random.uniform() < 0.5:
            direction = self.random_dir()
            self.move(direction)
            self.world.event_bus.append(f"{self} moved to {direction}")


class Zombie(Object):
    """Hostile creature that chases and attacks the player.

    Attributes:
        player (Player): Reference to the player
        health (int): Current health
        cooldown (int): Attack cooldown timer
    """

    def __init__(self, world, pos, player):
        """Initialize a new zombie.

        Args:
            world: The game world
            pos: Starting position
            player: Reference to the player
        """
        super().__init__(world, pos)
        self.player = player
        self.health = 5
        self.cooldown = 0

    @property
    def texture(self):
        """Get the zombie's texture name.

        Returns:
            str: Texture name
        """
        return "zombie"

    def update(self):
        """Update zombie state.

        Moves toward player if close, otherwise moves randomly.
        Attacks player if in range and cooldown is 0.
        """
        if self.health <= 0:
            self.world.remove(self)
            self.world.event_bus.append(f"{self} died")
        dist = self.distance(self.player)
        if dist <= 8 and self.random.uniform() < 0.9:
            self.move(self.toward(self.player, self.random.uniform() < 0.8))
            self.world.event_bus.append(f"{self} moved toward player")
        else:
            self.move(self.random_dir())
            self.world.event_bus.append(f"{self} moved randomly")
        dist = self.distance(self.player)
        if dist <= 1:
            if self.cooldown:
                self.cooldown -= 1
            else:
                if self.player.sleeping:
                    damage = 7
                else:
                    damage = 2
                self.player.health -= damage
                self.cooldown = 5
                self.world.event_bus.append(f"{self} attacked player")


class Skeleton(Object):
    """Hostile creature that shoots arrows at the player.

    Attributes:
        player (Player): Reference to the player
        health (int): Current health
        reload (int): Arrow shooting cooldown
    """

    def __init__(self, world, pos, player):
        """Initialize a new skeleton.

        Args:
            world: The game world
            pos: Starting position
            player: Reference to the player
        """
        super().__init__(world, pos)
        self.player = player
        self.health = 3
        self.reload = 0

    @property
    def texture(self):
        """Get the skeleton's texture name.

        Returns:
            str: Texture name
        """
        return "skeleton"

    def update(self):
        """Update skeleton state.

        Moves away from player if too close, shoots arrows if in range,
        otherwise moves randomly or toward player.
        """
        if self.health <= 0:
            self.world.remove(self)
        self.reload = max(0, self.reload - 1)
        dist = self.distance(self.player.pos)
        if dist <= 3:
            moved = self.move(-self.toward(self.player, self.random.uniform() < 0.6))
            if moved:
                return
        if dist <= 5 and self.random.uniform() < 0.5:
            self._shoot(self.toward(self.player))
        elif dist <= 8 and self.random.uniform() < 0.3:
            self.move(self.toward(self.player, self.random.uniform() < 0.6))
        elif self.random.uniform() < 0.2:
            self.move(self.random_dir())

    def _shoot(self, direction):
        """Shoot an arrow in a direction.

        Args:
            direction: Direction to shoot
        """
        if self.reload > 0:
            return
        if direction[0] == 0 and direction[1] == 0:
            return
        pos = self.pos + direction
        if self.is_free(pos, Arrow.walkable):
            self.world.add(Arrow(self.world, pos, direction))
            self.reload = 4


class Arrow(Object):
    """Projectile shot by skeletons.

    Attributes:
        facing (np.ndarray): Direction the arrow is moving
    """

    def __init__(self, world, pos, facing):
        """Initialize a new arrow.

        Args:
            world: The game world
            pos: Starting position
            facing: Direction to move
        """
        super().__init__(world, pos)
        self.facing = facing

    @property
    def texture(self):
        """Get the arrow's texture name based on direction.

        Returns:
            str: Texture name
        """
        return {
            (-1, 0): "arrow-left",
            (+1, 0): "arrow-right",
            (0, -1): "arrow-up",
            (0, +1): "arrow-down",
        }[tuple(self.facing)]

    @engine.staticproperty
    def walkable():
        """Get the list of materials arrows can pass through.

        Returns:
            List[str]: List of walkable materials
        """
        return constants.walkable + ["water", "lava"]

    def update(self):
        """Update arrow state.

        Moves in facing direction until hitting an object or wall.
        Damages objects it hits.
        """
        target = self.pos + self.facing
        material, obj = self.world[target]
        if obj:
            obj.health -= 2
            self.world.remove(self)
        elif material not in self.walkable:
            self.world.remove(self)
            if material in ["table", "furnace"]:
                self.world[target] = "path"
        else:
            self.move(self.facing)


class Plant(Object):
    """Growable plant that provides food when ripe.

    Attributes:
        health (int): Current health
        grown (int): Growth progress
    """

    def __init__(self, world, pos):
        """Initialize a new plant.

        Args:
            world: The game world
            pos: Starting position
        """
        super().__init__(world, pos)
        self.health = 1
        self.grown = 0

    @property
    def texture(self):
        """Get the plant's texture name based on growth state.

        Returns:
            str: Texture name
        """
        if self.ripe:
            return "plant-ripe"
        else:
            return "plant"

    @property
    def ripe(self):
        """Check if the plant is ready to harvest.

        Returns:
            bool: True if plant is ripe
        """
        return self.grown > 300

    def update(self):
        """Update plant state.

        Grows over time and takes damage from nearby creatures.
        """
        self.grown += 1
        objs = [self.world[self.pos + dir_][1] for dir_ in self.all_dirs]
        if any(isinstance(obj, (Zombie, Skeleton, Cow)) for obj in objs):
            self.health -= 1
        if self.health <= 0:
            self.world.remove(self)


class Fence(Object):
    """Placeable object that blocks movement.

    Fences can be collected and placed by the player.
    """

    def __init__(self, world, pos):
        """Initialize a new fence.

        Args:
            world: The game world
            pos: Starting position
        """
        super().__init__(world, pos)

    @property
    def texture(self):
        """Get the fence's texture name.

        Returns:
            str: Texture name
        """
        return "fence"

    def update(self):
        """Update fence state.

        Fences are static and don't need updates.
        """
        pass
