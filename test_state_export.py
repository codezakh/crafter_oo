"""
Tests for the state export utilities.
"""

import pytest
import numpy as np
from typing import List, Optional
from unittest.mock import Mock

from crafter import engine, objects, constants
from crafter.state_export import (
    Position,
    Inventory,
    Achievements,
    PlayerState,
    CowState,
    ZombieState,
    SkeletonState,
    ArrowState,
    PlantState,
    FenceState,
    WorldState,
    export_world_state,
    export_world_state_to_dict,
    export_world_state_to_json,
)


class TestPosition:
    """Test Position model."""

    def test_position_creation(self):
        """Test creating a Position from coordinates."""
        pos = Position(x=10, y=20)
        assert pos.x == 10
        assert pos.y == 20

    def test_position_from_numpy(self):
        """Test converting numpy array to Position."""
        from crafter.state_export import _position_from_numpy

        np_pos = np.array([5, 15])
        pos = _position_from_numpy(np_pos)
        assert pos.x == 5
        assert pos.y == 15


class TestInventory:
    """Test Inventory model."""

    def test_inventory_defaults(self):
        """Test inventory has correct default values."""
        inv = Inventory()
        assert inv.health == 0
        assert inv.food == 0
        assert inv.wood == 0
        assert inv.stone == 0

    def test_inventory_from_dict(self):
        """Test creating inventory from dictionary."""
        from crafter.state_export import _inventory_from_dict

        inv_dict = {"health": 5, "food": 3, "wood": 2}
        inv = _inventory_from_dict(inv_dict)
        assert inv.health == 5
        assert inv.food == 3
        assert inv.wood == 2
        assert inv.stone == 0  # Default value


class TestAchievements:
    """Test Achievements model."""

    def test_achievements_defaults(self):
        """Test achievements has correct default values."""
        ach = Achievements()
        assert ach.collect_wood == 0
        assert ach.defeat_zombie == 0
        assert ach.make_wood_pickaxe == 0

    def test_achievements_from_dict(self):
        """Test creating achievements from dictionary."""
        from crafter.state_export import _achievements_from_dict

        ach_dict = {"collect_wood": 5, "defeat_zombie": 2}
        ach = _achievements_from_dict(ach_dict)
        assert ach.collect_wood == 5
        assert ach.defeat_zombie == 2
        assert ach.collect_stone == 0  # Default value


class TestObjectStates:
    """Test various object state models."""

    def test_player_state(self):
        """Test PlayerState creation."""
        player = PlayerState(
            entity_id=1,
            position=Position(x=10, y=20),
            health=5,
            inventory=Inventory(health=5, food=3),
            facing=Position(x=0, y=1),
            action="move_down",
            sleeping=False,
            achievements=Achievements(collect_wood=2),
        )
        assert player.entity_id == 1
        assert player.position.x == 10
        assert player.position.y == 20
        assert player.health == 5
        assert player.facing.x == 0
        assert player.facing.y == 1
        assert player.action == "move_down"
        assert not player.sleeping
        assert player.achievements.collect_wood == 2

    def test_cow_state(self):
        """Test CowState creation."""
        cow = CowState(
            entity_id=2,
            position=Position(x=15, y=25),
            health=3,
            inventory=Inventory(health=3),
        )
        assert cow.entity_id == 2
        assert cow.position.x == 15
        assert cow.position.y == 25
        assert cow.health == 3

    def test_zombie_state(self):
        """Test ZombieState creation."""
        zombie = ZombieState(
            entity_id=3,
            position=Position(x=20, y=30),
            health=5,
            inventory=Inventory(health=5),
            cooldown=2,
        )
        assert zombie.entity_id == 3
        assert zombie.cooldown == 2

    def test_plant_state(self):
        """Test PlantState creation."""
        plant = PlantState(
            entity_id=4,
            position=Position(x=25, y=35),
            health=1,
            inventory=Inventory(health=1),
            grown=150,
            ripe=False,
        )
        assert plant.entity_id == 4
        assert plant.grown == 150
        assert not plant.ripe


class TestWorldState:
    """Test WorldState model."""

    def test_world_state_creation(self):
        """Test WorldState creation."""
        materials: List[List[Optional[str]]] = [
            ["grass", "water", "stone"],
            ["grass", "tree", "grass"],
            ["sand", "grass", "coal"],
        ]

        player = PlayerState(
            entity_id=1,
            position=Position(x=1, y=1),
            health=9,
            inventory=Inventory(health=9, food=9),
            facing=Position(x=0, y=1),
            action="noop",
            sleeping=False,
            achievements=Achievements(),
        )

        cow = CowState(
            entity_id=2,
            position=Position(x=2, y=2),
            health=3,
            inventory=Inventory(health=3),
        )

        world_state = WorldState(
            area=(3, 3),
            daylight=0.5,
            materials=materials,
            objects=[player, cow],
            player=player,
        )

        assert world_state.area == (3, 3)
        assert world_state.daylight == 0.5
        assert len(world_state.materials) == 3
        assert len(world_state.materials[0]) == 3
        assert world_state.materials[0][0] == "grass"
        assert world_state.materials[1][1] == "tree"
        assert len(world_state.objects) == 2
        assert world_state.player is player


class TestExportFunctions:
    """Test the export functions with a real game world."""

    def test_export_world_state(self):
        """Test exporting a complete world state."""
        # Create a simple world
        world = engine.World(
            area=(5, 5), materials=list(constants.materials), chunk_size=(2, 2)
        )

        # Add some materials
        world[(0, 0)] = "grass"
        world[(1, 1)] = "stone"
        world[(2, 2)] = "water"

        # Add a player
        player = objects.Player(world, (1, 1))
        world.add(player)

        # Add a cow
        cow = objects.Cow(world, (2, 2))
        world.add(cow)

        # Export the state
        state = export_world_state(world)

        # Verify the export
        assert state.area == (5, 5)
        assert state.daylight == 0.0
        assert len(state.materials) == 5
        assert len(state.materials[0]) == 5
        assert state.materials[1][1] == "stone"
        assert state.materials[2][2] == "water"
        assert len(state.objects) == 2

        # Check player
        assert state.player is not None
        assert state.player.position.x == 1
        assert state.player.position.y == 1
        assert state.player.health == 9
        assert state.player.action == "noop"
        assert not state.player.sleeping

        # Check cow
        cow_state = next(obj for obj in state.objects if isinstance(obj, CowState))
        assert cow_state.position.x == 2
        assert cow_state.position.y == 2
        assert cow_state.health == 3

    def test_export_world_state_to_dict(self):
        """Test exporting world state as dictionary."""
        world = engine.World(
            area=(3, 3), materials=list(constants.materials), chunk_size=(2, 2)
        )
        world[(1, 1)] = "grass"
        player = objects.Player(world, (1, 1))
        world.add(player)

        state_dict = export_world_state_to_dict(world)

        assert isinstance(state_dict, dict)
        assert state_dict["area"] == (3, 3)
        assert state_dict["daylight"] == 0.0
        assert "materials" in state_dict
        assert "objects" in state_dict
        assert "player" in state_dict

    def test_export_world_state_to_json(self):
        """Test exporting world state as JSON."""
        world = engine.World(
            area=(3, 3), materials=list(constants.materials), chunk_size=(2, 2)
        )
        world[(1, 1)] = "grass"
        player = objects.Player(world, (1, 1))
        world.add(player)

        json_str = export_world_state_to_json(world)

        assert isinstance(json_str, str)
        assert '"area":[3,3]' in json_str
        assert '"daylight":0.0' in json_str
        assert '"materials"' in json_str
        assert '"objects"' in json_str
        assert '"player"' in json_str

    def test_export_with_all_object_types(self):
        """Test exporting a world with all object types."""
        world = engine.World(
            area=(10, 10), materials=list(constants.materials), chunk_size=(5, 5)
        )

        # Add materials
        world[(1, 1)] = "grass"
        world[(2, 2)] = "stone"
        world[(3, 3)] = "water"

        # Add all object types
        player = objects.Player(world, (1, 1))
        world.add(player)

        cow = objects.Cow(world, (2, 2))
        world.add(cow)

        zombie = objects.Zombie(world, (3, 3), player)
        world.add(zombie)

        skeleton = objects.Skeleton(world, (4, 4), player)
        world.add(skeleton)

        arrow = objects.Arrow(world, (5, 5), np.array([1, 0]))
        world.add(arrow)

        plant = objects.Plant(world, (6, 6))
        world.add(plant)

        fence = objects.Fence(world, (7, 7))
        world.add(fence)

        # Export and verify
        state = export_world_state(world)

        assert len(state.objects) == 7

        # Count each type
        player_count = sum(1 for obj in state.objects if isinstance(obj, PlayerState))
        cow_count = sum(1 for obj in state.objects if isinstance(obj, CowState))
        zombie_count = sum(1 for obj in state.objects if isinstance(obj, ZombieState))
        skeleton_count = sum(
            1 for obj in state.objects if isinstance(obj, SkeletonState)
        )
        arrow_count = sum(1 for obj in state.objects if isinstance(obj, ArrowState))
        plant_count = sum(1 for obj in state.objects if isinstance(obj, PlantState))
        fence_count = sum(1 for obj in state.objects if isinstance(obj, FenceState))

        assert player_count == 1
        assert cow_count == 1
        assert zombie_count == 1
        assert skeleton_count == 1
        assert arrow_count == 1
        assert plant_count == 1
        assert fence_count == 1

    def test_export_empty_world(self):
        """Test exporting an empty world."""
        world = engine.World(
            area=(3, 3), materials=list(constants.materials), chunk_size=(2, 2)
        )

        state = export_world_state(world)

        assert state.area == (3, 3)
        assert state.daylight == 0.0
        assert len(state.objects) == 0
        assert state.player is None

        # Check materials grid is properly initialized
        assert len(state.materials) == 3
        assert len(state.materials[0]) == 3
        # All materials should be None in empty world
        assert all(material is None for row in state.materials for material in row)


if __name__ == "__main__":
    pytest.main([__file__])
