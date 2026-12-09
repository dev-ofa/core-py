import asyncio
from dataclasses import replace

import pytest

from core_py import context, model


@pytest.fixture(
    params=[
        (
            model.set_repo_data_isolation,
            "data_isolation",
            model.DataIsolation.USER,
            model.DataIsolation.TENANT,
        ),
        (
            model.set_repo_deploy_isolation,
            "deploy_isolation",
            model.DeployIsolation.CLUSTER,
            model.DeployIsolation.ENV,
        ),
        (
            model.set_repo_update_run_context,
            "update_run_context",
            model.UpdateRunContext.ALWAYS,
            model.UpdateRunContext.UNSPECIFIED,
        ),
        (
            model.set_soft_delete,
            "soft_delete",
            model.SoftDelete.ENABLE,
            model.SoftDelete.UNSPECIFIED,
        ),
        (
            model.set_fixed_strategy,
            "try_fix_sync_delay",
            model.FixedStrategy.BACKOFF,
            model.FixedStrategy.UNSPECIFIED,
        ),
    ],
    ids=[
        "data_isolation",
        "deploy_isolation",
        "update_run_context",
        "soft_delete",
        "fixed_strategy",
    ],
)
def option_case(request):
    return request.param


@pytest.fixture
def inherited_options() -> model.RepoOpt:
    return model.RepoOpt(
        data_isolation=model.DataIsolation.NONE,
        deploy_isolation=model.DeployIsolation.NONE,
        update_run_context=model.UpdateRunContext.AT_CREATING,
        soft_delete=model.SoftDelete.DISABLE,
        try_fix_sync_delay=model.FixedStrategy.NONE,
    )


@pytest.mark.parametrize("fail", [False, True], ids=["normal_exit", "exception_exit"])
def test_option_setter_preserves_parent_scope(option_case, inherited_options, fail):
    setter, field, value, _ = option_case
    original = replace(inherited_options)
    expected = replace(inherited_options, **{field: value})
    with context.use_context({model.CTX_KEY_REPO_OPT: inherited_options}):
        context.set_operator("parent")

        def update_nested_scope():
            with context.use_context():
                context.set_operator("child")
                setter(value)
                assert model.repo_opt_or_new() == expected
                assert model.repo_opt_or_new() is not inherited_options
                assert inherited_options == original
                if fail:
                    raise RuntimeError("scope failed")

        if fail:
            with pytest.raises(RuntimeError, match="scope failed"):
                update_nested_scope()
        else:
            update_nested_scope()

        assert model.repo_opt_or_new() is inherited_options
        assert model.repo_opt_or_new() == original
        assert context.get_operator() == ("parent", True)


def test_option_setter_creates_options_without_inherited_value(option_case):
    setter, field, value, _ = option_case
    with context.use_context({}):
        setter(value)
        assert model.repo_opt_or_new() == replace(model.RepoOpt(), **{field: value})


def test_option_setter_isolates_inherited_async_tasks(option_case, inherited_options):
    setter, field, first_value, second_value = option_case
    original = replace(inherited_options)

    async def child(value):
        setter(value)
        await asyncio.sleep(0)
        return model.repo_opt_or_new()

    async def run():
        with context.use_context({model.CTX_KEY_REPO_OPT: inherited_options}):
            first, second = await asyncio.gather(child(first_value), child(second_value))
            assert first == replace(original, **{field: first_value})
            assert second == replace(original, **{field: second_value})
            assert first is not second
            assert model.repo_opt_or_new() is inherited_options
            assert inherited_options == original

    asyncio.run(run())
