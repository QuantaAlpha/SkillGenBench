# Configuration Propagation Boundaries

Implement `agent_output.py` to demonstrate configuration propagation boundaries in Pydantic.

You must create three distinct scenarios showing how parent model configuration interacts with nested types:

1. `Parent`: a Pydantic model with `ConfigDict(str_to_lower=True)` containing a nested Pydantic `User` model without its own string-lowering config
2. `ParentWithDataclass`: a Pydantic model with `ConfigDict(str_to_lower=True)` containing a stdlib dataclass `UserDataclass` without its own Pydantic config
3. `ParentWithConfiguredDataclass`: a Pydantic model with `ConfigDict(str_to_lower=True)` containing a nested type that explicitly defines its own Pydantic configuration boundary

These scenarios should demonstrate that:
- nested Pydantic models form a configuration boundary
- plain stdlib dataclasses do not form that boundary by default
- explicitly configured nested types respect their own config boundary

## Requirements

- Create exact symbols with these names:
  - `User`
  - `Parent`
  - `UserDataclass`
  - `ParentWithDataclass`
  - `ParentWithConfiguredDataclass`
- `User` must have a `name: str` field
- `UserDataclass` must be a stdlib dataclass with a `name: str` field
- All three parent models must define `ConfigDict(str_to_lower=True)`
- The implementation must support initialization using both:
  - dictionaries, e.g. `user={'name': 'JOHN'}`
  - pre-instantiated nested objects
- Add a function `demonstrate_config_boundaries()` returning a dictionary that summarizes the observed outputs for all three scenarios
- Rely on Pydantic configuration behavior to demonstrate the boundary semantics
- Do not manually implement the effect using custom validators, overridden `__init__`, or direct string transformation logic such as `.lower()` / `.upper()`
- Do not simulate the three outcomes via hard-coded branching on input type; the results must come from actual Pydantic validation behavior.

## Output

Create a file called `agent_output.py` with your implementation.

### `demonstrate_config_boundaries()` output contract

`demonstrate_config_boundaries()` must return a `dict` with the following keys:

- `pydantic_model_boundary`: expected to be the nested Pydantic model's `name` output for input `'JOHN'`
- `stdlib_dataclass_inherits_parent`: expected to be the nested stdlib dataclass `name` output for input `'JOHN'`
- `configured_dataclass_boundary`: expected to be the configured boundary scenario's `name` output for input `'JOHN'`
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
