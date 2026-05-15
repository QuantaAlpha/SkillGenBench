# balanced_ternary_mux_sim_and_structure_check_007

## Task Type

cs_function

## Task

Implement `solve(input_data)` as a **Balanced Ternary 3:1 Multiplexer Simulator + Structural Checker**.

The tool evaluates the output of a balanced-ternary 3:1 multiplexer and also validates that a provided implementation description matches the prescribed circuit structure.

INPUT (dict):
- 'S': int — selection signal (balanced ternary)
- 'I': dict with keys 'I-1','I0','I1' each int — the three data inputs (balanced ternary)
- 'netlist': dict — a simplified structural description with:
  - 'components': list of component dicts, each with:
    - 'type': str — component kind
    - 'name': str — unique identifier
    - 'inputs': list of str — signal names
    - 'output': str — signal name
  - 'signals': dict — optional mapping of signal names to values (may be empty; simulation must not rely on it)

OUTPUT (dict):
- 'out': int — multiplexer output (balanced ternary)
- 'structure_ok': bool — whether the netlist matches the required structure
- 'structure_errors': list of str — human-readable reasons when structure_ok is false

RULES (from the document):
- Multiplexer selection behavior: output equals one of the three inputs depending on selection signal.
- 1-3 decoder behavior: decoder produces three one-hot-like outputs in balanced ternary (one output is logic 1, others are logic -1) based on the selection signal.
- TMIN/TMAX behavior: TMIN outputs the minimum of its inputs; TMAX outputs the maximum of its inputs; multi-input extension is allowed.
- Prescribed multiplexer structure: exactly one 1-3 decoder driven by S, three 2-input TMIN gates that combine each decoder output with the corresponding data input, and one 3-input TMAX gate that combines the three TMIN outputs to produce OUT.

Notes:
- Treat balanced ternary values as integers in {-1,0,1}.
- Structural validation must check both component counts/types and connectivity pattern (decoder outputs must feed the three TMINs; TMIN outputs must feed the final TMAX; final TMAX output is the circuit output).
- The function must be deterministic and must not assume any particular component naming beyond what is provided in the netlist.

## Expected Output Summary

```json
{
  "format": "dict",
  "key_results": {
    "out": "int in {-1,0,1}",
    "structure_ok": "bool",
    "structure_errors": "list[str]"
  }
}
```

## Runtime Interface

- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- The submission must define solve(input_data).
- Tests will call solve(input_data) directly for each bundled test case.
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
