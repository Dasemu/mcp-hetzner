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

```
feat/* ─┐
fix/*  ─┴─► development ──(release PR)──► main
                            hotfix/* ───► main
```

- `main` holds released code; `development` is the integration branch (to be created, see below).
  Both are to be protected: no deletion, no force push, no direct commits; changes land only through
  PRs with green CI (job `ci`).
- New work: `feat/<topic>` or `fix/<topic>` from `development`, PR into `development` (never `claude/*`).
  Urgent production fix: `hotfix/<topic>` from `main`, PR into `main`. Release: PR `development` → `main`, merge commit only.
- Quick checks: `bash .github/scripts/ci.sh quick`; full CI: `bash .github/scripts/ci.sh full`.
- Versioning is automatic (`.github/workflows/version.yml`, needs the `DEPLOY_KEY` secret); files with the version are
  listed in `.github/version-files`. Never edit the version by hand. Leave `version-bot` commits alone.
- Hooks in `.claude/` block commits when quick CI fails or the branch name is wrong, block pushes to protected
  branches and run full CI before finishing.
- Status: workflows and hooks are bootstrapped; the `development` branch, the branch ruleset and the `DEPLOY_KEY`
  are pending on the forge. Until then PRs target `main`.
