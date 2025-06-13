# Product Requirements Document: Crafter BDD Tests

**Date:** Fri Jun 13 2025
**Version:** 1.0

## 1. Introduction

This document outlines the requirements for implementing Pytest-based tests for the Crafter reinforcement learning environment. The tests are derived from the provided Behavior-Driven Development (BDD) specifications. The goal is to verify the core game mechanics, player actions, world interactions, and entity behaviors as defined in the Crafter codebase and data files.

All tests will utilize the provided test infrastructure, including helper utilities for player state manipulation (`player_utils.py`), world state manipulation (`world_utils.py`), action execution (`action_utils.py`), custom assertions (`assertion_utils.py`), game progression (`game_utils.py`), and Pytest fixtures (`env_fixture` for standard environment and `seeded_env_fixture` for tests requiring deterministic outcomes from probabilistic events).

## 2. General Test Structure

All Pytest test functions will follow the Arrange-Act-Assert pattern:

1.  **Arrange**: Set up the initial game state. This involves configuring the player's position, facing direction, inventory, and internal stats using functions from `player_utils`. It also includes setting up the world by defining tile materials, placing or removing objects using functions from `world_utils`. Initial states for achievements will also be set.
2.  **Act**: Execute the specific player action (e.g., "move_left", "do", "sleep") using `action_utils.perform_action()` or advance the game simulation using `game_utils.advance_steps()` or `game_utils.advance_until_condition()`.
3.  **Assert**: Verify that the game state has changed as expected. This includes checking the player's new position, facing direction, inventory, health, and other stats, as well as achievements unlocked, using functions from `assertion_utils`. World changes, such as tile material modifications or object states (presence, health), will also be asserted.

Relevant Crafter code modules are primarily:
-   `crafter/objects.py`: Contains logic for the player, mobs, and other dynamic entities.
-   `crafter/env.py`: Manages the game loop, action handling, rewards, and episode termination.
-   `crafter/engine.py`: Defines the world structure, object management, and rendering views.
-   `crafter/worldgen.py`: Handles procedural generation of the game world.
-   `crafter/data.yaml`: Stores game constants, item properties, crafting recipes, and material interactions. Loaded via `crafter/constants.py`.

A map for object string names to their classes will be useful, e.g.:
`object_class_map = {'Cow': objects.Cow, 'Zombie': objects.Zombie, ...}`

## 3. Detailed Test Requirements

### I. Actions

#### 1. Movement
*Relevant Crafter Code:* `crafter/objects.py` (Player.move, Player._move, Object.is_free), `crafter/data.yaml` (walkable materials).

**Test File:** `tests/test_movement.py` (Example tests already provided in infrastructure, expand as needed)

*   **Scenario: Move left to a walkable, empty tile**
    *   **Test Name:** `test_player_moves_left_to_walkable_empty_tile(env_fixture)`
    *   **Arrange:**
        *   `player = env_fixture._player; world = env_fixture._world`
        *   `player_utils.set_player_position(player, (5, 5))`
        *   `player_utils.set_player_facing(player, (0, 0))` (or any initial facing)
        *   `world_utils.set_tile_material(world, (4, 5), 'grass')` (walkable material)
        *   Ensure tile (4, 5) is empty (default or `world_utils.remove_object_from_world(world, world._obj_map[4,5])` if necessary).
    *   **Act:**
        *   `action_utils.perform_action(env_fixture, "move_left")`
    *   **Assert:**
        *   `assertion_utils.assert_player_position(player, (4, 5))`
        *   `assertion_utils.assert_player_facing(player, (-1, 0))`

*   **Scenario: Move right into an occupied tile**
    *   **Test Name:** `test_player_move_right_into_occupied_tile_updates_facing_not_position(env_fixture)`
    *   **Arrange:**
        *   `player_utils.set_player_position(player, (5, 5))`
        *   `world_utils.set_tile_material(world, (6, 5), 'grass')`
        *   `world_utils.add_object_to_world(world, objects.Cow, (6, 5))`
    *   **Act:**
        *   `action_utils.perform_action(env_fixture, "move_right")`
    *   **Assert:**
        *   `assertion_utils.assert_player_position(player, (5, 5))` (position does not change)
        *   `assertion_utils.assert_player_facing(player, (1, 0))` (facing updates)

*   **Scenario: Move up into an unwalkable tile**
    *   **Test Name:** `test_player_move_up_into_unwalkable_tile_updates_facing_not_position(env_fixture)`
    *   **Arrange:**
        *   `player_utils.set_player_position(player, (5, 5))`
        *   `world_utils.set_tile_material(world, (5, 4), 'stone')` (unwalkable)
    *   **Act:**
        *   `action_utils.perform_action(env_fixture, "move_up")`
    *   **Assert:**
        *   `assertion_utils.assert_player_position(player, (5, 5))`
        *   `assertion_utils.assert_player_facing(player, (0, -1))`

*   **Scenario: Move down into lava**
    *   **Test Name:** `test_player_moves_down_into_lava_dies(env_fixture)`
    *   **Arrange:**
        *   `player_utils.set_player_position(player, (5, 5))`
        *   `player_utils.set_player_inventory_item(player, 'health', 9)` (ensure full health initially)
        *   `world_utils.set_tile_material(world, (5, 6), 'lava')`
        *   Ensure tile (5,6) has no object.
    *   **Act:**
        *   `action_utils.perform_action(env_fixture, "move_down")`
    *   **Assert:**
        *   `assertion_utils.assert_player_position(player, (5, 6))`
        *   `assertion_utils.assert_player_facing(player, (0, 1))`
        *   `assertion_utils.assert_player_stat(player, 'health', 0)` (Code: `Player._move()`)

*   **Scenario: Facing direction is set before movement**
    *   This is implicitly tested by the above scenarios. The `Player._move()` method first sets `self.facing` and then calls `self.move()`. Correct final facing and position confirm this order.

#### 2. 'Do' Action
*Relevant Crafter Code:* `crafter/objects.py` (Player.update, _do_object, _do_material), `crafter/data.yaml` (collect rules).

**Test File:** `tests/test_do_action.py`

*   **Scenario Outline: Interacting with objects**
    *   Use `pytest.mark.parametrize` for object types and expected outcomes.
    *   **Test Name Template:** `test_do_action_on_object_{object_name}(env_fixture)`
    *   **Example (Plant):** `test_do_action_on_object_plant(env_fixture)`
        *   **Arrange:**
            *   `player_utils.set_player_position(player, (5, 5))`
            *   `player_utils.set_player_facing(player, (1, 0))` (to target (6,5))
            *   `plant = world_utils.add_object_to_world(world, objects.Plant, (6, 5))`
            *   `plant.grown = 301` (to make it ripe)
            *   `initial_food = player.inventory['food']; player_utils.reset_achievements(player)`
        *   **Act:** `action_utils.perform_action(env_fixture, "do")`
        *   **Assert:**
            *   `assert plant.grown == 0` (using direct attribute access for `grown` as it's not a stat)
            *   `assertion_utils.assert_inventory_item(player, 'food', initial_food + 4)`
            *   `assertion_utils.assert_achievement_unlocked(player, 'eat_plant')`
    *   **Example (Zombie):** `test_do_action_on_object_zombie(env_fixture)`
        *   **Arrange:**
            *   Setup player position and facing. Target tile (e.g., (6,5)).
            *   `zombie = world_utils.add_object_to_world(world, objects.Zombie, (6, 5), player)` (Zombie needs player ref)
            *   `initial_health_zombie = zombie.health; player_utils.reset_achievements(player)`
            *   Assume no sword for base damage. `damage = 1`.
        *   **Act:** `action_utils.perform_action(env_fixture, "do")`
        *   **Assert:**
            *   `assertion_utils.assert_entity_health(zombie, initial_health_zombie - damage)`
            *   If `initial_health_zombie - damage <= 0`:
                *   `assertion_utils.assert_object_at_tile(world, (6,5), None)` (or check `zombie.removed is True`)
                *   `assertion_utils.assert_achievement_unlocked(player, 'defeat_zombie')`
    *   (Repeat for Fence, Skeleton, Cow with their specific logic from BDD.)

*   **Scenario: Do action with no object (material interaction)**
    *   Use `pytest.mark.parametrize` for each material interaction rule from `data.yaml['collect']`.
    *   **Test Name Template:** `test_do_action_on_material_{material_name}(env_fixture)`
    *   **Example (Tree to Wood):** `test_do_action_on_material_tree(env_fixture)`
        *   **Arrange:**
            *   `player_utils.set_player_position(player, (5, 5))`
            *   `player_utils.set_player_facing(player, (1, 0))` (to target (6,5))
            *   `world_utils.set_tile_material(world, (6, 5), 'tree')`
            *   `initial_wood = player.inventory['wood']; player_utils.reset_achievements(player)`
        *   **Act:** `action_utils.perform_action(env_fixture, "do")`
        *   **Assert:**
            *   `assertion_utils.assert_tile_material(world, (6, 5), 'grass')` (leaves as grass)
            *   `assertion_utils.assert_inventory_item(player, 'wood', initial_wood + 1)`
            *   `assertion_utils.assert_achievement_unlocked(player, 'collect_wood')`
    *   **Example (Stone with Pickaxe):** `test_do_action_on_material_stone_with_pickaxe(env_fixture)`
        *   **Arrange:** Similar, set target to 'stone'.
            *   `player_utils.set_player_inventory_item(player, 'wood_pickaxe', 1)`
            *   `initial_stone = player.inventory['stone']`
        *   **Act/Assert:** Similar, check for 'stone' grant, 'path' left, 'collect_stone' achievement.
    *   **Example (Stone without Pickaxe):** `test_do_action_on_material_stone_without_pickaxe(env_fixture)`
        *   **Arrange:** Similar, but `player_utils.set_player_inventory_item(player, 'wood_pickaxe', 0)`
        *   **Act:** `action_utils.perform_action(env_fixture, "do")`
        *   **Assert:** Tile remains 'stone', inventory 'stone' unchanged, achievement 'collect_stone' not gained.

*   **Scenario: Drinking water resets thirst**
    *   **Test Name:** `test_do_action_on_water_resets_thirst(env_fixture)`
    *   **Arrange:**
        *   Setup player facing 'water' tile.
        *   `player_utils.set_player_internal_stat(player, '_thirst', 15)`
        *   `initial_drink = player.inventory['drink']`
    *   **Act:** `action_utils.perform_action(env_fixture, "do")`
    *   **Assert:**
        *   `assertion_utils.assert_player_stat(player, '_thirst', 0)`
        *   `assertion_utils.assert_inventory_item(player, 'drink', initial_drink + 1)`

*   **Scenario: Random chance applies for grass-sapling collection**
    *   Use `seeded_env_fixture`. Test for both outcomes by finding appropriate seeds.
    *   **Test Name:** `test_do_action_on_grass_grants_sapling_with_seed_X(seeded_env_fixture)`
        *   **Arrange (Seed for success):** `env = seeded_env_fixture` (param=seed_X). Setup player facing 'grass'.
            *   `player_utils.set_player_inventory_item(player, 'sapling', 0)`
        *   **Act:** `action_utils.perform_action(env, "do")`
        *   **Assert:** `assertion_utils.assert_inventory_item(player, 'sapling', 1)`
    *   **Test Name:** `test_do_action_on_grass_no_sapling_with_seed_Y(seeded_env_fixture)`
        *   **Arrange (Seed for failure):** `env = seeded_env_fixture` (param=seed_Y). Similar setup.
        *   **Act:** `action_utils.perform_action(env, "do")`
        *   **Assert:** `assertion_utils.assert_inventory_item(player, 'sapling', 0)`
    *   (Code: `Player._do_material`, `random.uniform() <= info.get('probability', 1)`)

*   **Scenario: Achievements granted only when collecting an item**
    *   BDD: "When the player gains an item type X". Code: `self.achievements[f'collect_{name}'] += 1` occurs if requirements met and probability check passes, before inventory update. This means achievement is granted even if inventory is full and no net gain occurs. Test current code behavior.
    *   This is covered by material interaction tests where achievement is asserted.
    *   To test specifically the "gains an item" vs "action successful":
        *   **Test Name:** `test_achievement_collect_X_if_inventory_full(env_fixture)`
        *   **Arrange:** Setup for collecting wood. `player_utils.set_player_inventory_item(player, 'wood', constants.items['wood']['max'])`. `player_utils.set_achievement(player, 'collect_wood', 0)`.
        *   **Act:** Perform 'do' action on a tree.
        *   **Assert:** `assertion_utils.assert_achievement_unlocked(player, 'collect_wood', 1)`. `assertion_utils.assert_inventory_item(player, 'wood', constants.items['wood']['max'])`.

*   **Scenario: Using "do" on anything not in collectables/materials has no effect**
    *   `pytest.mark.parametrize('material_name', ['sand', 'path', 'table', 'furnace', 'lava'])`
    *   **Test Name:** `test_do_action_on_non_interactive_material_{material_name}(env_fixture, material_name)`
    *   **Arrange:** Setup player facing `material_name`. Store `initial_inventory = player.inventory.copy()`, `initial_achievements = player.achievements.copy()`.
    *   **Act:** `action_utils.perform_action(env_fixture, "do")`
    *   **Assert:** `assert player.inventory == initial_inventory`, `assert player.achievements == initial_achievements`. `assertion_utils.assert_tile_material(world, target_pos, material_name)`.

*   **Scenario: Swords increase object damage**
    *   `pytest.mark.parametrize('sword_type, expected_damage', [(None, 1), ('wood_sword', 2), ('stone_sword', 3), ('iron_sword', 5)])`
    *   **Test Name:** `test_do_action_on_enemy_with_sword_{sword_type}(env_fixture, sword_type, expected_damage)`
    *   **Arrange:** Setup player facing a Zombie. `initial_zombie_health = zombie.health`.
        *   If `sword_type`: `player_utils.set_player_inventory_item(player, sword_type, 1)`
    *   **Act:** `action_utils.perform_action(env_fixture, "do")`
    *   **Assert:** `assertion_utils.assert_entity_health(zombie, initial_zombie_health - expected_damage)`

#### 3. Sleep
*Relevant Crafter Code:* `crafter/objects.py` (Player.update, _update_life_stats, _degen_or_regen_health, _wake_up_when_hurt).

**Test File:** `tests/test_sleep.py`

*   **Scenario: Initiating sleep with less than max energy**
    *   **Test Name:** `test_player_initiates_sleep_with_low_energy(env_fixture)`
    *   **Arrange:** `player_utils.set_player_inventory_item(player, 'energy', 5)` (max is 9). `player_utils.set_player_sleeping(player, False)`.
    *   **Act:** `action_utils.perform_action(env_fixture, "sleep")`
    *   **Assert:** `assert player.sleeping is True`

*   **Scenario: Sleeping restores energy and alters stat ticks**
    *   This covers multiple aspects. Break down or test over multiple steps.
    *   **Test Name:** `test_player_sleeping_stat_changes_per_tick(env_fixture)`
    *   **Arrange:** `player_utils.set_player_sleeping(player, True)`.
        *   `initial_hunger = 0; player_utils.set_player_internal_stat(player, '_hunger', initial_hunger)`
        *   `initial_thirst = 0; player_utils.set_player_internal_stat(player, '_thirst', initial_thirst)`
        *   `initial_fatigue = 0; player_utils.set_player_internal_stat(player, '_fatigue', initial_fatigue)`
        *   Set food/drink > 0 to avoid degen.
    *   **Act:** `game_utils.advance_steps(env_fixture, 1, "noop")` (Player already sleeping, action is 'sleep' internally if energy not max).
    *   **Assert:**
        *   `assertion_utils.assert_player_stat(player, '_hunger', initial_hunger + 0.5)`
        *   `assertion_utils.assert_player_stat(player, '_thirst', initial_thirst + 0.5)`
        *   `assertion_utils.assert_player_stat(player, '_fatigue', max(initial_fatigue - 1, -constants.items['energy']['max']))` (Note: BDD says min(fatigue-1,0), code is `min(self._fatigue - 1, 0)`. If fatigue is already negative, it will continue to decrease. If it's `0`, it becomes `-1`. It seems fatigue doesn't have a hard min other than effect triggering.)
    *   **Test Fatigue to Energy:** `test_player_sleeping_fatigue_converts_to_energy(env_fixture)`
        *   **Arrange:** `player_utils.set_player_sleeping(player, True)`. `player_utils.set_player_internal_stat(player, '_fatigue', -10)`. `initial_energy = 5; player_utils.set_player_inventory_item(player, 'energy', initial_energy)`.
        *   **Act:** `game_utils.advance_steps(env_fixture, 1, "noop")`.
        *   **Assert:** `assertion_utils.assert_player_stat(player, '_fatigue', 0)`. `assertion_utils.assert_inventory_item(player, 'energy', initial_energy + 1)`.
    *   **Test Hunger to Food Consumption:** (Similar for thirst)
        *   **Arrange:** `player_utils.set_player_sleeping(player, True)`. `player_utils.set_player_internal_stat(player, '_hunger', 25)`. `initial_food = 5; player_utils.set_player_inventory_item(player, 'food', initial_food)`.
        *   **Act:** `game_utils.advance_steps(env_fixture, 1, "noop")`.
        *   **Assert:** `assertion_utils.assert_player_stat(player, '_hunger', 0)`. `assertion_utils.assert_inventory_item(player, 'food', initial_food - 1)`.

*   **Scenario: Achieving wake_up by sleeping to max energy**
    *   **Test Name:** `test_player_wakes_up_on_max_energy_gains_achievement(env_fixture)`
    *   **Arrange:** `player_utils.set_player_sleeping(player, True)`.
        *   `player_utils.set_player_inventory_item(player, 'energy', constants.items['energy']['max'] - 1)`
        *   `player_utils.set_player_internal_stat(player, '_fatigue', -10)` (to ensure energy gain)
        *   `player_utils.reset_achievements(player)`
    *   **Act:** `game_utils.advance_steps(env_fixture, 1, "noop")`
    *   **Assert:** `assert player.sleeping is False`. `assertion_utils.assert_achievement_unlocked(player, 'wake_up')`. `assertion_utils.assert_inventory_item(player, 'energy', constants.items['energy']['max'])`.

*   **Scenario: Woken up when damaged**
    *   **Test Name:** `test_player_wakes_up_when_damaged(env_fixture)`
    *   **Arrange:** `player_utils.set_player_sleeping(player, True)`. `initial_health = 5; player_utils.set_player_inventory_item(player, 'health', initial_health)`.
    *   **Act:**
        *   Set player's `_last_health` attribute to `initial_health`.
        *   `player_utils.set_player_inventory_item(player, 'health', initial_health - 1)` (Simulate damage).
        *   `game_utils.advance_steps(env_fixture, 1, "noop")` (This calls `player.update()`, which calls `_wake_up_when_hurt()`).
    *   **Assert:** `assert player.sleeping is False`.

*   **Scenario: Fall asleep only if not at max energy**
    *   **Test Name:** `test_player_cannot_initiate_sleep_at_max_energy(env_fixture)`
    *   **Arrange:** `player_utils.set_player_inventory_item(player, 'energy', constants.items['energy']['max'])`. `player_utils.set_player_sleeping(player, False)`.
    *   **Act:** `action_utils.perform_action(env_fixture, "sleep")`
    *   **Assert:** `assert player.sleeping is False`.

*   **Scenario: Health regen/degen is increased/altered during sleep**
    *   **Test Regen:** `test_player_health_regen_rate_increases_during_sleep(env_fixture)`
        *   **Arrange:** `player_utils.set_player_sleeping(player, True)`. `player_utils.set_player_inventory_item(player, 'food', 1)`, `player_utils.set_player_inventory_item(player, 'drink', 1)`, `player_utils.set_player_inventory_item(player, 'energy', 1)`. `player_utils.set_player_internal_stat(player, '_recover', 0)`.
        *   **Act:** `game_utils.advance_steps(env_fixture, 1, "noop")`.
        *   **Assert:** `assertion_utils.assert_player_stat(player, '_recover', 2)`.
    *   **Test Degen:** `test_player_health_degen_rate_decreases_during_sleep(env_fixture)`
        *   **Arrange:** `player_utils.set_player_sleeping(player, True)`. `player_utils.set_player_inventory_item(player, 'food', 0)` (missing necessity). `player_utils.set_player_internal_stat(player, '_recover', 0)`.
        *   **Act:** `game_utils.advance_steps(env_fixture, 1, "noop")`.
        *   **Assert:** `assertion_utils.assert_player_stat(player, '_recover', -0.5)`.
    *   **Test Health Gain/Loss from Recover:**
        *   Gain: `player_utils.set_player_internal_stat(player, '_recover', 25)`. `initial_health = player.health`. Act. Assert `player.health == initial_health + 1`, `player._recover == 0`.
        *   Loss: `player_utils.set_player_internal_stat(player, '_recover', -15)`. `initial_health = player.health`. Act. Assert `player.health == initial_health - 1`, `player._recover == 0`.

#### 4. Placing Objects
*Relevant Crafter Code:* `crafter/objects.py` (Player._place), `crafter/data.yaml` (place rules).

**Test File:** `tests/test_place_object.py`

*   **Scenario Outline: Place action generic logic**
    *   Use `pytest.mark.parametrize` for each placeable item from `data.yaml['place']`.
    *   **Test Name Template:** `test_player_places_{object_name}_successfully(env_fixture)`
    *   **Example (Stone):** `test_player_places_stone_successfully(env_fixture)`
        *   **Arrange:**
            *   `player_utils.set_player_position(player, (5, 5))`
            *   `player_utils.set_player_facing(player, (1, 0))` (target (6,5))
            *   `world_utils.set_tile_material(world, (6, 5), 'grass')` (valid 'where' for stone)
            *   Ensure (6,5) is empty of objects.
            *   `player_utils.set_player_inventory_item(player, 'stone', 1)` (uses stone:1)
            *   `initial_stone_inv = player.inventory['stone']; player_utils.reset_achievements(player)`
        *   **Act:** `action_utils.perform_action(env_fixture, "place_stone")`
        *   **Assert:**
            *   `assertion_utils.assert_inventory_item(player, 'stone', initial_stone_inv - 1)`
            *   `assertion_utils.assert_tile_material(world, (6, 5), 'stone')` (type: material)
            *   `assertion_utils.assert_achievement_unlocked(player, 'place_stone')`
    *   **Example (Plant):** `test_player_places_plant_successfully(env_fixture)`
        *   **Arrange:** Similar. Target (6,5) must be 'grass'. `player_utils.set_player_inventory_item(player, 'sapling', 1)`.
        *   **Act:** `action_utils.perform_action(env_fixture, "place_plant")`
        *   **Assert:** Inventory 'sapling' reduced. `assertion_utils.assert_object_at_tile(world, (6, 5), objects.Plant)`. Achievement 'place_plant'.

*   **Scenario: Placing fails for insufficient resources or bad terrain or occupied**
    *   Parametrize for different failure conditions.
    *   **Test Name:** `test_player_place_stone_fails_insufficient_resources(env_fixture)`
        *   **Arrange:** Target (6,5) 'grass'. `player_utils.set_player_inventory_item(player, 'stone', 0)`. Store initial state.
        *   **Act:** `action_utils.perform_action(env_fixture, "place_stone")`
        *   **Assert:** Inventory, tile material at (6,5), achievements unchanged.
    *   **Test Name:** `test_player_place_table_fails_bad_terrain(env_fixture)`
        *   **Arrange:** Target (6,5) 'lava' (table cannot be placed on lava). `player_utils.set_player_inventory_item(player, 'wood', 2)`. Store initial state.
        *   **Act:** `action_utils.perform_action(env_fixture, "place_table")`
        *   **Assert:** Inventory, tile material at (6,5), achievements unchanged.
    *   **Test Name:** `test_player_place_stone_fails_tile_occupied(env_fixture)`
        *   **Arrange:** Target (6,5) 'grass'. `world_utils.add_object_to_world(world, objects.Cow, (6,5))`. `player_utils.set_player_inventory_item(player, 'stone', 1)`. Store initial state.
        *   **Act:** `action_utils.perform_action(env_fixture, "place_stone")`
        *   **Assert:** Inventory, object at (6,5), achievements unchanged.

#### 5. Crafting (Make)
*Relevant Crafter Code:* `crafter/objects.py` (Player._make), `crafter/data.yaml` (make rules).

**Test File:** `tests/test_craft_item.py`

*   **Scenario Outline: Crafting requirements and results**
    *   Use `pytest.mark.parametrize` for each craftable item from `data.yaml['make']`.
    *   **Test Name Template:** `test_player_crafts_{item_name}_successfully(env_fixture)`
    *   **Example (Wood Pickaxe):** `test_player_crafts_wood_pickaxe_successfully(env_fixture)`
        *   **Arrange:**
            *   `player_utils.set_player_position(player, (5, 5))`
            *   `world_utils.set_tile_material(world, (5, 6), 'table')` (nearby requirement)
            *   `player_utils.set_player_inventory_item(player, 'wood', 1)` (uses wood:1)
            *   `initial_wood_inv = player.inventory['wood']`
            *   `player_utils.set_player_inventory_item(player, 'wood_pickaxe', 0)`
            *   `player_utils.reset_achievements(player)`
        *   **Act:** `action_utils.perform_action(env_fixture, "make_wood_pickaxe")`
        *   **Assert:**
            *   `assertion_utils.assert_inventory_item(player, 'wood', initial_wood_inv - 1)`
            *   `assertion_utils.assert_inventory_item(player, 'wood_pickaxe', 1)` (gives 1)
            *   `assertion_utils.assert_achievement_unlocked(player, 'make_wood_pickaxe')`
    *   **Example (Iron Pickaxe):** Requires table AND furnace nearby.
        *   `world_utils.set_tile_material(world, (5, 6), 'table')`
        *   `world_utils.set_tile_material(world, (6, 5), 'furnace')`

*   **Scenario: Crafting fails if requirements not met (inventory or no utility nearby)**
    *   Parametrize for different failure conditions.
    *   **Test Name:** `test_player_craft_wood_pickaxe_fails_insufficient_resources(env_fixture)`
        *   **Arrange:** Table nearby. `player_utils.set_player_inventory_item(player, 'wood', 0)`. Store initial state.
        *   **Act:** `action_utils.perform_action(env_fixture, "make_wood_pickaxe")`
        *   **Assert:** Inventory, achievements unchanged.
    *   **Test Name:** `test_player_craft_wood_pickaxe_fails_no_table_nearby(env_fixture)`
        *   **Arrange:** No table nearby (e.g., all surrounding tiles are 'grass'). `player_utils.set_player_inventory_item(player, 'wood', 1)`. Store initial state.
        *   **Act:** `action_utils.perform_action(env_fixture, "make_wood_pickaxe")`
        *   **Assert:** Inventory, achievements unchanged.

### II. Player State

#### 1. Inventory
*Relevant Crafter Code:* `crafter/data.yaml` (items section), `crafter/objects.py` (Player.__init__, inventory updates, clamping in Player.update).

**Test File:** `tests/test_player_inventory.py`

*   **Scenario: Initial inventory values**
    *   **Test Name:** `test_player_inventory_initial_values(env_fixture)`
    *   **Arrange:** `env = env_fixture; player = env._player` (env.reset() is called by fixture).
    *   **Act:** (No action needed, state is after reset).
    *   **Assert:** For each item in `constants.items`:
        *   `assertion_utils.assert_inventory_item(player, item_name, constants.items[item_name]['initial'])`

*   **Scenario: Maximum and minimum inventory enforcement (clamping)**
    *   This is tested implicitly by `player_utils.set_player_inventory_item` if it uses the game's clamping. The BDD refers to clamping *during collection or crafting*.
    *   The primary clamping happens in `Player.update()`: `for name, amount in self.inventory.items(): ... self.inventory[name] = max(0, min(amount, maximum))`
    *   **Test Name:** `test_player_inventory_clamped_after_update(env_fixture)`
    *   **Arrange:**
        *   `player_utils.set_player_inventory_item(player, 'wood', constants.items['wood']['max'] + 5)` (set to value beyond max directly)
        *   `player_utils.set_player_inventory_item(player, 'stone', -5)` (set to value below min directly)
    *   **Act:** `game_utils.advance_steps(env_fixture, 1, "noop")` (to trigger `Player.update()`)
    *   **Assert:**
        *   `assertion_utils.assert_inventory_item(player, 'wood', constants.items['wood']['max'])`
        *   `assertion_utils.assert_inventory_item(player, 'stone', 0)`

*   **Scenario: Resource collection and update**
    *   Covered by 'Do Action' tests for material collection, and 'Crafting'/'Placing' tests for consumption.

*   **Scenario: Health in inventory is bounded**
    *   Health is an inventory item. The generic clamping test above covers this.
    *   If health is set directly: `player.health = value` setter already clamps `max(0, value)`. The overall max from `constants.items` is applied in `Player.update`.
    *   **Test Name:** `test_player_health_bounded(env_fixture)`
        *   **Arrange:** `player.inventory['health'] = constants.items['health']['max'] + 5` (direct modification for test)
        *   **Act:** `game_utils.advance_steps(env_fixture, 1, "noop")`
        *   **Assert:** `assertion_utils.assert_inventory_item(player, 'health', constants.items['health']['max'])`
        *   **Arrange:** `player.inventory['health'] = -5`
        *   **Act:** `game_utils.advance_steps(env_fixture, 1, "noop")`
        *   **Assert:** `assertion_utils.assert_inventory_item(player, 'health', 0)`

#### 2. Survival Stats (Health, Food, Drink, Energy, Fatigue, etc.)
*Relevant Crafter Code:* `crafter/objects.py` (Player._update_life_stats, _degen_or_regen_health).

**Test File:** `tests/test_player_survival_stats.py`

*   **Scenario: Hunger increases each step, faster when awake**
    *   **Test Awake:** `test_player_hunger_increases_when_awake(env_fixture)`
        *   **Arrange:** `player_utils.set_player_sleeping(player, False)`. `initial_hunger = 0; player_utils.set_player_internal_stat(player, '_hunger', initial_hunger)`.
        *   **Act:** `game_utils.advance_steps(env_fixture, 1, "noop")`.
        *   **Assert:** `assertion_utils.assert_player_stat(player, '_hunger', initial_hunger + 1)`.
    *   **Test Sleeping:** `test_player_hunger_increases_slower_when_sleeping(env_fixture)`
        *   **Arrange:** `player_utils.set_player_sleeping(player, True)`. `initial_hunger = 0; player_utils.set_player_internal_stat(player, '_hunger', initial_hunger)`.
        *   **Act:** `game_utils.advance_steps(env_fixture, 1, "noop")`.
        *   **Assert:** `assertion_utils.assert_player_stat(player, '_hunger', initial_hunger + 0.5)`.

*   **Scenario: Hunger causes food to be consumed**
    *   **Test Name:** `test_player_hunger_consumes_food(env_fixture)`
    *   **Arrange:** `player_utils.set_player_internal_stat(player, '_hunger', 25)`. `initial_food = 5; player_utils.set_player_inventory_item(player, 'food', initial_food)`.
    *   **Act:** `game_utils.advance_steps(env_fixture, 1, "noop")`.
    *   **Assert:** `assertion_utils.assert_player_stat(player, '_hunger', 0)`. `assertion_utils.assert_inventory_item(player, 'food', initial_food - 1)`.

*   **Scenarios for Thirst:** Similar to Hunger.
    *   `test_player_thirst_increases_when_awake(env_fixture)` (+1)
    *   `test_player_thirst_increases_slower_when_sleeping(env_fixture)` (+0.5)
    *   `test_player_thirst_consumes_drink(env_fixture)` (when _thirst > 20, drink -=1, _thirst = 0)

*   **Scenario: Fatigue changes on each update**
    *   **Test Awake:** `test_player_fatigue_increases_when_awake(env_fixture)`
        *   **Arrange:** `player_utils.set_player_sleeping(player, False)`. `initial_fatigue = 0; player_utils.set_player_internal_stat(player, '_fatigue', initial_fatigue)`.
        *   **Act:** `game_utils.advance_steps(env_fixture, 1, "noop")`.
        *   **Assert:** `assertion_utils.assert_player_stat(player, '_fatigue', initial_fatigue + 1)`.
    *   **Test Sleeping:** `test_player_fatigue_decreases_when_sleeping(env_fixture)`
        *   **Arrange:** `player_utils.set_player_sleeping(player, True)`. `initial_fatigue = 0; player_utils.set_player_internal_stat(player, '_fatigue', initial_fatigue)`.
        *   **Act:** `game_utils.advance_steps(env_fixture, 1, "noop")`.
        *   **Assert:** `assertion_utils.assert_player_stat(player, '_fatigue', initial_fatigue - 1)`. (If initial_fatigue is 0, then -1).

*   **Scenario: Fatigue gain/loss causes energy changes at edges**
    *   **Test Energy Gain:** `test_player_low_fatigue_increases_energy(env_fixture)`
        *   **Arrange:** `player_utils.set_player_internal_stat(player, '_fatigue', -10)`. `initial_energy = 5; player_utils.set_player_inventory_item(player, 'energy', initial_energy)`.
        *   **Act:** `game_utils.advance_steps(env_fixture, 1, "noop")`.
        *   **Assert:** `assertion_utils.assert_player_stat(player, '_fatigue', 0)`. `assertion_utils.assert_inventory_item(player, 'energy', initial_energy + 1)`.
    *   **Test Energy Loss:** `test_player_high_fatigue_decreases_energy(env_fixture)`
        *   **Arrange:** `player_utils.set_player_internal_stat(player, '_fatigue', 30)`. `initial_energy = 5; player_utils.set_player_inventory_item(player, 'energy', initial_energy)`.
        *   **Act:** `game_utils.advance_steps(env_fixture, 1, "noop")`.
        *   **Assert:** `assertion_utils.assert_player_stat(player, '_fatigue', 0)`. `assertion_utils.assert_inventory_item(player, 'energy', initial_energy - 1)`.

*   **Scenario: Health regeneration if food, drink, and energy > 0 (or sleeping is True for energy)**
    *   **Test Awake Regen:** `test_player_health_regenerates_when_awake_with_necessities(env_fixture)`
        *   **Arrange:** `player_utils.set_player_sleeping(player, False)`. `player_utils.set_player_inventory_item(player, 'food', 1)`, `player_utils.set_player_inventory_item(player, 'drink', 1)`, `player_utils.set_player_inventory_item(player, 'energy', 1)`. `initial_recover = 0; player_utils.set_player_internal_stat(player, '_recover', initial_recover)`.
        *   **Act:** `game_utils.advance_steps(env_fixture, 1, "noop")`.
        *   **Assert:** `assertion_utils.assert_player_stat(player, '_recover', initial_recover + 1)`.
    *   **Test Sleeping Regen:** Covered in Sleep section (_recover += 2).
    *   **Test Health Gain from Recover:** `test_player_high_recover_increases_health(env_fixture)`
        *   **Arrange:** Necessities met. `player_utils.set_player_internal_stat(player, '_recover', 25)`. `initial_health = 5; player_utils.set_player_inventory_item(player, 'health', initial_health)`.
        *   **Act:** `game_utils.advance_steps(env_fixture, 1, "noop")`.
        *   **Assert:** `assertion_utils.assert_player_stat(player, '_recover', 0)`. `assertion_utils.assert_inventory_item(player, 'health', initial_health + 1)`.

*   **Scenario: Health degeneration if missing any necessity**
    *   **Test Awake Degen (e.g. no food):** `test_player_health_degenerates_when_awake_missing_food(env_fixture)`
        *   **Arrange:** `player_utils.set_player_sleeping(player, False)`. `player_utils.set_player_inventory_item(player, 'food', 0)`. Other necessities met. `initial_recover = 0; player_utils.set_player_internal_stat(player, '_recover', initial_recover)`.
        *   **Act:** `game_utils.advance_steps(env_fixture, 1, "noop")`.
        *   **Assert:** `assertion_utils.assert_player_stat(player, '_recover', initial_recover - 1)`.
    *   **Test Sleeping Degen:** Covered in Sleep section (_recover -= 0.5).
    *   **Test Health Loss from Recover:** `test_player_low_recover_decreases_health(env_fixture)`
        *   **Arrange:** Missing necessity. `player_utils.set_player_internal_stat(player, '_recover', -15)`. `initial_health = 5; player_utils.set_player_inventory_item(player, 'health', initial_health)`.
        *   **Act:** `game_utils.advance_steps(env_fixture, 1, "noop")`.
        *   **Assert:** `assertion_utils.assert_player_stat(player, '_recover', 0)`. `assertion_utils.assert_inventory_item(player, 'health', initial_health - 1)`.

*   **Scenario: Sleep interrupted when health is lost**
    *   Covered in Sleep section (`test_player_wakes_up_when_damaged`).

*   **Scenario: Death on health <= 0**
    *   **Test Name:** `test_player_dies_at_zero_health(env_fixture)`
    *   **Arrange:** `player_utils.set_player_inventory_item(player, 'health', 1)`.
    *   **Act:** Simulate lethal damage, e.g., make player step on lava or take damage from mob. Or directly:
        *   `player_utils.set_player_inventory_item(player, 'health', 0)`.
        *   `_, _, done, _ = game_utils.advance_steps(env_fixture, 1, "noop")`. (Check `done` flag).
    *   **Assert:** `assert done is True`. `assertion_utils.assert_player_stat(player, 'health', 0)`.
    *   (Note: `dead` flag in `env.step()` indicates this, `done` is true.)

#### 3. Facing & Directional Logic
*Relevant Crafter Code:* `crafter/objects.py` (Player._move, Player.update uses self.facing).

**Test File:** `tests/test_player_facing.py`

*   **Scenario: Facing is set upon movement**
    *   Covered by Movement tests (e.g., `test_player_moves_left_to_walkable_empty_tile`).

*   **Scenario: Facing persists between actions if player does not move**
    *   **Test Name:** `test_player_facing_persists_on_non_movement_action(env_fixture)`
    *   **Arrange:** `initial_facing = (-1, 0); player_utils.set_player_facing(player, initial_facing)`.
    *   **Act:** `action_utils.perform_action(env_fixture, "noop")` (or "sleep", "make_wood_pickaxe" if conditions allow but don't cause movement).
    *   **Assert:** `assertion_utils.assert_player_facing(player, initial_facing)`.

*   **Scenario: Facing determines which object/tile is acted upon**
    *   This is implicitly tested by all 'Do', 'Place' actions. For example, in `test_do_action_on_material_tree`, the tree is placed at `pos + facing`, and the action targets that specific tile.

#### 4. Achievement System
*Relevant Crafter Code:* `crafter/data.yaml` (achievements list), various `Player` methods.

**Test File:** `tests/test_achievements.py`

*   **Scenario: Achievement is only granted when specific event occurs**
    *   This is implicitly tested by all action tests that grant achievements (Movement->Lava, Do->Collect/Eat/Defeat, Sleep->WakeUp, Place->PlaceItem, Craft->MakeItem). Ensure `player_utils.reset_achievements(player)` is called in Arrange, and `assertion_utils.assert_achievement_unlocked(player, achievement_name)` in Assert.

*   **Scenario: Achievements are tracked per-episode**
    *   **Test Name:** `test_player_achievements_reset_on_new_episode(env_fixture)`
    *   **Arrange:**
        *   Gain an achievement: `player_utils.set_achievement(player, 'collect_wood', 1)`.
    *   **Act:** `env_fixture.reset()`
    *   **Assert:** `assertion_utils.assert_achievement_unlocked(player, 'collect_wood', 0)` (actually, should be `player.achievements['collect_wood'] == 0`).

*   **Scenario: Each of the 22 achievements is triggered by its unique event**
    *   Create a specific test for each of the 22 achievements.
    *   **Test Name Template:** `test_achievement_unlock_{achievement_name}(env_fixture)`
    *   Example for `collect_coal`: (Similar to `test_do_action_on_material_coal`)
        *   **Arrange:** Setup to successfully collect coal. `player_utils.reset_achievements(player)`.
        *   **Act:** Perform action to collect coal.
        *   **Assert:** `assertion_utils.assert_achievement_unlocked(player, 'collect_coal')`.
    *   Example for `defeat_skeleton`: (Similar to `test_do_action_on_object_skeleton` leading to defeat)
        *   **Arrange:** Setup to defeat a skeleton. `player_utils.reset_achievements(player)`.
        *   **Act:** Defeat skeleton.
        *   **Assert:** `assertion_utils.assert_achievement_unlocked(player, 'defeat_skeleton')`.
    *   (Repeat for all 22 achievements, leveraging arrangements from previous action tests.)

### III. World Generation
*Relevant Crafter Code:* `crafter/worldgen.py` (generate_world, _set_material, _set_object).
*Note:* World generation tests are highly dependent on specific noise values and probabilities. They require using `seeded_env_fixture` and potentially analyzing statistical distributions or specific seed outcomes. These tests can be complex.

**Test File:** `tests/test_world_generation.py`

*   **Scenario: Center region (close to player) is always grass**
    *   **Test Name:** `test_worldgen_center_region_is_grass(seeded_env_fixture)`
    *   **Arrange:** `env = seeded_env_fixture` (any seed). `player = env._player; world = env._world`. Player starts at `area // 2`.
    *   **Act:** (World is generated by `env.reset()` in fixture).
    *   **Assert:** For a few coordinates `(x,y)` near `player.pos` (e.g., player.pos, player.pos + (1,0)):
        *   `assertion_utils.assert_tile_material(world, (x,y), 'grass')` (Based on `start > 0.5` condition in `_set_material`).

*   **Scenarios for Stone/Sand/Water/Grassland/Tree placement:**
    *   These are difficult to test precisely due to complex simplex noise interactions.
    *   Possible approaches:
        1.  **Statistical Sampling:** Generate many worlds with a fixed seed (if noise seed is independent of episode seed, or use same episode seed) and check distribution of materials in expected regions.
        2.  **Specific Seed Spot Checks:** Find specific seeds and coordinates where a known material should appear due to the logic. This is brittle.
        3.  **Mocking Simplex Noise:** (Advanced, if infra allows) Replace `opensimplex.OpenSimplex` with a mock that returns controlled values to force specific paths in `_set_material`.
    *   For a PRD, we can specify a high-level test assuming a way to get predictable noise or by checking for the *presence* of materials rather than exact locations.
    *   **Test Name Template:** `test_worldgen_material_X_can_be_generated(seeded_env_fixture)`
        *   **Arrange:** `env = seeded_env_fixture` (specific seed known to produce material X).
        *   **Act:** `env.reset()`.
        *   **Assert:** Search a relevant part of the map for material X. `assert world.count(material_X_name) > 0`.

*   **Scenario: Cows spawn rarely on grass, not too close to player**
    *   Use `seeded_env_fixture`. Find a seed that spawns a cow.
    *   **Test Name:** `test_worldgen_cow_spawns_on_grass_far_from_player(seeded_env_fixture)`
    *   **Arrange:** `env = seeded_env_fixture` (seed known to spawn cow).
    *   **Act:** `env.reset()`.
    *   **Assert:**
        *   Find the cow object: `cow = next((obj for obj in world.objects if isinstance(obj, objects.Cow)), None)`.
        *   `assert cow is not None`.
        *   `assertion_utils.assert_tile_material(world, cow.pos, 'grass')`.
        *   `assert player.distance(cow.pos) > 3`.
    *   (Code: `_set_object`, `uniform() > 0.985`). This implies needing to test statistically or find a good seed.

*   **Scenarios for Zombie/Skeleton spawn:** Similar approach to Cow, checking their specific conditions (distance, material, `tunnels` flag for skeletons).

### IV. Entities & AI
*Relevant Crafter Code:* `crafter/objects.py` (specific classes like Cow, Zombie, Skeleton, Arrow, Plant, Fence).

**Test File:** `tests/test_entity_ai.py` (Can be split, e.g., `test_cow_ai.py`, `test_zombie_ai.py`)

#### 1. Cow
*   **Scenario: Cow moves randomly**
    *   Use `seeded_env_fixture`.
    *   **Test Name:** `test_cow_can_move_randomly(seeded_env_fixture)`
    *   **Arrange:** `env = seeded_env_fixture`. `cow = world_utils.add_object_to_world(world, objects.Cow, (5,5))`. `initial_pos = tuple(cow.pos)`.
        *   Make surrounding tiles walkable and empty.
    *   **Act:** `game_utils.advance_steps(env, 1, "noop")` (triggers `cow.update()`).
    *   **Assert:** `assert tuple(cow.pos) != initial_pos` (for a seed where it does move).
        *   To check randomness, use multiple seeds or check that it *can* move to different adjacent cells with different seeds. (Code: `random.uniform() < 0.5` then `random_dir`).

*   **Scenario: Cow is removed from world if health <= 0**
    *   **Test Name:** `test_cow_removed_at_zero_health(env_fixture)`
    *   **Arrange:** `cow = world_utils.add_object_to_world(world, objects.Cow, (5,5))`. `cow.health = 1`.
    *   **Act:** `cow.health = 0`. `game_utils.advance_steps(env, 1, "noop")` (triggers `cow.update()`).
    *   **Assert:** `assert cow.removed is True`. `assertion_utils.assert_object_at_tile(world, (5,5), None)`.

#### 2. Zombie
*   **Scenario: Zombie is removed at zero health** (Similar to Cow).
*   **Scenario: Zombie pursues player if nearby**
    *   Use `seeded_env_fixture`.
    *   **Test Name:** `test_zombie_pursues_player_when_nearby(seeded_env_fixture)`
    *   **Arrange:** `env = seeded_env_fixture` (seed for `random.uniform() < 0.9`). Player at (10,5), Zombie at (5,5). `zombie = world_utils.add_object_to_world(world, objects.Zombie, (5,5), player)`.
        *   Make path between zombie and player clear.
    *   **Act:** `game_utils.advance_steps(env, 1, "noop")`.
    *   **Assert:** `assertion_utils.assert_player_position(zombie, (6,5))` (moved towards player).
*   **Scenario: Zombie moves randomly if not pursuing** (e.g., player far away, or random check fails).
*   **Scenario: Zombie attacks player in melee if adjacent**
    *   **Test Name:** `test_zombie_attacks_adjacent_player(env_fixture)`
    *   **Arrange:** Player at (6,5), Zombie at (5,5). `zombie = world_utils.add_object_to_world(world, objects.Zombie, (5,5), player)`. `zombie.cooldown = 0`. `initial_player_health = player.health`.
    *   **Act:** `game_utils.advance_steps(env, 1, "noop")`.
    *   **Assert:** `assertion_utils.assert_player_stat(player, 'health', initial_player_health - 2)` (damage for awake player). `assert zombie.cooldown == 5`.
    *   Test sleeping player damage (7).
*   **Scenario: Zombie cannot attack if on cooldown**
    *   **Arrange:** Similar, but `zombie.cooldown = 3`.
    *   **Assert:** Player health unchanged. `zombie.cooldown == 2`.

#### 3. Skeleton (Similar structure for flee, shoot, move towards, random move)
*   **Scenario: Skeleton shoots an arrow**
    *   Use `seeded_env_fixture`.
    *   **Test Name:** `test_skeleton_shoots_arrow_at_player(seeded_env_fixture)`
    *   **Arrange:** `env = seeded_env_fixture`. Player at (10,5), Skeleton at (5,5). `skeleton = world_utils.add_object_to_world(world, objects.Skeleton, (5,5), player)`. `skeleton.reload = 0`. Tile (6,5) (where arrow spawns) is walkable.
    *   **Act:** `game_utils.advance_steps(env, 1, "noop")`. (Needs seed where `random.uniform() < 0.5`).
    *   **Assert:** `assertion_utils.assert_object_at_tile(world, (6,5), objects.Arrow)`. `assert skeleton.reload == 4`. Arrow facing towards player.

#### 4. Arrow
*   **Scenario: Arrow moves each tick**
    *   **Test Name:** `test_arrow_moves_along_facing(env_fixture)`
    *   **Arrange:** `arrow = world_utils.add_object_to_world(world, objects.Arrow, (5,5), facing=(1,0))`. Tile (6,5) is walkable and empty.
    *   **Act:** `game_utils.advance_steps(env, 1, "noop")`.
    *   **Assert:** `assertion_utils.assert_object_at_tile(world, (6,5), objects.Arrow)`. `assertion_utils.assert_player_position(arrow, (6,5))`.
*   **Scenario: Arrow hits object and deals damage**
    *   **Arrange:** Arrow at (5,5) facing (1,0). `target_obj = world_utils.add_object_to_world(world, objects.Cow, (6,5))`. `initial_obj_health = target_obj.health`.
    *   **Act/Assert:** Arrow removed. `target_obj.health == initial_obj_health - 2`.
*   **Scenario: Arrow hits non-walkable tile**
    *   **Arrange:** Arrow at (5,5) facing (1,0). `world_utils.set_tile_material(world, (6,5), 'stone')` (not in Arrow.walkable).
    *   **Act/Assert:** Arrow removed. If tile was 'table'/'furnace', it becomes 'path'.

#### 5. Plant/Fence
*   **Plant Growth/Ripe:** `test_plant_grows_and_becomes_ripe(env_fixture)`
    *   **Arrange:** `plant = world_utils.add_object_to_world(world, objects.Plant, (5,5))`. `plant.grown = 0`.
    *   **Act:** `game_utils.advance_steps(env, 301, "noop")`.
    *   **Assert:** `assert plant.ripe is True`. `assert plant.grown == 301`.
*   **Plant takes damage from adjacent mobs:**
    *   **Arrange:** Plant at (5,5). `world_utils.add_object_to_world(world, objects.Zombie, (5,6), player)`. `initial_plant_health = plant.health`.
    *   **Act:** `game_utils.advance_steps(env, 1, "noop")`.
    *   **Assert:** `plant.health == initial_plant_health - 1`.
*   **Fence is inert:** `test_fence_is_inert(env_fixture)`
    *   **Arrange:** `fence = world_utils.add_object_to_world(world, objects.Fence, (5,5))`. Store initial state.
    *   **Act:** `game_utils.advance_steps(env, 1, "noop")`.
    *   **Assert:** Fence state (health, pos) unchanged. No side effects.


### V. Game System/Engine

#### 1. World Map/Chunking
*Relevant Crafter Code:* `crafter/engine.py` (World class).

**Test File:** `tests/test_world_engine.py`

*   **Scenarios for add, remove, move objects:**
    *   These are implicitly tested by `world_utils` and object interaction tests.
    *   Direct tests for `world.add/remove/move` can be made to ensure `_obj_map` and `_chunks` are updated correctly.
    *   **Test Name:** `test_world_add_object_updates_maps(env_fixture)`
        *   **Arrange:** `obj_pos = (5,5)`. `cow = objects.Cow(world, obj_pos)`.
        *   **Act:** `world.add(cow)`.
        *   **Assert:** `assert world._obj_map[obj_pos] > 0`. `assert cow in world._chunks[world.chunk_key(obj_pos)]`.
*   **Material set/get, is_free, chunk_key:** These are fundamental and used everywhere. `world_utils.set_tile_material` and `assertion_utils.assert_tile_material` test set/get. `is_free` is part of movement logic.

#### 2. Views
*Relevant Crafter Code:* `crafter/engine.py` (LocalView, ItemView, SemanticView).
*Note:* View tests involve image/matrix comparison.

**Test File:** `tests/test_views.py`

*   **Scenario: LocalView creates centered grid**
    *   **Test Name:** `test_local_view_renders_correctly(env_fixture)`
    *   **Arrange:** Setup a known small world configuration (e.g., player at (5,5) on 'grass', 'stone' at (6,5)).
        *   `local_view_instance = env_fixture._local_view`. `unit = env_fixture._size // env_fixture._view`.
    *   **Act:** `rendered_view = local_view_instance(player, unit)`.
    *   **Assert:** Compare `rendered_view` with an expected NumPy array (potentially a saved snapshot or programmatically constructed expected image). Check dimensions. Check specific pixel colors corresponding to known materials/objects.
*   **Scenario: ItemView draws inventory items** (Similar approach, check for item icons and amounts).
*   **Scenario: SemanticView encodes material/object IDs**
    *   **Arrange:** Known world config. `sem_view_instance = env_fixture._sem_view`.
    *   **Act:** `semantic_matrix = sem_view_instance()`.
    *   **Assert:** Check specific cells in `semantic_matrix` for correct material/object IDs based on `world._mat_ids` and `sem_view_instance._obj_ids`.

#### 3. Time/Daylight
*Relevant Crafter Code:* `crafter/env.py` (_update_time), `crafter/engine.py` (LocalView._light).

**Test File:** `tests/test_time_daylight.py`

*   **Scenario: Daylight updated each step periodically**
    *   **Test Name:** `test_daylight_updates_periodically_over_steps(env_fixture)`
    *   **Arrange:** `initial_step = env_fixture._step`.
    *   **Act & Assert (loop for several steps):**
        *   `game_utils.advance_steps(env_fixture, 1, "noop")`.
        *   `current_step = env_fixture._step`.
        *   `expected_daylight = 1 - abs(np.cos(np.pi * ((current_step / 300) % 1 + 0.3))) ** 3`.
        *   `assert world.daylight == pytest.approx(expected_daylight)`.

*   **Scenario: Rendering affected by daylight**
    *   This is part of LocalView testing. Set `world.daylight` to a low value (e.g., 0.1) and check if the rendered LocalView is darker/tinted as per `LocalView._light()` logic.

#### 4. Mob/Entity Balancing
*Relevant Crafter Code:* `crafter/env.py` (_balance_chunk, _balance_object).
*Note:* Highly probabilistic. Use `seeded_env_fixture`.

**Test File:** `tests/test_mob_balancing.py`

*   **Scenario: _balance_chunk called every 10 steps**
    *   This requires introspection or mocking. A simpler test is to check effects of balancing.
*   **Scenario Outline: Spawning and despawning logic for each entity type**
    *   These are complex. Focus on one entity, e.g., Zombie.
    *   **Test Spawn:** `test_zombie_spawns_under_correct_conditions(seeded_env_fixture)`
        *   **Arrange:** `env = seeded_env_fixture` (seed that results in spawn).
            *   Set `env._step` so `env._step % 10 == 0` (or advance to it).
            *   Set `world.daylight` (e.g., low light for more zombies).
            *   Ensure a chunk has 'grass', sufficient space, and few/no zombies. Player distant from potential spawn points.
            *   `initial_zombie_count = len([obj for obj in world.objects if isinstance(obj, objects.Zombie)])`.
        *   **Act:** `game_utils.advance_steps(env, 1, "noop")` (to trigger balancing if step is right). If balancing is not triggered automatically by a single step after setup, call `env._balance_chunk(target_chunk, world.chunks[target_chunk])` directly for testing the function.
        *   **Assert:** `len([obj for obj in world.objects if isinstance(obj, objects.Zombie)]) > initial_zombie_count`. New zombie is on 'grass', empty tile, distance conditions met.
    *   **Test Despawn:** Similar, arrange for too many zombies, player far from one, check removal.

#### 5. Step Processing & Tick Order
*Relevant Crafter Code:* `crafter/env.py` (Env.step).

**Test File:** `tests/test_step_processing.py`

*   **Scenario: Player and nearby objects updated on step**
    *   This is fundamental. Test by checking if an object's state changes after a step.
    *   **Test Name:** `test_object_update_called_on_step(env_fixture)`
        *   **Arrange:** `cow = world_utils.add_object_to_world(world, objects.Cow, (5,5))`. `cow.health = 1`. (Cow's update will remove it if health is 0).
        *   **Act:** `cow.health = 0`. `action_utils.perform_action(env_fixture, "noop")`.
        *   **Assert:** `assert cow.removed is True`.

*   **Scenario: Episode ends if health<=0 or step>=length**
    *   **Test Death:** Covered in Player Survival Stats. `_, _, done, _ = env.step(...)`. `assert done is True`.
    *   **Test Length:** `test_episode_ends_at_max_length(env_fixture)`
        *   **Arrange:** `env_fixture._length = 50` (set a short length).
            *   `player_utils.set_player_inventory_item(player, 'health', 9)`.
        *   **Act:** `done = game_utils.advance_steps(env_fixture, 50, "noop")`.
        *   **Assert:** `assert done is True`. `assert env_fixture._step == 50`.

*   **Scenario: Env.step returns observation, reward, done, info**
    *   **Test Name:** `test_env_step_return_types_and_structure(env_fixture)`
    *   **Act:** `obs, reward, done, info = action_utils.perform_action(env_fixture, "noop")`.
    *   **Assert:**
        *   `assert isinstance(obs, np.ndarray) and obs.shape == tuple(env_fixture._size) + (3,)`.
        *   `assert isinstance(reward, float)`.
        *   `assert isinstance(done, bool)`.
        *   `assert isinstance(info, dict)`. Check for keys: 'inventory', 'achievements', 'discount', 'semantic', 'player_pos', 'reward'.

#### 6. Rendering & Observation Construction
*Relevant Crafter Code:* `crafter/env.py` (Env.render, _obs), `crafter/engine.py` (View classes).

**Test File:** `tests/test_rendering.py`

*   **Scenario: Observation is a 3-channel image of specified size**
    *   Covered by `test_env_step_return_types_and_structure`.
    *   Also direct test: `test_env_render_output(env_fixture)`
        *   `rendered_img = env_fixture.render()`. Assert shape and dtype.

*   **Scenario: LocalView and ItemView outputs concatenated**
    *   This is an implementation detail of `Env.render()`. The overall rendered image correctness is what matters. If specific view concatenation needs testing, it's more of a unit test for `Env.render()`.

This PRD provides a comprehensive plan for testing Crafter's functionalities. Each test sketch refers to the BDD specifications, relevant Crafter code, and how to use the provided test infrastructure. Remember to use `seeded_env_fixture` for any test involving probabilistic outcomes to ensure reproducibility.