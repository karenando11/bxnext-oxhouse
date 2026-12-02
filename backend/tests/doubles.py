"""Test doubles for production interfaces."""

from __future__ import annotations


class RecordingAlerts:
    """An alert sink that keeps every alert in memory."""

    def __init__(self) -> None:
        self.sent: list[tuple[str, str, str]] = []

    def send(self, kind: str, subject: str, body: str) -> None:
        self.sent.append((kind, subject, body))

    def kinds(self) -> list[str]:
        return [kind for kind, _, _ in self.sent]
