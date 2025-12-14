"""
Pytest configuration and fixtures for adk-save-patch tests.
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import AsyncGenerator, Generator
from unittest.mock import AsyncMock, MagicMock

import pytest


@pytest.fixture
def temp_agents_dir() -> Generator[Path, None, None]:
    """Create a temporary directory for test agents."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def mock_upload_file() -> MagicMock:
    """Create a mock UploadFile for testing."""
    mock = MagicMock()
    mock.filename = "test_agent/root_agent.yaml"
    mock.read = AsyncMock(return_value=b"name: test_agent\nmodel: gemini-2.5-flash")
    mock.seek = AsyncMock()
    return mock


@pytest.fixture
def mock_upload_files(mock_upload_file: MagicMock) -> list:
    """Create a list of mock UploadFiles."""
    return [mock_upload_file]


@pytest.fixture
def sample_agent_yaml() -> bytes:
    """Sample agent YAML content."""
    return b"""name: sample_agent
model: gemini-2.5-flash
description: A sample agent for testing
instruction: You are a helpful assistant.
"""


@pytest.fixture
def sample_subagent_yaml() -> bytes:
    """Sample sub-agent YAML content."""
    return b"""name: helper_agent
model: gemini-2.5-flash
description: A helper sub-agent
instruction: You assist the main agent.
"""


@pytest.fixture(autouse=True)
def reset_patch_state() -> Generator[None, None, None]:
    """Reset patch state before each test."""
    import adk_save_patch.patch as patch_module

    # Store original state
    original_patched = patch_module._patched
    original_func = patch_module._original_get_fast_api_app

    yield

    # Restore original state after test
    patch_module._patched = original_patched
    patch_module._original_get_fast_api_app = original_func
