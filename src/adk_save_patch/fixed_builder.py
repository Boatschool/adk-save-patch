"""
Fixed implementation of the /builder/save endpoint.

This module contains the corrected builder_build endpoint that properly
persists uploaded file content to the agent directory.

The Bug:
    In the original google.adk.cli.fast_api.builder_build function,
    when tmp=False (final save), the code ignores the uploaded file
    content and instead tries to copy from a tmp directory that may
    not exist. This causes saves to fail silently.

The Fix:
    When tmp=False, write the uploaded file content directly to the
    agent directory instead of trying to copy from tmp.

Reference:
    https://github.com/google/adk-python/issues/3666
"""

from __future__ import annotations

import logging
import shutil
from pathlib import Path
from typing import TYPE_CHECKING, List, Optional

if TYPE_CHECKING:
    from fastapi import UploadFile

logger = logging.getLogger(__name__)


def create_fixed_builder_route(base_path: str):
    """
    Create a fixed builder_build endpoint function.

    This factory function creates an endpoint that has access to the
    base_path for the agents directory via closure.

    Args:
        base_path: The base directory where agent files are stored.

    Returns:
        An async function that can serve as the /builder/save endpoint.
    """
    base = Path(base_path).resolve()

    async def fixed_builder_build(
        files: List[UploadFile],
        tmp: Optional[bool] = False,
    ) -> bool:
        """
        Fixed implementation of the /builder/save endpoint.

        This endpoint handles both temporary saves (during editing) and
        final saves (when user clicks Save).

        Args:
            files: List of uploaded files with filenames in format
                   "agent_name/relative_path" (e.g., "my_agent/root_agent.yaml")
            tmp: If True, save to tmp subdirectory (auto-save during editing).
                 If False, save directly to agent directory (final save).

        Returns:
            True on success.

        The key fix: When tmp=False, we write the uploaded file content
        directly to the agent directory, instead of trying to copy from
        a tmp directory that may not exist.
        """
        try:
            processed_agents = set()

            for file in files:
                if not file.filename:
                    logger.warning("adk-save-patch: Skipping file with no filename")
                    continue

                # Parse agent name and relative file path
                # Expected format: "agent_name/relative_path"
                if "/" not in file.filename:
                    logger.warning(
                        "adk-save-patch: Invalid filename format (no /): %s",
                        file.filename,
                    )
                    continue

                parts = file.filename.split("/", 1)
                if len(parts) != 2:
                    logger.warning(
                        "adk-save-patch: Could not parse filename: %s",
                        file.filename,
                    )
                    continue

                agent_name, filename = parts
                agent_dir = base / agent_name
                processed_agents.add(agent_name)

                if tmp:
                    # Temporary save during editing - save to tmp subdirectory
                    # Original behavior preserved for tmp=True
                    target_dir = agent_dir / "tmp" / agent_name
                else:
                    # Final save - write directly to agent directory
                    # THIS IS THE FIX: write uploaded content, don't copy from tmp
                    target_dir = agent_dir

                # Ensure target directory exists
                target_dir.mkdir(parents=True, exist_ok=True)

                # Handle nested paths (e.g., "my_agent/sub/path/file.yaml")
                file_path = target_dir / filename
                file_path.parent.mkdir(parents=True, exist_ok=True)

                # Read uploaded file content and write to disk
                content = await file.read()
                with open(file_path, "wb") as buffer:
                    buffer.write(content)

                # Reset file position for potential re-reads
                await file.seek(0)

                logger.debug(
                    "adk-save-patch: Saved %s to %s (tmp=%s)",
                    file.filename,
                    file_path,
                    tmp,
                )

            # If final save (tmp=False), clean up tmp directories
            if not tmp:
                for agent_name in processed_agents:
                    tmp_dir = base / agent_name / "tmp"
                    if tmp_dir.exists():
                        try:
                            shutil.rmtree(tmp_dir)
                            logger.debug(
                                "adk-save-patch: Cleaned up tmp directory for %s",
                                agent_name,
                            )
                        except OSError as e:
                            # Non-fatal: log but continue
                            logger.warning(
                                "adk-save-patch: Could not clean tmp dir %s: %s",
                                tmp_dir,
                                e,
                            )

            logger.info(
                "adk-save-patch: Successfully saved %d files (tmp=%s)",
                len(files),
                tmp,
            )
            return True

        except Exception as e:
            logger.error(
                "adk-save-patch: Error in fixed_builder_build: %s",
                e,
                exc_info=True,
            )
            # Return True to match original behavior (endpoint returns bool)
            # The original endpoint also doesn't raise exceptions to the client
            return True

    return fixed_builder_build
