# Colab-mcp

An MCP server for interacting with Colab.

# Setup

- Install `uv` (`pip install uv`)
- Configure for usage (eg for mcp.json style services):

```
...
  "mcpServers": {
    "colab-mcp": {
      "command": "uvx",
      "args": ["git+https://github.com/googlecolab/colab-mcp"],
      "timeout": 30000
    }
  }
...
```

(If you have a non-standard default package index (**Googlers**), you may also need to add `--index https://pypi.org/simple`)

## Runtime Modes

`colab-mcp` can expose two independent sets of tools:

- Runtime tools, such as `runtime.execute_code`, for talking directly to a Colab runtime.
- Session proxy/browser tools, used to connect through the notebook UI and browser session.

The proxy/browser tools remain enabled by default for backwards compatibility. If you want to use `colab-mcp` strictly as a remote execution backend, start it with `--disable-proxy`.

### Runtime-only backend

This starts only the runtime MCP backend and does not expose browser/UI session tools:

```json
{
  "mcpServers": {
    "colab-runtime": {
      "command": "uvx",
      "args": [
        "git+https://github.com/googlecolab/colab-mcp",
        "--enable-runtime",
        "--disable-proxy"
      ],
      "timeout": 30000
    }
  }
}
```

### Requesting a GPU runtime

You can ask the runtime backend to request a specific runtime variant and accelerator during assignment:

```json
{
  "mcpServers": {
    "colab-runtime-gpu": {
      "command": "uvx",
      "args": [
        "git+https://github.com/googlecolab/colab-mcp",
        "--enable-runtime",
        "--disable-proxy",
        "--runtime-variant",
        "GPU",
        "--runtime-accelerator",
        "T4"
      ],
      "timeout": 30000
    }
  }
}
```

Supported runtime variants include `DEFAULT`, `GPU`, and `TPU`.
Supported accelerators currently include `NONE`, `T4`, `L4`, `A100`, `V2-8`, `V5E-1`, and `V6E-1`.

`--runtime-accelerator` is only accepted when `--runtime-variant` is also set.

## How Agents Use `colab-mcp`

When `colab-mcp` is attached to an MCP client, an agent can call the tools that the server has already exposed for that session. For example, if the server was started with `--enable-runtime`, the agent can call runtime tools such as `runtime.execute_code`.

The agent does not normally control how the MCP server itself was launched. In typical MCP setups, the choice of runtime mode, proxy mode, and requested hardware is made when the MCP host process starts, before any agent begins using the tools.

### What an agent can do

- Call tools that are already exposed by the connected `colab-mcp` server.
- Execute Python code in the assigned Colab runtime by using `runtime.execute_code`.
- Use notebook/browser session tools if the proxy/browser mode was enabled at startup.

### What an agent cannot usually do

- Re-launch `colab-mcp` with different startup flags from inside the same MCP session.
- Change an existing runtime-only server from CPU to GPU after the server has already started.
- Dynamically attach a new `colab-mcp` instance unless the surrounding MCP host or orchestration layer provides a separate mechanism for doing that.

## Choosing CPU vs GPU

If you want a coding agent to have GPU access through `colab-mcp`, the MCP server should usually be configured for that before the agent starts using it.

For example, this decision is made through startup flags such as:

- `--enable-runtime`
- `--disable-proxy`
- `--runtime-variant GPU`
- `--runtime-accelerator T4`

In other words, GPU selection is an MCP server configuration decision, not a normal tool call made by the agent after connection.

### Why this is fixed at startup

The runtime backend requests a Colab assignment using the configured variant and accelerator, and then reuses that assignment for later tool calls. That means the server does not renegotiate hardware on every `runtime.execute_code` call.

### Practical implications

- If `colab-mcp` was started without GPU flags, an agent should assume it only has access to the default runtime that was assigned.
- If `colab-mcp` was started with GPU flags, the runtime assignment may still be denied depending on account entitlements, quota, availability, or the requested accelerator.
- If you need predictable GPU behavior, prefer specifying both `--runtime-variant GPU` and a concrete `--runtime-accelerator`.

## Recommended Deployment Patterns

### 1. Pre-configure the server

This is the simplest setup for most coding agents.

- Start one `colab-mcp` server for CPU work.
- Start a separate `colab-mcp` server for GPU work if needed.
- Let the agent choose between already-available MCP servers, instead of asking it to reconfigure one at runtime.

### 2. Use an external orchestrator

If you want the agent to decide whether it needs CPU or GPU, that decision usually has to happen outside `colab-mcp` itself.

For example, an external wrapper can:

- inspect the task,
- launch `colab-mcp` with the appropriate startup flags,
- attach that server to the agent session.

In this model, the agent is deciding through orchestration, not through a built-in `colab-mcp` tool that switches hardware after connection.

## Issues & Discussions

We are using GitHub [discussions](https://github.com/googlecolab/colab-mcp/discussions) as the
place for issue discussion and feature requests. As discussions mature into action items, we
will add those items as issues. This helps us ensure that issues in the issue tracker are
well-understood, deduplicated, and actionable. For these reasons, **please do <u>NOT</u> open
issues directly.** 

## Internal - For Colab Developers

### Prerequisites

- `uv` is required (`pip install uv`)
- Configure git hooks to run repo presubmits

```shell
git config core.hooksPath .githooks
```

### Gemini CLI setup

```
...
  "mcpServers": {
    "colab-mcp": {
      "command": "uv",
      "args": ["run", "colab-mcp"],
      "cwd": "/path/to/github/colab-mcp",
      "timeout": 30000
    }
  }
...
```
