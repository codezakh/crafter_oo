# Functional Crafter Environment

This module provides a functional version of the Crafter environment that explicitly passes around state and defines pure transition functions. Unlike the original environment which has mutable internal state, this version is designed to be purely functional.

## Key Features

- **Pure Functions**: No mutable internal state
- **Explicit State Passing**: State is explicitly passed between function calls
- **Composable**: Easy to compose with other functional programming patterns
- **Compatible**: Uses the same underlying engine and state export/reconstruction utilities

## Core Functions

### `FunctionalEnv` Class

The main class that provides the functional interface:

```python
from crafter.functional_env import FunctionalEnv

env = FunctionalEnv(
    area=(64, 64),      # World size
    view=(9, 9),        # View size
    size=(64, 64),      # Observation size
    reward=True,        # Whether to compute rewards
    length=10000,       # Maximum episode length
    seed=42            # Random seed
)
```

#### Methods

- `initial(episode=0) -> WorldState`: Create an initial world state
- `transition(state, action, step) -> (next_state, obs, reward, done, info)`: Apply an action to get the next state
- `render(state) -> np.ndarray`: Render a state as an image

### Convenience Functions

For simpler usage without creating an environment instance:

```python
from crafter.functional_env import initial_state, transition, render

# Create initial state
state = initial_state(area=(64, 64), seed=42)

# Apply action
next_state, obs, reward, done, info = transition(state, action=0, step=1)

# Render state
img = render(state, size=(64, 64))
```

## Usage Examples

### Random Agent

```python
import numpy as np
from crafter.functional_env import FunctionalEnv

# Create environment
env = FunctionalEnv(area=(32, 32), seed=42)

# Create initial state
state = env.initial()

# Run random agent
for step in range(100):
    action = np.random.randint(0, len(env.action_names))
    state, obs, reward, done, info = env.transition(state, action, step)
    
    print(f"Step {step}: Action {env.action_names[action]}, Reward {reward}")
    
    if done:
        print("Episode finished!")
        break
```

### Human Controls

Use the provided `run_functional_crafter.py` script:

```bash
python run_functional_crafter.py --area 64 64 --size 1024 1024
```

Controls:
- WASD: Move
- SPACE: Do action
- E: Sleep
- 1-4: Place objects
- 5-0: Craft items
- ESC: Quit

### Testing

Run the test script to verify functionality:

```bash
python test_functional_env.py
```

This will test:
- Basic functionality
- Convenience functions
- Performance comparison with original environment

## State Representation

The environment uses the `WorldState` Pydantic model from `state_export.py` to represent the complete game state. This includes:

- World area and materials
- All game objects (player, enemies, items, etc.)
- Object positions, health, inventory, and other properties
- Player achievements and facing direction

## Performance

The functional environment is approximately 1.2x slower than the original environment due to the overhead of state export/reconstruction on each transition. This is expected since we're serializing and deserializing the entire world state.

## Implementation Details

The functional environment works by:

1. **State Export**: Using `state_export.py` to serialize the complete world state
2. **State Reconstruction**: Using `state_reconstruction.py` to rebuild the world from state
3. **Transition Application**: Applying actions to the reconstructed world
4. **State Re-export**: Exporting the new state for the next transition

This approach ensures that:
- No state is shared between transitions
- Each transition is a pure function
- The complete state is explicitly passed around
- The underlying game logic remains unchanged

## Benefits

- **Reproducibility**: Same state + action always produces same result
- **Parallelization**: Easy to run multiple transitions in parallel
- **Caching**: Can cache state transitions
- **Debugging**: Easy to inspect and modify state
- **Composition**: Can easily compose with other functional patterns

## Limitations

- **Performance**: Slower than original due to serialization overhead
- **Memory**: Higher memory usage due to state copying
- **Complexity**: More complex than the original mutable interface

## Future Improvements

- Optimize state serialization/deserialization
- Add state compression
- Implement incremental state updates
- Add state validation and error handling 