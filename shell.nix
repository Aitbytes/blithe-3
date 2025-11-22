{ pkgs ? import <nixpkgs> { config.allowUnfree = true; } }:

pkgs.mkShell {
  name = "blithe-3-infrastructure";

  buildInputs = with pkgs; [
    # Core utilities
    git
    curl
    wget
    jq
    yq  # YAML processing tool used in Dockerfile

    # Terraform and related tools
    terraform
    terraform-ls
    tflint

    # Ansible
    ansible
    ansible-lint

    # Python with required packages
    (python3.withPackages (ps: with ps; [
      # Core dependencies for secret management
      pyyaml
      hvac  # HashiCorp Vault client
      passlib  # Password hashing for htpasswd generation
      
      # Additional useful packages
      requests
      pytest
      cryptography
    ]))

    # Container tools
    docker
    docker-compose

    # Cloud provider CLI tools
    hcloud  # Hetzner Cloud CLI

    # Security and secret management tools
    vault  # HashiCorp Vault client
    age  # Modern encryption tool
    sops  # Secrets operations

    # Development tools
    pre-commit
    shellcheck
    yamllint
  ];

  shellHook = ''
    echo "🚀 Blithe-3 Infrastructure Development Environment"
    echo "📦 Available tools:"
    echo "  - Terraform: $(terraform version | head -n1)"
    echo "  - Ansible: $(ansible --version | head -n1)"
    echo "  - Python: $(python3 --version)"
    echo "  - Vault: $(vault version | head -n1)"
    echo "  - HCloud CLI: $(hcloud version | head -n1)"
    echo ""
    echo "🔐 Secret Management Setup:"
    echo "  - Set VAULT_ADDR environment variable"
    echo "  - Set VAULT_TOKEN environment variable"
    echo "  - Or create .secrets file with vault_root_token"
    echo ""
    echo "📝 Quick Start:"
    echo "  cd infra-terraform && terraform init"
    echo "  cd ../config-ansible && ansible-playbook configure-server.yml"
    echo ""
  '';

  # Environment variables for development
  VAULT_ADDR = "https://hashi-vault.aitbytes.fyi";
  
  # Enable Docker if available
  DOCKER_BUILDKIT = "1";
  COMPOSE_DOCKER_CLI_BUILD = "1";
}
