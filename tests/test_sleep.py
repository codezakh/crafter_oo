import pytest
from crafter_oo import objects
from crafter_oo.testing_helpers import (
    player_utils,
    world_utils,
    action_utils,
    assertion_utils,
    game_utils,
)


def test_initiate_sleep_with_less_than_max_energy(env_fixture):
    """Test initiating sleep when energy is below max."""
    env = env_fixture
    player = env._player

    # Set up initial state
    player_utils.set_player_inventory_item(player, "energy", 5)  # Below max
    player_utils.set_player_sleeping(player, False)

    # Perform action
    action_utils.perform_action(env, "sleep")

    # Assert results
    assert player.sleeping is True


def test_sleep_restores_energy_and_alters_stat_ticks(env_fixture):
    """Test that sleeping affects stat ticks and restores energy."""
    env = env_fixture
    player = env._player

    # Set up initial state
    player_utils.set_player_sleeping(player, True)
    player_utils.set_player_internal_stat(player, "_hunger", 10)
    player_utils.set_player_internal_stat(player, "_thirst", 10)
    player_utils.set_player_internal_stat(player, "_fatigue", 10)
    player_utils.set_player_inventory_item(player, "energy", 5)

    # Advance one step
    action_utils.perform_action(env, "noop")

    # Assert results
    assertion_utils.assert_player_stat(player, "_hunger", 10.5)  # +0.5 when sleeping
    assertion_utils.assert_player_stat(player, "_thirst", 10.5)  # +0.5 when sleeping
    assertion_utils.assert_player_stat(
        player, "_fatigue", 0
    )  # Reset to 0 when sleeping


def test_sleep_consumes_food_when_hunger_high(env_fixture):
    """Test that sleeping consumes food when hunger is high."""
    env = env_fixture
    player = env._player

    # Set up initial state
    player_utils.set_player_sleeping(player, True)
    player_utils.set_player_internal_stat(player, "_hunger", 26)  # Above 25 threshold
    player_utils.set_player_inventory_item(player, "food", 5)
    initial_food = player.inventory["food"]

    # Advance one step
    action_utils.perform_action(env, "noop")

    # Assert results
    assertion_utils.assert_player_stat(player, "_hunger", 0)  # Reset to 0
    assertion_utils.assert_inventory_item(player, "food", initial_food - 1)


def test_sleep_consumes_drink_when_thirst_high(env_fixture):
    """Test that sleeping consumes drink when thirst is high."""
    env = env_fixture
    player = env._player

    # Set up initial state
    player_utils.set_player_sleeping(player, True)
    player_utils.set_player_internal_stat(player, "_thirst", 21)  # Above 20 threshold
    player_utils.set_player_inventory_item(player, "drink", 5)
    initial_drink = player.inventory["drink"]

    # Advance one step
    action_utils.perform_action(env, "noop")

    # Assert results
    assertion_utils.assert_player_stat(player, "_thirst", 0)  # Reset to 0
    assertion_utils.assert_inventory_item(player, "drink", initial_drink - 1)


def test_sleep_restores_energy_when_fatigue_low(env_fixture):
    """Test that sleeping restores energy when fatigue is very low."""
    env = env_fixture
    player = env._player

    # Set up initial state
    player_utils.set_player_sleeping(player, True)
    player_utils.set_player_internal_stat(
        player, "_fatigue", -11
    )  # Below -10 threshold
    player_utils.set_player_inventory_item(player, "energy", 5)
    initial_energy = player.inventory["energy"]

    # Advance one step
    action_utils.perform_action(env, "noop")

    # Assert results
    assertion_utils.assert_player_stat(player, "_fatigue", 0)  # Reset to 0
    assertion_utils.assert_inventory_item(player, "energy", initial_energy + 1)


def test_wake_up_when_energy_max(env_fixture):
    """Test that player wakes up when energy reaches max."""
    env = env_fixture
    player = env._player

    # Set up initial state
    player_utils.set_player_sleeping(player, True)
    player_utils.set_player_inventory_item(player, "energy", 9)  # Max energy
    player_utils.reset_achievements(player)

    # Advance one step
    action_utils.perform_action(env, "noop")

    # Assert results
    assert player.sleeping is False
    assertion_utils.assert_achievement_unlocked(player, "wake_up")


def test_wake_up_when_damaged(env_fixture):
    """Test that player wakes up when taking damage."""
    env = env_fixture
    player = env._player

    # Set up initial state
    player_utils.set_player_sleeping(player, True)
    player_utils.set_player_inventory_item(player, "health", 10)
    initial_health = player.inventory["health"]

    # Take damage and trigger update
    player.inventory["health"] = initial_health - 1
    action_utils.perform_action(env, "noop")  # Trigger update to check wake-up

    # Assert results
    assert player.sleeping is False


def test_cannot_sleep_at_max_energy(env_fixture):
    """Test that player cannot sleep when at max energy."""
    env = env_fixture
    player = env._player

    # Set up initial state
    player_utils.set_player_inventory_item(player, "energy", 9)  # Max energy
    player_utils.set_player_sleeping(player, False)

    # Perform action
    action_utils.perform_action(env, "sleep")

    # Assert results
    assert player.sleeping is False


def test_health_regen_increased_during_sleep(env_fixture):
    """Test that health regeneration is increased during sleep."""
    env = env_fixture
    player = env._player

    # Set up initial state
    player_utils.set_player_sleeping(player, True)
    player_utils.set_player_inventory_item(player, "food", 1)
    player_utils.set_player_inventory_item(player, "drink", 1)
    player_utils.set_player_inventory_item(player, "energy", 1)
    player_utils.set_player_internal_stat(
        player, "_recover", 24
    )  # Just below threshold
    player_utils.set_player_inventory_item(player, "health", 5)
    initial_health = player.inventory["health"]

    # Advance one step
    action_utils.perform_action(env, "noop")

    # Assert results
    assertion_utils.assert_player_stat(player, "_recover", 0)  # Reset to 0
    assertion_utils.assert_inventory_item(player, "health", initial_health + 1)


def test_health_degen_increased_during_sleep(env_fixture):
    """Test that health degeneration is increased during sleep."""
    env = env_fixture
    player = env._player

    # Set up initial state
    player_utils.set_player_sleeping(player, True)
    player_utils.set_player_inventory_item(player, "food", 0)  # Missing food
    player_utils.set_player_internal_stat(
        player, "_recover", -14.5
    )  # Just below -15 threshold
    player_utils.set_player_inventory_item(player, "health", 5)
    initial_health = player.inventory["health"]

    # Advance one step
    action_utils.perform_action(env, "noop")

    # Assert results
    assertion_utils.assert_player_stat(
        player, "_recover", 0
    )  # Reset to 0 after health decrease
    assertion_utils.assert_inventory_item(player, "health", initial_health - 1)
