from crafter_oo import constants


def advance_steps(env_obj, num_steps, action_name_str="noop"):
    """Advance the game state by a specified number of steps.

    Args:
        env_obj: The environment instance
        num_steps: Number of steps to advance
        action_name_str: Action to perform each step (default: "noop")

    Returns:
        True if episode ended during advancement, False otherwise
    """
    action_index = constants.actions.index(action_name_str)
    for _ in range(num_steps):
        _, _, done, _ = env_obj.step(action_index)
        if done:
            return True
    return False


def advance_until_condition(
    env_obj, condition_fn, max_steps=1000, action_name_str="noop"
):
    """Advance the game state until a condition is met or max steps reached.

    Args:
        env_obj: The environment instance
        condition_fn: Function that takes env_obj and returns bool
        max_steps: Maximum number of steps to try (default: 1000)
        action_name_str: Action to perform each step (default: "noop")

    Returns:
        Tuple of (success, steps_taken)
        success: True if condition was met, False if max_steps reached
        steps_taken: Number of steps taken
    """
    action_index = constants.actions.index(action_name_str)
    for step in range(max_steps):
        if condition_fn(env_obj):
            return True, step
        _, _, done, _ = env_obj.step(action_index)
        if done:
            return False, step + 1
    return False, max_steps
