from typing import Literal
import numpy as np
from ..state_export import (
    WorldState,
    Position,
    PlantState,
    ZombieState,
    SkeletonState,
    FenceState,
    CowState,
    PlayerState,
    ArrowState,
)
from typing import Type, Optional, cast
from .physics_engine import WorldLaw, Event
from dataclasses import dataclass
from typing_extensions import assert_never
from crafter import constants as crafter_constants
from loguru import logger


@dataclass
class PlayerMoved(Event):
    pass


@dataclass
class NoOp(Event):
    pass


class MovementLaw:
    def __init__(
        self, walkable_materials: tuple[str, ...] = ("grass", "path", "sand", "lava")
    ):
        self.walkable_materials = {_ for _ in walkable_materials}

    def scope(self, state: WorldState, action: str) -> bool:
        if action not in {"move_left", "move_right", "move_up", "move_down"}:
            return False
        return True

    def apply(
        self, state: WorldState, action: str
    ) -> tuple[WorldState, PlayerMoved | NoOp]:
        state = state.model_copy(deep=True)

        match action:
            case "move_left":
                facing = (-1, 0)
            case "move_right":
                facing = (1, 0)
            case "move_up":
                facing = (0, -1)
            case "move_down":
                facing = (0, 1)
            case _:
                raise ValueError(f"Invalid action: {action}")

        # Set the player's facing direction
        state.player.facing = Position(x=facing[0], y=facing[1])

        # Before moving the player, we check if the target position is free
        # target = Position(
        #     x=state.player.position.x + facing[0], y=state.player.position.y + facing[1]
        # )
        # A position is free if it is not occupied by an object and the material is walkable
        # material, obj = state.get_tile(target)
        material, obj = state.get_target_tile()
        if obj is not None:
            return state, NoOp()

        if material not in self.walkable_materials:
            return state, NoOp()

        # Update the position of the player
        state.player.position += state.player.facing

        return state, PlayerMoved()

    def likelihood(
        self, state: WorldState, action: str, next_state: WorldState
    ) -> float:
        expected_next_state, _ = self.apply(state, action)

        if (
            expected_next_state.player.position.x != next_state.player.position.x
            or expected_next_state.player.position.y != next_state.player.position.y
        ):
            return 0.0
        return 1.0


@dataclass
class PlayerDied(Event):
    pass


class DieOnLavaLaw:
    def scope(self, state: WorldState, action: str) -> bool:
        # Check if the player is on lava
        if state.materials[state.player.position.x][state.player.position.y] == "lava":
            return True
        return False

    def apply(self, state: WorldState, action: str) -> tuple[WorldState, PlayerDied]:
        state = state.model_copy(deep=True)

        state.player.health = 0

        return state, PlayerDied()

    def likelihood(
        self, state: WorldState, action: str, next_state: WorldState
    ) -> float:
        expected_next_state, _ = self.apply(state, action)

        if expected_next_state.player.health == 0:
            return 1.0
        return 0.0


@dataclass
class MonsterDied(Event):
    pass


@dataclass
class MonsterDamaged(Event):
    pass


class PlayerAttackLaw:
    def scope(self, state: WorldState, action: str) -> bool:
        if action != "do":
            return False
        return True

    def apply(
        self, state: WorldState, action: str
    ) -> tuple[WorldState, MonsterDied | MonsterDamaged | NoOp]:
        state = state.model_copy(deep=True)

        damage_potential: list[int] = [1]  # default damage is 1

        # Different weapons have different damage potential
        if state.player.inventory.wood_sword:
            damage_potential.append(2)
        if state.player.inventory.stone_sword:
            damage_potential.append(3)
        if state.player.inventory.iron_sword:
            damage_potential.append(5)

        # Damage done is whatever the damage of the strongest weapon is
        damage = max(damage_potential)

        target = Position(
            x=state.player.position.x + state.player.facing.x,
            y=state.player.position.y + state.player.facing.y,
        )

        # A position is free if it is not occupied by an object and the material is walkable
        maybe_object: Optional[
            PlantState
            | ZombieState
            | SkeletonState
            | FenceState
            | CowState
            | ArrowState
            | PlayerState
        ] = None
        for obj in state.objects:
            if obj.position.x == target.x and obj.position.y == target.y:
                maybe_object = obj
                break
        else:
            return state, NoOp()

        match maybe_object:
            case ZombieState():
                maybe_object.health = -damage
                if maybe_object.health <= 0:
                    state.player.achievements.defeat_zombie += 1
                    state.objects.remove(maybe_object)
                    for chunk in state.chunks:
                        if maybe_object.entity_id in chunk.objects:
                            chunk.objects.remove(maybe_object.entity_id)
                    return state, MonsterDied()
                return state, MonsterDamaged()
            case SkeletonState():
                maybe_object.health = -damage
                if maybe_object.health <= 0:
                    state.player.achievements.defeat_skeleton += 1
                    state.objects.remove(maybe_object)
                    for chunk in state.chunks:
                        if maybe_object.entity_id in chunk.objects:
                            chunk.objects.remove(maybe_object.entity_id)
                    return state, MonsterDied()
                return state, MonsterDamaged()
            case CowState():
                maybe_object.health = -damage
                if maybe_object.health <= 0:
                    state.player.inventory.food += 6
                    state.player.hunger = 0
                    state.player.achievements.eat_cow += 1
                    state.objects.remove(maybe_object)
                    for chunk in state.chunks:
                        if maybe_object.entity_id in chunk.objects:
                            chunk.objects.remove(maybe_object.entity_id)
                    return state, MonsterDied()
                return state, MonsterDamaged()
            case FenceState():
                return state, NoOp()
            case _:
                return state, NoOp()


@dataclass
class ZombieGaveChase(Event):
    pass


@dataclass
class ZombieAttackedPlayer(Event):
    pass


class ZombieUpdateLaw:
    def __init__(
        self,
        max_chase_distance: int = 8,
        chase_player_probability: float = 0.9,
        chase_along_long_axis_probability: float = 0.8,
        random_direction_distribution: tuple[float, float, float, float] = (
            0.25,
            0.25,
            0.25,
            0.25,
        ),
        zombie_attack_range: int = 1,
        zombie_attack_damage: int = 2,
        zombie_attack_cooldown: int = 5,
        walkable_materials: tuple[str, ...] = ("grass", "path", "sand"),
    ):
        self.max_chase_distance = max_chase_distance
        self.chase_player_probability = chase_player_probability
        self.chase_along_long_axis_probability = chase_along_long_axis_probability
        self.walkable_materials = {_ for _ in walkable_materials}
        self.random_direction_distribution = random_direction_distribution
        self.zombie_attack_range = zombie_attack_range
        self.zombie_attack_damage = zombie_attack_damage
        self.zombie_attack_cooldown = zombie_attack_cooldown

    def get_zombies_in_range(self, state: WorldState) -> list[ZombieState]:
        view_distance = max(state.view)
        zombies: list[ZombieState] = []
        for game_obj in state.objects:
            if not isinstance(game_obj, ZombieState):
                continue
            zombies.append(game_obj)
        zombies_in_range: list[ZombieState] = []
        for zombie in zombies:
            player_pos = state.player.position
            if zombie.distance(player_pos) <= 2 * view_distance:
                zombies_in_range.append(zombie)
        return zombies_in_range

    def scope(self, state: WorldState, action: str) -> bool:
        zombies_in_range = self.get_zombies_in_range(state)
        if len(zombies_in_range) == 0:
            return False
        return True

    def move_zombie(
        self, state: WorldState, zombie: ZombieState, vector: np.ndarray
    ) -> bool:
        material, occupant = state.get_tile(zombie.position + vector)
        if material not in self.walkable_materials:
            return False
        if occupant is not None:
            return False
        zombie.position = zombie.position + vector
        return True

    def apply(
        self, state: WorldState, action: str
    ) -> tuple[WorldState, Optional[ZombieGaveChase | ZombieAttackedPlayer]]:
        state = state.model_copy(deep=True)

        zombies_in_range = self.get_zombies_in_range(state)

        events: list[ZombieGaveChase | ZombieAttackedPlayer] = []
        for zombie in zombies_in_range:
            distance_to_player = zombie.distance(state.player.position)
            in_chase_range = distance_to_player <= self.max_chase_distance
            chase_roll = state.random_state.uniform()
            chase_roll_succeeded = chase_roll < self.chase_player_probability
            if in_chase_range and chase_roll_succeeded:
                chase_along_long_axis_roll_succeeded = (
                    state.random_state.uniform()
                    < self.chase_along_long_axis_probability
                )
                chase_vector = zombie.toward(
                    state.player.position,
                    chase_along_long_axis_roll_succeeded,
                )
                moved = self.move_zombie(state, zombie, chase_vector)
                if moved:
                    events.append(ZombieGaveChase())
            else:
                # Move the zombie randomly
                # Sample a random direction from the distribution
                direction: Literal["left", "right", "up", "down"] = (
                    state.random_state.choice(
                        ["left", "right", "up", "down"],
                        p=self.random_direction_distribution,
                    )
                )
                match direction:
                    case "left":
                        self.move_zombie(state, zombie, np.array((-1, 0)))
                    case "right":
                        self.move_zombie(state, zombie, np.array((1, 0)))
                    case "up":
                        self.move_zombie(state, zombie, np.array((0, -1)))
                    case "down":
                        self.move_zombie(state, zombie, np.array((0, 1)))
                    case _:
                        assert_never(direction)

            # The zombie should strike the player if it is close enough
            distance_to_player = zombie.distance(state.player.position)

            if distance_to_player <= self.zombie_attack_range:
                if zombie.cooldown:
                    zombie.cooldown -= 1
                else:
                    # This never actually gets trigger in the Crafter game engine.
                    if state.player.sleeping:
                        damage = 7
                    else:
                        damage = self.zombie_attack_damage
                    state.player.health -= damage
                    zombie.cooldown = self.zombie_attack_cooldown
                    events.append(ZombieAttackedPlayer())

        return state, events[-1] if events else None


@dataclass
class PlayerDrankWater(Event):
    pass


class DrinkWaterFromSourceLaw:
    def scope(self, state: WorldState, action: str) -> bool:
        material, occupant = state.get_target_tile()
        if material == "water" and occupant is None and action == "do":
            return True
        return False

    def apply(
        self, state: WorldState, action: str
    ) -> tuple[WorldState, PlayerDrankWater]:
        state = state.model_copy(deep=True)
        state.player.thirst = 0
        return state, PlayerDrankWater()

    def likelihood(
        self, state: WorldState, action: str, next_state: WorldState
    ) -> float:
        # Apply the law
        expected_next_state, _ = self.apply(state, action)

        # Check that the player's thirst has changed
        if expected_next_state.player.thirst != next_state.player.thirst:
            return 0.0

        return 1.0


@dataclass
class PlayerCollectedMaterial(Event):
    pass


@dataclass
class PlayerRemovedMaterialFromWorld(Event):
    pass


class CollectMaterialLaw:
    def __init__(
        self,
        collectable_configuration: Optional[
            dict[crafter_constants.CollectableT, crafter_constants.CollectRecipe]
        ] = None,
    ):
        self.collectable_configuration = (
            collectable_configuration or crafter_constants.collect
        )

    def scope(self, state: WorldState, action: str) -> bool:
        material, occupant = state.get_target_tile()
        if (
            material in self.collectable_configuration
            and occupant is None
            and action == "do"
        ):
            return True
        return False

    def apply(
        self, state: WorldState, action: str
    ) -> tuple[
        WorldState, PlayerCollectedMaterial | PlayerRemovedMaterialFromWorld | NoOp
    ]:
        state = state.model_copy(deep=True)

        material, _ = state.get_target_tile()

        material = cast(crafter_constants.CollectableT, material)

        recipe = self.collectable_configuration[material]

        for required_item, required_amount in recipe["require"].items():
            try:
                player_inventory_amount = getattr(state.player.inventory, required_item)
            except AttributeError:
                player_inventory_amount = 0

            if player_inventory_amount < required_amount:
                return state, NoOp()

        # All conditions are met, so we can collect the material by removing
        # it from the world first.
        target = state.player.facing + state.player.position
        state.materials[target.x][target.y] = recipe["leaves"]

        # Now we can add the material to the player's inventory.
        collection_roll = state.random_state.uniform()
        if collection_roll < recipe["probability"]:
            for item, amount in recipe["receive"].items():
                setattr(
                    state.player.inventory,
                    item,
                    getattr(state.player.inventory, item) + amount,
                )
            return state, PlayerCollectedMaterial()
        else:
            return state, PlayerRemovedMaterialFromWorld()

    def likelihood(
        self, state: WorldState, action: str, next_state: WorldState
    ) -> float:
        # Apply the law
        expected_next_state, _ = self.apply(state, action)

        # Check that the player's inventory has changed
        if expected_next_state.player.inventory != next_state.player.inventory:
            return 0.0

        # Check that the material of the target tile is the same
        # in both the state and the next state
        target = expected_next_state.player.facing + expected_next_state.player.position
        material, _ = expected_next_state.get_tile(target)
        next_material, _ = next_state.get_tile(target)
        if material != next_material:
            return 0.0

        return 1.0


@dataclass
class LifeStatsUpdated(Event):
    pass


class UpdateLifeStatsLaw:
    def scope(self, state: WorldState, action: str) -> bool:
        return True

    def apply(
        self, state: WorldState, action: str
    ) -> tuple[WorldState, LifeStatsUpdated]:
        state = state.model_copy(deep=True)
        if state.player.sleeping:
            state.player.hunger += 0.5
        else:
            state.player.hunger += 1

        if state.player.hunger > 25:
            state.player.hunger = 0
            state.player.inventory.food -= 1

        if state.player.thirst > 20:
            state.player.thirst = 0
            state.player.inventory.drink -= 1

        if state.player.sleeping:
            state.player.fatigue = min(state.player.fatigue - 1, 0)
        else:
            state.player.fatigue += 1

        if state.player.fatigue < -10:
            state.player.fatigue = 0
            state.player.inventory.energy += 1
        if state.player.fatigue > 30:
            state.player.fatigue = 0
            state.player.inventory.energy -= 1

        return state, LifeStatsUpdated()

    def likelihood(
        self, state: WorldState, action: str, next_state: WorldState
    ) -> float:
        # Apply the law
        expected_next_state, _ = self.apply(state, action)

        # Check that the player's life stats have changed
        if expected_next_state.player.hunger != next_state.player.hunger:
            return 0.0
        if expected_next_state.player.thirst != next_state.player.thirst:
            return 0.0
        if expected_next_state.player.fatigue != next_state.player.fatigue:
            return 0.0

        # Check that the player's inventory has changed
        if (
            expected_next_state.player.inventory.energy
            != next_state.player.inventory.energy
        ):
            return 0.0
        if (
            expected_next_state.player.inventory.food
            != next_state.player.inventory.food
        ):
            return 0.0
        if (
            expected_next_state.player.inventory.drink
            != next_state.player.inventory.drink
        ):
            return 0.0

        return 1.0


@dataclass
class CowMoved(Event):
    pass


class CowMovementLaw:
    def __init__(
        self,
        move_probability: float = 0.5,
        move_direction_distribution: tuple[float, float, float, float] = (
            0.25,
            0.25,
            0.25,
            0.25,
        ),
        walkable_materials: tuple[str, ...] = ("grass", "path", "sand"),
    ):
        self.move_probability = move_probability
        self.move_direction_distribution = list(move_direction_distribution)
        self.walkable_materials = {_ for _ in walkable_materials}

    def scope(self, state: WorldState, action: str) -> bool:
        cows_in_range = self.get_cows_in_range(state)
        if len(cows_in_range) == 0:
            return False
        return True

    def get_cows_in_range(self, state: WorldState) -> list[CowState]:
        view_distance = max(state.view)
        cows: list[CowState] = []
        for game_obj in state.objects:
            if not isinstance(game_obj, CowState):
                continue
            cows.append(game_obj)
        cows_in_range: list[CowState] = []
        for cow in cows:
            player_pos = state.player.position
            if cow.distance(player_pos) <= 2 * view_distance:
                cows_in_range.append(cow)
        return cows_in_range

    def move_cow(
        self,
        state: WorldState,
        cow: CowState,
        direction: np.ndarray,
    ) -> bool:
        material, occupant = state.get_tile(cow.position + direction)
        if material not in self.walkable_materials:
            return False
        if occupant is not None:
            return False
        cow.position = cow.position + direction
        return True

    def apply(self, state: WorldState, action: str) -> tuple[WorldState, CowMoved]:
        state = state.model_copy(deep=True)

        cows_in_range = self.get_cows_in_range(state)

        for cow in cows_in_range:
            move_roll = state.random_state.uniform()
            if move_roll < self.move_probability:
                direction = state.random_state.choice(
                    ["left", "right", "up", "down"], p=self.move_direction_distribution
                )
                match direction:
                    case "left":
                        self.move_cow(state, cow, np.array((-1, 0)))
                    case "right":
                        self.move_cow(state, cow, np.array((1, 0)))
                    case "up":
                        self.move_cow(state, cow, np.array((0, -1)))
                    case "down":
                        self.move_cow(state, cow, np.array((0, 1)))
                    case _:
                        assert_never(direction)

        return state, CowMoved()

    def likelihood(
        self, state: WorldState, action: str, next_state: WorldState
    ) -> float:
        raise NotImplementedError("Likelihood not implemented for CowMovementLaw")
