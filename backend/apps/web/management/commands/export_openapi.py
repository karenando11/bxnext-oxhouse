"""Print the OpenAPI description as JSON, for importing into a REST client.

python manage.py export_openapi > ../docs/openapi.json
"""

from __future__ import annotations

import json
from typing import Any

from django.core.management.base import BaseCommand

from apps.web.openapi import SPEC


def exported() -> str:
    """The text of ``docs/openapi.json``."""
    return json.dumps(SPEC, indent=2) + "\n"


class Command(BaseCommand):
    help = "Print the OpenAPI description (JSON)."

    def handle(self, *args: Any, **options: Any) -> None:
        self.stdout.write(exported(), ending="")
