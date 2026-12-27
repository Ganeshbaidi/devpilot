import pytest

from limits import ai_limiter, visitor_limiter


@pytest.fixture(autouse=True)
def reset_limits():
    """Start every test with fresh limits."""
    ai_limiter.reset()
    visitor_limiter.reset()
