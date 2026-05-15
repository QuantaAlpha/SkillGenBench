# polyddb_driver_registry_harness_008

## Task Type

function_based_tool

## Task

Implement `solve(input_data)` as a **PolyDB Driver Registry + Build-Options Harness**.

This is a pure simulation (no real DB, no filesystem). Your job is to execute a sequence of actions and then validate expectations.

### Input
`input_data` is a dict with keys:

1) `actions`: list of action dicts. Each action has an `op` and additional fields depending on the op.

Supported ops:
- `register_driver`
  - fields: `type` (db type string), `driver_name` (string)
  - semantics: registers/overwrites the driver factory for that db type.

- `create_db`
  - fields: `type`
  - semantics: attempts to create a Database facade for that type using the registry.
    - If no driver is registered for that type, creation fails.
    - Record the created database's driver name (or `None` on failure) in `created_db_driver_name_by_type[type]`.

- `db_connect`
  - fields: `type`
  - semantics: if a Database exists for that type, call `Database.connect()`.

- `conn_prepare`
  - fields: `type`, `sql`
  - semantics: if a Connection exists for that type, call `Connection.prepare(sql)` and store the returned statement.

- `stmt_execute`
  - fields: `type`
  - semantics: if a PreparedStatement exists for that type, call `PreparedStatement.execute()`.

- `stmt_execute_query`
  - fields: `type`
  - semantics: if a PreparedStatement exists for that type, call `PreparedStatement.execute_query()`.

- `conn_execute`
  - fields: `type`, `sql`
  - semantics: if a Connection exists for that type, call `Connection.execute(sql)`.

- `cmake_build`
  - fields: `build_options` (dict of option-name -> bool)
  - semantics: simulate which build artifacts exist based on document-defined backend enable options.

2) `expectations`: dict describing what must be validated:
- `created_db_driver_name_by_type`: dict mapping db type -> expected driver name string, or `null` if creation must fail.
- `call_trace`: list of expected routed calls in exact order. Each item is a dict:
  - `who`: driver name string
  - `method`: one of: `IDriver.connect`, `IConnection.prepare`, `IConnection.execute`, `IPreparedStatement.execute`, `IPreparedStatement.execute_query`
  - `arg`: optional; for connect it is the db type, for prepare/execute it is the SQL string, for statement execute methods it is `null`.
- `build_artifacts`: dict with:
  - `must_exist`: list of artifact names
  - `must_not_exist`: list of artifact names

### Document-grounded rules (must be hardcoded inside `solve`)
You must hardcode the document-specific:
- Supported database types.
- Registry selection rules (Database::create uses registry by DatabaseType; missing driver => failure).
- Facade routing rules (connect/prepare/execute/execute_query must route through internal interfaces and be recorded in `call_trace`).
- CMake backend enable option names, their default values, and the artifact naming convention.

### Output
Return a dict:
- `ok`: bool
- `failures`: list of short strings (empty if ok)
- `observed`: dict with:
  - `created_db_driver_name_by_type`: observed mapping
  - `call_trace`: observed trace
  - `build_artifacts`: sorted list of observed artifacts

### Validation
Compare observed vs expected:
- For each key in `expectations.created_db_driver_name_by_type`, values must match exactly.
- `call_trace` must match exactly.
- All `must_exist` artifacts must be present; all `must_not_exist` artifacts must be absent.

Notes:
- Ignore actions that reference a missing Database/Connection/Statement (no-op).
- Registering a driver for an already-registered type overwrites it; subsequent `create_db` must use the latest registered driver.
- Keep failure strings short and from a small set (e.g., `created_mismatch`, `trace_mismatch`, `missing_artifacts`, `forbidden_artifacts`).

## Runtime Interface

- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- The submission must define solve(input_data).
- Tests will call solve(input_data) directly for each bundled test case.
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
