"""
Functional Crafter Environment.

This module provides a functional version of the Crafter environment that
explicitly passes around state and defines pure transition functions.
"""

from typing import Dict, Any, Optional, Tuple, Union, Sequence
import numpy as np

from . import constants
from . import engine
from . import objects
from . import worldgen
from .state_export import WorldState, export_world_state
from .state_reconstruction import reconstruct_world_from_state


class FunctionalEnv:
    """Functional version of the Crafter environment.

    This environment has no mutable internal state. Instead, it explicitly
    passes around a state and defines pure functions for transitions.
    """

    def __init__(
        self,
        area: Tuple[int, int] = (64, 64),
        view: Tuple[int, int] = (9, 9),
        size: Tuple[int, int] = (64, 64),
        reward: bool = True,
        length: int = 10000,
        seed: Optional[int] = None,
    ):
        """Initialize the functional environment.

        Args:
            area: Size of the world grid (width, height)
            view: Size of the local view (width, height)
            size: Size of the observation image (width, height)
            reward: Whether to compute rewards
            length: Maximum episode length
            seed: Random seed for world generation
        """
        self._area = area
        self._view = np.array(view if hasattr(view, "__len__") else (view, view))
        self._size = np.array(size if hasattr(size, "__len__") else (size, size))
        self._reward = reward
        self._length = length
        self._seed = seed if seed is not None else np.random.randint(0, 2**31 - 1)

        # Initialize rendering components (these are stateless)
        self._textures = engine.Textures(constants.root / "assets")
        # Note: View components will be created when needed since they require a world object

    @property
    def observation_space(self):
        """Get the observation space."""
        try:
            import gymnasium as gym

            return gym.spaces.Box(0, 255, tuple(self._size) + (3,), np.uint8)
        except ImportError:
            from collections import namedtuple

            BoxSpace = namedtuple("BoxSpace", "low, high, shape, dtype")
            return BoxSpace(0, 255, tuple(self._size) + (3,), np.uint8)

    @property
    def action_space(self):
        """Get the action space."""
        try:
            import gymnasium as gym

            return gym.spaces.Discrete(len(constants.actions))
        except ImportError:
            from collections import namedtuple

            DiscreteSpace = namedtuple("DiscreteSpace", "n")
            return DiscreteSpace(len(constants.actions))

    @property
    def action_names(self):
        """Get the list of action names."""
        return constants.actions

    def initial(self, episode: int = 0) -> WorldState:
        """Create an initial world state.

        Args:
            episode: Episode number for seeding

        Returns:
            Initial world state
        """
        # Create a temporary world to generate the initial state
        world = engine.World(self._area, list(constants.materials), (12, 12))

        # Reset with episode-specific seed
        episode_seed = hash((self._seed, episode)) % (2**31 - 1)
        world.reset(seed=episode_seed)

        # Set initial daylight
        world.daylight = 0.0

        # Create player at center
        center = (world.area[0] // 2, world.area[1] // 2)
        player = objects.Player(world, center)
        world.add(player)

        # Generate world
        worldgen.generate_world(world, player)

        # Export and return the state
        return export_world_state(world)

    def transition(
        self, state: WorldState, action: int, step: int
    ) -> Tuple[WorldState, np.ndarray, float, bool, Dict[str, Any]]:
        """Apply an action to the current state and return the next state.

        Args:
            state: Current world state
            action: Action index to apply
            step: Current step number

        Returns:
            Tuple of (next_state, observation, reward, done, info)
        """
        # Reconstruct world from state
        world = reconstruct_world_from_state(state, chunk_size=(12, 12))

        # Find the player
        player = None
        for obj in world.objects:
            if isinstance(obj, objects.Player):
                player = obj
                break

        if player is None:
            raise ValueError("No player found in world state")

        # Update time
        progress = (step / 300) % 1 + 0.3
        daylight = 1 - np.abs(np.cos(np.pi * progress)) ** 3
        world.daylight = daylight

        # Apply action
        player.action = constants.actions[action]

        # Update objects near player
        for obj in world.objects:
            if hasattr(obj, "update") and player.distance(obj) < 2 * max(self._view):
                obj.update()

        # Balance chunks every 10 steps
        if step % 10 == 0:
            self._balance_chunks(world, player)

        # Generate observation
        obs = self._render(world, player)

        # Compute reward
        reward = 0.0
        if self._reward:
            # Note: We can't track health change without previous state
            # For now, we'll use a simple reward based on achievements
            unlocked_achievements = sum(
                1 for count in player.achievements.values() if count > 0
            )
            reward = unlocked_achievements * 0.1  # Small reward per achievement

        # Check if done
        dead = player.health <= 0
        over = self._length and step >= self._length
        done = bool(dead or over)

        # Create info dict
        info = {
            "inventory": player.inventory.copy(),
            "achievements": player.achievements.copy(),
            "discount": 1 - float(dead),
            "semantic": self._create_semantic_view(world),
            "player_pos": tuple(player.pos),
            "reward": reward,
        }

        # Export new state
        next_state = export_world_state(world)

        return next_state, obs, reward, done, info

    def render(self, state: WorldState) -> np.ndarray:
        """Render the current state as an image.

        Args:
            state: World state to render

        Returns:
            Rendered image as numpy array
        """
        world = reconstruct_world_from_state(state, chunk_size=(12, 12))

        # Find the player
        player = None
        for obj in world.objects:
            if isinstance(obj, objects.Player):
                player = obj
                break

        if player is None:
            raise ValueError("No player found in world state")

        return self._render(world, player)

    def _render(self, world: engine.World, player: objects.Player) -> np.ndarray:
        """Internal rendering method."""
        size = self._size
        unit = size // self._view
        canvas = np.zeros(tuple(size) + (3,), np.uint8)

        # Create new view instances with the current world
        item_rows = int(np.ceil(len(constants.items) / self._view[0]))
        local_view = engine.LocalView(
            world, self._textures, [self._view[0], self._view[1] - item_rows]
        )
        item_view = engine.ItemView(self._textures, [self._view[0], item_rows])

        local_view_img = local_view(player, unit)
        item_view_img = item_view(player.inventory, unit)
        view = np.concatenate([local_view_img, item_view_img], 1)

        border = (size - (size // self._view) * self._view) // 2
        (x, y), (w, h) = border, view.shape[:2]
        canvas[x : x + w, y : y + h] = view

        return canvas.transpose((1, 0, 2))

    def _create_semantic_view(self, world: engine.World) -> np.ndarray:
        """Create a semantic view of the world."""
        sem_view = engine.SemanticView(
            world,
            [
                objects.Player,
                objects.Cow,
                objects.Zombie,
                objects.Skeleton,
                objects.Arrow,
                objects.Plant,
            ],
        )
        return sem_view()

    def _balance_chunks(self, world: engine.World, player: objects.Player) -> None:
        """Balance chunks by spawning/despawning objects."""
        light = world.daylight

        for chunk, objs in world.chunks.items():
            self._balance_object(
                world,
                chunk,
                objs,
                player,
                objects.Zombie,
                "grass",
                6,
                0,
                0.3,
                0.4,
                lambda pos: objects.Zombie(world, pos, player),
                lambda num, space: (
                    0 if space < 50 else 3.5 - 3 * light,
                    3.5 - 3 * light,
                ),
            )
            self._balance_object(
                world,
                chunk,
                objs,
                player,
                objects.Skeleton,
                "path",
                7,
                7,
                0.1,
                0.1,
                lambda pos: objects.Skeleton(world, pos, player),
                lambda num, space: (0 if space < 6 else 1, 2),
            )
            self._balance_object(
                world,
                chunk,
                objs,
                player,
                objects.Cow,
                "grass",
                5,
                5,
                0.01,
                0.1,
                lambda pos: objects.Cow(world, pos),
                lambda num, space: (0 if space < 30 else 1, 1.5 + light),
            )

    def _balance_object(
        self,
        world,
        chunk,
        objs,
        player,
        cls,
        material,
        span_dist,
        despan_dist,
        spawn_prob,
        despawn_prob,
        ctor,
        target_fn,
    ):
        """Balance a specific object type in a chunk."""
        xmin, xmax, ymin, ymax = chunk
        random = world.random
        creatures = [obj for obj in objs if isinstance(obj, cls)]
        mask = world.mask(*chunk, material)
        target_min, target_max = target_fn(len(creatures), mask.sum())

        if len(creatures) < int(target_min) and random.uniform() < spawn_prob:
            xs = np.tile(np.arange(xmin, xmax)[:, None], [1, ymax - ymin])
            ys = np.tile(np.arange(ymin, ymax)[None, :], [xmax - xmin, 1])
            xs, ys = xs[mask], ys[mask]
            if len(xs) > 0:
                i = random.randint(0, len(xs))
                pos = np.array((xs[i], ys[i]))
                empty = world[pos][1] is None
                away = player.distance(pos) >= span_dist
                if empty and away:
                    world.add(ctor(pos))
        elif len(creatures) > int(target_max) and random.uniform() < despawn_prob:
            obj = creatures[random.randint(0, len(creatures))]
            away = player.distance(obj.pos) >= despan_dist
            if away:
                world.remove(obj)


# Convenience functions for easy usage
def initial_state(
    area: Tuple[int, int] = (64, 64), seed: Optional[int] = None
) -> WorldState:
    """Create an initial world state.

    Args:
        area: Size of the world grid
        seed: Random seed

    Returns:
        Initial world state
    """
    env = FunctionalEnv(area=area, seed=seed)
    return env.initial()


def transition(
    state: WorldState,
    action: int,
    step: int,
    area: Tuple[int, int] = (64, 64),
    view: Tuple[int, int] = (9, 9),
    size: Tuple[int, int] = (64, 64),
    reward: bool = True,
    length: int = 10000,
    seed: Optional[int] = None,
) -> Tuple[WorldState, np.ndarray, float, bool, Dict[str, Any]]:
    """Apply an action to a state and return the next state.

    Args:
        state: Current world state
        action: Action index to apply
        step: Current step number
        area: World area size
        view: View size
        size: Observation size
        reward: Whether to compute rewards
        length: Maximum episode length
        seed: Random seed

    Returns:
        Tuple of (next_state, observation, reward, done, info)
    """
    env = FunctionalEnv(
        area=area, view=view, size=size, reward=reward, length=length, seed=seed
    )
    return env.transition(state, action, step)


def render(state: WorldState, size: Tuple[int, int] = (64, 64)) -> np.ndarray:
    """Render a world state as an image.

    Args:
        state: World state to render
        size: Size of the output image

    Returns:
        Rendered image as numpy array
    """
    env = FunctionalEnv(size=size)
    return env.render(state)
