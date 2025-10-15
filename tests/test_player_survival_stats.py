import pytest
from crafter_oo import objects
from crafter_oo.testing_helpers import (
    player_utils,
    world_utils,
    action_utils,
    assertion_utils,
    game_utils,
)


def test_player_hunger_increases_when_awake(env_fixture):
    """Test that hunger increases by 1 each step when player is awake."""
    env = env_fixture
    player = env._player

    # Arrange
    player_utils.set_player_sleeping(player, False)
    initial_hunger = 0
    player_utils.set_player_internal_stat(player, "_hunger", initial_hunger)

    # Act
    game_utils.advance_steps(env, 1, "noop")

    # Assert
    assertion_utils.assert_player_stat(player, "_hunger", initial_hunger + 1)


def test_player_hunger_increases_slower_when_sleeping(env_fixture):
    """Test that hunger increases by 0.5 each step when player is sleeping."""
    env = env_fixture
    player = env._player

    # Arrange
    player_utils.set_player_sleeping(player, True)
    player_utils.set_player_inventory_item(player, "energy", 0)  # Ensure not max energy
    initial_hunger = 0
    player_utils.set_player_internal_stat(player, "_hunger", initial_hunger)

    # Act
    game_utils.advance_steps(env, 1, "noop")

    # Assert
    assertion_utils.assert_player_stat(player, "_hunger", initial_hunger + 0.5)
    assert player.sleeping is True  # Verify sleeping state is maintained


def test_player_hunger_consumes_food(env_fixture):
    """Test that high hunger causes food to be consumed."""
    env = env_fixture
    player = env._player

    # Arrange
    player_utils.set_player_internal_stat(player, "_hunger", 25)
    initial_food = 5
    player_utils.set_player_inventory_item(player, "food", initial_food)

    # Act
    game_utils.advance_steps(env, 1, "noop")

    # Assert
    assertion_utils.assert_player_stat(player, "_hunger", 0)
    assertion_utils.assert_inventory_item(player, "food", initial_food - 1)


def test_player_thirst_increases_when_awake(env_fixture):
    """Test that thirst increases by 1 each step when player is awake."""
    env = env_fixture
    player = env._player

    # Arrange
    player_utils.set_player_sleeping(player, False)
    initial_thirst = 0
    player_utils.set_player_internal_stat(player, "_thirst", initial_thirst)

    # Act
    game_utils.advance_steps(env, 1, "noop")

    # Assert
    assertion_utils.assert_player_stat(player, "_thirst", initial_thirst + 1)


def test_player_thirst_increases_slower_when_sleeping(env_fixture):
    """Test that thirst increases by 0.5 each step when player is sleeping."""
    env = env_fixture
    player = env._player

    # Arrange
    player_utils.set_player_sleeping(player, True)
    player_utils.set_player_inventory_item(player, "energy", 0)  # Ensure not max energy
    initial_thirst = 0
    player_utils.set_player_internal_stat(player, "_thirst", initial_thirst)

    # Act
    game_utils.advance_steps(env, 1, "noop")

    # Assert
    assertion_utils.assert_player_stat(player, "_thirst", initial_thirst + 0.5)
    assert player.sleeping is True  # Verify sleeping state is maintained


def test_player_thirst_consumes_drink(env_fixture):
    """Test that high thirst causes drink to be consumed."""
    env = env_fixture
    player = env._player

    # Arrange
    player_utils.set_player_internal_stat(player, "_thirst", 20)
    initial_drink = 5
    player_utils.set_player_inventory_item(player, "drink", initial_drink)

    # Act
    game_utils.advance_steps(env, 1, "noop")

    # Assert
    assertion_utils.assert_player_stat(player, "_thirst", 0)
    assertion_utils.assert_inventory_item(player, "drink", initial_drink - 1)


def test_player_fatigue_increases_when_awake(env_fixture):
    """Test that fatigue increases by 1 each step when player is awake."""
    env = env_fixture
    player = env._player

    # Arrange
    player_utils.set_player_sleeping(player, False)
    initial_fatigue = 0
    player_utils.set_player_internal_stat(player, "_fatigue", initial_fatigue)

    # Act
    game_utils.advance_steps(env, 1, "noop")

    # Assert
    assertion_utils.assert_player_stat(player, "_fatigue", initial_fatigue + 1)


def test_player_fatigue_decreases_when_sleeping(env_fixture):
    """Test that fatigue decreases by 1 each step when player is sleeping."""
    env = env_fixture
    player = env._player

    # Arrange
    player_utils.set_player_sleeping(player, True)
    player_utils.set_player_inventory_item(player, "energy", 0)  # Ensure not max energy
    initial_fatigue = 1  # Start at 1 to test decrease
    player_utils.set_player_internal_stat(player, "_fatigue", initial_fatigue)

    # Act
    game_utils.advance_steps(env, 1, "noop")

    # Assert
    assertion_utils.assert_player_stat(player, "_fatigue", 0)  # Should decrease to 0
    assert player.sleeping is True  # Verify sleeping state is maintained


def test_player_low_fatigue_increases_energy(env_fixture):
    """Test that low fatigue causes energy to increase."""
    env = env_fixture
    player = env._player

    # Arrange
    player_utils.set_player_internal_stat(
        player, "_fatigue", -12
    )  # Below -10 threshold, accounting for +1 update
    player_utils.set_player_inventory_item(player, "energy", 0)  # Start with 0 energy
    initial_energy = 0
    player_utils.set_player_inventory_item(player, "energy", initial_energy)

    # Act
    game_utils.advance_steps(env, 1, "noop")

    # Assert
    assertion_utils.assert_player_stat(player, "_fatigue", 0)  # Should reset to 0
    assertion_utils.assert_inventory_item(player, "energy", initial_energy + 1)


def test_player_high_fatigue_decreases_energy(env_fixture):
    """Test that high fatigue causes energy to decrease."""
    env = env_fixture
    player = env._player

    # Arrange
    player_utils.set_player_internal_stat(player, "_fatigue", 30)
    initial_energy = 5
    player_utils.set_player_inventory_item(player, "energy", initial_energy)

    # Act
    game_utils.advance_steps(env, 1, "noop")

    # Assert
    assertion_utils.assert_player_stat(player, "_fatigue", 0)
    assertion_utils.assert_inventory_item(player, "energy", initial_energy - 1)


def test_player_health_regenerates_when_awake_with_necessities(env_fixture):
    """Test that health regenerates when player has all necessities."""
    env = env_fixture
    player = env._player

    # Arrange
    player_utils.set_player_sleeping(player, False)
    player_utils.set_player_inventory_item(player, "food", 1)
    player_utils.set_player_inventory_item(player, "drink", 1)
    player_utils.set_player_inventory_item(player, "energy", 1)
    initial_recover = 0
    player_utils.set_player_internal_stat(player, "_recover", initial_recover)

    # Act
    game_utils.advance_steps(env, 1, "noop")

    # Assert
    assertion_utils.assert_player_stat(player, "_recover", initial_recover + 1)


def test_player_health_degenerates_when_awake_missing_food(env_fixture):
    """Test that health degenerates when player is missing food."""
    env = env_fixture
    player = env._player

    # Arrange
    player_utils.set_player_sleeping(player, False)
    player_utils.set_player_inventory_item(player, "food", 0)
    player_utils.set_player_inventory_item(player, "drink", 1)
    player_utils.set_player_inventory_item(player, "energy", 1)
    initial_recover = 0
    player_utils.set_player_internal_stat(player, "_recover", initial_recover)

    # Act
    game_utils.advance_steps(env, 1, "noop")

    # Assert
    assertion_utils.assert_player_stat(player, "_recover", initial_recover - 1)


def test_player_high_recover_increases_health(env_fixture):
    """Test that high recover stat causes health to increase."""
    env = env_fixture
    player = env._player

    # Arrange
    player_utils.set_player_internal_stat(player, "_recover", 25)
    initial_health = 5
    player_utils.set_player_inventory_item(player, "health", initial_health)

    # Act
    game_utils.advance_steps(env, 1, "noop")

    # Assert
    assertion_utils.assert_player_stat(player, "_recover", 0)
    assertion_utils.assert_inventory_item(player, "health", initial_health + 1)


def test_player_low_recover_decreases_health(env_fixture):
    """Test that low recover stat causes health to decrease."""
    env = env_fixture
    player = env._player

    # Arrange
    player_utils.set_player_internal_stat(
        player, "_recover", -16
    )  # Below -15 threshold
    initial_health = 5
    player_utils.set_player_inventory_item(player, "health", initial_health)
    player_utils.set_player_inventory_item(
        player, "food", 0
    )  # Missing food to ensure health decrease

    # Act
    game_utils.advance_steps(env, 1, "noop")

    # Assert
    assertion_utils.assert_player_stat(player, "_recover", 0)  # Should reset to 0
    assertion_utils.assert_inventory_item(player, "health", initial_health - 1)


def test_player_dies_at_zero_health(env_fixture):
    """Test that player dies when health reaches zero."""
    env = env_fixture
    player = env._player

    # Arrange
    player_utils.set_player_inventory_item(player, "health", 1)

    # Act
    player_utils.set_player_inventory_item(player, "health", 0)
    done = game_utils.advance_steps(env, 1, "noop")

    # Assert
    assert done is True
    assertion_utils.assert_player_stat(player, "health", 0)
