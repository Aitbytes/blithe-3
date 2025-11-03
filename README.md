# Blithe-3 Infrastructure

A comprehensive infrastructure-as-code project that provisions and configures secure, production-ready cloud servers on Hetzner Cloud with automated deployment, security hardening, and service orchestration.

## 🏗️ Architecture Overview

This project implements a modern DevOps workflow combining Terraform for infrastructure provisioning and Ansible for configuration management, creating a robust foundation for cloud-native applications.

### Core Components

- **Infrastructure Provisioning**: Terraform configuration for Hetzner Cloud servers
- **Configuration Management**: Ansible playbooks for server hardening and service deployment
- **Container Orchestration**: Docker with Traefik reverse proxy
- **Secrets Management**: HashiCorp Vault integration
- **DNS Management**: Cloudflare DNS automation
- **Security**: Multi-layered security with UFW, Fail2Ban, and SSH hardening

## 📁 Project Structure

```
blithe-3/
├── infra-terraform/          # Terraform infrastructure code
│   ├── main.tf              # Main infrastructure resources
│   ├── variables.tf         # Input variables
│   ├── outputs.tf          # Output values
│   ├── providers.tf        # Cloud provider configurations
│   ├── versions.tf         # Terraform version and provider constraints
│   ├── inventory.tf        # Dynamic Ansible inventory generation
│   ├── inventory.tftpl     # Template for Ansible inventory
│   └── secrets/            # Sensitive configuration (gitignored)
├── config-ansible/          # Ansible configuration management
│   ├── configure-server.yml # Main playbook
│   ├── inventory.yml       # Generated inventory file
│   ├── group_vars/         # Global variables
│   └── roles/              # Reusable configuration roles
│       ├── security/       # System hardening
│       ├── docker/         # Docker installation
│       ├── traefik/        # Reverse proxy setup
│       ├── vault/          # Secrets management
│       └── traefik-net/    # Docker networking
├── docker/                 # Docker configuration
│   ├── Dockerfile         # Ansible execution environment
│   └── docker-compose.yml # Containerized Ansible runner
└── .secrets               # Local secrets storage (gitignored)
```

## 🚀 Design Choices & Rationale

### Infrastructure as Code (IaC) Strategy

**Terraform for Provisioning**

- **Why Terraform**: Declarative syntax, state management, and multi-cloud support
- **Provider Choice**: Hetzner Cloud for cost-effective European hosting with excellent performance
- **State Management**: Cloudflare R2 backend for secure, remote state storage with S3-compatible API

**Ansible for Configuration**

- **Why Ansible**: Agentless, idempotent, and excellent for complex orchestration
- **Role-Based Design**: Modular, reusable configuration components
- **Containerized Execution**: Consistent environment with Docker-based Ansible runner

### Security Architecture

**Multi-Layer Security Approach**:

1. **Network Level**: UFW firewall with deny-by-default policy
2. **Application Level**: Fail2Ban for intrusion prevention
3. **Access Level**: SSH hardening with key-based authentication
4. **Secrets Level**: HashiCorp Vault for centralized secrets management
5. **Container Level**: Docker networks and Traefik security headers

**Security Hardening Features**:

- Automated security updates via unattended-upgrades
- SSH configuration hardening (disable root login, key-based auth only)
- AppArmor for mandatory access control
- Custom firewall rules for specific services (WireGuard, Git SSH, etc.)

### Service Architecture

**Traefik as Edge Router**:

- **Why Traefik**: Native Docker integration, automatic service discovery, and built-in Let's Encrypt support
- **Certificate Management**: Cloudflare DNS challenge for wildcard SSL certificates
- **Load Balancing**: Automatic load balancing for containerized services
- **Monitoring**: Prometheus metrics and structured logging

**Vault for Secrets Management**:

- **Why Vault**: Centralized secrets management with audit logging
- **Initialization**: Automated initialization with secure key generation
- **Storage**: File-based backend for simplicity and reliability
- **Access Control**: Token-based authentication with fine-grained policies

### DNS and Networking

**Cloudflare Integration**:

- **Why Cloudflare**: Global CDN, DDoS protection, and excellent DNS management
- **Automation**: Terraform-managed DNS records pointing to provisioned servers
- **SSL/TLS**: End-to-end encryption with Cloudflare-issued certificates
- **Performance**: DNS optimization and caching

## 🛠️ Getting Started

### Prerequisites

- Terraform >= 1.0
- Docker and Docker Compose
- Hetzner Cloud account and API token
- Cloudflare account with API token
- SSH key pair for server access

### Environment Setup

1. **Clone the repository**:

   ```bash
   git clone <repository-url>
   cd blithe-3
   ```

2. **Configure environment variables**:

   ```bash
   export HCLOUD_TOKEN="your-hetzner-token"
   export CLOUDFLARE_API_TOKEN="your-cloudflare-token"
   export CLOUDFLARE_ACCOUNT_ID="your-account-id"
   export CLOUDFLARE_ZONE_ID="your-zone-id"
   export CLOUDFLARE_RECORD_NAME="your-domain"
   ```

3. **Initialize Terraform**:
   ```bash
   cd infra-terraform
   terraform init
   ```

### Deployment Process

1. **Provision Infrastructure**:

   ```bash
   terraform apply -var="hcloud_token=$HCLOUD_TOKEN" \
                   -var="cloudflare_api_token=$CLOUDFLARE_API_TOKEN" \
                   -var="cloudflare_account_id=$CLOUDFLARE_ACCOUNT_ID" \
                   -var="cloudflare_zone_id=$CLOUDFLARE_ZONE_ID" \
                   -var="cloudflare_record_name=$CLOUDFLARE_RECORD_NAME"
   ```

2. **Configure Servers**:
   ```bash
   cd ../docker
   docker-compose up --build
   ```

### Configuration Variables

Key configurable parameters in `infra-terraform/variables.tf`:

- `node_count`: Number of servers to provision (default: 1)
- `server_type`: Hetzner Cloud server type (default: cax11)
- `image`: Operating system image (default: debian-12)
- `admin_username`: Admin user for servers (default: adminuser)
- `node_prefix`: Naming prefix for servers (default: blithe)

## 🔧 Customization Guide

### Adding New Services

1. **Create Ansible Role**:

   ```bash
   mkdir -p config-ansible/roles/new-service/{tasks,templates,defaults,handlers}
   ```

2. **Add Role to Playbook**:

   ```yaml
   # config-ansible/configure-server.yml
   - role: new-service
     tags: ["new-service"]
   ```

3. **Configure Traefik Router**:
   Add service configuration to `config-ansible/roles/traefik/templates/dynamic_conf.yml.j2`

### Modifying Security Rules

Update firewall rules in `config-ansible/roles/security/tasks/main.yml`:

```yaml
- name: Allow custom service
  ufw:
    rule: allow
    port: "8080"
    proto: tcp
```

### Scaling Infrastructure

Modify `node_count` variable and reapply Terraform:

```bash
terraform apply -var="node_count=3"
```

## 🔍 Monitoring and Maintenance

### Health Checks

- **Vault Status**: Check via `docker exec vault vault status`
- **Traefik Dashboard**: Available at `https://your-domain/dashboard/`
- **Service Logs**: Monitor via `docker-compose logs -f`

### Backup Strategy

- **Terraform State**: Automatically backed up to Cloudflare R2
- **Vault Data**: File-based storage in `/vault/file`
- **Configuration**: Git-tracked Ansible playbooks and Terraform code

### Updates and Upgrades

- **System Updates**: Automated via unattended-upgrades
- **Docker Images**: Update via `docker-compose pull`
- **Terraform Providers**: Update via `terraform init -upgrade`

## 🔐 Security Considerations

### Secret Management

- Vault initialization keys are stored locally in `.secrets` file
- Terraform state contains sensitive data and is secured in remote backend
- SSH keys are managed separately and not stored in repository

### Network Security

- Default deny firewall policy with explicit allow rules
- SSH access restricted to key-based authentication
- Services exposed only through Traefik reverse proxy
- Internal Docker networks for service isolation

### Access Control

- Admin user with sudo privileges created during provisioning
- Vault token-based authentication for secrets access
- Role-based access control for different service components

## 🐛 Troubleshooting

### Common Issues

1. **Terraform State Lock**: If state is locked, check for concurrent runs
2. **Ansible Connection**: Verify SSH keys and firewall rules
3. **Vault Initialization**: Ensure Vault container is running before initialization
4. **Traefik Certificates**: Check Cloudflare API credentials and DNS propagation

### Debug Commands

```bash
# Check Terraform state
terraform show

# Test Ansible connectivity
ansible hcloud_nodes -i config-ansible/inventory.yml -m ping

# Check Docker services
docker-compose ps

# View Vault status
docker exec vault vault status
```

## 📚 Additional Resources

- [Terraform Documentation](https://www.terraform.io/docs)
- [Ansible Documentation](https://docs.ansible.com)
- [Traefik Documentation](https://doc.traefik.io/traefik)
- [Vault Documentation](https://www.vaultproject.io/docs)
- [Hetzner Cloud Documentation](https://docs.hetzner.com/cloud)
- [Cloudflare API Documentation](https://developers.cloudflare.com/api)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

**Note**: This infrastructure is designed for production use but should be thoroughly tested in a staging environment before deployment to critical systems.
