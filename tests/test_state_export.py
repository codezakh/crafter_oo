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
    _serialize_random_state,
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
            chunk_size=(2, 2),
            serialized_random_state=_serialize_random_state(np.random.RandomState()),
        )

        assert world_state.area == (3, 3)
        assert world_state.daylight == 0.5
        assert len(world_state.materials) == 3
        assert len(world_state.materials[0]) == 3
        assert world_state.materials[0][0] == "grass"
        assert world_state.materials[1][1] == "tree"
        assert len(world_state.objects) == 2
        assert world_state.player is player

    def test_world_state_equality(self):
        """Test WorldState equality with __eq__ method."""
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

        # Create two identical world states
        world_state_1 = WorldState(
            area=(3, 3),
            daylight=0.5,
            materials=materials,
            objects=[player, cow],
            player=player,
            chunk_size=(2, 2),
            serialized_random_state=_serialize_random_state(np.random.RandomState()),
        )

        world_state_2 = WorldState(
            area=(3, 3),
            daylight=0.5,
            materials=materials,
            objects=[player, cow],
            player=player,
            chunk_size=(2, 2),
            serialized_random_state=_serialize_random_state(np.random.RandomState()),
        )

        # WorldState should be equal to itself
        assert world_state_1 == world_state_1

        # Two identical WorldStates should be equal (ignoring random state)
        assert world_state_1 == world_state_2

        # Test inequality with different area
        world_state_different_area = WorldState(
            area=(4, 4),  # Different area
            daylight=0.5,
            materials=materials,
            objects=[player, cow],
            player=player,
            chunk_size=(2, 2),
            serialized_random_state=_serialize_random_state(np.random.RandomState()),
        )
        assert world_state_1 != world_state_different_area

        # Test inequality with different daylight
        world_state_different_daylight = WorldState(
            area=(3, 3),
            daylight=0.7,  # Different daylight
            materials=materials,
            objects=[player, cow],
            player=player,
            chunk_size=(2, 2),
            serialized_random_state=_serialize_random_state(np.random.RandomState()),
        )
        assert world_state_1 != world_state_different_daylight

        # Test inequality with different materials
        different_materials: List[List[Optional[str]]] = [
            ["grass", "water", "stone"],
            ["grass", "tree", "grass"],
            ["sand", "grass", "iron"],  # Different material
        ]
        world_state_different_materials = WorldState(
            area=(3, 3),
            daylight=0.5,
            materials=different_materials,
            objects=[player, cow],
            player=player,
            chunk_size=(2, 2),
            serialized_random_state=_serialize_random_state(np.random.RandomState()),
        )
        assert world_state_1 != world_state_different_materials

        # Test inequality with different object health
        cow_different_health = CowState(
            entity_id=2,
            position=Position(x=2, y=2),
            health=5,  # Different health
            inventory=Inventory(health=3),
        )
        world_state_different_object_health = WorldState(
            area=(3, 3),
            daylight=0.5,
            materials=materials,
            objects=[player, cow_different_health],
            player=player,
            chunk_size=(2, 2),
            serialized_random_state=_serialize_random_state(np.random.RandomState()),
        )
        assert world_state_1 != world_state_different_object_health

        # Test inequality with missing object
        world_state_missing_object = WorldState(
            area=(3, 3),
            daylight=0.5,
            materials=materials,
            objects=[player],  # Missing cow
            player=player,
            chunk_size=(2, 2),
            serialized_random_state=_serialize_random_state(np.random.RandomState()),
        )
        assert world_state_1 != world_state_missing_object

        # Test inequality with different step count
        world_state_different_step = WorldState(
            area=(3, 3),
            daylight=0.5,
            materials=materials,
            objects=[player, cow],
            player=player,
            step_count=5,  # Different step count
            chunk_size=(2, 2),
            serialized_random_state=_serialize_random_state(np.random.RandomState()),
        )
        assert world_state_1 != world_state_different_step

        # Test inequality with different type
        assert world_state_1 != "not a WorldState"
        assert world_state_1 != 42
        assert world_state_1 != None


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
        plant.health = 1
        plant.grown = 400  # Set grown high enough to make it ripe (> 300)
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

    def test_reconstruction_with_relationships(self):
        """Test that state reconstruction properly handles object relationships."""
        from crafter.state_reconstruction import reconstruct_world_from_state

        # Create a world with player, zombie, and skeleton
        world = engine.World(
            area=(5, 5), materials=list(constants.materials), chunk_size=(2, 2)
        )

        # Add materials
        world[(1, 1)] = "grass"
        world[(2, 2)] = "stone"

        # Add player with specific facing direction
        player = objects.Player(world, (1, 1))
        player.facing = (1, 0)  # Facing right
        player.action = "move_right"
        player.inventory["wood"] = 5
        player.achievements["collect_wood"] = 3
        world.add(player)

        # Add zombie
        zombie = objects.Zombie(world, (2, 2), player)
        zombie.health = 3
        zombie.cooldown = 2
        world.add(zombie)

        # Add skeleton
        skeleton = objects.Skeleton(world, (3, 3), player)
        skeleton.health = 2
        skeleton.reload = 1
        world.add(skeleton)

        # Export and reconstruct
        state = export_world_state(world)
        reconstructed_world = reconstruct_world_from_state(state)

        # Verify reconstruction
        assert reconstructed_world.area == (5, 5)
        assert reconstructed_world.daylight == 0.0

        # Check materials
        material, _ = reconstructed_world[(1, 1)]
        assert material == "grass"
        material, _ = reconstructed_world[(2, 2)]
        assert material == "stone"

        # Check objects
        assert len(reconstructed_world.objects) == 3

        # Find reconstructed objects
        recon_player = next(
            obj
            for obj in reconstructed_world.objects
            if isinstance(obj, objects.Player)
        )
        recon_zombie = next(
            obj
            for obj in reconstructed_world.objects
            if isinstance(obj, objects.Zombie)
        )
        recon_skeleton = next(
            obj
            for obj in reconstructed_world.objects
            if isinstance(obj, objects.Skeleton)
        )

        # Verify player state
        assert recon_player.pos[0] == 1 and recon_player.pos[1] == 1
        assert recon_player.facing == (1, 0)  # Facing direction restored
        assert recon_player.action == "move_right"
        assert recon_player.inventory["wood"] == 5
        assert recon_player.achievements["collect_wood"] == 3

        # Verify zombie state and relationship
        assert recon_zombie.pos[0] == 2 and recon_zombie.pos[1] == 2
        assert recon_zombie.health == 3
        assert recon_zombie.cooldown == 2
        assert recon_zombie.player is recon_player  # Player reference restored

        # Verify skeleton state and relationship
        assert recon_skeleton.pos[0] == 3 and recon_skeleton.pos[1] == 3
        assert recon_skeleton.health == 2
        assert recon_skeleton.reload == 1
        assert recon_skeleton.player is recon_player  # Player reference restored

    def test_reconstruction_without_player(self):
        """Test that reconstruction fails gracefully when zombies/skeletons exist without player."""
        from crafter.state_reconstruction import reconstruct_world_from_state

        # Create a world with only zombie and skeleton (no player)
        world = engine.World(
            area=(3, 3), materials=list(constants.materials), chunk_size=(2, 2)
        )

        # Add a temporary player for creation, then remove it
        temp_player = objects.Player(world, (0, 0))
        world.add(temp_player)

        zombie = objects.Zombie(world, (1, 1), temp_player)
        world.add(zombie)

        skeleton = objects.Skeleton(world, (2, 2), temp_player)
        world.add(skeleton)

        # Remove player
        world.remove(temp_player)

        # Export state (this should work)
        state = export_world_state(world)

        # Reconstruction should fail because zombies/skeletons need player reference
        with pytest.raises(
            ValueError, match="Cannot create zombie without player reference"
        ):
            reconstruct_world_from_state(state)

    def test_complete_export_reconstruction_workflow(self):
        """Test the complete workflow: create world -> export -> reconstruct -> validate."""
        from crafter.state_reconstruction import (
            reconstruct_world_from_state,
            validate_reconstruction,
        )

        # Create a complex world with all object types
        world = engine.World(
            area=(10, 10), materials=list(constants.materials), chunk_size=(5, 5)
        )

        # Add various materials
        world[(1, 1)] = "grass"
        world[(2, 2)] = "stone"
        world[(3, 3)] = "water"
        world[(4, 4)] = "coal"
        world[(5, 5)] = "iron"

        # Add player with complex state
        player = objects.Player(world, (1, 1))
        player.facing = (-1, 0)  # Facing left
        player.action = "place_furnace"
        player.sleeping = True
        player.inventory.update(
            {
                "health": 8,
                "food": 5,
                "wood": 10,
                "stone": 3,
                "iron": 2,
                "wood_pickaxe": 1,
            }
        )
        player.achievements.update(
            {
                "collect_wood": 5,
                "defeat_zombie": 2,
                "make_wood_pickaxe": 1,
            }
        )
        world.add(player)

        # Add various objects
        zombie = objects.Zombie(world, (2, 2), player)
        zombie.health = 4
        zombie.cooldown = 1
        world.add(zombie)

        skeleton = objects.Skeleton(world, (3, 3), player)
        skeleton.health = 2
        skeleton.reload = 3
        world.add(skeleton)

        cow = objects.Cow(world, (4, 4))
        cow.health = 3
        world.add(cow)

        plant = objects.Plant(world, (5, 5))
        plant.health = 1
        plant.grown = 400  # Set grown high enough to make it ripe (> 300)
        world.add(plant)

        fence = objects.Fence(world, (6, 6))
        fence.health = 1
        world.add(fence)

        arrow = objects.Arrow(world, (7, 7), np.array([0, 1]))
        arrow.health = 1
        world.add(arrow)

        # Export the world
        state = export_world_state(world)
        state_dict = export_world_state_to_dict(world)
        state_json = export_world_state_to_json(world)

        # Verify export formats
        assert isinstance(state_dict, dict)
        assert isinstance(state_json, str)
        assert "area" in state_dict
        assert "objects" in state_dict
        assert "player" in state_dict

        # Reconstruct the world
        reconstructed_world = reconstruct_world_from_state(state)

        # Validate reconstruction
        validation_results = validate_reconstruction(world, reconstructed_world)

        # All validations should pass
        assert validation_results[
            "materials_match"
        ], f"Material mismatch: {validation_results['errors']}"
        assert validation_results[
            "object_count_match"
        ], f"Object count mismatch: {validation_results['errors']}"
        assert validation_results[
            "player_state_match"
        ], f"Player state mismatch: {validation_results['errors']}"
        assert validation_results[
            "object_positions_match"
        ], f"Object positions mismatch: {validation_results['errors']}"

        # Additional detailed checks
        recon_player = next(
            obj
            for obj in reconstructed_world.objects
            if isinstance(obj, objects.Player)
        )

        # Check player state restoration
        assert recon_player.facing == (-1, 0)  # Facing direction restored
        assert recon_player.action == "place_furnace"
        assert recon_player.sleeping is True
        assert recon_player.inventory["wood"] == 10
        assert recon_player.inventory["iron"] == 2
        assert recon_player.achievements["collect_wood"] == 5
        assert recon_player.achievements["defeat_zombie"] == 2

        # Check object relationships
        recon_zombie = next(
            obj
            for obj in reconstructed_world.objects
            if isinstance(obj, objects.Zombie)
        )
        recon_skeleton = next(
            obj
            for obj in reconstructed_world.objects
            if isinstance(obj, objects.Skeleton)
        )

        assert recon_zombie.player is recon_player
        assert recon_skeleton.player is recon_player
        assert recon_zombie.health == 4
        assert recon_zombie.cooldown == 1
        assert recon_skeleton.health == 2
        assert recon_skeleton.reload == 3

        # Check other objects
        recon_plant = next(
            obj for obj in reconstructed_world.objects if isinstance(obj, objects.Plant)
        )
        assert recon_plant.grown == 400
        assert recon_plant.ripe is True

        recon_arrow = next(
            obj for obj in reconstructed_world.objects if isinstance(obj, objects.Arrow)
        )
        assert tuple(recon_arrow.facing) == (0, 1)


if __name__ == "__main__":
    pytest.main([__file__])
