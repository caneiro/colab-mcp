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

import argparse
import asyncio
import datetime
import logging
import tempfile
import sys

from fastmcp import FastMCP
from fastmcp.utilities import logging as fastmcp_logger

from colab_mcp import runtime
from colab_mcp import auth
from colab_mcp import client
from colab_mcp.session import ColabSessionProxy


mcp = FastMCP(name="ColabMCP")


def init_logger(logdir):
    log_filename = datetime.datetime.now().strftime(
        f"{logdir}/colab-mcp.%Y-%m-%d_%H-%M-%S.log"
    )
    logging.basicConfig(
        format="%(asctime)s %(levelname)s:%(message)s",
        datefmt="%m/%d/%Y %I:%M:%S %p",
        filename=log_filename,
        level=logging.INFO,  # Set the minimum logging level to capture
    )
    fastmcp_logger.get_logger("colab-mcp").info("logging to %s" % log_filename)


def _parse_runtime_variant(value: str) -> client.Variant:
    return client.Variant(value.upper())


def _parse_runtime_accelerator(value: str) -> client.Accelerator:
    return client.Accelerator(value.upper())


def parse_args(v):
    parser = argparse.ArgumentParser(
        description="ColabMCP is an MCP server that lets you interact with Colab."
    )
    parser.add_argument(
        "-l",
        "--log",
        help="if set, use this directory as a location for logfiles (if unset, will log to %s/colab-mcp-logs/)"
        % tempfile.gettempdir(),
        action="store",
        default=tempfile.mkdtemp(prefix="colab-mcp-logs-"),
    )
    parser.add_argument(
        "-r",
        "--enable-runtime",
        help="if set, export tools to talk directly to the Colab Jupyter runtime (disabled by default).",
        action="store_true",
        default=False,
    )
    parser.add_argument(
        "-p",
        "--enable-proxy",
        help="retain the runtime proxy/browser tools (enabled by default).",
        action="store_true",
        default=True,
        dest="enable_proxy",
    )
    parser.add_argument(
        "--disable-proxy",
        help="disable the runtime proxy/browser tools and expose only the mounted MCP backends.",
        action="store_false",
        dest="enable_proxy",
    )
    parser.add_argument(
        "--runtime-variant",
        help="request a specific Colab runtime variant when runtime tools are enabled.",
        action="store",
        type=str.upper,
        choices=[variant.value for variant in client.Variant],
        default=None,
    )
    parser.add_argument(
        "--runtime-accelerator",
        help="request a specific accelerator when runtime tools are enabled.",
        action="store",
        type=str.upper,
        choices=[accelerator.value for accelerator in client.Accelerator],
        default=None,
    )
    parser.add_argument(
        "-c",
        "--client-oauth-config",
        help="client oauth config json",
        action="store",
        default="colab-mcp-oauth-config.json",
    )
    args = parser.parse_args(v)
    if args.runtime_accelerator and not args.runtime_variant:
        parser.error("--runtime-accelerator requires --runtime-variant")
    if args.runtime_variant:
        args.runtime_variant = _parse_runtime_variant(args.runtime_variant)
    if args.runtime_accelerator:
        args.runtime_accelerator = _parse_runtime_accelerator(args.runtime_accelerator)
    return args


async def main_async():
    args = parse_args(sys.argv[1:])
    init_logger(args.log)
    crt = None
    session_mcp = None

    if args.enable_runtime:
        # preemptively initialize credentials when we start so they're available
        try:
            auth.get_credentials(args.client_oauth_config)
        except PermissionError as e:
            sys.exit(f"failed to initialize authentication credentials, exiting - {e}")

        crt = runtime.ColabRuntimeTool(
            runtime_variant=args.runtime_variant,
            runtime_accelerator=args.runtime_accelerator,
        )
        logging.info(
            "enabling runtime tools (variant=%s accelerator=%s)",
            args.runtime_variant.value if args.runtime_variant else "default",
            args.runtime_accelerator.value if args.runtime_accelerator else "default",
        )
        mcp.mount(crt.mcp, prefix="runtime")

    if args.enable_proxy:
        logging.info("enabling session proxy tools")
        session_mcp = ColabSessionProxy()
        await session_mcp.start_proxy_server()
        mcp.mount(session_mcp.proxy_server)
        for middleware in session_mcp.middleware:
            mcp.add_middleware(middleware)

    try:
        await mcp.run_async()

    finally:
        if args.enable_proxy and session_mcp:
            await session_mcp.cleanup()

        if crt:
            crt.stop()


def main() -> None:
    asyncio.run(main_async())
