"""
Tests for step count and random state handling in state export/import.
"""

import pytest
import numpy as np
from crafter import Env
from crafter.state_export import export_world_state, export_world_state_to_dict
from crafter.state_reconstruction import (
    reconstruct_env_from_state,
    validate_reconstruction,
)


def test_step_count_and_random_state_export_import():
    """Test that step count and random state are properly exported and imported."""
    # Create environment with fixed seed
    env = Env(area=(32, 32), length=1000, seed=42)
    env.reset()

    # Take a few steps to advance the state
    for i in range(5):
        action = np.random.randint(0, env.action_space.n)
        obs, reward, done, info = env.step(action)

    # Export state
    step_count = env._step if env._step is not None else 0
    state = export_world_state(env._world, step_count=step_count, view=tuple(env._view))

    # Verify step count is exported
    assert state.step_count == step_count
    assert hasattr(state, "random_state")
    assert state.random_state is not None

    # Reconstruct environment
    reconstructed_env = reconstruct_env_from_state(state)

    # Verify step count is restored
    assert reconstructed_env._step == step_count

    # Verify random state is restored
    # Test that both random states generate the same sequence
    orig_randoms = [env._world.random.uniform() for _ in range(10)]
    recon_randoms = [reconstructed_env._world.random.uniform() for _ in range(10)]

    for orig, recon in zip(orig_randoms, recon_randoms):
        assert abs(orig - recon) < 1e-10

    # Validate reconstruction
    validation = validate_reconstruction(env._world, reconstructed_env._world)
    assert validation["materials_match"]
    assert validation["object_count_match"]
    assert validation["player_state_match"]
    assert validation["object_positions_match"]
    assert validation["random_state_match"]


def test_step_count_and_random_state_determinism():
    """Test that taking the same action produces the same exported state after reconstruction."""
    # Create environment with fixed seed
    env = Env(area=(32, 32), length=1000, seed=42)
    env.reset()

    # Take a few steps
    for i in range(5):
        action = np.random.randint(0, env.action_space.n)
        env.step(action)

    # Export state
    step_count = env._step if env._step is not None else 0
    state = export_world_state(env._world, step_count=step_count, view=tuple(env._view))

    # Reconstruct environment
    reconstructed_env = reconstruct_env_from_state(state)

    # Take the same action in both
    action = 0  # noop
    env.step(action)
    reconstructed_env.step(action)

    # Export state from both
    orig_step = env._step if env._step is not None else 0
    recon_step = reconstructed_env._step if reconstructed_env._step is not None else 0
    orig_state = export_world_state(
        env._world, step_count=orig_step, view=tuple(env._view)
    )
    recon_state = export_world_state(
        reconstructed_env._world,
        step_count=recon_step,
        view=tuple(reconstructed_env._view),
    )

    # Compare exported states as dicts, ignoring serialized_random_state
    orig_dict = orig_state.model_dump()
    recon_dict = recon_state.model_dump()
    orig_dict.pop("serialized_random_state", None)
    recon_dict.pop("serialized_random_state", None)
    assert orig_dict == recon_dict

    # Check random number sequence
    orig_randoms = [env._world.random.uniform() for _ in range(5)]
    recon_randoms = [reconstructed_env._world.random.uniform() for _ in range(5)]
    for orig, recon in zip(orig_randoms, recon_randoms):
        assert abs(orig - recon) < 1e-10


def test_state_serialization():
    """Test that state can be serialized to dict with step count and random state."""
    # Create environment and take some steps
    env = Env(area=(16, 16), length=100, seed=123)
    env.reset()

    for i in range(3):
        action = np.random.randint(0, env.action_space.n)
        env.step(action)

    # Export to dict
    step_count = env._step if env._step is not None else 0
    state_dict = export_world_state_to_dict(
        env._world, step_count=step_count, view=tuple(env._view)
    )

    # Verify required keys are present
    assert "step_count" in state_dict
    assert "serialized_random_state" in state_dict
    assert state_dict["step_count"] == step_count

    # Verify random state structure
    random_state_dict = state_dict["serialized_random_state"]
    assert isinstance(random_state_dict, str)


def test_random_state_restoration():
    """Test that random state restoration works correctly."""
    # Create environment
    env = Env(area=(16, 16), seed=42)
    env.reset()

    # Take some steps to advance random state
    for i in range(10):
        action = np.random.randint(0, env.action_space.n)
        env.step(action)

    # Export state
    step_count = env._step if env._step is not None else 0
    state = export_world_state(env._world, step_count=step_count, view=tuple(env._view))

    # Reconstruct world
    from crafter.state_reconstruction import reconstruct_world_from_state

    reconstructed_world = reconstruct_world_from_state(state)

    # Verify random states match
    # Test that both random states generate the same sequence
    orig_randoms = [env._world.random.uniform() for _ in range(5)]
    recon_randoms = [reconstructed_world.random.uniform() for _ in range(5)]

    for orig, recon in zip(orig_randoms, recon_randoms):
        assert abs(orig - recon) < 1e-10

    # Test that random numbers generated after restoration are identical
    orig_randoms = [env._world.random.uniform() for _ in range(5)]
    recon_randoms = [reconstructed_world.random.uniform() for _ in range(5)]

    for orig, recon in zip(orig_randoms, recon_randoms):
        assert abs(orig - recon) < 1e-10


def test_step_count_affects_daylight():
    """Test that step count affects daylight calculation correctly."""
    # Create environment
    env = Env(area=(16, 16), seed=42)
    env.reset()

    # Take steps to different daylight phases
    step_counts = [0, 150, 300, 450]
    daylight_values = []

    for step in step_counts:
        # Set step count directly for testing
        env._step = step

        # Calculate daylight manually (same as in env._update_time)
        progress = (step / 300) % 1 + 0.3
        daylight = 1 - np.abs(np.cos(np.pi * progress)) ** 3

        # Export and reconstruct
        state = export_world_state(env._world, step_count=step, view=tuple(env._view))
        reconstructed_env = reconstruct_env_from_state(state)

        # Verify step count is preserved
        assert reconstructed_env._step == step

        # Verify daylight calculation would be the same
        recon_step = reconstructed_env._step
        assert recon_step is not None
        recon_progress = (recon_step / 300) % 1 + 0.3
        recon_daylight = 1 - np.abs(np.cos(np.pi * recon_progress)) ** 3
        assert abs(daylight - recon_daylight) < 1e-10
