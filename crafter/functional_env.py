"""
Functional Crafter Environment.

This module provides a functional version of the Crafter environment that
explicitly passes around state and defines pure transition functions.
"""

from typing import Dict, Any, Optional, Tuple, Union, Sequence, NamedTuple
import numpy as np

from . import constants
from . import engine
from . import objects
from . import worldgen
from .state_export import WorldState, export_world_state
from .state_reconstruction import reconstruct_world_from_state


class EnvConfig(NamedTuple):
    """Configuration for the functional environment."""

    view: Tuple[int, int] = (9, 9)
    size: Tuple[int, int] = (64, 64)
    reward: bool = True
    length: int = 10000
    seed: Optional[int] = None


def initial_state(
    area: Tuple[int, int], episode: int = 1, seed: Optional[int] = None
) -> WorldState:
    """Create an initial world state.

    Args:
        area: Size of the world grid (width, height)
        episode: Episode number for seeding (default: 1 to match regular env)
        seed: Random seed for world generation

    Returns:
        Initial world state
    """
    # Use provided seed or generate one
    base_seed = seed if seed is not None else np.random.randint(0, 2**31 - 1)

    # Create a temporary world to generate the initial state
    world = engine.World(area, list(constants.materials), (12, 12))

    # Reset with episode-specific seed
    episode_seed = hash((base_seed, episode)) % (2**31 - 1)
    world.reset(seed=episode_seed)

    # Set initial daylight to match regular environment behavior
    # Regular env calls _update_time() during reset with step=0
    progress = (0 / 300) % 1 + 0.3
    daylight = 1 - np.abs(np.cos(np.pi * progress)) ** 3
    world.daylight = daylight

    # Create player at center
    center = (world.area[0] // 2, world.area[1] // 2)
    player = objects.Player(world, center)
    world.add(player)

    # Generate world
    worldgen.generate_world(world, player)

    # Export and return the state with step_count=0
    return export_world_state(world, step_count=0)


def transition(
    state: WorldState, action: int, config: EnvConfig
) -> Tuple[WorldState, np.ndarray, float, bool, Dict[str, Any]]:
    """Apply an action to the current state and return the next state.

    Args:
        state: Current world state
        action: Action index to apply
        step: Current step number
        config: Environment configuration

    Returns:
        Tuple of (next_state, observation, reward, done, info)
    """
    # Reconstruct world from state
    world = reconstruct_world_from_state(state)

    # Find the player
    player = None
    for obj in world.objects:
        if isinstance(obj, objects.Player):
            player = obj
            break

    if player is None:
        raise ValueError("No player found in world state")

    # Update time
    progress = (state.step_count / 300) % 1 + 0.3
    daylight = 1 - np.abs(np.cos(np.pi * progress)) ** 3
    world.daylight = daylight

    # Apply action
    player.action = constants.actions[action]

    # Update objects near player
    for obj in world.objects:
        if hasattr(obj, "update") and player.distance(obj) < 2 * max(config.view):
            obj.update()

    # Balance chunks every 10 steps
    if state.step_count % 10 == 0:
        _balance_chunks(world, player)

    # Generate observation
    obs = observation(state, config.view)

    # Compute reward
    reward = reward_function(state, config) if config.reward else 0.0

    # Check if done
    dead = player.health <= 0
    over = config.length and state.step_count >= config.length
    done = bool(dead or over)

    # Create info dict
    info = {
        "inventory": player.inventory.copy(),
        "achievements": player.achievements.copy(),
        "discount": 1 - float(dead),
        "semantic": _create_semantic_view(world),
        "player_pos": tuple(player.pos),
        "reward": reward,
    }

    # Export new state with updated step count
    next_state = export_world_state(world, step_count=state.step_count + 1)

    return next_state, obs, reward, done, info


def observation(state: WorldState, view: Tuple[int, int]) -> np.ndarray:
    """Generate an observation from the current state.

    Args:
        state: World state
        config: Environment configuration

    Returns:
        Observation as numpy array
    """
    world = reconstruct_world_from_state(state)

    # Find the player
    player = None
    for obj in world.objects:
        if isinstance(obj, objects.Player):
            player = obj
            break

    if player is None:
        raise ValueError("No player found in world state")

    return _render(world, player, view, state.area)


def reward_function(state: WorldState, config: EnvConfig) -> float:
    """Compute reward for the current state.

    Args:
        state: World state
        config: Environment configuration

    Returns:
        Reward value
    """
    if not config.reward:
        return 0.0

    # Find player in state
    if state.player is None:
        return 0.0

    # Simple reward based on achievements
    # Access achievement fields from the Pydantic model
    achievement_values = [
        state.player.achievements.collect_coal,
        state.player.achievements.collect_diamond,
        state.player.achievements.collect_drink,
        state.player.achievements.collect_iron,
        state.player.achievements.collect_sapling,
        state.player.achievements.collect_stone,
        state.player.achievements.collect_wood,
        state.player.achievements.defeat_skeleton,
        state.player.achievements.defeat_zombie,
        state.player.achievements.eat_cow,
        state.player.achievements.eat_plant,
        state.player.achievements.make_iron_pickaxe,
        state.player.achievements.make_iron_sword,
        state.player.achievements.make_stone_pickaxe,
        state.player.achievements.make_stone_sword,
        state.player.achievements.make_wood_pickaxe,
        state.player.achievements.make_wood_sword,
        state.player.achievements.place_furnace,
        state.player.achievements.place_plant,
        state.player.achievements.place_stone,
        state.player.achievements.place_table,
        state.player.achievements.wake_up,
    ]

    unlocked_achievements = sum(1 for count in achievement_values if count > 0)
    return unlocked_achievements * 0.1


def render(state: WorldState, config: EnvConfig) -> np.ndarray:
    """Render the current state as an image.

    Args:
        state: World state to render
        config: Environment configuration

    Returns:
        Rendered image as numpy array
    """
    world = reconstruct_world_from_state(state)

    # Find the player
    player = None
    for obj in world.objects:
        if isinstance(obj, objects.Player):
            player = obj
            break

    if player is None:
        raise ValueError("No player found in world state")

    return _render(world, player, config.view, config.size)


def _render(
    world: engine.World,
    player: objects.Player,
    view_dims: Tuple[int, int],
    size_dims: Tuple[int, int],
) -> np.ndarray:
    """Internal rendering method."""
    size = np.array(size_dims)
    unit = size // np.array(view_dims)
    canvas = np.zeros(tuple(size) + (3,), np.uint8)

    # Create textures (this is stateless)
    textures = engine.Textures(constants.root / "assets")

    # Create new view instances with the current world
    item_rows = int(np.ceil(len(constants.items) / view_dims[0]))
    local_view = engine.LocalView(
        world, textures, [view_dims[0], view_dims[1] - item_rows]
    )
    item_view = engine.ItemView(textures, [view_dims[0], item_rows])

    local_view_img = local_view(player, unit)
    item_view_img = item_view(player.inventory, unit)
    view = np.concatenate([local_view_img, item_view_img], 1)

    border = (size - (size // np.array(view_dims)) * np.array(view_dims)) // 2
    (x, y), (w, h) = border, view.shape[:2]
    canvas[x : x + w, y : y + h] = view

    return canvas.transpose((1, 0, 2))


def _create_semantic_view(world: engine.World) -> np.ndarray:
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


def _balance_chunks(world: engine.World, player: objects.Player) -> None:
    """Balance chunks by spawning/despawning objects."""
    light = world.daylight

    for chunk, objs in world.chunks.items():
        _balance_object(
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
        _balance_object(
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
        _balance_object(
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
        self._config = EnvConfig(
            view=view,
            size=size,
            reward=reward,
            length=length,
            seed=seed,
        )

    @property
    def observation_space(self):
        """Get the observation space."""
        try:
            import gymnasium as gym

            return gym.spaces.Box(0, 255, tuple(self._config.size) + (3,), np.uint8)
        except ImportError:
            from collections import namedtuple

            BoxSpace = namedtuple("BoxSpace", "low, high, shape, dtype")
            return BoxSpace(0, 255, tuple(self._config.size) + (3,), np.uint8)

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

    def initial(self, episode: int = 1) -> WorldState:
        """Create an initial world state.

        Args:
            episode: Episode number for seeding (default: 1 to match regular env)

        Returns:
            Initial world state
        """
        return initial_state(self._area, episode, self._config.seed)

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
        return transition(state, action, self._config)

    def render(self, state: WorldState) -> np.ndarray:
        """Render the current state as an image.

        Args:
            state: World state to render

        Returns:
            Rendered image as numpy array
        """
        return render(state, self._config)


# Convenience functions for easy usage
def initial_state_conv(
    area: Tuple[int, int] = (64, 64), seed: Optional[int] = None
) -> WorldState:
    """Create an initial world state.

    Args:
        area: Size of the world grid
        seed: Random seed

    Returns:
        Initial world state
    """
    return initial_state(area, seed=seed)


def transition_conv(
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
    config = EnvConfig(
        view=view,
        size=size,
        reward=reward,
        length=length,
        seed=seed,
    )
    return transition(state, action, config)


def render_conv(state: WorldState, size: Tuple[int, int] = (64, 64)) -> np.ndarray:
    """Render a world state as an image.

    Args:
        state: World state to render
        size: Size of the output image

    Returns:
        Rendered image as numpy array
    """
    config = EnvConfig(size=size)
    return render(state, config)
