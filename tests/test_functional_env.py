#!/usr/bin/env python3
"""
Test script for the functional Crafter environment.

This script tests the functional environment by running a random agent
and verifying that the state transitions work correctly.
"""

import numpy as np
import time

from crafter.functional_env import (
    FunctionalEnv,
    initial_state,
    transition_impure,
)
from crafter import Env
from crafter.state_export import export_world_state, WorldState
from crafter.functional_env import transition


def test_functional_transition_matches_real_env():
    """Test that the functional environment's transition matches the real environment."""

    # Dump state dicts, excluding serialized_random_state, and sort objects by entity_id
    def dump_and_sort(state):
        d = state.model_dump(exclude={"serialized_random_state"})
        if "objects" in d and isinstance(d["objects"], list):
            d["objects"] = sorted(d["objects"], key=lambda o: o.get("entity_id", 0))
        if d.get("player") and isinstance(d["player"], dict):
            # Ensure player dict is sorted for consistency (optional, not strictly needed)
            d["player"] = dict(sorted(d["player"].items()))
        return d

    # Create regular environment with fixed seed
    env_area = 9
    episode_length = 1000
    env = Env(area=(env_area, env_area), length=episode_length, seed=42)
    env.reset()

    assert env._player is not None
    assert env._step is not None

    history: list[WorldState] = []
    actions: list[int] = []

    action_map = {
        0: "noop",
        1: "move_left",
        2: "move_right",
        3: "move_up",
        4: "move_down",
        5: "do",
        6: "sleep",
    }

    for _ in range(episode_length):
        # env._step should be n
        before_state = export_world_state(
            env._world, view=tuple(env._view), step_count=env._step
        )

        action = 0  # execute a no-op
        action = np.random.randint(0, 7)
        actions.append(action)
        env.step(action)

        # env._step should be n+1

        # Export the expected state after the action
        assert env._step is not None
        expected_state = export_world_state(
            env._world, view=tuple(env._view), step_count=env._step
        )

        # Use functional environment's transition function
        projected_state, projected_world = transition(before_state, action)
        # the .step attrribute of the projected state should be n+1

        # The test does not make sense unless the steps match, so check
        # that first
        assert projected_state.step_count == expected_state.step_count

        actual_dict = dump_and_sort(projected_state)
        expected_dict = dump_and_sort(expected_state)

        # Check that the materials match
        assert actual_dict["materials"] == expected_dict["materials"]
        # Pop the materials from the dicts
        actual_dict.pop("materials")
        expected_dict.pop("materials")

        # Compare the rest of the attributes
        assert actual_dict == expected_dict

        # If they match, we can add the projected state to the history
        history.append(projected_state)


def benchmark_functional_vs_original():
    """Compare performance of functional vs original environment."""
    print("\nBenchmarking functional vs original environment...")

    try:
        from crafter import Env

        # Test original environment
        print("Testing original environment...")
        start_time = time.time()

        env_orig = Env(area=(9, 9), length=100, seed=42)
        obs = env_orig.reset()

        for step in range(50):
            action = np.random.randint(0, env_orig.action_space.n)
            obs, reward, done, info = env_orig.step(action)
            if done:
                break

        orig_time = time.time() - start_time
        print(f"Original environment: {orig_time:.3f}s")

        # Test functional environment
        print("Testing functional environment...")
        start_time = time.time()

        env_func = FunctionalEnv(area=(32, 32), length=100, seed=42)
        state = env_func.initial()

        for step in range(50):
            action = int(np.random.randint(0, env_func.action_space.n))
            state, obs, reward, done, info = env_func.transition(state, action, step)
            if done:
                break

        func_time = time.time() - start_time
        print(f"Functional environment: {func_time:.3f}s")

        print(f"Performance ratio (func/orig): {func_time/orig_time:.2f}x")

    except ImportError as e:
        print(f"Could not import original environment: {e}")
