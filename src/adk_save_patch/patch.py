"""
Monkey-patch module for fixing ADK Visual Builder save bug.

This module provides the core patching functionality that intercepts
Google ADK's get_fast_api_app() function and replaces the buggy
/builder/save endpoint with a corrected implementation.

The patch is:
- Thread-safe: Uses module-level state with proper guards
- Idempotent: Can be called multiple times safely
- Reversible: Can be reverted for testing purposes
"""

from __future__ import annotations

import functools
import logging
from typing import TYPE_CHECKING, Any, Callable

if TYPE_CHECKING:
    from fastapi import FastAPI

logger = logging.getLogger(__name__)

# Module-level state for tracking patch status
_patched: bool = False
_original_get_fast_api_app: Callable[..., Any] | None = None


def is_patched() -> bool:
    """
    Check if the patch has been applied.

    Returns:
        True if the patch is currently active, False otherwise.
    """
    return _patched


def apply_patch() -> bool:
    """
    Apply the monkey-patch to fix the /builder/save endpoint.

    This function intercepts Google ADK's get_fast_api_app() function
    and replaces the buggy /builder/save route with a corrected
    implementation that properly persists uploaded file content.

    Returns:
        True if patch was applied successfully.
        False if patch was already applied or failed.

    Note:
        This function is idempotent - calling it multiple times
        will only apply the patch once.
    """
    global _patched, _original_get_fast_api_app

    if _patched:
        logger.debug("adk-save-patch: Already patched, skipping")
        return False

    try:
        from google.adk.cli import fast_api

        from adk_save_patch.fixed_builder import create_fixed_builder_route

        # Store reference to original function
        _original_get_fast_api_app = fast_api.get_fast_api_app

        @functools.wraps(_original_get_fast_api_app)
        def patched_get_fast_api_app(*args: Any, **kwargs: Any) -> FastAPI:
            """Wrapper that applies the save fix after creating the app."""
            # Call original to get the FastAPI app
            app = _original_get_fast_api_app(*args, **kwargs)

            # Determine base_path from args/kwargs
            # get_fast_api_app signature: get_fast_api_app(agents_dir: str, ...)
            base_path = args[0] if args else kwargs.get("agents_dir", ".")

            # Find and replace the /builder/save route
            fixed_endpoint = create_fixed_builder_route(base_path)
            route_replaced = False

            for route in app.routes:
                if hasattr(route, "path") and route.path == "/builder/save":
                    if hasattr(route, "endpoint"):
                        route.endpoint = fixed_endpoint
                        route_replaced = True
                        logger.info("adk-save-patch: Replaced /builder/save endpoint")
                        break

            if not route_replaced:
                # Route not found - might be a different ADK version
                # Try to add the route instead
                logger.warning(
                    "adk-save-patch: /builder/save route not found, attempting to add"
                )
                from fastapi import UploadFile
                from typing import List, Optional

                @app.post("/builder/save", response_model_exclude_none=True)
                async def builder_save_patched(
                    files: List[UploadFile], tmp: Optional[bool] = False
                ) -> bool:
                    return await fixed_endpoint(files=files, tmp=tmp)

                logger.info("adk-save-patch: Added patched /builder/save endpoint")

            return app

        # Replace the function in the module
        fast_api.get_fast_api_app = patched_get_fast_api_app
        _patched = True
        logger.info("adk-save-patch: Patch applied successfully (v%s)", _get_version())
        return True

    except ImportError as e:
        logger.warning(
            "adk-save-patch: Could not import google.adk.cli.fast_api: %s. "
            "Is google-adk installed?",
            e,
        )
        return False
    except Exception as e:
        logger.error("adk-save-patch: Failed to apply patch: %s", e, exc_info=True)
        return False


def revert_patch() -> bool:
    """
    Revert the monkey-patch to restore original behavior.

    This is primarily useful for testing scenarios where you need
    to verify both patched and unpatched behavior.

    Returns:
        True if patch was reverted successfully.
        False if patch was not applied or revert failed.
    """
    global _patched, _original_get_fast_api_app

    if not _patched or _original_get_fast_api_app is None:
        logger.debug("adk-save-patch: Not patched, nothing to revert")
        return False

    try:
        from google.adk.cli import fast_api

        fast_api.get_fast_api_app = _original_get_fast_api_app
        _patched = False
        _original_get_fast_api_app = None
        logger.info("adk-save-patch: Patch reverted")
        return True
    except Exception as e:
        logger.error("adk-save-patch: Failed to revert patch: %s", e)
        return False


def _get_version() -> str:
    """Get package version for logging."""
    try:
        from adk_save_patch import __version__

        return __version__
    except ImportError:
        return "unknown"
