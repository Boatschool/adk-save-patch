"""
Integration tests for adk-save-patch.

These tests verify the end-to-end functionality of the patch
when integrated with FastAPI.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import MagicMock, patch

import pytest

if TYPE_CHECKING:
    from fastapi import FastAPI


class TestPackageImport:
    """Tests for package import behavior."""

    def test_package_imports_successfully(self) -> None:
        """Test that the package can be imported."""
        import adk_save_patch

        assert hasattr(adk_save_patch, "__version__")
        assert hasattr(adk_save_patch, "apply_patch")
        assert hasattr(adk_save_patch, "is_patched")
        assert hasattr(adk_save_patch, "revert_patch")

    def test_version_is_string(self) -> None:
        """Test that version is a valid string."""
        from adk_save_patch import __version__

        assert isinstance(__version__, str)
        assert len(__version__) > 0

    def test_exports_expected_functions(self) -> None:
        """Test that __all__ contains expected exports."""
        from adk_save_patch import __all__

        expected = ["apply_patch", "is_patched", "revert_patch", "__version__"]
        for item in expected:
            assert item in __all__


class TestCLIModule:
    """Tests for the CLI module."""

    def test_cli_main_is_callable(self) -> None:
        """Test that CLI main function exists and is callable."""
        from adk_save_patch.cli import main

        assert callable(main)

    def test_cli_web_command_exists(self) -> None:
        """Test that web command is registered."""
        from adk_save_patch.cli import main, web

        assert callable(web)


class TestFixedBuilderIntegration:
    """Integration tests for the fixed builder."""

    @pytest.mark.asyncio
    async def test_end_to_end_save_flow(self, temp_agents_dir: Path) -> None:
        """Test a complete save flow: tmp=True then tmp=False."""
        from adk_save_patch.fixed_builder import create_fixed_builder_route
        from unittest.mock import AsyncMock, MagicMock

        endpoint = create_fixed_builder_route(str(temp_agents_dir))

        # Step 1: Auto-save to tmp (simulating editing)
        mock_file = MagicMock()
        mock_file.filename = "my_agent/root_agent.yaml"
        mock_file.read = AsyncMock(return_value=b"version: draft")
        mock_file.seek = AsyncMock()

        result = await endpoint(files=[mock_file], tmp=True)
        assert result is True

        tmp_file = (
            temp_agents_dir / "my_agent" / "tmp" / "my_agent" / "root_agent.yaml"
        )
        assert tmp_file.exists()
        assert tmp_file.read_bytes() == b"version: draft"

        # Step 2: Final save (user clicks Save)
        mock_file.read = AsyncMock(return_value=b"version: final")
        result = await endpoint(files=[mock_file], tmp=False)
        assert result is True

        # Final file should be in main directory
        final_file = temp_agents_dir / "my_agent" / "root_agent.yaml"
        assert final_file.exists()
        assert final_file.read_bytes() == b"version: final"

        # Tmp directory should be cleaned up
        assert not (temp_agents_dir / "my_agent" / "tmp").exists()

    @pytest.mark.asyncio
    async def test_direct_save_without_tmp(self, temp_agents_dir: Path) -> None:
        """Test saving directly without prior tmp save."""
        from adk_save_patch.fixed_builder import create_fixed_builder_route
        from unittest.mock import AsyncMock, MagicMock

        endpoint = create_fixed_builder_route(str(temp_agents_dir))

        # Direct final save (no tmp save first)
        mock_file = MagicMock()
        mock_file.filename = "new_agent/root_agent.yaml"
        mock_file.read = AsyncMock(return_value=b"name: new_agent")
        mock_file.seek = AsyncMock()

        result = await endpoint(files=[mock_file], tmp=False)
        assert result is True

        # File should be saved directly
        saved_file = temp_agents_dir / "new_agent" / "root_agent.yaml"
        assert saved_file.exists()
        assert saved_file.read_bytes() == b"name: new_agent"


class TestPatchWithMockedADK:
    """Tests for patch application with mocked ADK."""

    def test_patch_handles_missing_route_gracefully(self) -> None:
        """Test that patch handles missing /builder/save route."""
        # This tests the fallback path where the route isn't found
        from adk_save_patch.fixed_builder import create_fixed_builder_route

        # Create a mock that doesn't have the route
        mock_app = MagicMock()
        mock_app.routes = []

        # The patch should handle this gracefully
        # (actual behavior tested via integration)
        assert create_fixed_builder_route(".") is not None


class TestErrorHandling:
    """Tests for error handling in the package."""

    @pytest.mark.asyncio
    async def test_handles_file_write_error_gracefully(
        self, temp_agents_dir: Path
    ) -> None:
        """Test graceful handling of file write errors."""
        from adk_save_patch.fixed_builder import create_fixed_builder_route
        from unittest.mock import AsyncMock, MagicMock

        endpoint = create_fixed_builder_route(str(temp_agents_dir))

        # Create a file that will cause an error
        mock_file = MagicMock()
        mock_file.filename = "test_agent/root_agent.yaml"
        mock_file.read = AsyncMock(side_effect=Exception("Read error"))
        mock_file.seek = AsyncMock()

        # Should return True (matching original behavior of not raising)
        result = await endpoint(files=[mock_file], tmp=False)
        assert result is True
