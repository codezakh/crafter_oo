#!/usr/bin/env python3
"""
Test script for the functional Crafter environment.

This script tests the functional environment by running a random agent
and verifying that the state transitions work correctly.
"""

import numpy as np
import time

from crafter_oo.functional_env import (
    initial_state,
)
from crafter_oo import Env
from crafter_oo.state_export import export_world_state, WorldState
from crafter_oo.functional_env import transition


# Dump state dicts, excluding serialized_random_state, and sort objects by entity_id
def dump_and_sort(state: WorldState) -> dict:
    d = state.model_dump(exclude={"serialized_random_state"})
    if "objects" in d and isinstance(d["objects"], list):
        d["objects"] = sorted(d["objects"], key=lambda o: o.get("entity_id", 0))
    if d.get("player") and isinstance(d["player"], dict):
        # Ensure player dict is sorted for consistency (optional, not strictly needed)
        d["player"] = dict(sorted(d["player"].items()))
    # Make sure the chunks are sorted by chunk_key
    d["chunks"] = sorted(d["chunks"], key=lambda c: c["chunk_key"])
    # Make sure the objects in each chunk are sorted by entity_id
    for chunk in d["chunks"]:
        chunk["objects"] = sorted(chunk["objects"])
    return d


def test_functional_env_init_matches_real_env():
    """Test that the functional environment's init matches the real environment."""
    area = (64, 64)
    seed = 42
    view = (9, 9)
    env = Env(area=area, view=view, length=10000, seed=seed)
    env.reset()

    assert env._step is not None

    expected_state = export_world_state(
        env._world, view=tuple(env._view), step_count=env._step
    )

    actual_state = initial_state(area=area, view=view, seed=seed)

    expected_state_dict = dump_and_sort(expected_state)
    actual_state_dict = dump_and_sort(actual_state)

    # Pop the materials from the dicts
    expected_materials = expected_state_dict.pop("materials")
    actual_materials = actual_state_dict.pop("materials")

    # Check that the materials match
    assert expected_materials == actual_materials

    # Compare the rest of the attributes
    assert expected_state_dict == actual_state_dict


def test_functional_transition_matches_real_env():
    """Test that the functional environment's transition matches the real environment."""

    # Create regular environment with fixed seed
    env_area = 64
    episode_length = 10000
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
