# Crafter Test Infrastructure

This directory contains the test infrastructure for the Crafter reinforcement learning environment. The infrastructure is designed to support Behavior-Driven Development (BDD) style testing, making it easy to write, read, and maintain tests for game mechanics, player actions, world interactions, and entity behaviors.

## Directory Structure

```
tests/
├── conftest.py           # Core Pytest fixtures
├── helpers/             # Utility modules
│   ├── __init__.py
│   ├── player_utils.py  # Player state manipulation
│   ├── world_utils.py   # World state manipulation
│   ├── action_utils.py  # Action execution
│   ├── assertion_utils.py # Custom assertions
│   └── game_utils.py    # Game progression utilities
└── test_*.py           # Test files
```

## Core Components

### Environment Fixtures

- `env_fixture`: Standard environment fixture
- `seeded_env_fixture`: Seeded environment fixture for deterministic testing

### Player Utilities

Functions for manipulating player state:
- `set_player_position`
- `set_player_facing`
- `set_player_inventory_item`
- `set_player_internal_stat`
- `set_player_sleeping`
- `reset_achievements`
- `set_achievement`

### World Utilities

Functions for manipulating world state:
- `set_tile_material`
- `add_object_to_world`
- `remove_object_from_world`
- `clear_objects_from_area`
- `clear_all_objects`
- `set_daylight`

### Action Utilities

Functions for executing actions:
- `perform_action`

### Assertion Utilities

Custom assertion functions:
- `assert_player_position`
- `assert_player_facing`
- `assert_inventory_item`
- `assert_achievement_unlocked`
- `assert_player_stat`
- `assert_tile_material`
- `assert_object_at_tile`
- `assert_entity_health`

### Game Progression Utilities

Functions for advancing game state:
- `advance_steps`
- `advance_until_condition`

## Example Usage

```python
import pytest
from crafter import objects
from tests.helpers import (
    player_utils,
    world_utils,
    action_utils,
    assertion_utils,
    game_utils
)

def test_move_left_to_walkable_tile(env_fixture):
    """Test moving left to a walkable, empty tile."""
    env = env_fixture
    player = env._player
    world = env._world
    
    # Set up initial state
    player_utils.set_player_position(player, (5, 5))
    player_utils.set_player_facing(player, (0, 0))
    world_utils.set_tile_material(world, (4, 5), 'grass')
    
    # Perform action
    action_utils.perform_action(env, "move_left")
    
    # Assert results
    assertion_utils.assert_player_position(player, (4, 5))
    assertion_utils.assert_player_facing(player, (-1, 0))
```

## Best Practices

1. Use descriptive test names that reflect the scenario being tested
2. Follow the Arrange-Act-Assert pattern in test structure
3. Use fixtures for common setup
4. Use seeded environments when testing probabilistic behavior
5. Keep tests focused and test one thing at a time
6. Use helper functions to make tests more readable and maintainable

## Running Tests

To run all tests:
```bash
pytest tests/
```

To run a specific test file:
```bash
pytest tests/test_movement.py
```

To run tests with verbose output:
```bash
pytest -v tests/
``` 