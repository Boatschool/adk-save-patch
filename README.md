# adk-save-patch

Fix for Google ADK Visual Builder save bug ([Issue #3666](https://github.com/google/adk-python/issues/3666))

## The Problem

The Google ADK Visual Builder has a critical bug where clicking "Save" does not persist changes. Sub-agent modifications, renaming, and configuration changes are lost after saving, even though POST requests return 200 OK status.

**Affected versions:** google-adk 1.16.0 - 1.21.x (and likely future versions until Google fixes Issue #3666)

## Installation

```bash
pip install git+https://github.com/Boatschool/adk-save-patch.git
```

## Usage

### Option 1: CLI Wrapper (Recommended)

Use `adk-patched` as a drop-in replacement for `adk`:

```bash
# Start Visual Builder with the fix
adk-patched web ./agents

# Start on a specific port
adk-patched web ./agents --port 8080

# Show version info
adk-patched --version
```

### Option 2: Auto-Patch on Import

Simply import the package before using ADK:

```python
import adk_save_patch  # Patch is automatically applied

# Now use ADK normally
from google.adk.cli import main
main.web(["./agents"])
```

### Option 3: Manual Patch Application

```python
from adk_save_patch import apply_patch, is_patched

# Apply the patch
apply_patch()

# Check if patched
print(f"Patch applied: {is_patched()}")
```

## How It Works

The patch uses monkey-patching to intercept Google ADK's `get_fast_api_app()` function and replace the buggy `/builder/save` endpoint with a corrected implementation.

**The Bug:** In the original endpoint, when `tmp=False` (final save), the uploaded file content is ignored. Instead, the code tries to copy from a tmp directory that may not exist.

**The Fix:** When `tmp=False`, write the uploaded file content directly to the agent directory.

```python
# Before (buggy): Ignores uploaded content, copies from tmp
if not tmp:
    source_dir = os.path.join(agent_dir, "tmp/" + agent_name)
    for item in os.listdir(source_dir):  # Fails if tmp doesn't exist
        ...

# After (fixed): Writes uploaded content directly
if not tmp:
    target_dir = agent_dir  # Write directly to main directory
    content = await file.read()
    with open(file_path, "wb") as buffer:
        buffer.write(content)
```

## Compatibility

| adk-save-patch | google-adk | Python |
|----------------|------------|--------|
| 0.1.x | 1.16.0 - 1.21.x | 3.11+ |

> **Note:** The bug remains unfixed as of google-adk 1.21.0 (December 2024). This patch will continue to work until Google merges a fix for [Issue #3666](https://github.com/google/adk-python/issues/3666).

## Development

```bash
# Clone the repository
git clone https://github.com/Boatschool/adk-save-patch.git
cd adk-save-patch

# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest -v

# Run linting
ruff check .

# Run type checking
mypy src/
```

## Testing

The package includes comprehensive tests:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src/adk_save_patch --cov-report=html
```

### Manual Testing Checklist

1. Start patched builder: `adk-patched web ./agents`
2. Open Visual Builder: `http://localhost:8000/dev-ui`
3. Test scenarios:
   - [ ] Create new agent, save, refresh - verify persisted
   - [ ] Modify agent description, save, refresh - verify persisted
   - [ ] Add sub-agent, save, refresh - verify persisted
   - [ ] Rename sub-agent, save, refresh - verify persisted
   - [ ] Modify sub-agent config, save, refresh - verify persisted

## Contributing

We welcome contributions! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests: `pytest`
5. Submit a pull request

## License

Apache-2.0 - See [LICENSE](LICENSE) for details.

## Related Links

- [GitHub Issue #3666](https://github.com/google/adk-python/issues/3666) - Original bug report
- [Google ADK Documentation](https://google.github.io/adk-docs/)
- [GraymatterLab](https://graymatterlab.com)

## Acknowledgments

This fix was developed by GraymatterLab to support the ADK workshop training platform. We plan to contribute this fix upstream to the Google ADK project once validated.
