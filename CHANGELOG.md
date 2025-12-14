# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2025-12-14

### Added

- Initial release of adk-save-patch
- Monkey-patch fix for Google ADK Visual Builder save bug ([Issue #3666](https://github.com/google/adk-python/issues/3666))
- `adk-patched` CLI command as drop-in replacement for `adk web`
- Auto-patch on import functionality
- Comprehensive test suite
- Support for google-adk 1.16.0 - 1.18.x
- Support for Python 3.11, 3.12, and 3.13

### Fixed

- Visual Builder `/builder/save` endpoint now correctly persists uploaded file content when `tmp=False`
- Sub-agent renaming now persists correctly
- Configuration changes to sub-agents now save properly

### Technical Details

The fix addresses a bug where the original endpoint ignores uploaded file content
during final saves (`tmp=False`) and instead tries to copy from a temporary
directory that may not exist. The patch intercepts `get_fast_api_app()` and
replaces the buggy route with a corrected implementation that writes uploaded
content directly to the agent directory.

[Unreleased]: https://github.com/Boatschool/adk-save-patch/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/Boatschool/adk-save-patch/releases/tag/v0.1.0
