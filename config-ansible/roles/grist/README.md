# Grist Role

This role deploys Grist, a modern relational spreadsheet and database hybrid, as a Docker container with Traefik reverse proxy integration.

## Features

- **SQLite Database**: Uses SQLite by default for simplicity and portability
- **Traefik Integration**: Automatically configured with HTTPS via Cloudflare
- **Security**: Includes sandboxing with gVisor for code execution
- **Persistent Data**: All documents and data are persisted
- **Auto-updates**: Watchtower integration for automatic updates

## Configuration

### Default Variables

- `grist_domain`: `grist.{{ hostname }}` - Domain for Grist access
- `grist_port`: `8484` - Internal port
- `grist_image`: `gristlabs/grist:latest` - Docker image
- `grist_single_org`: `blithe` - Organization name
- `grist_sandbox_flavor`: `gvisor` - Code sandboxing

### Data Persistence

- Documents stored in `{{ docker_base_dir }}/data/grist`
- SQLite database at `/persist/grist.db`

### Access

Grist will be available at: `https://grist.{{ hostname }}`

## Usage

Add to your playbook:

```yaml
- role: grist
  tags: ["grist"]
```

Or run with specific tag:

```bash
ansible-playbook configure-server.yml --tags grist
```

## Security Features

- gVisor sandboxing for formula execution
- Force login required
- Anonymous access disabled
- HTTPS enforced via Traefik

## Customization

You can override variables in group_vars or host_vars:

```yaml
grist_single_org: "mycompany"
grist_force_login: "false"
grist_support_anon: "true"
```

## Database Options

While SQLite is used by default, you can configure PostgreSQL by overriding:

```yaml
grist_typeorm_type: "postgres"
grist_typeorm_host: "postgres"
grist_typeorm_username: "grist"
grist_typeorm_password: "yourpassword"
grist_typeorm_database: "grist"
```
