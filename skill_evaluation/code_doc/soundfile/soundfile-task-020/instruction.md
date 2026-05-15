# Validate seekability requirements for Python file-like objects in soundfile

Implement a demonstration of how python-soundfile handles Python file-like objects that do not provide seeking support.

## Requirements

1. Create a custom binary file-like object that supports reading and writing bytes but intentionally does NOT provide `seek()` and `tell()`.
2. Attempt to open that object with `soundfile.SoundFile` in write mode using a valid audio configuration.
3. Verify, with actual runtime behavior, that opening such an object is rejected.
4. Capture and return:
   - whether opening failed
   - the exception type
   - the exception message
5. Also document which soundfile operations require seekability by extracting evidence from the installed `soundfile` implementation or its documentation.
6. Your documentation must specifically cover:
   - that Python file-like objects are expected to provide `seek()` and `tell()`
   - that `read(..., start=...)` with non-zero `start` requires a seekable file
   - that reading with unspecified frame count on a non-seekable file is not allowed

## Output

Create a file called `agent_output.py`.

Your implementation must expose a function `main()` that returns a dictionary with at least these keys:

- `open_failed_without_seek_tell`
- `open_exception_type`
- `open_exception_message`
- `source_confirms_seek_tell_required`
- `source_confirms_start_requires_seekable`
- `source_confirms_frames_required_for_non_seekable`
- `documentation`

The value of `documentation` should be a human-readable string summarizing the findings.
## Runtime Interface

- Inputs directory: /workspace/input
- Documentation context directory: /workspace/docs
- Skill assets directory: /workspace/skill
- Final submission file: /workspace/agent_output.py
- Tests run from /workspace/tests/test.sh with TEST_ROOT_DIR=/workspace.
