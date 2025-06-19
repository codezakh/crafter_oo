#!/usr/bin/env python3
"""
Example usage of the functional Crafter environment.

This script demonstrates how to use the pure functional interface
without the FunctionalEnv class wrapper.
"""

import numpy as np
from crafter.functional_env import (
    initial_state,
    transition,
    observation,
    reward_function,
    render,
    EnvConfig,
)


def main():
    """Demonstrate the functional interface."""
    print("Functional Crafter Environment Example")
    print("=" * 40)

    # Create configuration
    config = EnvConfig(
        view=(9, 9),
        size=(64, 64),
        reward=True,
        length=1000,
        seed=42,
    )

    # Create initial state
    print("Creating initial state...")
    state = initial_state(area=(32, 32), episode=0, seed=42)
    print(f"World area: {state.area}")
    print(f"Number of objects: {len(state.objects)}")
    print(f"Player position: {state.player.position if state.player else 'None'}")

    # Run a few steps
    print("\nRunning simulation...")
    for step in range(10):
        # Choose a random action
        action = np.random.randint(0, 17)  # 17 possible actions

        # Apply transition
        next_state, obs, reward, done, info = transition(state, action, step, config)

        # Compute reward separately (demonstrating function separation)
        computed_reward = reward_function(next_state, config)

        # Generate observation separately (demonstrating function separation)
        computed_obs = observation(next_state, config)

        # Render separately (demonstrating function separation)
        rendered_img = render(next_state, config)

        print(f"Step {step}: Action {action}, Reward: {reward:.3f}, Done: {done}")
        print(f"  Player health: {info['inventory']['health']}")
        print(f"  Player position: {info['player_pos']}")
        print(f"  Computed reward matches: {abs(reward - computed_reward) < 1e-6}")
        print(f"  Observation shape: {obs.shape}")
        print(f"  Rendered image shape: {rendered_img.shape}")

        # Update state
        state = next_state

        if done:
            print("Episode finished!")
            break

    print("\nFunctional interface demonstration completed!")


if __name__ == "__main__":
    main()
