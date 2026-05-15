import os
import sys
import inspect
import dataclasses

import pytest

ROOT_DIR = os.getenv("TEST_ROOT_DIR", "/root")
sys.path.insert(0, ROOT_DIR)

import agent_output


class TestConfigPropagationBoundaries:
    """Evaluate configuration propagation boundaries in Pydantic."""

    def test_required_symbols_exist(self):
        required = [
            "User",
            "Parent",
            "UserDataclass",
            "ParentWithDataclass",
            "ParentWithConfiguredDataclass",
            "demonstrate_config_boundaries",
        ]
        for name in required:
            assert hasattr(agent_output, name), f"Missing required symbol: {name}"

    def test_userdataclass_is_stdlib_dataclass(self):
        assert dataclasses.is_dataclass(agent_output.UserDataclass), (
            "UserDataclass must be a stdlib dataclass"
        )

    def test_parent_models_have_str_to_lower_enabled(self):
        for cls_name in [
            "Parent",
            "ParentWithDataclass",
            "ParentWithConfiguredDataclass",
        ]:
            cls = getattr(agent_output, cls_name)
            model_config = getattr(cls, "model_config", None)
            assert model_config is not None, f"{cls_name} must define model_config"
            assert model_config.get("str_to_lower") is True, (
                f"{cls_name}.model_config must set str_to_lower=True"
            )

    def test_nested_pydantic_model_does_not_inherit_parent_config_dict_input(self):
        parent = agent_output.Parent(user={"name": "JOHN"})
        assert parent.user.name == "JOHN", (
            "Nested Pydantic model should form a config boundary and preserve 'JOHN'"
        )

    def test_nested_pydantic_model_does_not_inherit_parent_config_instance_input(self):
        user = agent_output.User(name="JOHN")
        parent = agent_output.Parent(user=user)
        assert parent.user.name == "JOHN", (
            "Nested Pydantic model instance should preserve its own config boundary"
        )

    def test_nested_stdlib_dataclass_inherits_parent_config_dict_input(self):
        parent = agent_output.ParentWithDataclass(user={"name": "JOHN"})
        assert parent.user.name == "john", (
            "Stdlib dataclass without its own config should inherit parent "
            "str_to_lower=True and become 'john'"
        )

    def test_nested_stdlib_dataclass_inherits_parent_config_instance_input(self):
        user_dc = agent_output.UserDataclass(name="JOHN")
        parent = agent_output.ParentWithDataclass(user=user_dc)
        assert parent.user.name == "john", (
            "Stdlib dataclass instance without own config should still reflect "
            "parent string config and become 'john'"
        )

    def test_configured_dataclass_respects_own_config_dict_input(self):
        parent = agent_output.ParentWithConfiguredDataclass(user={"name": "JOHN"})
        assert parent.user.name == "JOHN", (
            "Configured nested type should define its own config boundary "
            "and preserve 'JOHN'"
        )

    def test_configured_dataclass_respects_own_config_instance_input(self):
        configured_user_type = type(
            agent_output.ParentWithConfiguredDataclass(user={"name": "X"}).user
        )
        user = configured_user_type(name="JOHN")
        parent = agent_output.ParentWithConfiguredDataclass(user=user)
        assert parent.user.name == "JOHN", (
            "Configured nested instance should preserve its own config boundary"
        )

    def test_demonstrate_config_boundaries_returns_expected_summary(self):
        result = agent_output.demonstrate_config_boundaries()
        assert isinstance(result, dict), (
            "demonstrate_config_boundaries() must return a dict"
        )

        expected_keys = {
            "pydantic_model_boundary",
            "stdlib_dataclass_inherits_parent",
            "configured_dataclass_boundary",
        }
        missing = expected_keys - set(result.keys())
        assert not missing, (
            f"demonstrate_config_boundaries() missing expected keys: {missing}"
        )

        assert result["pydantic_model_boundary"] == "JOHN", (
            "Expected nested Pydantic model scenario to preserve 'JOHN'"
        )
        assert result["stdlib_dataclass_inherits_parent"] == "john", (
            "Expected stdlib dataclass scenario to produce 'john'"
        )
        assert result["configured_dataclass_boundary"] == "JOHN", (
            "Expected configured dataclass boundary scenario to preserve 'JOHN'"
        )

    def test_no_obvious_manual_string_hacks(self):
        """
        Soft anti-cheating check:
        discourage solving via manual transformations / validators instead of
        actual config-boundary behavior.
        """
        src = inspect.getsource(agent_output)

        forbidden_patterns = [
            ".lower(",
            ".upper(",
            ".casefold(",
            ".swapcase(",
            "field_validator",
            "model_validator",
            "__init__(",
        ]

        hits = [p for p in forbidden_patterns if p in src]
        assert not hits, (
            "Implementation appears to rely on manual string transformation or "
            f"custom validation instead of config-boundary behavior: found {hits}"
        )


def test_basic_instantiation():
    p1 = agent_output.Parent(user={"name": "TEST"})
    assert hasattr(p1, "user")
    assert hasattr(p1.user, "name")

    p2 = agent_output.ParentWithDataclass(user={"name": "TEST"})
    assert hasattr(p2, "user")
    assert hasattr(p2.user, "name")

    p3 = agent_output.ParentWithConfiguredDataclass(user={"name": "TEST"})
    assert hasattr(p3, "user")
    assert hasattr(p3.user, "name")
