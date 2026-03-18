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
