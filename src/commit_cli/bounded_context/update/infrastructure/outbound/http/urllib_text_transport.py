"""The one place that talks HTTP: stdlib `urllib`, https only."""

import urllib.request

_MAX_BYTES: int = 1_000_000


def urllib_text_transport(url: str, timeout: float) -> str:
    """GET a text resource.

    Args:
        url: An `https://` URL.
        timeout: Seconds before giving up.

    Returns:
        The response body decoded as UTF-8.

    Raises:
        OSError: Not https, network failure, timeout or HTTP error status.
        UnicodeDecodeError: The body is not UTF-8.
    """
    if not url.startswith("https://"):
        raise OSError(f"refusing non-https url: {url}")
    with urllib.request.urlopen(url, timeout=timeout) as response:  # noqa: S310 - https checked above
        body: bytes = response.read(_MAX_BYTES)
    return body.decode("utf-8")
