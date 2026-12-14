import contextvars
import inspect
import json
import os
import re
from hcloud import Client
from mcp.server.fastmcp import FastMCP

raw = os.environ.get("HETZNER_PROJECTS", "{}").strip() or "{}"
try:
    projects = json.loads(raw)
except json.JSONDecodeError as exc:
    raise RuntimeError("HETZNER_PROJECTS must be a JSON object mapping project aliases to token environment variable names") from exc
if not isinstance(projects, dict):
    raise RuntimeError("HETZNER_PROJECTS must be a JSON object")
for alias, env_name in projects.items():
    if not isinstance(alias, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", alias):
        raise RuntimeError("Invalid project alias in HETZNER_PROJECTS")
    if not isinstance(env_name, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", env_name):
        raise RuntimeError("Project token references must be environment variable names")

# The upstream module requires a token at import. Its initial client is replaced immediately;
# this placeholder is never used for a request or persisted in the manager configuration.
os.environ.setdefault("HCLOUD_TOKEN", "unused-import-placeholder")
if not os.environ["HCLOUD_TOKEN"]:
    os.environ["HCLOUD_TOKEN"] = "unused-import-placeholder"
import mcp_hetzner.server as upstream

# Recent hcloud versions expose server.location directly and removed datacenter.
_original_server_to_dict = upstream.server_to_dict
class _ServerCompat:
    def __init__(self, server):
        self._server = server
    def __getattr__(self, name):
        if name == "datacenter":
            return getattr(self._server, name, None)
        return getattr(self._server, name)
def _server_to_dict_compat(server):
    result = _original_server_to_dict(_ServerCompat(server))
    if result["location"] is None:
        location = getattr(server, "location", None)
        result["location"] = getattr(location, "name", None)
    return result
upstream.server_to_dict = _server_to_dict_compat
current_client = contextvars.ContextVar("hetzner_project_client")

class ClientProxy:
    def __getattr__(self, name):
        return getattr(current_client.get(), name)

upstream.client = ClientProxy()
# HOST/PORT are injected by remote-mcp-manager; MCP_HOST/MCP_PORT still work. Stateless JSON
# responses at MCP_HTTP_PATH (default /mcp), same as `python -m mcp_hetzner --transport streamable-http`.
mcp = FastMCP(
    "Hetzner Cloud Multi-Project",
    host=upstream._env("HOST", "MCP_HOST") or "0.0.0.0",
    port=int(upstream._env("PORT", "MCP_PORT") or 8080),
    streamable_http_path=upstream._env("MCP_HTTP_PATH") or "/mcp",
    stateless_http=True,
    json_response=True,
)

@mcp.tool()
def list_projects() -> dict:
    """List configured project aliases and whether their API token is present. No tokens are returned."""
    return {"projects": [{"alias": alias, "configured": bool(os.environ.get(env_name))} for alias, env_name in projects.items()]}

def wrap(fn):
    original = inspect.signature(fn)
    project_param = inspect.Parameter("project", inspect.Parameter.KEYWORD_ONLY, annotation=str)
    params = list(original.parameters.values()) + [project_param]
    signature = original.replace(parameters=params)
    def invoke(**kwargs):
        alias = kwargs.pop("project")
        env_name = projects.get(alias)
        if env_name is None:
            return {"error": f"Unknown project: {alias}. Use list_projects to see available aliases."}
        token = os.environ.get(env_name)
        if not token:
            return {"error": f"No API token configured for project: {alias}."}
        ctx = current_client.set(Client(token=token))
        try:
            return fn(**kwargs)
        finally:
            current_client.reset(ctx)
    invoke.__name__ = fn.__name__
    invoke.__signature__ = signature
    invoke.__annotations__ = {p.name: p.annotation for p in params if p.annotation is not inspect.Parameter.empty}
    if signature.return_annotation is not inspect.Signature.empty:
        invoke.__annotations__["return"] = signature.return_annotation
    return invoke

for name, tool in upstream.mcp._tool_manager._tools.items():
    mcp.add_tool(wrap(tool.fn), name=name, description=(tool.description or "") + "\nRequires project: the configured project alias. Use list_projects to discover aliases.")

if __name__ == "__main__":
    mcp.run(transport="streamable-http")
