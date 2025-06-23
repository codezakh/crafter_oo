"""
Functional Crafter Environment.

This module provides a functional version of the Crafter environment that
explicitly passes around state and defines pure transition functions.
"""

from typing import Dict, Any, Optional, Tuple, Union, Sequence, NamedTuple, Callable
import numpy as np

from . import constants
from . import engine
from . import objects
from . import worldgen
from .state_export import WorldState, export_world_state
from .state_reconstruction import reconstruct_world_from_state
from loguru import logger


class EnvConfig(NamedTuple):
    """Configuration for the functional environment."""

    view: Tuple[int, int] = (9, 9)
    size: Tuple[int, int] = (64, 64)
    reward: bool = True
    length: int = 10000
    seed: Optional[int] = None


def initial_state(
    area: Tuple[int, int] = (64, 64),
    view: Tuple[int, int] = (9, 9),
    episode: int = 1,
    seed: Optional[int] = None,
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
    return export_world_state(world, view=view, step_count=0)


def transition(state: WorldState, action: int) -> WorldState:
    """Apply an action to the current state and return the next state.

    Args:
        state: Current world state
        action: Action index to apply

    Returns:
        Next world state
    """
    state.step_count += 1

    # Reconstruct world from state
    world = reconstruct_world_from_state(state)

    # Update time
    progress = (state.step_count / 300) % 1 + 0.3
    daylight = 1 - np.abs(np.cos(np.pi * progress)) ** 3
    world.daylight = daylight

    # Find the player
    player = None
    for obj in world.objects:
        if isinstance(obj, objects.Player):
            player = obj
            break

    if player is None:
        raise ValueError("No player found in world state")

    # Apply action
    player.action = constants.actions[action]

    # Update the player
    player.update()

    # Update objects near player
    for obj in world.objects:
        if isinstance(obj, objects.Player):
            # Don't double update the player
            continue
        if player.distance(obj) < 2 * max(state.view):
            obj.update()

    # Balance chunks every 10 steps
    if state.step_count % 10 == 0:
        for chunk, objs in world.chunks.items():
            balance_chunk(chunk, objs, player, world, daylight)

    return export_world_state(world, step_count=state.step_count, view=state.view)


def transition_impure(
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
    next_state = transition(state, action)

    # Generate observation
    obs = observation(next_state, render_size=config.size)

    # Compute reward
    reward = reward_function(next_state, config) if config.reward else 0.0

    # Check if done
    dead = next_state.player.health <= 0 if next_state.player else False
    over = config.length and next_state.step_count >= config.length
    done = bool(dead or over)

    # Create info dict
    info = {
        "inventory": (
            next_state.player.inventory.model_dump() if next_state.player else None
        ),
        "achievements": (
            next_state.player.achievements.model_dump() if next_state.player else None
        ),
        "discount": 1 - float(dead),
        # "semantic": _create_semantic_view(world),
        "player_pos": tuple(next_state.player.position) if next_state.player else None,
        "reward": reward,
    }

    return next_state, obs, reward, done, info


def observation(state: WorldState, render_size: Tuple[int, int]) -> np.ndarray:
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

    return _render(
        world=world, player=player, view_dims=state.view, render_size=render_size
    )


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


# def render(state: WorldState, config: EnvConfig) -> np.ndarray:
#     """Render the current state as an image.

#     Args:
#         state: World state to render
#         config: Environment configuration

#     Returns:
#         Rendered image as numpy array
#     """
#     world = reconstruct_world_from_state(state)

#     # Find the player
#     player = None
#     for obj in world.objects:
#         if isinstance(obj, objects.Player):
#             player = obj
#             break

#     if player is None:
#         raise ValueError("No player found in world state")

#     return _render(world, player, config.view, config.size)


def _render(
    world: engine.World,
    player: objects.Player,
    view_dims: Tuple[int, int],
    render_size: Tuple[int, int],
) -> np.ndarray:
    """Internal rendering method."""
    size = np.array(render_size)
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


def balance_chunk(
    chunk: Tuple[int, int, int, int],
    objs: set[engine.GameObject],
    player: objects.Player,
    world: engine.World,
    daylight: float,
) -> None:
    balance_object(
        world=world,
        player=player,
        chunk=chunk,
        objs=objs,
        cls=objects.Zombie,
        material="grass",
        span_dist=6,
        despan_dist=0,
        spawn_prob=0.3,
        despawn_prob=0.4,
        ctor=lambda pos: objects.Zombie(world, pos, player),
        target_fn=lambda num, space: (
            0 if space < 50 else 3.5 - 3 * daylight,
            3.5 - 3 * daylight,
        ),
    )
    balance_object(
        world=world,
        player=player,
        chunk=chunk,
        objs=objs,
        cls=objects.Skeleton,
        material="path",
        span_dist=7,
        despan_dist=7,
        spawn_prob=0.1,
        despawn_prob=0.1,
        ctor=lambda pos: objects.Skeleton(world, pos, player),
        target_fn=lambda num, space: (0 if space < 6 else 1, 2),
    )
    balance_object(
        world=world,
        player=player,
        chunk=chunk,
        objs=objs,
        cls=objects.Cow,
        material="grass",
        span_dist=5,
        despan_dist=5,
        spawn_prob=0.01,
        despawn_prob=0.1,
        ctor=lambda pos: objects.Cow(world, pos),
        target_fn=lambda num, space: (0 if space < 30 else 1, 1.5 + daylight),
    )


def balance_object(
    world: engine.World,
    player: objects.Player,
    chunk: Tuple[int, int, int, int],
    objs: set[engine.GameObject],
    cls: type[engine.GameObject],
    material: str,
    span_dist: float,
    despan_dist: float,
    spawn_prob: float,
    despawn_prob: float,
    ctor: Callable[[np.ndarray], engine.GameObject],
    target_fn: Callable[[int, int], Tuple[float, float]],
) -> None:
    xmin, xmax, ymin, ymax = chunk
    random = world.random
    # Because we're handed a set, we need to sort the creatures by entity_id
    # to ensure that balancing ops further down that select an index and then
    # remove the object at that index will match the behavior of the original
    # env — this is not guaranteed since sets are unordered.
    creatures = sorted(
        [obj for obj in objs if isinstance(obj, cls)], key=lambda obj: obj.entity_id
    )
    mask = world.mask(*chunk, material)
    target_min, target_max = target_fn(len(creatures), mask.sum())
    if len(creatures) < int(target_min) and random.uniform() < spawn_prob:
        xs = np.tile(np.arange(xmin, xmax)[:, None], [1, ymax - ymin])
        ys = np.tile(np.arange(ymin, ymax)[None, :], [xmax - xmin, 1])
        xs, ys = xs[mask], ys[mask]
        i = random.randint(0, len(xs))
        pos = np.array((xs[i], ys[i]))
        empty = world[tuple(pos)][1] is None
        away = player.distance(pos) >= span_dist
        if empty and away:
            added_entity = ctor(pos)
            logger.debug(f"Adding {added_entity} to chunk {chunk}")
            world.add(added_entity)
    elif len(creatures) > int(target_max) and random.uniform() < despawn_prob:
        obj_index = random.randint(0, len(creatures))
        obj = creatures[obj_index]
        away = player.distance(obj.pos) >= despan_dist
        if away:
            logger.debug(
                f"Removing {obj} at creature_index={obj_index} from chunk {chunk}, creatures={creatures}"
            )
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
        return initial_state(
            area=self._area,
            episode=episode,
            seed=self._config.seed,
            view=self._config.view,
        )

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
        return transition_impure(state, action, self._config)

    def render(self, state: WorldState) -> np.ndarray:
        """Render the current state as an image.

        Args:
            state: World state to render

        Returns:
            Rendered image as numpy array
        """
        return observation(state, render_size=self._config.size)
