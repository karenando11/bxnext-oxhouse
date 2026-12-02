"""What every outbound HTTP client shares: the transport, the retry delays and the errors that
count as a transient connection problem.

A transport returns ``(status, body)`` and raises on a connection problem. HTTP error statuses
(404, 503, ...) are returned, not raised, so each client decides what they mean. A reply cut short
(``http.client.IncompleteRead``) is not an ``OSError``, so it is listed beside it.
"""

from __future__ import annotations

import http.client
import urllib.error
import urllib.request

USER_AGENT = "oxhouse-research/0.1"
BACKOFF_SECONDS = (1.0, 2.0, 4.0)
CONNECTION_ERRORS = (OSError, http.client.HTTPException)


def fetch(url: str, headers: dict[str, str], timeout: float) -> tuple[int, bytes]:
    request = urllib.request.Request(url, headers=headers)  # noqa: S310 (https URLs we build)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, b""


def urllib_transport(url: str, timeout: float) -> tuple[int, bytes]:
    """The default transport of the Finviz and FINRA clients."""
    return fetch(url, {"User-Agent": USER_AGENT}, timeout)
