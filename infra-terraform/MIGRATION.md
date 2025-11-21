# Migration Strategy: Preserve Existing Infrastructure

## Problem
Terraform wants to destroy and recreate resources because we changed from:
- `count`-based: `hcloud_server.nodes[0]` 
- `for_each`-based: `hcloud_server.nodes["main"]`

## Solution Options

### Option 1: Terraform State Import (Recommended)
Import existing resources into new resource names:

```bash
# 1. Import the existing server to the new resource name
terraform import hcloud_server.nodes[\"main\"] 112001889

# 2. Import existing DNS records
terraform import cloudflare_dns_record.server_dns[\"main\"] 49a373b9f57599b71401ef7e0cfa515d
terraform import cloudflare_dns_record.server_wildcard_dns[\"main\"] 14d26d1b7ab52af84d7fbce62bb5ad0f

# 3. Run plan again - should show no destruction
terraform plan
```

### Option 2: Manual State Editing (More complex)
Edit the Terraform state to rename resources:

```bash
# 1. Pull state
terraform state pull > state.json

# 2. Edit state.json to change resource names
# Change "hcloud_server.nodes[0]" to "hcloud_server.nodes[\"main\"]"
# Change DNS record names accordingly

# 3. Push state back
terraform state push state.json
```

### Option 3: Temporary Dual Configuration (Safest)
Keep both old and new resources temporarily, then migrate:

```bash
# 1. Apply new resources alongside old ones
terraform apply

# 2. Manually migrate data/services to new servers

# 3. Remove old resources from configuration
# 4. Apply again to destroy old resources
```

## Recommended Steps

1. **Backup current state:**
   ```bash
   cp terraform.tfstate terraform.tfstate.backup
   ```

2. **Import existing server:**
   ```bash
   terraform import hcloud_server.nodes[\"main\"] 112001889
   ```

3. **Import DNS records:**
   ```bash
   terraform import cloudflare_dns_record.server_dns[\"main\"] 49a373b9f57599b71401ef7e0cfa515d
   terraform import cloudflare_dns_record.server_wildcard_dns[\"main\"] 14d26d1b7ab52af84d7fbce62bb5ad0f
   ```

4. **Verify plan shows no destruction:**
   ```bash
   terraform plan
   ```

5. **Apply if safe:**
   ```bash
   terraform apply
   ```

## Resource IDs from your output:
- Server ID: 112001889
- Main DNS record ID: 49a373b9f57599b71401ef7e0cfa515d  
- Wildcard DNS record ID: 14d26d1b7ab52af84d7fbce62bb5ad0f

## After Migration
Your existing server "blithe-main" with IP "91.98.19.13" will be preserved and associated with the new map-based configuration.