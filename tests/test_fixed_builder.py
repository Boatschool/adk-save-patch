"""
Unit tests for the fixed_builder module.

Tests the corrected builder_build endpoint implementation
that properly persists uploaded file content.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from adk_save_patch.fixed_builder import create_fixed_builder_route


class TestCreateFixedBuilderRoute:
    """Tests for create_fixed_builder_route factory function."""

    def test_returns_callable(self, temp_agents_dir: Path) -> None:
        """Test that factory returns a callable endpoint."""
        endpoint = create_fixed_builder_route(str(temp_agents_dir))
        assert callable(endpoint)

    @pytest.mark.asyncio
    async def test_final_save_writes_to_main_directory(
        self, temp_agents_dir: Path
    ) -> None:
        """Test that tmp=False writes directly to agent directory."""
        # Create mock UploadFile
        mock_file = MagicMock()
        mock_file.filename = "test_agent/root_agent.yaml"
        content = b"name: test_agent\nmodel: gemini-2.5-flash"
        mock_file.read = AsyncMock(return_value=content)
        mock_file.seek = AsyncMock()

        endpoint = create_fixed_builder_route(str(temp_agents_dir))
        result = await endpoint(files=[mock_file], tmp=False)

        assert result is True
        expected_file = temp_agents_dir / "test_agent" / "root_agent.yaml"
        assert expected_file.exists()
        assert expected_file.read_bytes() == content

    @pytest.mark.asyncio
    async def test_tmp_save_writes_to_tmp_directory(
        self, temp_agents_dir: Path
    ) -> None:
        """Test that tmp=True writes to tmp subdirectory."""
        mock_file = MagicMock()
        mock_file.filename = "test_agent/root_agent.yaml"
        content = b"temporary content"
        mock_file.read = AsyncMock(return_value=content)
        mock_file.seek = AsyncMock()

        endpoint = create_fixed_builder_route(str(temp_agents_dir))
        result = await endpoint(files=[mock_file], tmp=True)

        assert result is True
        expected_file = (
            temp_agents_dir / "test_agent" / "tmp" / "test_agent" / "root_agent.yaml"
        )
        assert expected_file.exists()
        assert expected_file.read_bytes() == content

    @pytest.mark.asyncio
    async def test_final_save_cleans_up_tmp_directory(
        self, temp_agents_dir: Path
    ) -> None:
        """Test that tmp=False cleans up tmp directory after save."""
        # First, create a tmp save
        mock_file = MagicMock()
        mock_file.filename = "test_agent/root_agent.yaml"
        mock_file.read = AsyncMock(return_value=b"tmp content")
        mock_file.seek = AsyncMock()

        endpoint = create_fixed_builder_route(str(temp_agents_dir))
        await endpoint(files=[mock_file], tmp=True)

        # Verify tmp directory exists
        tmp_dir = temp_agents_dir / "test_agent" / "tmp"
        assert tmp_dir.exists()

        # Now do a final save
        mock_file.read = AsyncMock(return_value=b"final content")
        await endpoint(files=[mock_file], tmp=False)

        # Verify tmp directory is cleaned up
        assert not tmp_dir.exists()

    @pytest.mark.asyncio
    async def test_handles_nested_file_paths(self, temp_agents_dir: Path) -> None:
        """Test handling of nested file paths like 'agent/sub/path/file.yaml'."""
        mock_file = MagicMock()
        mock_file.filename = "test_agent/subdir/nested/config.yaml"
        content = b"nested content"
        mock_file.read = AsyncMock(return_value=content)
        mock_file.seek = AsyncMock()

        endpoint = create_fixed_builder_route(str(temp_agents_dir))
        result = await endpoint(files=[mock_file], tmp=False)

        assert result is True
        expected_file = (
            temp_agents_dir / "test_agent" / "subdir" / "nested" / "config.yaml"
        )
        assert expected_file.exists()
        assert expected_file.read_bytes() == content

    @pytest.mark.asyncio
    async def test_handles_multiple_files(self, temp_agents_dir: Path) -> None:
        """Test saving multiple files at once."""
        files = []
        for name in ["root_agent.yaml", "helper.yaml", "config.json"]:
            mock_file = MagicMock()
            mock_file.filename = f"test_agent/{name}"
            mock_file.read = AsyncMock(return_value=f"content of {name}".encode())
            mock_file.seek = AsyncMock()
            files.append(mock_file)

        endpoint = create_fixed_builder_route(str(temp_agents_dir))
        result = await endpoint(files=files, tmp=False)

        assert result is True
        for name in ["root_agent.yaml", "helper.yaml", "config.json"]:
            expected_file = temp_agents_dir / "test_agent" / name
            assert expected_file.exists()

    @pytest.mark.asyncio
    async def test_handles_empty_filename(self, temp_agents_dir: Path) -> None:
        """Test graceful handling of files with no filename."""
        mock_file = MagicMock()
        mock_file.filename = None

        endpoint = create_fixed_builder_route(str(temp_agents_dir))
        result = await endpoint(files=[mock_file], tmp=False)

        # Should succeed but not create any files
        assert result is True

    @pytest.mark.asyncio
    async def test_handles_invalid_filename_format(
        self, temp_agents_dir: Path
    ) -> None:
        """Test graceful handling of filenames without '/'."""
        mock_file = MagicMock()
        mock_file.filename = "no_slash_in_name.yaml"

        endpoint = create_fixed_builder_route(str(temp_agents_dir))
        result = await endpoint(files=[mock_file], tmp=False)

        # Should succeed but not create any files
        assert result is True

    @pytest.mark.asyncio
    async def test_resets_file_position_after_read(
        self, temp_agents_dir: Path
    ) -> None:
        """Test that file position is reset after reading."""
        mock_file = MagicMock()
        mock_file.filename = "test_agent/root_agent.yaml"
        mock_file.read = AsyncMock(return_value=b"content")
        mock_file.seek = AsyncMock()

        endpoint = create_fixed_builder_route(str(temp_agents_dir))
        await endpoint(files=[mock_file], tmp=False)

        # Verify seek(0) was called
        mock_file.seek.assert_called_with(0)


class TestSubAgentSaveScenarios:
    """Test scenarios specific to sub-agent saving."""

    @pytest.mark.asyncio
    async def test_save_main_agent_with_subagents(
        self, temp_agents_dir: Path
    ) -> None:
        """Test saving a main agent with sub-agent files."""
        files = []

        # Main agent
        main = MagicMock()
        main.filename = "router_agent/root_agent.yaml"
        main.read = AsyncMock(
            return_value=b"name: router\nsub_agents:\n  - helper"
        )
        main.seek = AsyncMock()
        files.append(main)

        # Sub-agent
        sub = MagicMock()
        sub.filename = "router_agent/helper.yaml"
        sub.read = AsyncMock(return_value=b"name: helper\nmodel: gemini-2.5-flash")
        sub.seek = AsyncMock()
        files.append(sub)

        endpoint = create_fixed_builder_route(str(temp_agents_dir))
        result = await endpoint(files=files, tmp=False)

        assert result is True
        assert (temp_agents_dir / "router_agent" / "root_agent.yaml").exists()
        assert (temp_agents_dir / "router_agent" / "helper.yaml").exists()

    @pytest.mark.asyncio
    async def test_renamed_subagent_saves_correctly(
        self, temp_agents_dir: Path
    ) -> None:
        """Test that renamed sub-agents are saved with new names."""
        # Simulate renaming sub-agent from "old_helper" to "new_helper"
        mock_file = MagicMock()
        mock_file.filename = "router_agent/new_helper.yaml"
        mock_file.read = AsyncMock(
            return_value=b"name: new_helper\nmodel: gemini-2.5-flash"
        )
        mock_file.seek = AsyncMock()

        endpoint = create_fixed_builder_route(str(temp_agents_dir))
        result = await endpoint(files=[mock_file], tmp=False)

        assert result is True
        # The new file should exist
        new_file = temp_agents_dir / "router_agent" / "new_helper.yaml"
        assert new_file.exists()
        assert b"new_helper" in new_file.read_bytes()
