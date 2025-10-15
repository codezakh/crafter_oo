from crafter_oo import constants


def perform_action(env_obj, action_name_str):
    """Perform an action by its string name.

    Args:
        env_obj: The environment instance
        action_name_str: Name of the action (e.g., "move_left", "do")

    Returns:
        Tuple of (observation, reward, done, info) from env.step()

    Raises:
        ValueError: If action_name_str is not a valid action
    """
    if action_name_str not in constants.actions:
        raise ValueError(f"Unknown action: {action_name_str}")
    action_index = constants.actions.index(action_name_str)
    return env_obj.step(action_index)
