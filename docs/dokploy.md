# Dokploy Research Findings

## Overview
Dokploy is an open-source, self-hostable Platform as a Service (PaaS) that simplifies application deployment and management using Docker containers and Docker Swarm orchestration.

## Installation Methods

### 1. Quick Install (Recommended)
```bash
curl -sSL https://dokploy.com/install.sh | sh
```

### 2. Manual Installation
The install script performs comprehensive setup including:
- Docker installation (if needed)
- Docker Swarm initialization
- Service deployment (PostgreSQL, Redis, Dokploy, Traefik)
- Network configuration
- Volume setup

## Architecture

### Core Components
- **Dokploy Application**: Main web UI and API (`dokploy/dokploy:latest`)
- **PostgreSQL**: Primary database (postgres:16)
- **Redis**: Cache and session storage (redis:7)
- **Traefik**: Reverse proxy with SSL termination (traefik:v3.5.0)

### Infrastructure Requirements
- **Minimum**: 2GB RAM, 30GB disk space
- **Ports**: 80, 443, 3000 must be available
- **OS**: Ubuntu 18.04+, Debian 10+, CentOS 8+, Fedora 40
- **Docker**: Required (auto-installed if missing)

## Database Support

Dokploy supports multiple database types for applications:
- **PostgreSQL** - Default, SQL-compliant
- **MySQL** - Popular relational database
- **MariaDB** - MySQL fork with enhanced features
- **MongoDB** - NoSQL document database
- **Redis** - In-memory key-value store

## Docker Compose Integration

### Configuration Rules
1. Use `dokploy-network` external network
2. Don't set `container_name` property
3. Use ports as strings: `"3000"` instead of `3000:3000`
4. Add Traefik labels for domain routing
5. Use `../files/` for persistent volumes

### Example Docker Compose Application
```yaml
version: "3.8"

services:
  next-app:
    build:
      context: ./next-app
      dockerfile: prod.Dockerfile
    restart: always
    ports:
      - "3000"  # Don't use host:container mapping
    networks:
      - dokploy-network
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.myapp.rule=Host(`your-domain.com`)"
      - "traefik.http.routers.myapp.entrypoints=websecure"
      - "traefik.http.routers.myapp.tls.certResolver=letsencrypt"
      - "traefik.http.services.myapp.loadbalancer.server.port=3000"

networks:
  dokploy-network:
    external: true
```

## Installation Script Analysis

### Script Structure
The `install.sh` script performs these key functions:

#### 1. Environment Validation
- Root privilege check
- OS compatibility (Linux only)
- Port availability (80, 443)
- Container detection (prevents running inside containers)

#### 2. Docker Setup
- Auto-installation if missing
- Docker Swarm initialization
- Overlay network creation

#### 3. IP Detection
- Multiple fallback services for public IP
- Private IP detection for Swarm advertise address
- IPv6 support

#### 4. Service Deployment
- **PostgreSQL**: Persistent volume, environment variables
- **Redis**: Persistent volume
- **Dokploy**: Docker socket access, volume mounts
- **Traefik**: SSL termination, dynamic configuration

#### 5. Special Handling
- **Proxmox LXC**: Uses `--endpoint-mode dnsrr` for compatibility
- **Updates**: `curl -sSL https://dokploy.com/install.sh | sh -s update`

### Key Environment Variables
- `ADVERTISE_ADDR`: Server IP for Docker Swarm
- `PORT`: Dokploy port (default: 3000)
- `TRAEFIK_SSL_PORT`: SSL port for Traefik
- `DATABASE_URL`: Custom database URL
- `REDIS_HOST`: Custom Redis host

## Features

### Application Management
- **Multi-language Support**: Node.js, PHP, Python, Go, Ruby, etc.
- **Build Methods**: Nixpacks, Heroku Buildpacks, custom Dockerfile
- **Git Integration**: GitHub, GitLab, Bitbucket, Gitea
- **Auto-deployment**: Webhook-based deployments

### Database Management
- **Automated Backups**: S3 destination support
- **Monitoring**: Real-time metrics (CPU, memory, disk, network)
- **Environment Variables**: Configuration management
- **Custom Images**: Use custom database Docker images

### Infrastructure Features
- **Multi-server Support**: Deploy to remote servers
- **Docker Swarm Clustering**: Scale across multiple nodes
- **Templates**: One-click deployment of popular applications
- **SSL/TLS**: Automatic certificate management via Let's Encrypt
- **Monitoring**: Real-time performance metrics

### Advanced Features
- **API Access**: RESTful API for automation
- **CLI Support**: Command-line interface
- **Notifications**: Slack, Discord, Telegram, Email
- **Volume Backups**: Persistent data backup
- **Scheduled Jobs**: Cron-like job scheduling

## Security Considerations

### Access Control
- Admin account creation on first setup
- User management with roles and permissions
- SSH key integration
- Token-based authentication

### Network Security
- Traefik reverse proxy for SSL termination
- Docker network isolation
- Firewall requirements (ports 80, 443, 3000)

### Data Protection
- Automated database backups
- S3-compatible storage destinations
- Volume persistence across deployments
- Environment variable encryption

## Configuration

### Initial Setup
1. Access via `http://your-server-ip:3000`
2. Create admin account
3. Configure servers and applications
4. Set up domains and SSL certificates

### Application Deployment
1. Create new project
2. Add application or Docker Compose service
3. Configure Git repository or upload files
4. Set environment variables
5. Deploy and monitor

### Domain Configuration
- A record pointing to server IP
- Automatic SSL certificate generation
- Custom routing rules via Traefik labels
- Load balancing for multiple instances

## Comparison with Alternatives

### vs. Traditional Docker Compose
- **Pros**: UI management, automatic SSL, monitoring, backups
- **Cons**: Additional complexity, Docker Swarm requirement

### vs. Cloud PaaS (Heroku, Vercel)
- **Pros**: Self-hosted, cost-effective, full control
- **Cons**: Manual infrastructure management

### vs. Kubernetes
- **Pros**: Simpler setup, lower resource requirements
- **Cons**: Less scalable, fewer advanced features

## Use Cases

### Ideal For
- Small to medium applications
- Development and staging environments
- Self-hosted infrastructure
- Multi-application deployments
- Teams wanting PaaS simplicity with infrastructure control

### Less Suitable For
- Large-scale enterprise deployments
- Complex microservices architectures
- Organizations requiring Kubernetes features
- Teams preferring fully managed solutions

## Pricing Model
- **Open Source**: Free, self-hosted
- **Dokploy Cloud**: $4.50/month for managed hosting
- **Infrastructure**: User-provided VPS (recommended: Hetzner, DigitalOcean)

## Community and Support
- **GitHub**: 26k+ stars, active development
- **Discord**: Community support and discussions
- **Documentation**: Comprehensive docs at docs.dokploy.com
- **Contributors**: 200+ community contributors

## Limitations
- Docker Swarm requirement (not Kubernetes)
- Linux-only installation
- Requires root privileges
- Limited to single-region deployments (without additional configuration)
- No built-in CI/CD pipeline (relies on Git webhooks)

## Recommendations

### For Current Infrastructure
Given the existing Traefik, Docker, and Ansible setup, Dokploy could be integrated as:
1. **Additional Management Layer**: Complement existing infrastructure
2. **Application Deployment**: Use for new applications while maintaining existing services
3. **Gradual Migration**: Test with non-critical applications first

### Integration Considerations
- **Network Compatibility**: Can use existing Docker networks
- **Traefik Integration**: May conflict with existing Traefik instance
- **Port Conflicts**: Ensure port 3000 is available
- **Resource Planning**: Additional services require more resources

### Deployment Strategy
1. **Staging Environment**: Deploy on separate server for testing
2. **Network Isolation**: Use separate Docker networks
3. **Backup Strategy**: Implement before production use
4. **Monitoring**: Integrate with existing monitoring systems