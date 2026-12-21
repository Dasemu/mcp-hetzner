# CLAUDE.md

## Overview
MCP server for the Hetzner Cloud API. Fork of `dkruyt/mcp-hetzner`; `multi_project.py` adds a
multi-project wrapper (one API token per project alias) served over Streamable HTTP for
[remote-mcp-manager](https://github.com/Dasemu/remote-mcp-manager).

## Commands
- Install: `pip install -e .`
- Run (multi-project, what Nixpacks starts): `python multi_project.py`
- Run (single token): `python -m mcp_hetzner --transport streamable-http` (or `stdio`/`sse`)
- Test / lint: none configured (the upstream code has no tests)

## Architecture
`mcp_hetzner/server.py` defines the tools on top of `hcloud` (`client.py`); `multi_project.py` wraps them
adding a required `project` argument and a `list_projects` tool. Env vars are in `.env.example`.

## Conventions
- `mcp>=1.10,<2`: the code uses `FastMCP`; mcp 2.x renamed it, so do not lift the upper bound without porting.
- Never commit tokens: `HCLOUD_TOKEN*` live only in the environment / `.env`.

## Deployment
Run by remote-mcp-manager (Nixpacks, `nixpacks.toml`; it injects `PORT`/`HOST` and proxies an authenticated
`/mcp/<slug>`). The HTTP server has no auth of its own and the tokens give full control of the Hetzner
projects: never expose its port directly.

## Git workflow
Not yet bootstrapped to the `development`/`main` workflow (no CI, no `development` branch): work on a
`feat/*` or `fix/*` branch and open a PR against `main`.
