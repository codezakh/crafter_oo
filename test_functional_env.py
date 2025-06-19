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
    transition,
    render,
    initial_state_conv,
    transition_conv,
    render_conv,
)


def test_functional_env():
    """Test the functional environment with a random agent."""
    print("Testing Functional Crafter Environment...")

    # Create environment
    env = FunctionalEnv(area=(32, 32), length=1000, seed=42)

    print(f"Action space: {env.action_space}")
    print(f"Observation space: {env.observation_space}")
    print(f"Available actions: {env.action_names}")

    # Test initial state
    print("\nCreating initial state...")
    state = env.initial(episode=0)
    print(f"Initial state area: {state.area}")
    print(f"Initial state objects: {len(state.objects)}")

    # Find player in initial state
    player = None
    for obj in state.objects:
        if hasattr(obj, "entity_id") and hasattr(obj, "position"):
            print(f"Object {obj.entity_id}: {type(obj).__name__} at {obj.position}")
            if hasattr(obj, "inventory") and hasattr(obj.inventory, "health"):
                player = obj
                break

    if player:
        print(f"Player found at {player.position} with health {player.health}")
    else:
        print("No player found in initial state!")
        return

    # Test a few transitions
    print("\nTesting transitions...")
    random = np.random.RandomState(42)

    for step in range(10):
        # Choose random action
        action = random.randint(0, len(env.action_names))
        action_name = env.action_names[action]

        print(f"Step {step}: Action {action} ({action_name})")

        # Apply transition
        next_state, obs, reward, done, info = env.transition(state, action, step)

        print(f"  Reward: {reward:.3f}")
        print(f"  Done: {done}")
        print(f"  Player health: {info['inventory']['health']}")
        print(f"  Player position: {info['player_pos']}")

        # Update state
        state = next_state

        if done:
            print("Episode finished!")
            break

    print("\nFunctional environment test completed successfully!")


def test_convenience_functions():
    """Test the convenience functions."""
    print("\nTesting convenience functions...")

    # Test initial_state
    state = initial_state_conv(area=(16, 16), seed=123)
    print(f"Convenience initial state area: {state.area}")

    # Test transition
    next_state, obs, reward, done, info = transition_conv(state, 0, 1)  # noop action
    print(f"Convenience transition reward: {reward}")

    # Test render
    img = render_conv(state, size=(64, 64))
    print(f"Rendered image shape: {img.shape}")

    print("Convenience functions test completed!")


def benchmark_functional_vs_original():
    """Compare performance of functional vs original environment."""
    print("\nBenchmarking functional vs original environment...")

    try:
        from crafter import Env

        # Test original environment
        print("Testing original environment...")
        start_time = time.time()

        env_orig = Env(area=(32, 32), length=100, seed=42)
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


if __name__ == "__main__":
    test_functional_env()
    test_convenience_functions()
    benchmark_functional_vs_original()
