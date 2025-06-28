from typing import Protocol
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
from typing import Type, Optional
from .physics_engine import WorldLaw, Event
from dataclasses import dataclass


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
        target = Position(
            x=state.player.position.x + facing[0], y=state.player.position.y + facing[1]
        )

        # A position is free if it is not occupied by an object and the material is walkable
        for obj in state.objects:
            if obj.position.x == target.x and obj.position.y == target.y:
                return state, NoOp()
        if state.materials[target.x][target.y] not in self.walkable_materials:
            return state, NoOp()

        # Update the position of the player
        state.player.position = target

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
