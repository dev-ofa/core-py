"""Snowflake ID value type."""

from __future__ import annotations

from core_py import data

_MAX_INT64 = (1 << 63) - 1


class SnowflakeID(str):
    """Snowflake ID that is JSON-safe as a string and DB-safe as an integer.

    Use this type when callers need API-safe strings but still want numeric database
    storage. It has a higher integration cost than plain fixed-width string IDs
    because every persistence layer must honor the custom codec. When a project can
    choose its ID format freely, prefer fixed-width lexicographic IDs so application
    code does not need numeric/string conversion at every boundary.
    """

    def __new__(cls, value: int | str) -> SnowflakeID:
        if isinstance(value, bool) or not isinstance(value, (int, str)):
            raise data.new_validation_error("snowflake id should be an integer or decimal string")
        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                raise data.new_validation_error("snowflake id should not be empty")
            try:
                numeric = int(raw)
            except ValueError as exc:
                raise data.new_validation_error("parse snowflake id failed", cause=exc) from exc
        else:
            numeric = value
        if numeric < 0:
            raise data.new_validation_error("snowflake id should not be negative")
        if numeric > _MAX_INT64:
            raise data.new_validation_error("snowflake id exceeds int64 range")
        return str.__new__(cls, str(numeric))

    @property
    def int_value(self) -> int:
        """Return the numeric value used by database storage and ordering."""

        return int(self)

    def __int__(self) -> int:
        return int(str(self))

    @classmethod
    def parse(cls, value: int | str) -> SnowflakeID:
        """Parse an integer or decimal string into SnowflakeID."""

        return cls(value)
