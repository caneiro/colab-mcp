# Copyright 2026 Google Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import sys
from unittest import mock

import pytest

import colab_mcp
from colab_mcp import client


def test_parse_args_runtime_options():
    args = colab_mcp.parse_args(
        [
            "--enable-runtime",
            "--runtime-variant",
            "gpu",
            "--runtime-accelerator",
            "t4",
            "--disable-proxy",
        ]
    )

    assert args.enable_runtime is True
    assert args.runtime_variant == client.Variant.GPU
    assert args.runtime_accelerator == client.Accelerator.T4
    assert args.enable_proxy is False


def test_parse_args_defaults_to_proxy_enabled():
    args = colab_mcp.parse_args([])

    assert args.enable_proxy is True


def test_parse_args_rejects_accelerator_without_variant():
    with pytest.raises(SystemExit):
        colab_mcp.parse_args(["--runtime-accelerator", "T4"])


@pytest.mark.asyncio
async def test_main_async_runtime_only_disables_proxy():
    mock_mcp = mock.Mock()
    mock_mcp.run_async = mock.AsyncMock()
    mock_runtime_tool = mock.Mock()
    mock_runtime_tool.mcp = mock.sentinel.runtime_mcp

    with (
        mock.patch.object(colab_mcp, "mcp", mock_mcp),
        mock.patch.object(colab_mcp, "init_logger"),
        mock.patch.object(colab_mcp.auth, "get_credentials"),
        mock.patch.object(
            colab_mcp.runtime,
            "ColabRuntimeTool",
            return_value=mock_runtime_tool,
        ) as mock_runtime_ctor,
        mock.patch.object(colab_mcp, "ColabSessionProxy") as mock_session_proxy,
        mock.patch.object(
            sys,
            "argv",
            [
                "colab-mcp",
                "--enable-runtime",
                "--runtime-variant",
                "GPU",
                "--runtime-accelerator",
                "T4",
                "--disable-proxy",
            ],
        ),
    ):
        await colab_mcp.main_async()

    mock_runtime_ctor.assert_called_once_with(
        runtime_variant=client.Variant.GPU,
        runtime_accelerator=client.Accelerator.T4,
    )
    mock_session_proxy.assert_not_called()
    mock_mcp.mount.assert_called_once_with(mock_runtime_tool.mcp, prefix="runtime")
    mock_runtime_tool.stop.assert_called_once()


@pytest.mark.asyncio
async def test_main_async_enables_proxy_by_default():
    mock_mcp = mock.Mock()
    mock_mcp.run_async = mock.AsyncMock()
    mock_session_instance = mock.Mock()
    mock_session_instance.start_proxy_server = mock.AsyncMock()
    mock_session_instance.cleanup = mock.AsyncMock()
    mock_session_instance.proxy_server = mock.sentinel.proxy_server
    mock_session_instance.middleware = [mock.sentinel.middleware]

    with (
        mock.patch.object(colab_mcp, "mcp", mock_mcp),
        mock.patch.object(colab_mcp, "init_logger"),
        mock.patch.object(
            colab_mcp, "ColabSessionProxy", return_value=mock_session_instance
        ) as mock_session_proxy,
        mock.patch.object(sys, "argv", ["colab-mcp"]),
    ):
        await colab_mcp.main_async()

    mock_session_proxy.assert_called_once_with()
    mock_session_instance.start_proxy_server.assert_awaited_once()
    mock_mcp.mount.assert_called_once_with(mock_session_instance.proxy_server)
    mock_mcp.add_middleware.assert_called_once_with(mock.sentinel.middleware)
    mock_session_instance.cleanup.assert_awaited_once()
