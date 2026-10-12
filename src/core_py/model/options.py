"""Repository options and audit helpers."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from core_py import context
from core_py.model.errors import (
    MissingAppIDContextError,
    MissingTenantIDContextError,
    MissingUserContextError,
)


class FixedStrategy(StrEnum):
    UNSPECIFIED = ""
    NONE = "none"
    BACKOFF = "backoff"


class UpdateRunContext(StrEnum):
    UNSPECIFIED = ""
    AT_CREATING = "at-creating"
    ALWAYS = "always"


class DeployIsolation(StrEnum):
    UNSPECIFIED = ""
    NONE = "none"
    CLUSTER = "cluster"
    ENV = "env"


class DataIsolation(StrEnum):
    UNSPECIFIED = ""
    NONE = "none"
    TENANT = "tenant"
    USER = "user"
    APP = "app"


class SoftDelete(StrEnum):
    UNSPECIFIED = ""
    ENABLE = "enable"
    DISABLE = "disable"


@dataclass
class RepoOpt:
    deploy_isolation: DeployIsolation = DeployIsolation.UNSPECIFIED
    data_isolation: DataIsolation = DataIsolation.UNSPECIFIED
    update_run_context: UpdateRunContext = UpdateRunContext.UNSPECIFIED
    try_fix_sync_delay: FixedStrategy = FixedStrategy.UNSPECIFIED
    soft_delete: SoftDelete = SoftDelete.UNSPECIFIED

    def __post_init__(self) -> None:
        self.deploy_isolation = DeployIsolation(self.deploy_isolation)
        self.data_isolation = DataIsolation(self.data_isolation)
        self.update_run_context = UpdateRunContext(self.update_run_context)
        self.try_fix_sync_delay = FixedStrategy(self.try_fix_sync_delay)
        self.soft_delete = SoftDelete(self.soft_delete)


@dataclass(slots=True)
class UpdatesResult:
    has_original_update: bool = False
    original_updated_at: Any = None


CTX_KEY_REPO_OPT = "repo-opt"
FIXED_STRATEGY_NONE = FixedStrategy.NONE
FIXED_STRATEGY_BACKOFF = FixedStrategy.BACKOFF
UPDATE_RUN_CONTEXT_AT_CREATING = UpdateRunContext.AT_CREATING
UPDATE_RUN_CONTEXT_ALWAYS = UpdateRunContext.ALWAYS
DEPLOY_ISOLATION_NONE = DeployIsolation.NONE
DEPLOY_ISOLATION_CLUSTER = DeployIsolation.CLUSTER
DEPLOY_ISOLATION_ENV = DeployIsolation.ENV
DATA_ISOLATION_NONE = DataIsolation.NONE
DATA_ISOLATION_TENANT = DataIsolation.TENANT
DATA_ISOLATION_USER = DataIsolation.USER
DATA_ISOLATION_APP = DataIsolation.APP
SOFT_DELETE_ENABLE = SoftDelete.ENABLE
SOFT_DELETE_DISABLE = SoftDelete.DISABLE


def repo_opt_or_new() -> RepoOpt:
    value = context.current_context().get(CTX_KEY_REPO_OPT)
    return value if isinstance(value, RepoOpt) else RepoOpt()


def _set_repo_opt(opt: RepoOpt) -> None:
    current = context.current_context()
    current[CTX_KEY_REPO_OPT] = opt
    context.set_current_context(current)


def set_repo_data_isolation(data_isolation: DataIsolation) -> None:
    opt = repo_opt_or_new()
    opt.data_isolation = DataIsolation(data_isolation)
    _set_repo_opt(opt)


def set_repo_deploy_isolation(deploy_isolation: DeployIsolation) -> None:
    opt = repo_opt_or_new()
    opt.deploy_isolation = DeployIsolation(deploy_isolation)
    _set_repo_opt(opt)


def set_repo_update_run_context(update_run_context: UpdateRunContext) -> None:
    opt = repo_opt_or_new()
    opt.update_run_context = UpdateRunContext(update_run_context)
    _set_repo_opt(opt)


def set_soft_delete(soft_delete: SoftDelete) -> None:
    opt = repo_opt_or_new()
    opt.soft_delete = SoftDelete(soft_delete)
    _set_repo_opt(opt)


def set_fixed_strategy(fixed_strategy: FixedStrategy) -> None:
    opt = repo_opt_or_new()
    opt.try_fix_sync_delay = FixedStrategy(fixed_strategy)
    _set_repo_opt(opt)


def merge_repo_opt(merge: RepoOpt | None) -> RepoOpt:
    opt = repo_opt_or_new()
    if merge is None:
        return opt
    return RepoOpt(
        deploy_isolation=opt.deploy_isolation or merge.deploy_isolation,
        data_isolation=opt.data_isolation or merge.data_isolation,
        update_run_context=opt.update_run_context or merge.update_run_context,
        try_fix_sync_delay=opt.try_fix_sync_delay or merge.try_fix_sync_delay,
        soft_delete=opt.soft_delete or merge.soft_delete,
    )


def create_audit(entity: Any) -> None:
    if hasattr(entity, "set_creator"):
        user, ok = context.get_operator()
        if not ok:
            raise MissingUserContextError()
        entity.set_creator(user)
    if hasattr(entity, "set_tenant_id") and hasattr(entity, "set_app_id"):
        tenant_id, ok = context.get_tenant_id()
        if not ok:
            raise MissingTenantIDContextError()
        app_id, ok = context.get_app_id()
        if not ok:
            raise MissingAppIDContextError()
        entity.set_tenant_id(tenant_id)
        entity.set_app_id(app_id)
    update_audit(entity)


def update_audit(entity: Any) -> None:
    if hasattr(entity, "set_updater"):
        user, ok = context.get_operator()
        if not ok:
            raise MissingUserContextError()
        entity.set_updater(user)


def update_audit_and_env(entity: Any) -> None:
    update_audit(entity)


def update_lock_and_audit(
    entity: Any,
    opt: RepoOpt | None = None,
) -> UpdatesResult:
    repo_opt = opt or RepoOpt()
    original_updated_at = None
    if hasattr(entity, "get_update_time_raw"):
        original_updated_at = entity.get_update_time_raw()

    if repo_opt.update_run_context is UpdateRunContext.ALWAYS:
        update_audit_and_env(entity)
    else:
        update_audit(entity)

    return UpdatesResult(
        has_original_update=bool(original_updated_at),
        original_updated_at=original_updated_at,
    )


def delete_audit(entity: Any) -> bool:
    if hasattr(entity, "set_deleter"):
        user, ok = context.get_operator()
        if not ok:
            raise MissingUserContextError()
        entity.set_deleter(user)
        return True
    return False


def audit(auditors: list[Any]) -> None:
    for auditor in auditors:
        if hasattr(auditor, "set_creator"):
            user, ok = context.get_operator()
            if not ok:
                raise MissingUserContextError()
            auditor.set_creator(user)
        elif hasattr(auditor, "set_updater"):
            user, ok = context.get_operator()
            if not ok:
                raise MissingUserContextError()
            auditor.set_updater(user)
        elif hasattr(auditor, "set_deleter"):
            user, ok = context.get_operator()
            if not ok:
                raise MissingUserContextError()
            auditor.set_deleter(user)
        elif hasattr(auditor, "set_user"):
            user, ok = context.get_operator()
            if not ok:
                raise MissingUserContextError()
            auditor.set_user(user)
        if hasattr(auditor, "set_tenant_id") and hasattr(auditor, "set_app_id"):
            tenant_id, ok = context.get_tenant_id()
            if not ok:
                raise MissingTenantIDContextError()
            app_id, ok = context.get_app_id()
            if not ok:
                raise MissingAppIDContextError()
            auditor.set_tenant_id(tenant_id)
            auditor.set_app_id(app_id)
