from typing import TypeVar

from core_py.model.snowflake_id import SnowflakeID

IdT = TypeVar("IdT", str, int, SnowflakeID)
