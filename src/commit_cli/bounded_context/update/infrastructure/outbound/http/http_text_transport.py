"""How the adapter fetches text, so tests can replace the network."""

from collections.abc import Callable

HttpTextTransport = Callable[[str, float], str]
"""`(url, timeout_seconds) -> response text`; raises `OSError` on network failure."""
