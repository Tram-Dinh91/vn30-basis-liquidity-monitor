"""Alias for backwards compatibility. Implementation moved to src.neo_api.client."""
from src.neo_api.client import NeoAPIClient, NeoApiClient, RateLimiter

__all__ = ["NeoAPIClient", "NeoApiClient", "RateLimiter"]
