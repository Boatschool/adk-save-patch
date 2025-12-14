"""
adk-save-patch: Fix for Google ADK Visual Builder save bug (Issue #3666)

This package patches the Google ADK Visual Builder to fix a critical bug where
clicking "Save" does not persist changes to agent configurations.

Usage:
    # Option 1: Auto-patch on import (recommended)
    import adk_save_patch  # Patch is automatically applied

    # Option 2: Use the CLI wrapper
    # $ adk-patched web ./agents --port 8000

    # Option 3: Manual patch application
    from adk_save_patch import apply_patch
    apply_patch()

The Bug (GitHub Issue #3666):
    In Google ADK's Visual Builder, the POST /builder/save endpoint has a flaw
    where tmp=False saves ignore uploaded file content and try to copy from
    a non-existent tmp directory, causing saves to fail silently.

The Fix:
    This patch intercepts the endpoint and correctly writes uploaded file
    content directly to the agent directory when tmp=False.

For more information:
    https://github.com/google/adk-python/issues/3666
"""

__version__ = "0.1.0"
__author__ = "GraymatterLab"

from adk_save_patch.patch import apply_patch, is_patched, revert_patch

# Auto-apply patch on import
_auto_applied = apply_patch()

__all__ = [
    "apply_patch",
    "is_patched",
    "revert_patch",
    "__version__",
]
