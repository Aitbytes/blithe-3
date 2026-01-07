# AGENTS.md

## Build/Lint/Test Commands

### Terraform

```bash
cd infra-terraform
terraform fmt -check -recursive  # Format check
terraform validate                # Validate syntax
terraform plan                    # Plan changes
terraform apply                   # Apply changes
./terraform-wrapper.sh plan       # Plan with secrets
./terraform-wrapper.sh apply      # Apply with secrets
```

### Ansible

```bash
cd config-ansible
ansible-playbook configure-server.yml --syntax-check  # Syntax check
ansible-lint config-ansible/                          # Lint Ansible code
ansible-playbook -i inventory.yml configure-server.yml --check  # Dry run
```

### Docker

```bash
cd docker
docker-compose config              # Validate compose files
docker-compose up --build           # Build and run
docker build -t blithe-ansible -f docker/Dockerfile .  # Build Ansible image
```

### Python (Secret Management)

```bash
cd secret-management
PYTHONPATH=src pytest tests/unit/ -v   # Run unit tests
PYTHONPATH=src pytest tests/ -v        # Run all tests
python -m flake8 src/                  # Lint Python code
python -m mypy src/                    # Type checking
```

## Code Style Guidelines

### General

- Use 2-space indentation for YAML files
- Use 4-space indentation for Python files
- Follow PEP 8 for Python code
- Use descriptive variable and function names

### Terraform

- Use snake_case for resource names
- Include description tags for all variables
- Keep resource blocks logically grouped
- Use consistent naming conventions across environments

### Ansible

- Use FQCN (fully qualified collection names) for modules
- Include proper error handling with failed_when conditions
- Use tags for playbook organization
- Keep tasks idempotent and declarative

### Python

- Use type hints for function signatures
- Include docstrings for classes and public methods
- Handle exceptions gracefully with specific error types
- Use f-strings for string formatting

### Security

- Never commit secrets or sensitive data
- Use environment variables for configuration
- Validate all external inputs
- Follow principle of least privilege

## Contribution Guide: Data Flow & Operations

### 1. Provisioning New Machines

**Step 1: Define Server Configuration**
Edit `infra-terraform/terraform.tfvars` (copy from `example.configuration.tfvars`):

```hcl
servers = {
  new-server = {
    server_type      = "cax11"           # ARM-based, cheap
    domain_name      = "new.example.com" # Public domain
    zone_id          = "your-zone-id"    # Cloudflare zone
    image            = "debian-12"
    location         = "nbg1"
    backups          = true
    delete_protection = false
  }
}
```

**Data Flow:**

1. `terraform.tfvars` → `main.tf` (creates Hetzner servers)
2. `main.tf` → `inventory.tf` (generates Ansible inventory)
3. `inventory.tftpl` → `../config-ansible/inventory.yml`

**Step 2: Apply Infrastructure**

```bash
cd infra-terraform
terraform init
terraform plan -var-file="terraform.tfvars"
terraform apply -var-file="terraform.tfvars"
```

**Step 3: Configure Server**

```bash
cd ../docker
docker-compose up --build
```

### 2. Creating New Ansible Roles

**Step 1: Create Role Structure**

```bash
mkdir -p config-ansible/roles/new-service/{tasks,templates,defaults,handlers}
```

**Step 2: Define Role Variables**
Create `config-ansible/roles/new-service/defaults/main.yml`:

```yaml
---
new_service_port: "8080"
new_service_image: "nginx:latest"
new_service_domain: "new-service.{{ hostname }}"
```

**Step 3: Create Tasks**
Create `config-ansible/roles/new-service/tasks/main.yml`:

```yaml
---
- name: Create service directories
  file:
    path: "{{ docker_base_dir }}/compose/new-service"
    state: directory

- name: Deploy docker-compose configuration
  template:
    src: docker-compose.yml.j2
    dest: "{{ docker_base_dir }}/compose/new-service/docker-compose.yml"

- name: Start service
  community.docker.docker_compose_v2:
    project_src: "{{ docker_base_dir }}/compose/new-service/"
    state: present
```

**Step 4: Add to Main Playbook**
Edit `config-ansible/configure-server.yml`:

```yaml
- name: Configure New Server
  hosts: blithe-main
  roles:
    - role: new-service
      tags: ["new-service"]
```

### 3. Deploying & Exposing Services

**Step 1: Add Service to Traefik Configuration**
Edit `config-ansible/roles/traefik/defaults/main.yml`:

```yaml
traefik_services:
  - name: new-service
    domain: new-service.{{ hostname }}
    url: "http://new-service:8080/"
    basic_auth: true # Set to false for public access
```

**Data Flow:**

1. `traefik/defaults/main.yml` → `traefik/templates/dynamic_conf.yml.j2`
2. Traefik reads dynamic config and creates routes
3. External traffic → Cloudflare DNS → Traefik → Docker service

**Step 2: Create Service Role**
Follow the role creation steps above, ensuring the service exposes the correct port.

**Step 3: Apply Configuration**

```bash
cd docker
docker-compose up --build
# Or run specific role:
ansible-playbook -i ../config-ansible/inventory.yml \
  ../config-ansible/configure-server.yml --tags "new-service"
```

### 4. Secret Management Integration

**Package Structure:**

```
secret-management/
├── config/
│   └── secrets.yml              # Secrets configuration
├── src/secret_management/       # Main Python package
│   ├── core/                    # Core modules (config, exceptions, plugin_manager, etc.)
│   └── integrations/            # Ansible & Terraform integrations
└── tests/                       # Test suite
```

**Adding New Secrets:**
Edit `secret-management/config/secrets.yml`:

```yaml
new_service_password:
  - source: kv-v2
    path: blithe/new-service
    key: password
  - source: generate
    length: 32
  - source: env
    key: NEW_SERVICE_PASSWORD
```

**Using Secrets in Ansible:**

```yaml
- name: Configure service with secret
  template:
    src: config.yml.j2
    dest: "{{ service_config_dir }}/config.yml"
  vars:
    service_password: "{{ lookup('custom_secrets', 'new_service_password') }}"
```

**Data Flow:**

1. Ansible task → `src/secret_management/integrations/ansible/custom_secrets.py` lookup plugin
2. Lookup plugin → `src/secret_management/core/secret_processor.py`
3. Secret processor → Multiple sources (Vault → files → env → generate)
4. Result returned to Ansible task

**Development Setup:**

```bash
cd secret-management
export PYTHONPATH=src  # Required for imports to work
pytest tests/unit/ -v  # Run tests
```

### 5. Complete Service Deployment Example

**Example: Deploy CouchDB Service**

1. **Infrastructure**: Server defined in `terraform.tfvars`
2. **Role**: `config-ansible/roles/couchdb/` with tasks and templates
3. **Traefik**: Service added to `traefik/defaults/main.yml`
4. **Secrets**: Admin credentials in `secrets.yml`
5. **Deployment**: `docker-compose up` applies all changes

**Example: Deploy Grist Service**

1. **Infrastructure**: Server defined in `terraform.tfvars`
2. **Role**: `config-ansible/roles/grist/` with tasks and templates
3. **Traefik**: Service added to `traefik/defaults/main.yml`
4. **Secrets**: Database credentials in `secrets.yml`
5. **Deployment**: `docker-compose up` applies all changes

**Data Flow Summary:**

```
Terraform (servers) → Ansible Inventory → Ansible Roles → Docker Services → Traefik Routes → External Access
                    ↓
                Secret Management → Vault/Files/Env → Service Configuration
```

### 6. Testing & Validation

**Test Infrastructure:**

```bash
cd infra-terraform
terraform plan -detailed-exitcode
echo $?
# 0 = no changes, 1 = changes present, 2 = error
```

**Test Configuration:**

```bash
cd config-ansible
ansible-playbook configure-server.yml --syntax-check
ansible-playbook configure-server.yml --check
```

**Test Service Access:**

```bash
# Test Traefik route
curl -k https://new-service.example.com

# Test Docker service
docker exec -it new-service curl http://localhost:8080/health
```

### 7. Common Patterns

**Service Template Pattern:**

- All services follow: `roles/{service}/tasks/main.yml` → `docker-compose.yml.j2`
- Consistent directory structure: `/srv/docker/compose/{service}/`
- Health checks via `uri` module with retries

**Secret Pattern:**

- Define in `secrets.yml` with fallback chain
- Use in Ansible via `lookup('custom_secrets', 'secret_name')`
- Auto-provision back to Vault when found from other sources

**Networking Pattern:**

- Services on Docker networks
- Traefik as only public-facing component
- Internal services use Docker DNS (service names)
