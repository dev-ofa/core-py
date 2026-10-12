"""Model-specific validation errors."""

from __future__ import annotations

from core_py import data


class MissingContextError(data.ValidationError):
    __slots__ = ("context_name",)

    def __init__(self, context_name: str) -> None:
        self.context_name = context_name
        super().__init__(f"there is no {context_name.replace('_', ' ')} in context")


class MissingUserContextError(MissingContextError):
    __slots__ = ()

    def __init__(self) -> None:
        super().__init__("user")


class MissingTenantIDContextError(MissingContextError):
    __slots__ = ()

    def __init__(self) -> None:
        super().__init__("tenant_id")


class MissingAppIDContextError(MissingContextError):
    __slots__ = ()

    def __init__(self) -> None:
        super().__init__("app_id")
