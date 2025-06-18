# Handling Stochasticity in Tests

## Overview

Many entity behaviors in the game engine are stochastic (random). For example, a skeleton might have a 30% chance to shoot an arrow. To write robust, deterministic tests, we can use monkeypatching to override the random behavior.

## Why Monkeypatching?

- **Deterministic Tests:** Tests should be repeatable and not rely on finding a specific random seed.
- **Fast Execution:** Avoid running tests hundreds of times to sample behavior.
- **Robustness:** Tests should not break if the underlying random distribution changes.

## How It Works

1. **Identify the Random Function:**  
   For example, the skeleton uses `self.random.uniform()` to decide whether to shoot.

2. **Monkeypatch the Function:**  
   Replace the random function with a deterministic one that always returns a value that triggers the desired behavior.

   Example:
   ```python
   # Original behavior: if self.random.uniform() < 0.3: shoot
   # To force shooting, make uniform() always return 0.0
   skeleton.random.uniform = lambda *args, **kwargs: 0.0
   ```

3. **Run the Test:**  
   The entity will now behave deterministically, making the test robust and fast.

## Example: Skeleton Shooting Test

```python
def test_skeleton_shoots_arrow_at_player(seeded_env_fixture):
    env = seeded_env_fixture
    world = env._world
    player = env._player

    # Arrange: Place player and skeleton within range with clear path
    player_utils.set_player_position(player, (10, 5))
    skeleton = world_utils.add_object_to_world(world, objects.Skeleton, (5, 5), player)
    skeleton.reload = 0  # Ready to shoot

    # Monkeypatch skeleton's random.uniform to always return 0.0 (guaranteed to shoot)
    skeleton.random.uniform = lambda *args, **kwargs: 0.0

    # Make path between skeleton and player clear and ensure skeleton has line of sight
    for x in range(6, 10):
        world_utils.set_tile_material(world, (x, 5), "grass")
        world_utils.clear_objects_from_area(world, ((x, 5), (x, 5)))

    # Act: Advance step to trigger skeleton update
    game_utils.advance_steps(env, 1, "noop")

    # Assert: Arrow should be created and skeleton should be on cooldown
    arrow = next((obj for obj in world.objects if isinstance(obj, objects.Arrow)), None)
    assert arrow is not None, "Skeleton did not shoot an arrow"
    assert skeleton.reload == 4, "Skeleton reload not set correctly"
    assert tuple(arrow.facing) == (1, 0), "Arrow not facing towards player"
```

## Generalizing for All Entities

If you want to patch all entities in the world:
```python
for obj in world.objects:
    if hasattr(obj, 'random'):
        obj.random.uniform = lambda *args, **kwargs: 0.0
```

## Using pytest's monkeypatch Fixture

For more control, use pytest's `monkeypatch` fixture:
```python
def test_skeleton_shoots_arrow_at_player(seeded_env_fixture, monkeypatch):
    ...
    monkeypatch.setattr(skeleton.random, "uniform", lambda *a, **k: 0.0)
    ...
```

## Conclusion

Monkeypatching randomness is a robust, fast, and maintainable way to test stochastic behaviors. It ensures tests are deterministic and not brittle to changes in the random seed or distribution. 