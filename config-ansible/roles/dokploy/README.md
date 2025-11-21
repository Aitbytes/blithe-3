# Dokploy Role

This Ansible role installs Dokploy, an open-source Platform as a Service (PaaS) for application deployment and management, using the official installation script.

## Features

- **Official Installation**: Uses the official Dokploy installation script
- **Docker Swarm Integration**: Automatically initializes Docker Swarm for orchestration
- **Database Services**: Deploys PostgreSQL and Redis for Dokploy's data storage
- **Traefik Reverse Proxy**: Configures Traefik for SSL termination and routing
- **Proxmox LXC Support**: Automatically detects and configures for Proxmox LXC containers
- **Health Monitoring**: Includes health checks and service monitoring

## Requirements

- Docker and Docker Compose installed
- Ports 80, 443, and 3000 must be available
- Root privileges for Docker Swarm initialization
- Sufficient system resources (2GB RAM minimum)
- Internet connection to download the installation script

## Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `dokploy_domain` | `dokploy.{{ hostname }}` | Domain for Dokploy access |
| `dokploy_port` | `3000` | Port for Dokploy web interface |

## Dependencies

- `docker` role for Docker installation
- System with sufficient privileges for Docker Swarm

## Example Playbook

```yaml
- hosts: servers
  become: true
  roles:
    - role: security
    - role: docker
    - role: dokploy
      vars:
        dokploy_domain: "deploy.example.com"
```

## Installation Process

The role executes the official Dokploy installation script which performs:

1. **Environment Validation**: Checks for container environment and port conflicts
2. **Docker Setup**: Installs Docker if missing and initializes Docker Swarm
3. **IP Detection**: Automatically detects server IP addresses
4. **Service Deployment**: Deploys PostgreSQL, Redis, Dokploy, and Traefik services
5. **Network Configuration**: Creates Docker overlay networks
6. **Proxmox LXC Support**: Automatically detects and configures for LXC containers

## Access Information

After installation, Dokploy will be accessible at:

- **Direct Access**: `http://<server-ip>:3000`
- **Domain Access**: `https://<dokploy-domain>`

## Post-Installation

1. Access the web interface to create an admin account
2. Configure your servers and applications
3. Set up domains and SSL certificates
4. Configure backup destinations if needed

## Security Considerations

- The installation script uses default passwords that should be changed in production
- Docker socket access is required for container management
- SSL certificates are automatically configured via Let's Encrypt
- The script requires root privileges for Docker Swarm initialization

## Troubleshooting

### Common Issues

1. **Port Conflicts**: Ensure ports 80, 443, and 3000 are available
2. **Docker Issues**: Check Docker daemon status and permissions
3. **Network Issues**: Verify Docker Swarm initialization
4. **Script Failures**: Check internet connectivity and script permissions

### Debug Commands

```bash
# Check Docker Swarm status
docker info

# Check service status
docker service ls

# View service logs
docker service logs dokploy

# Check network connectivity
docker network ls
```

## Integration with Existing Infrastructure

This role uses the official installation script which:

- Handles Docker Swarm initialization automatically
- Deploys its own Traefik instance (may conflict with existing Traefik)
- Creates independent Docker networks
- Manages its own SSL certificates

**Note**: If you have an existing Traefik installation, there may be port conflicts. Consider running Dokploy on a separate server or adjusting port configurations.

## Notes

- The role follows the official Dokploy installation methodology exactly
- All configuration is handled by the installation script
- The script automatically detects and handles Proxmox LXC environments
- Regular backups should be configured for the PostgreSQL database
- The installation script is idempotent and can be safely re-run