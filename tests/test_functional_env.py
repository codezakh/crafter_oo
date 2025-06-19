"""
Tests for the functional environment.

This module tests that the functional environment behaves identically
to the regular environment by comparing world states after the same actions.
"""

import pytest
import numpy as np
from typing import cast
from crafter import Env, constants
from crafter.functional_env import FunctionalEnv, initial_state, transition, render
from crafter.state_export import export_world_state
from tests.helpers import assertion_utils, action_utils


class TestFunctionalEnvEquivalence:
    """Test that functional environment behaves identically to regular environment."""

    @pytest.mark.parametrize("seed", [42, 123, 456, 789])
    def test_initial_state_equivalence(self, seed):
        """Test that initial states are identical between regular and functional envs."""
        # Create regular environment
        regular_env = Env(seed=seed)
        regular_env.reset()

        # Create functional environment
        func_env = FunctionalEnv(seed=seed)
        func_state = func_env.initial()

        # Export state from regular environment
        regular_state = export_world_state(regular_env._world)

        # Compare states
        self._assert_states_equivalent(
            regular_state, func_state, f"Initial state mismatch for seed {seed}"
        )

    @pytest.mark.parametrize("seed", [42, 123, 456])
    @pytest.mark.parametrize(
        "action_name",
        ["move_left", "move_right", "move_up", "move_down", "do", "sleep"],
    )
    def test_single_action_equivalence(self, seed, action_name):
        """Test that single actions produce identical results."""
        # Create regular environment
        regular_env = Env(seed=seed)
        regular_env.reset()

        # Create functional environment
        func_env = FunctionalEnv(seed=seed)
        func_state = func_env.initial()

        # Take action in regular environment
        action_idx = constants.actions.index(cast(constants.ActionT, action_name))
        regular_obs, regular_reward, regular_done, regular_info = regular_env.step(
            action_idx
        )
        regular_state = export_world_state(regular_env._world)

        # Take same action in functional environment
        func_state, func_obs, func_reward, func_done, func_info = func_env.transition(
            func_state, action_idx, 1
        )

        # Compare results
        self._assert_states_equivalent(
            regular_state, func_state, f"State mismatch after action {action_name}"
        )
        np.testing.assert_array_equal(
            regular_obs, func_obs, f"Observation mismatch after action {action_name}"
        )
        assert (
            regular_reward == func_reward
        ), f"Reward mismatch after action {action_name}"
        assert (
            regular_done == func_done
        ), f"Done flag mismatch after action {action_name}"

        # Compare info dicts (excluding semantic view which may differ due to rendering)
        for key in ["inventory", "achievements", "discount", "player_pos", "reward"]:
            if key == "player_pos":
                assert (
                    regular_info[key] == func_info[key]
                ), f"Info {key} mismatch after action {action_name}"
            elif key == "inventory" or key == "achievements":
                assert (
                    regular_info[key] == func_info[key]
                ), f"Info {key} mismatch after action {action_name}"
            else:
                assert (
                    regular_info[key] == func_info[key]
                ), f"Info {key} mismatch after action {action_name}"

    @pytest.mark.parametrize("seed", [42, 123])
    def test_multiple_actions_equivalence(self, seed):
        """Test that multiple actions produce identical results."""
        # Create regular environment
        regular_env = Env(seed=seed)
        regular_env.reset()

        # Create functional environment
        func_env = FunctionalEnv(seed=seed)
        func_state = func_env.initial()

        # Define a sequence of actions
        actions = ["move_right", "move_up", "do", "move_left", "sleep"]

        for step, action_name in enumerate(actions, 1):
            action_idx = constants.actions.index(cast(constants.ActionT, action_name))

            # Take action in regular environment
            regular_obs, regular_reward, regular_done, regular_info = regular_env.step(
                action_idx
            )
            regular_state = export_world_state(regular_env._world)

            # Take same action in functional environment
            func_state, func_obs, func_reward, func_done, func_info = (
                func_env.transition(func_state, action_idx, step)
            )

            # Compare results
            self._assert_states_equivalent(
                regular_state,
                func_state,
                f"State mismatch after step {step} ({action_name})",
            )
            np.testing.assert_array_equal(
                regular_obs,
                func_obs,
                f"Observation mismatch after step {step} ({action_name})",
            )
            assert (
                regular_reward == func_reward
            ), f"Reward mismatch after step {step} ({action_name})"
            assert (
                regular_done == func_done
            ), f"Done flag mismatch after step {step} ({action_name})"

    @pytest.mark.parametrize("seed", [42])
    def test_episode_length_equivalence(self, seed):
        """Test that both environments handle episode length identically."""
        episode_length = 100

        # Create regular environment
        regular_env = Env(seed=seed, length=episode_length)
        regular_env.reset()

        # Create functional environment
        func_env = FunctionalEnv(seed=seed, length=episode_length)
        func_state = func_env.initial()

        # Run until done
        step = 0
        while step < episode_length:
            step += 1
            action_idx = 0  # noop action

            # Take action in regular environment
            regular_obs, regular_reward, regular_done, regular_info = regular_env.step(
                action_idx
            )
            regular_state = export_world_state(regular_env._world)

            # Take same action in functional environment
            func_state, func_obs, func_reward, func_done, func_info = (
                func_env.transition(func_state, action_idx, step)
            )

            # Compare results
            self._assert_states_equivalent(
                regular_state, func_state, f"State mismatch at step {step}"
            )
            assert regular_done == func_done, f"Done flag mismatch at step {step}"

            if regular_done:
                break

        # Both should be done at the same step
        assert (
            regular_done and func_done
        ), "Both environments should be done at episode end"

    @pytest.mark.parametrize("seed", [42, 123])
    def test_reward_disabled_equivalence(self, seed):
        """Test that both environments handle disabled rewards identically."""
        # Create regular environment with rewards disabled
        regular_env = Env(seed=seed, reward=False)
        regular_env.reset()

        # Create functional environment with rewards disabled
        func_env = FunctionalEnv(seed=seed, reward=False)
        func_state = func_env.initial()

        # Take some actions
        actions = ["move_right", "do", "move_up"]

        for step, action_name in enumerate(actions, 1):
            action_idx = constants.actions.index(cast(constants.ActionT, action_name))

            # Take action in regular environment
            regular_obs, regular_reward, regular_done, regular_info = regular_env.step(
                action_idx
            )
            regular_state = export_world_state(regular_env._world)

            # Take same action in functional environment
            func_state, func_obs, func_reward, func_done, func_info = (
                func_env.transition(func_state, action_idx, step)
            )

            # Both should have zero reward
            assert (
                regular_reward == 0.0
            ), f"Regular env should have zero reward at step {step}"
            assert (
                func_reward == 0.0
            ), f"Functional env should have zero reward at step {step}"

            # Compare states
            self._assert_states_equivalent(
                regular_state, func_state, f"State mismatch after step {step}"
            )

    @pytest.mark.parametrize("seed", [42])
    def test_different_configurations_equivalence(self, seed):
        """Test that both environments handle different configurations identically."""
        # Test different area sizes
        area_sizes = [(32, 32), (64, 64), (48, 48)]

        for area in area_sizes:
            # Create regular environment
            regular_env = Env(seed=seed, area=area)
            regular_env.reset()

            # Create functional environment
            func_env = FunctionalEnv(seed=seed, area=area)
            func_state = func_env.initial()

            # Take an action
            action_idx = 0  # noop

            # Take action in regular environment
            regular_obs, regular_reward, regular_done, regular_info = regular_env.step(
                action_idx
            )
            regular_state = export_world_state(regular_env._world)

            # Take same action in functional environment
            func_state, func_obs, func_reward, func_done, func_info = (
                func_env.transition(func_state, action_idx, 1)
            )

            # Compare results
            self._assert_states_equivalent(
                regular_state, func_state, f"State mismatch for area {area}"
            )
            assert (
                regular_state.area == area
            ), f"Regular env area mismatch: expected {area}, got {regular_state.area}"
            assert (
                func_state.area == area
            ), f"Functional env area mismatch: expected {area}, got {func_state.area}"

    @pytest.mark.parametrize("seed", [42])
    def test_observation_space_equivalence(self, seed):
        """Test that both environments have identical observation spaces."""
        # Create regular environment
        regular_env = Env(seed=seed)

        # Create functional environment
        func_env = FunctionalEnv(seed=seed)

        # Compare observation spaces
        assert regular_env.observation_space.shape == func_env.observation_space.shape
        assert regular_env.observation_space.dtype == func_env.observation_space.dtype
        assert regular_env.observation_space.low == func_env.observation_space.low
        assert regular_env.observation_space.high == func_env.observation_space.high

    @pytest.mark.parametrize("seed", [42])
    def test_action_space_equivalence(self, seed):
        """Test that both environments have identical action spaces."""
        # Create regular environment
        regular_env = Env(seed=seed)

        # Create functional environment
        func_env = FunctionalEnv(seed=seed)

        # Compare action spaces
        assert regular_env.action_space.n == func_env.action_space.n
        assert regular_env.action_names == func_env.action_names

    @pytest.mark.parametrize("seed", [42])
    def test_render_equivalence(self, seed):
        """Test that both environments render identically."""
        # Create regular environment
        regular_env = Env(seed=seed)
        regular_env.reset()

        # Create functional environment
        func_env = FunctionalEnv(seed=seed)
        func_state = func_env.initial()

        # Take an action
        action_idx = 0  # noop
        regular_env.step(action_idx)
        func_state, _, _, _, _ = func_env.transition(func_state, action_idx, 1)

        # Render both
        regular_render = regular_env.render()
        func_render = func_env.render(func_state)

        # Compare renders
        np.testing.assert_array_equal(regular_render, func_render, "Render mismatch")

    def _assert_states_equivalent(self, state1, state2, message=""):
        """Assert that two world states are equivalent."""
        # Compare basic properties
        assert state1.area == state2.area, f"{message}: Area mismatch"
        assert state1.daylight == state2.daylight, f"{message}: Daylight mismatch"

        # Compare materials
        assert len(state1.materials) == len(
            state2.materials
        ), f"{message}: Materials grid height mismatch"
        for x in range(len(state1.materials)):
            assert len(state1.materials[x]) == len(
                state2.materials[x]
            ), f"{message}: Materials grid width mismatch at row {x}"
            for y in range(len(state1.materials[x])):
                assert (
                    state1.materials[x][y] == state2.materials[x][y]
                ), f"{message}: Material mismatch at ({x}, {y})"

        # Compare objects
        assert len(state1.objects) == len(
            state2.objects
        ), f"{message}: Object count mismatch"

        # Compare player states
        if state1.player is None:
            assert (
                state2.player is None
            ), f"{message}: Player state mismatch (one is None)"
        else:
            assert (
                state2.player is not None
            ), f"{message}: Player state mismatch (one is None)"
            self._assert_player_states_equivalent(state1.player, state2.player, message)

        # Compare all objects (excluding player which was already compared)
        obj1_dict = {
            obj.entity_id: obj
            for obj in state1.objects
            if not isinstance(obj, type(state1.player))
        }
        obj2_dict = {
            obj.entity_id: obj
            for obj in state2.objects
            if not isinstance(obj, type(state2.player))
        }

        assert set(obj1_dict.keys()) == set(
            obj2_dict.keys()
        ), f"{message}: Object entity IDs mismatch"

        for entity_id in obj1_dict:
            self._assert_object_states_equivalent(
                obj1_dict[entity_id], obj2_dict[entity_id], message
            )

    def _assert_player_states_equivalent(self, player1, player2, message=""):
        """Assert that two player states are equivalent."""
        assert (
            player1.entity_id == player2.entity_id
        ), f"{message}: Player entity ID mismatch"
        assert (
            player1.position == player2.position
        ), f"{message}: Player position mismatch"
        assert player1.health == player2.health, f"{message}: Player health mismatch"
        assert player1.facing == player2.facing, f"{message}: Player facing mismatch"
        assert player1.action == player2.action, f"{message}: Player action mismatch"
        assert (
            player1.sleeping == player2.sleeping
        ), f"{message}: Player sleeping mismatch"

        # Compare inventory
        assert (
            player1.inventory == player2.inventory
        ), f"{message}: Player inventory mismatch"

        # Compare achievements
        assert (
            player1.achievements == player2.achievements
        ), f"{message}: Player achievements mismatch"

    def _assert_object_states_equivalent(self, obj1, obj2, message=""):
        """Assert that two object states are equivalent."""
        assert type(obj1) == type(obj2), f"{message}: Object type mismatch"
        assert obj1.entity_id == obj2.entity_id, f"{message}: Object entity ID mismatch"
        assert obj1.position == obj2.position, f"{message}: Object position mismatch"
        assert obj1.health == obj2.health, f"{message}: Object health mismatch"
        assert obj1.inventory == obj2.inventory, f"{message}: Object inventory mismatch"

        # Compare type-specific attributes
        if hasattr(obj1, "cooldown") and hasattr(obj2, "cooldown"):
            assert (
                obj1.cooldown == obj2.cooldown
            ), f"{message}: Object cooldown mismatch"

        if hasattr(obj1, "reload") and hasattr(obj2, "reload"):
            assert obj1.reload == obj2.reload, f"{message}: Object reload mismatch"

        if hasattr(obj1, "facing") and hasattr(obj2, "facing"):
            assert obj1.facing == obj2.facing, f"{message}: Object facing mismatch"

        if hasattr(obj1, "grown") and hasattr(obj2, "grown"):
            assert obj1.grown == obj2.grown, f"{message}: Object grown mismatch"

        if hasattr(obj1, "ripe") and hasattr(obj2, "ripe"):
            assert obj1.ripe == obj2.ripe, f"{message}: Object ripe mismatch"


class TestFunctionalEnvStandalone:
    """Test the functional environment in isolation."""

    def test_initial_state_creation(self):
        """Test that initial state can be created."""
        state = initial_state(area=(32, 32), seed=42)

        assert state.area == (32, 32)
        assert state.daylight == 0.0
        assert state.player is not None
        assert len(state.materials) == 32
        assert len(state.materials[0]) == 32

    def test_transition_function(self):
        """Test that transition function works correctly."""
        state = initial_state(area=(32, 32), seed=42)

        # Take a noop action
        next_state, obs, reward, done, info = transition(
            state, action=0, step=1, config=FunctionalEnv()._config
        )

        assert isinstance(next_state, type(state))
        assert isinstance(obs, np.ndarray)
        assert isinstance(reward, (int, float))
        assert isinstance(done, bool)
        assert isinstance(info, dict)

    def test_render_function(self):
        """Test that render function works correctly."""
        state = initial_state(area=(32, 32), seed=42)

        img = render(state, config=FunctionalEnv()._config)

        assert isinstance(img, np.ndarray)
        assert img.shape == (64, 64, 3)  # Default size
        assert img.dtype == np.uint8

    def test_functional_env_class(self):
        """Test the FunctionalEnv class."""
        env = FunctionalEnv(area=(32, 32), seed=42)

        # Test properties
        assert env.observation_space.shape == (64, 64, 3)
        assert env.action_space.n == len(env.action_names)

        # Test initial state
        state = env.initial()
        assert state.area == (32, 32)

        # Test transition
        next_state, obs, reward, done, info = env.transition(state, action=0, step=1)
        assert isinstance(next_state, type(state))
        assert isinstance(obs, np.ndarray)

        # Test render
        img = env.render(state)
        assert isinstance(img, np.ndarray)

    def test_convenience_functions(self):
        """Test the convenience functions."""
        from crafter.functional_env import (
            initial_state_conv,
            transition_conv,
            render_conv,
        )

        # Test initial_state_conv
        state = initial_state_conv(area=(32, 32), seed=42)
        assert state.area == (32, 32)

        # Test transition_conv
        next_state, obs, reward, done, info = transition_conv(state, action=0, step=1)
        assert isinstance(next_state, type(state))

        # Test render_conv
        img = render_conv(state, size=(64, 64))
        assert isinstance(img, np.ndarray)
        assert img.shape == (64, 64, 3)


class TestFunctionalEnvEdgeCases:
    """Test edge cases and error conditions."""

    def test_invalid_action(self):
        """Test that invalid actions raise appropriate errors."""
        env = FunctionalEnv(seed=42)
        state = env.initial()

        # Test action index out of bounds
        with pytest.raises(IndexError):
            env.transition(state, action=999, step=1)

        # Test negative action index
        with pytest.raises(IndexError):
            env.transition(state, action=-1, step=1)

    def test_state_without_player(self):
        """Test that state without player raises appropriate error."""
        from crafter.state_export import WorldState

        # Create a state without a player
        state = WorldState(
            area=(32, 32),
            daylight=0.0,
            materials=[[None for _ in range(32)] for _ in range(32)],
            objects=[],
            player=None,
        )

        env = FunctionalEnv(seed=42)

        with pytest.raises(ValueError, match="No player found in world state"):
            env.transition(state, action=0, step=1)

    def test_different_episode_numbers(self):
        """Test that different episode numbers produce different states."""
        env = FunctionalEnv(seed=42)

        state1 = env.initial(episode=0)
        state2 = env.initial(episode=1)

        # States should be different for different episodes
        assert state1 != state2

        # But areas should be the same
        assert state1.area == state2.area

    def test_seed_consistency(self):
        """Test that the same seed produces consistent results."""
        env1 = FunctionalEnv(seed=42)
        env2 = FunctionalEnv(seed=42)

        state1 = env1.initial()
        state2 = env2.initial()

        # States should be identical for the same seed
        assert state1.area == state2.area
        assert state1.daylight == state2.daylight
        assert state1.player is not None and state2.player is not None
        assert state1.player.position == state2.player.position
