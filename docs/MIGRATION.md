# Infrastructure Migration: Count-based to Map-based Configuration

## Overview

This document describes the migration from count-based to map-based Terraform configuration for the blithe-3 infrastructure project. This migration enables better scalability and support for multiple servers with different domains and configurations.

## Problem Statement

The original infrastructure used a count-based approach:
- Single server type configuration
- All servers had identical settings
- Limited to one domain per infrastructure
- Difficult to scale or customize individual servers

## Solution Architecture

### Before (Count-based)
```hcl
resource "hcloud_server" "nodes" {
  count = var.node_count
  name  = "${var.node_prefix}-main"
  # Single configuration for all servers
}
```

### After (Map-based)
```hcl
resource "hcloud_server" "nodes" {
  for_each = var.servers
  name     = "${var.node_prefix}-${each.key}"
  # Individual configuration per server
}
```

## Migration Process

### 1. Configuration Changes

#### Variables Update (`variables.tf`)
- Replaced `node_count`, `server_type`, `image` with `servers` map
- Added `zone_id` support for multi-domain DNS management
- Maintained backward compatibility

#### Main Resources (`main.tf`)
- Changed from `count` to `for_each` iteration
- Added per-server DNS record creation
- Implemented zone-specific DNS management
- Added `ignore_changes` lifecycle to preserve existing servers

#### DNS Management
- Automatic DNS record creation for each server with domain
- Wildcard subdomain support
- Multi-zone Cloudflare support

#### Outputs (`outputs.tf`)
- Enhanced server information output
- DNS record mapping
- Better visibility into infrastructure state

### 2. State Migration

#### Challenge
Terraform treats `hcloud_server.nodes[0]` (count) and `hcloud_server.nodes["main"]` (for_each) as different resources.

#### Solution: State Import
```bash
# Import existing server
terraform import hcloud_server.nodes["main"] 112001889

# Import existing DNS records
terraform import cloudflare_dns_record.server_dns["main"] zone_id/record_id
terraform import cloudflare_dns_record.server_wildcard_dns["main"] zone_id/record_id

# Remove old resources from state
terraform state rm hcloud_server.nodes[0]
terraform state rm cloudflare_dns_record.main_dns_record
terraform state rm cloudflare_dns_record.wildcard_subdomain
```

### 3. Configuration Files

#### Example Configuration (`testing.tfvars`)
```hcl
servers = {
  main = {
    server_type      = "cax11"
    domain_name      = "aitbytes.fyi"
    zone_id          = "85dbea32fbd1e9e53e72636900c39f8e"
    location         = "nbg1"
    backups          = false
    delete_protection = false
  },
  web = {
    server_type      = "cx23"
    domain_name      = "aitbytes.dev"
    zone_id          = "5475201f4fb1dc4797f8246737323f53"
    location         = "fsn1"
    backups          = true
    delete_protection = true
  }
}
```

## Benefits of Map-based Approach

### 1. **Scalability**
- Easy to add/remove servers
- No need to modify core configuration
- Individual server lifecycle management

### 2. **Flexibility**
- Different server types per workload
- Multiple domain support
- Location-specific deployments
- Custom backup and protection settings

### 3. **DNS Management**
- Automatic DNS record creation
- Multi-zone Cloudflare support
- Wildcard subdomain handling
- Domain-specific zone management

### 4. **Maintainability**
- Clear server identification
- Better state management
- Enhanced visibility through outputs

## Usage Examples

### Single Server Setup
```hcl
servers = {
  main = {
    server_type = "cax11"
    domain_name = "example.com"
    zone_id     = "zone-id"
  }
}
```

### Multi-Environment Setup
```hcl
servers = {
  prod = {
    server_type = "cax21"
    domain_name = "prod.example.com"
    zone_id     = "prod-zone-id"
    backups     = true
  },
  dev = {
    server_type = "cax11"
    domain_name = "dev.example.com"
    zone_id     = "dev-zone-id"
    backups     = false
  }
}
```

### Mixed Services Setup
```hcl
servers = {
  web = {
    server_type = "cax21"
    domain_name = "example.com"
    zone_id     = "web-zone-id"
  },
  api = {
    server_type = "cpx11"
    domain_name = "api.example.com"
    zone_id     = "api-zone-id"
  },
  database = {
    server_type = "cax21"
    domain_name = ""  # No public DNS
    backups     = true
    delete_protection = true
  }
}
```

## Migration Commands

### Pre-Migration Backup
```bash
# Backup current state (if local)
cp terraform.tfstate terraform.tfstate.backup
```

### Migration Steps
```bash
# 1. Import existing server
terraform import hcloud_server.nodes["main"] SERVER_ID

# 2. Import DNS records
terraform import cloudflare_dns_record.server_dns["main"] ZONE_ID/RECORD_ID
terraform import cloudflare_dns_record.server_wildcard_dns["main"] ZONE_ID/RECORD_ID

# 3. Remove old resources
terraform state rm hcloud_server.nodes[0]
terraform state rm cloudflare_dns_record.main_dns_record
terraform state rm cloudflare_dns_record.wildcard_subdomain

# 4. Verify migration
terraform plan

# 5. Apply changes
terraform apply
```

## Post-Migration Verification

### Check Infrastructure State
```bash
# List all servers
terraform output server_info

# Check DNS records
terraform output dns_records

# Verify inventory
cat ../config-ansible/inventory.yml
```

### Expected Results
- Existing server preserved with same IP
- Existing DNS records maintained
- New servers created as specified
- Ansible inventory updated with all servers

## Troubleshooting

### Common Issues

1. **Resource Replacement Required**
   - Add `ignore_changes` lifecycle to prevent unnecessary replacements
   - Focus on `user_data` and `ssh_keys` for existing servers

2. **DNS Record Import Errors**
   - Use format: `zone_id/record_id`
   - Verify zone IDs in Cloudflare dashboard

3. **State Conflicts**
   - Remove old count-based resources from state
   - Ensure no duplicate resource names

### Recovery
If migration fails:
```bash
# Restore from backup (if local)
cp terraform.tfstate.backup terraform.tfstate

# Or manually edit state to revert changes
terraform state pull > state.json
# Edit state.json
terraform state push state.json
```

## Future Enhancements

### Potential Improvements
1. **Auto-scaling**: Dynamic server addition based on metrics
2. **Load Balancing**: Integrated load balancer configuration
3. **Multi-cloud**: Support for additional cloud providers
4. **Service Discovery**: Automatic service registration
5. **Monitoring**: Built-in monitoring and alerting

### Configuration Templates
- Predefined server templates for common workloads
- Environment-specific configurations
- Cost optimization presets

## Conclusion

The migration to map-based configuration successfully addresses the limitations of the count-based approach while preserving existing infrastructure. The new architecture provides:

- ✅ **Better scalability** for growing infrastructure needs
- ✅ **Enhanced flexibility** for diverse workloads
- ✅ **Improved maintainability** through clearer resource management
- ✅ **Multi-domain support** for complex deployments
- ✅ **Zero-downtime migration** preserving existing services

This foundation enables future growth and simplifies infrastructure management for the blithe-3 project.