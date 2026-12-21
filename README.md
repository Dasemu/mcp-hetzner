# Hetzner Cloud MCP Server

A Model Context Protocol (MCP) server for interacting with the Hetzner Cloud API. This server allows language models to manage Hetzner Cloud resources through structured functions.

![MCP Hetzner Demo](media/mcp-hetzner.gif)

> Fork of [dkruyt/mcp-hetzner](https://github.com/dkruyt/mcp-hetzner) extended with a Streamable HTTP
> transport and a multi-project server (`multi_project.py`) so it can run under
> [remote-mcp-manager](https://github.com/Dasemu/remote-mcp-manager). See
> [Remote HTTP server](#remote-http-server-remote-mcp-manager).

## Features

- List, create, and manage Hetzner Cloud servers
- Create, attach, detach, and resize volumes
- Manage firewall rules and apply them to servers
- Create and manage SSH keys for secure server access
- View available images, server types, and locations
- Power on/off and reboot servers
- Simple, structured API for language model interaction
- Claude Code integration for managing Hetzner resources directly from Claude

## Requirements

- Python 3.11+
- Hetzner Cloud API token

## Installation

### Method 1: Direct Installation

1. Clone this repository:

```bash
git clone https://github.com/Dasemu/mcp-hetzner.git
cd mcp-hetzner
```

2. Install dependencies:

```bash
pip install -e .
```

3. Create a `.env` file and add your Hetzner Cloud API token:

```
HCLOUD_TOKEN=your_hetzner_cloud_api_token_here
```

### Method 2: Install as a Package

```bash
# Install directly from the repository
pip install git+https://github.com/Dasemu/mcp-hetzner.git
```

After installing as a package, create a `.env` file in your working directory with your Hetzner Cloud API token.

## Usage

### Starting the Server

Option 1: Run the installed package:

```bash
# Using default stdio transport
mcp-hetzner

# Using SSE transport
mcp-hetzner --transport sse

# Setting a custom port
mcp-hetzner --transport sse --port 8000
```

Option 2: Run as a module:

```bash
python -m mcp_hetzner
# or
python -m mcp_hetzner.server
```

The server supports three transport modes:
- `stdio` (default): Standard I/O transport, typically used with Claude Code
- `sse`: Server-Sent Events transport (legacy HTTP)
- `streamable-http`: Streamable HTTP transport, for remote MCP clients (see below)

By default, the server runs on `localhost:8080`. You can customize the host and port by:
1. Setting the `MCP_HOST` and `MCP_PORT` environment variables in your `.env` file
2. Using the `--port` command line argument (overrides the environment variable)

### Remote HTTP server (remote-mcp-manager)

Besides `stdio` and `sse`, the server supports MCP **Streamable HTTP** (stateless, JSON responses), so it can run as a remote MCP, e.g. installed from this repo with [remote-mcp-manager](https://github.com/Dasemu/remote-mcp-manager):

```bash
HOST=0.0.0.0 PORT=8080 mcp-hetzner --transport streamable-http
```

- Endpoint: `POST http://<host>:<port>/mcp` (override with `MCP_HTTP_PATH`).
- Host/port: `--host`/`--port`, else `HOST`/`PORT`, else `MCP_HOST`/`MCP_PORT`, else `localhost:8080`.
- Transport default can also be set with `MCP_TRANSPORT` (`stdio`, `sse`, `streamable-http`).
- The HTTP server has **no authentication of its own** and the Hetzner token gives full control of the project: always put it behind something that authenticates (remote-mcp-manager's bearer-token proxy does), never expose the port publicly by itself.

### Multiple Hetzner projects (`multi_project.py`)

Hetzner API tokens are per project. `multi_project.py` serves every tool for several projects from one MCP server: each tool gets a required `project` argument (an alias), and a new `list_projects` tool lists the configured aliases and whether each has a token (tokens are never returned).

```bash
HETZNER_PROJECTS='{"prod":"HCLOUD_TOKEN_PROD","dev":"HCLOUD_TOKEN_DEV"}' \
HCLOUD_TOKEN_PROD=... HCLOUD_TOKEN_DEV=... \
HOST=0.0.0.0 PORT=8080 python multi_project.py
```

`HETZNER_PROJECTS` maps each alias to the **name** of the env var holding its token, so the tokens themselves stay in their own variables. It always uses the Streamable HTTP transport (same host/port/path variables as above). A `Dockerfile` that runs it is included too.

**Installing it in remote-mcp-manager:** install from this repo's URL. Nixpacks builds it with Python 3.12 and starts `python multi_project.py` (see `nixpacks.toml`; change the start command to `python -m mcp_hetzner --transport streamable-http` for the single-token server). Keep the manager's defaults (port env var `PORT`, host env var `HOST`, path `/mcp`), set `HETZNER_PROJECTS` and one token variable per project (add or rename variables in the installation's env if your aliases differ from `.env.example`), and deploy. Then use the manager's `https://<your-domain>/mcp/<slug>` URL with its bearer token in your MCP client.

### Using with Claude Code

To use with Claude Code, run the server with SSE transport:

```bash
# Start the server with SSE transport
mcp-hetzner --transport sse --port 8080

# In another terminal, connect Claude Code to the server
claude-code --mcp-server localhost:8080
```

### Testing the API

A test client is included to verify the server functionality:

```bash
python -m mcp_hetzner.client
```

## Example Workflows

### Basic Server Management

```
# List all your servers
list_servers

# Create a new server
create_server {
  "name": "web-server", 
  "server_type": "cx11", 
  "image": "ubuntu-22.04"
}

# Power operations
power_off {"server_id": 12345}
power_on {"server_id": 12345}
reboot {"server_id": 12345}

# Delete a server when no longer needed
delete_server {"server_id": 12345}
```

### Volume Management

```
# List all volumes
list_volumes

# Create a new volume
create_volume {
  "name": "data-volume",
  "size": 10,
  "location": "nbg1",
  "format": "ext4"
}

# Attach volume to a server
attach_volume {
  "volume_id": 12345,
  "server_id": 67890,
  "automount": true
}

# Detach volume from server
detach_volume {
  "volume_id": 12345
}

# Resize a volume (can only increase size)
resize_volume {
  "volume_id": 12345,
  "size": 50
}

# Delete a volume when no longer needed
delete_volume {
  "volume_id": 12345
}
```

### Firewall Management

```
# List all firewalls
list_firewalls

# Create a firewall for web servers
create_firewall {
  "name": "web-firewall",
  "rules": [
    {
      "direction": "in",
      "protocol": "tcp",
      "port": "80",
      "source_ips": ["0.0.0.0/0", "::/0"]
    },
    {
      "direction": "in",
      "protocol": "tcp",
      "port": "443",
      "source_ips": ["0.0.0.0/0", "::/0"]
    }
  ]
}

# Apply firewall to a server
apply_firewall_to_resources {
  "firewall_id": 12345,
  "resources": [
    {
      "type": "server",
      "server_id": 67890
    }
  ]
}
```

### SSH Key Management

```
# List all SSH keys
list_ssh_keys

# Create a new SSH key
create_ssh_key {
  "name": "my-laptop",
  "public_key": "ssh-rsa AAAAB3NzaC1yc2EAAA... user@laptop"
}

# Use the SSH key when creating a server
create_server {
  "name": "secure-server",
  "server_type": "cx11",
  "image": "ubuntu-22.04",
  "ssh_keys": [12345]
}

# Update an SSH key's name
update_ssh_key {
  "ssh_key_id": 12345,
  "name": "work-laptop"
}

# Delete an SSH key
delete_ssh_key {
  "ssh_key_id": 12345
}
```

### Infrastructure Planning

```
# Explore available resources
list_server_types
list_images
list_locations

# Get specific server information
get_server {"server_id": 12345}
```

## Available Functions

The MCP server provides the following functions:

### Server Management
- `list_servers`: List all servers in your Hetzner Cloud account
- `get_server`: Get details about a specific server
- `create_server`: Create a new server
- `delete_server`: Delete a server
- `power_on`: Power on a server
- `power_off`: Power off a server
- `reboot`: Reboot a server

### Volume Management
- `list_volumes`: List all volumes in your Hetzner Cloud account
- `get_volume`: Get details about a specific volume
- `create_volume`: Create a new volume
- `delete_volume`: Delete a volume
- `attach_volume`: Attach a volume to a server
- `detach_volume`: Detach a volume from a server
- `resize_volume`: Increase the size of a volume

### Firewall Management
- `list_firewalls`: List all firewalls in your Hetzner Cloud account
- `get_firewall`: Get details about a specific firewall
- `create_firewall`: Create a new firewall
- `update_firewall`: Update firewall name or labels
- `delete_firewall`: Delete a firewall
- `set_firewall_rules`: Set or update firewall rules
- `apply_firewall_to_resources`: Apply a firewall to servers or server groups
- `remove_firewall_from_resources`: Remove a firewall from servers or server groups

### SSH Key Management
- `list_ssh_keys`: List all SSH keys in your Hetzner Cloud account
- `get_ssh_key`: Get details about a specific SSH key
- `create_ssh_key`: Create a new SSH key
- `update_ssh_key`: Update SSH key name or labels
- `delete_ssh_key`: Delete an SSH key

### Information
- `list_images`: List available OS images
- `list_server_types`: List available server types
- `list_locations`: List available datacenter locations

## License

MIT