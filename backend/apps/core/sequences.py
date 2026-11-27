"""Atomic document sequence generation.

PostgreSQL sequences provide uniqueness without the read-then-increment race of
``MAX(number) + 1``. Sequences are independent of rolled-back business rows.
"""
import re

from django.db import connection


class DocumentSequence:
    """Allocate collision-free, gap-tolerant document numbers."""

    @staticmethod
    def next(prefix: str, scope: str = 'default', width: int = 6) -> str:
        """Return the next number for ``prefix`` within ``scope``."""
        # Keep the historical sequence names stable, but make the identifier
        # safe for direct interpolation into PostgreSQL DDL/regclass syntax.
        key = re.sub(r'[^A-Za-z0-9_:-]', '_', f'{prefix}:{scope}')
        # PostgreSQL identifiers are limited to 63 bytes.
        if len(key) > 55:
            import hashlib
            key = f'{key[:40]}_{hashlib.sha256(key.encode()).hexdigest()[:12]}'
        sequence_name = f'docseq_{key}'
        with connection.cursor() as cursor:
            cursor.execute(
                f'CREATE SEQUENCE IF NOT EXISTS "{sequence_name}" START 1 INCREMENT 1',
            )
            # ``nextval`` accepts a regclass. Pass the quoted identifier as a
            # literal so PostgreSQL cannot reinterpret the scope separator.
            cursor.execute(f'SELECT nextval(\'"{sequence_name}"\'::regclass)')
            value = cursor.fetchone()[0]
        scoped_prefix = prefix if scope == 'default' else f'{prefix}-{scope}'
        return f'{scoped_prefix}-{value:0{width}d}'
