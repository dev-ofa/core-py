import json
from dataclasses import dataclass

import pytest

from core_py import context, data, model


@dataclass
class Audited(model.CreateAudit, model.UpdateAudit, model.DeleteAudit, model.TenantAudit):
    pass


@dataclass
class EntityItem(model.Entity[str], model.UpdateAudit, model.DeleteAudit, model.TenantAudit):
    name: str = ""


@dataclass
class OperatorCarrier:
    user: str = ""

    def set_user(self, user: str) -> None:
        self.user = user


def test_audit_helpers_fill_context_values() -> None:
    with context.use_context():
        context.set_operator("user-1")
        context.set_tenant_id("tenant-1")
        context.set_app_id("app-1")

        item = Audited()
        carrier = OperatorCarrier()
        model.create_audit(item)
        deleted = model.delete_audit(item)
        model.audit([carrier])

        assert item.created_by == "user-1"
        assert item.updated_by == "user-1"
        assert item.deleted_by == "user-1"
        assert item.tenant_id == "tenant-1"
        assert item.app_id == "app-1"
        assert deleted is True
        assert carrier.user == "user-1"


def test_update_lock_and_audit_returns_original_updated_time() -> None:
    with context.use_context():
        context.set_operator("user-1")

        item = Audited()
        item.updated_at = 123  # type: ignore[assignment]

        result = model.update_lock_and_audit(item, model.RepoOpt())

        assert result.has_original_update is True
        assert result.original_updated_at == 123
        assert item.updated_by == "user-1"


def test_merge_repo_opt_allows_explicit_soft_delete_enable() -> None:
    with context.use_context():
        model.set_soft_delete(model.SoftDelete.ENABLE)

        merged = model.merge_repo_opt(model.RepoOpt(soft_delete=model.SoftDelete.DISABLE))

        assert merged.soft_delete is model.SoftDelete.ENABLE


def test_repo_opt_uses_string_enums_and_keeps_legacy_values_compatible() -> None:
    opt = model.RepoOpt(
        deploy_isolation="cluster",  # type: ignore[arg-type]
        data_isolation="tenant",  # type: ignore[arg-type]
        update_run_context="always",  # type: ignore[arg-type]
        try_fix_sync_delay="backoff",  # type: ignore[arg-type]
        soft_delete="enable",  # type: ignore[arg-type]
    )

    assert opt.deploy_isolation is model.DeployIsolation.CLUSTER
    assert opt.data_isolation is model.DataIsolation.TENANT
    assert opt.update_run_context is model.UpdateRunContext.ALWAYS
    assert opt.try_fix_sync_delay is model.FixedStrategy.BACKOFF
    assert opt.soft_delete is model.SoftDelete.ENABLE
    assert model.DATA_ISOLATION_TENANT is model.DataIsolation.TENANT
    assert json.dumps({"data_isolation": opt.data_isolation}) == ('{"data_isolation": "tenant"}')


def test_repo_opt_rejects_unknown_enum_value() -> None:
    with pytest.raises(ValueError, match="'unknown' is not a valid DataIsolation"):
        model.RepoOpt(data_isolation="unknown")  # type: ignore[arg-type]


def test_audit_helpers_raise_structured_error_without_context() -> None:
    with (
        context.use_context({}),
        pytest.raises(model.MissingUserContextError) as exc_info,
    ):
        model.create_audit(Audited())

    assert isinstance(exc_info.value, model.MissingContextError)
    assert isinstance(exc_info.value, data.ValidationError)
    assert exc_info.value.context_name == "user"
    assert exc_info.value.message == "there is no user in context"


def test_create_audit_reports_specific_missing_tenant_and_app_context() -> None:
    with context.use_context({}):
        context.set_operator("user-1")
        with pytest.raises(model.MissingTenantIDContextError) as tenant_exc:
            model.create_audit(Audited())

        context.set_tenant_id("tenant-1")
        with pytest.raises(model.MissingAppIDContextError) as app_exc:
            model.create_audit(Audited())

    assert tenant_exc.value.context_name == "tenant_id"
    assert tenant_exc.value.message == "there is no tenant id in context"
    assert app_exc.value.context_name == "app_id"
    assert app_exc.value.message == "there is no app id in context"


def test_entity_aligns_with_core_go_inline_create_audit() -> None:
    with context.use_context():
        context.set_operator("user-1")
        context.set_tenant_id("tenant-1")
        context.set_app_id("app-1")

        item = EntityItem(id="e-1", name="demo")
        model.create_audit(item)

        assert item.created_by == "user-1"
        assert item.updated_by == "user-1"
        assert item.tenant_id == "tenant-1"
        assert item.app_id == "app-1"
        assert not hasattr(item, "create_audit")
