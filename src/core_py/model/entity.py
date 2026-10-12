"""Entity helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic

from core_py.model._typing import IdT
from core_py.model.audit import CreateAudit


@dataclass
class Entity(CreateAudit, Generic[IdT]):
    id: IdT | None = None

    def get_id(self) -> IdT | None:
        return self.id

    def set_id(self, id_: IdT) -> None:
        self.id = id_
