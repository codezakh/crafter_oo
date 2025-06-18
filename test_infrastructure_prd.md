## Crafter Test Infrastructure: Product Requirements Document

**Version:** 1.0
**Date:** Fri Jun 13 2025

**1. Introduction**

This document outlines the requirements for a test infrastructure designed to support Behavior-Driven Development (BDD) style testing for the Crafter reinforcement learning environment. The primary goal is to enable the creation of robust, readable, and maintainable Pytest tests that can verify game mechanics, player actions, world interactions, and entity behaviors as specified in the BDDs and reflected in the Crafter codebase. The infrastructure should provide utilities to easily set up specific game states, execute actions, and assert outcomes.

**2. Goals**

*   Enable comprehensive testing of all Crafter game mechanics.
*   Facilitate deterministic testing of probabilistic game elements where necessary.
*   Provide a clear and intuitive API for test authors.
*   Ensure tests are easy to write, read, and maintain.
*   Integrate seamlessly with Pytest.

**3. Core Components & Functionality**

The test infrastructure will consist of several key components, primarily delivered as Pytest fixtures and helper utility functions.

**3.1. Environment Management**

*   **Requirement ID:** INFRA-ENV-001
*   **Description:** Provide a standardized way to instantiate and reset the Crafter environment for each test, ensuring test isolation.
*   **Functionality:**
    1.  **Standard Environment Fixture:** A fixture that yields a newly initialized `crafter.Env` instance, reset for each test.
    2.  **Seeded Environment Fixture:** A fixture that yields a `crafter.Env` instance initialized with a specific seed, reset for each test, to ensure deterministic world generation and other global random events.
*   **Implementation Sketch:**
    *   **File:** `tests/conftest.py`
    *   **Fixture 1 (`env_fixture`):**
        ```python
        import pytest
        import crafter

        @pytest.fixture
        def env_fixture():
            env = crafter.Env() # Default parameters
            env.reset()
            return env
        ```
    *   **Fixture 2 (`seeded_env_fixture`):**
        ```python
        @pytest.fixture
        def seeded_env_fixture(request): # Allow parameterization of seed
            seed = getattr(request, "param", None) # Get seed from pytest.mark.parametrize
            env = crafter.Env(seed=seed)
            env.reset() # This reset also uses the Env's seed for worldgen
            return env
        ```
    *   **Access:** Tests will use these fixtures to get an `env` object. Internal components like `env._world` and `env._player` will be directly accessible for state manipulation and assertion.
    *   **Relevant Code:** `crafter.Env.__init__`, `crafter.Env.reset`, `crafter.worldgen.generate_world` (uses `world.random` seeded from `env._seed`).

**3.2. Player State Manipulation**

*   **Requirement ID:** INFRA-PLAYER-001
*   **Description:** Provide utilities to directly set various aspects of the player's state for precise test scenario setup.
*   **Functionality:**
    1.  **Set Player Position:** Teleport the player to specific (x, y) coordinates.
    2.  **Set Player Facing:** Set the player's `facing` direction.
    3.  **Set Player Inventory:** Modify counts of specific items in `player.inventory`. This includes health, food, drink, energy, and crafting materials. Should respect item maximums defined in `constants.items`.
    4.  **Set Player Internal Stats:** Modify internal counters like `_hunger`, `_thirst`, `_fatigue`, `_recover`.
    5.  **Set Player Sleeping Status:** Set `player.sleeping` to `True` or `False`.
    6.  **Reset/Modify Achievements:** Clear all achievements or set specific achievement counts.
*   **Implementation Sketch:**
    *   **File:** `tests/helpers/player_utils.py` (or similar utility module imported into `conftest.py` or tests)
    *   **Example Utility Function (`set_player_position`):**
        ```python
        import numpy as np

        def set_player_position(player_obj, pos_tuple):
            # player_obj is env._player
            player_obj.pos = np.array(pos_tuple)
        ```
    *   **Example Utility Function (`set_player_inventory_item`):**
        ```python
        from crafter import constants

        def set_player_inventory_item(player_obj, item_name, quantity):
            if item_name not in player_obj.inventory:
                raise ValueError(f"Unknown item: {item_name}")
            max_val = constants.items[item_name].get('max', float('inf'))
            player_obj.inventory[item_name] = max(0, min(quantity, max_val))
        ```
    *   Other utilities would similarly access attributes of the `player_obj` (passed from `env._player`).
    *   **Relevant Code:** `crafter.objects.Player` attributes (`pos`, `facing`, `inventory`, `achievements`, `sleeping`, `_hunger`, `_thirst`, `_fatigue`, `_recover`), `crafter.constants.items`.

**3.3. World State Manipulation**

*   **Requirement ID:** INFRA-WORLD-001
*   **Description:** Provide utilities to modify the game world's map, including terrain materials and objects.
*   **Functionality:**
    1.  **Set Tile Material:** Change the material of a specific (x, y) tile.
    2.  **Add Object:** Place a new game object (e.g., Cow, Zombie, Plant, Table) at specified coordinates.
    3.  **Remove Object:** Remove an existing object from the world.
    4.  **Clear Objects from Area/All:** Remove all or specific types of objects from a region or the entire map.
    5.  **Set Daylight Level:** Directly set `world.daylight`.
*   **Implementation Sketch:**
    *   **File:** `tests/helpers/world_utils.py`
    *   **Example Utility Function (`set_tile_material`):**
        ```python
        def set_tile_material(world_obj, pos_tuple, material_name_str):
            # world_obj is env._world
            if material_name_str not in world_obj._mat_ids and material_name_str not in constants.materials:
                 # Potentially handle new materials if needed, or error
                 raise ValueError(f"Unknown material: {material_name_str}")
            world_obj[pos_tuple] = material_name_str # Uses World.__setitem__
        ```
    *   **Example Utility Function (`add_object_to_world`):**
        ```python
        from crafter import objects # To access object classes like objects.Cow

        def add_object_to_world(world_obj, obj_class, pos_tuple, *args):
            # e.g., obj_class = objects.Cow, args could be player for Zombie/Skeleton
            new_obj = obj_class(world_obj, pos_tuple, *args)
            world_obj.add(new_obj)
            return new_obj # Return for further manipulation or assertions
        ```
    *   Removing objects would use `world_obj.remove(obj_instance)`.
    *   **Relevant Code:** `crafter.engine.World` methods (`__setitem__`, `add`, `remove`, `__getitem__`, `_mat_map`, `_obj_map`, `_objects`), `crafter.objects` (for class definitions), `crafter.constants.materials`.

**3.4. Action Execution**

*   **Requirement ID:** INFRA-ACTION-001
*   **Description:** Provide a simple way to execute player actions by their string names and retrieve results.
*   **Functionality:**
    1.  **Perform Action by Name:** A utility that takes an action string (e.g., "move_left", "do"), converts it to the corresponding action index, calls `env.step()`, and returns the `(obs, reward, done, info)` tuple.
*   **Implementation Sketch:**
    *   **File:** `tests/helpers/action_utils.py`
    *   **Example Utility Function (`perform_action`):**
        ```python
        from crafter import constants

        def perform_action(env_obj, action_name_str):
            if action_name_str not in constants.actions:
                raise ValueError(f"Unknown action: {action_name_str}")
            action_index = constants.actions.index(action_name_str)
            return env_obj.step(action_index)
        ```
    *   **Relevant Code:** `crafter.Env.step`, `crafter.constants.actions`.

**3.5. Randomness Control**

*   **Requirement ID:** INFRA-RANDOM-001
*   **Description:** Enable deterministic testing for game mechanics that involve randomness.
*   **Functionality:**
    1.  **Global Seeding:** Handled by `seeded_env_fixture` (INFRA-ENV-001).
    2.  **Targeted RNG Mocking:** Provide utilities or fixtures to temporarily mock or replace the random number generator's output (e.g., `world.random.uniform`, `player.random.uniform`) for specific probabilistic events (like sapling collection chance, mob attack chance).
*   **Implementation Sketch:**
    *   Leverage Pytest's `monkeypatch` fixture.
    *   **Example Usage in a Test:**
        ```python
        def test_sapling_collection_guaranteed(seeded_env_fixture, monkeypatch):
            env = seeded_env_fixture
            player = env._player
            # Force player.random.uniform() to return 0.0, ensuring probability checks succeed
            monkeypatch.setattr(player.random, 'uniform', lambda: 0.0)
            # ... set up player facing grass ...
            # ... perform "do" action ...
            # ... assert sapling is collected ...
        ```
    *   The `world.random` object is an instance of `np.random.RandomState`. The same applies to `object.random` as they usually point to `world.random`.
    *   **Relevant Code:** `env._world.random` (which is `np.random.RandomState`), `crafter.objects.Player._do_material` (example of `self.random.uniform()`).

**3.6. Assertion Utilities**

*   **Requirement ID:** INFRA-ASSERT-001
*   **Description:** Provide a set of custom assertion functions for common checks to make tests more readable and provide better failure messages.
*   **Functionality:**
    1.  `assert_player_position(player_obj, expected_pos_tuple, msg="")`
    2.  `assert_player_facing(player_obj, expected_facing_tuple, msg="")`
    3.  `assert_inventory_item(player_obj, item_name, expected_quantity, msg="")`
    4.  `assert_achievement_unlocked(player_obj, achievement_name, min_count=1, msg="")`
    5.  `assert_player_stat(player_obj, stat_name, expected_value, msg="")` (for health, energy, or internal stats like `_hunger`)
    6.  `assert_tile_material(world_obj, pos_tuple, expected_material_name, msg="")`
    7.  `assert_object_at_tile(world_obj, pos_tuple, expected_obj_class_or_None, msg="")`
    8.  `assert_entity_health(entity_obj, expected_health, msg="")`
*   **Implementation Sketch:**
    *   **File:** `tests/helpers/assertion_utils.py`
    *   **Example Utility Function (`assert_player_position`):**
        ```python
        import numpy as np

        def assert_player_position(player_obj, expected_pos_tuple, msg=""):
            actual_pos = tuple(player_obj.pos)
            assert actual_pos == expected_pos_tuple, \
                f"Player position mismatch. Expected: {expected_pos_tuple}, Got: {actual_pos}. {msg}"
        ```
    *   Other assertion functions would follow a similar pattern, accessing the relevant state and comparing it.
    *   **Relevant Code:** Attributes of `Player`, `World`, and other `Object` subclasses.

**3.7. Game Progression Utilities**

*   **Requirement ID:** INFRA-PROGRESS-001
*   **Description:** Utilities to advance the game state easily.
*   **Functionality:**
    1.  **Advance N Steps:** A function to step the environment `N` times, typically with a "noop" action.
    2.  **Advance Until Condition:** A function to step the environment until a provided callback function (evaluating game state) returns `True` or a timeout is reached.
*   **Implementation Sketch:**
    *   **File:** `tests/helpers/game_utils.py`
    *   **Example (`advance_steps`):**
        ```python
        from crafter import constants

        def advance_steps(env_obj, num_steps, action_name_str="noop"):
            action_index = constants.actions.index(action_name_str)
            for _ in range(num_steps):
                _, _, done, _ = env_obj.step(action_index)
                if done: # Stop if episode ends prematurely
                    break
        ```
    *   **Relevant Code:** `env.step()`.

**4. Non-Functional Requirements**

*   **NFR-001 (Readability):** All infrastructure code (fixtures, helpers) must be well-documented and follow clear naming conventions.
*   **NFR-002 (Maintainability):** Code should be modular and easy to update if the Crafter core codebase changes.
*   **NFR-003 (Determinism):** Infrastructure supporting randomness control must ensure tests can be run deterministically.
*   **NFR-004 (Usability):** The API provided to test writers should be simple and intuitive.

**5. Deliverables**

*   A `tests/conftest.py` file containing core Pytest fixtures.
*   A `tests/helpers/` directory (or similar structure) containing utility modules for:
    *   `player_utils.py`
    *   `world_utils.py`
    *   `action_utils.py`
    *   `assertion_utils.py`
    *   `game_utils.py`
*   Example usage documentation or illustrative test cases demonstrating how to use the infrastructure.

This PRD provides a comprehensive overview of the required testing infrastructure. An engineer familiar with Python, Pytest, and with access to the Crafter codebase should be able to implement these components.