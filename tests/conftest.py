import pytest
import crafter_oo
import numpy as np


@pytest.fixture
def env_fixture():
    """Standard environment fixture that yields a newly initialized crafter.Env instance."""
    env = crafter.Env()  # Default parameters
    env.reset()
    return env


@pytest.fixture
def seeded_env_fixture(request):
    """Seeded environment fixture that yields a crafter.Env instance initialized with a specific seed.

    Usage:
        @pytest.mark.parametrize('seeded_env_fixture', [42], indirect=True)
        def test_something(seeded_env_fixture):
            env = seeded_env_fixture
            # Test code here
    """
    seed = getattr(request, "param", None)  # Get seed from pytest.mark.parametrize
    env = crafter.Env(seed=seed)
    env.reset()  # This reset also uses the Env's seed for worldgen
    return env
