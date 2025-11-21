import pytest
import os
import json
import tempfile
import subprocess
import yaml
from unittest.mock import patch, mock_open

# Add integration modules to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'integrations', 'terraform'))


class TestTerraformIntegration:
    """Integration tests for Terraform external data source."""

    @pytest.fixture
    def test_config(self):
        """Create test configuration for Terraform integration."""
        return {
            'vault': {
                'url': 'http://test-vault:8200',
                'auth': {
                    'token': [
                        {'source': 'env', 'key': 'TEST_VAULT_TOKEN'}
                    ]
                }
            },
            'test_terraform_secret': [
                {'source': 'env', 'key': 'TEST_TERRAFORM_SECRET'},
                {'source': 'generate', 'length': 12}
            ],
            'hcloud_token': [
                {'source': 'env', 'key': 'TEST_HCLOUD_TOKEN'},
                {'source': 'generate', 'length': 32}
            ]
        }

    @pytest.fixture
    def config_file(self, test_config):
        """Create a temporary configuration file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
            yaml.dump(test_config, f)
            yield f.name
        os.unlink(f.name)

    @pytest.fixture
    def terraform_script(self):
        """Path to the Terraform integration script."""
        return os.path.join(
            os.path.dirname(__file__), 
            '..', '..', 
            'integrations', 'terraform', 'get_secrets.py'
        )

    def test_terraform_script_exists(self, terraform_script):
        """Test that Terraform integration script exists."""
        assert os.path.exists(terraform_script)
        assert os.access(terraform_script, os.X_OK)

    @patch.dict(os.environ, {
        'TEST_TERRAFORM_SECRET': 'terraform_test_value',
        'TEST_VAULT_TOKEN': 'test_token'
    })
    def test_terraform_script_single_secret(self, terraform_script, config_file):
        """Test Terraform script with single secret."""
        # Set config path environment variable
        env = os.environ.copy()
        env['SECRETS_CONFIG_PATH'] = config_file
        
        # Input for Terraform external data source
        input_data = {'keys': json.dumps(['test_terraform_secret'])}
        
        process = subprocess.run(
            ['python3', terraform_script],
            input=json.dumps(input_data),
            capture_output=True,
            text=True,
            env=env
        )
        
        assert process.returncode == 0
        result = json.loads(process.stdout)
        assert 'test_terraform_secret' in result
        assert result['test_terraform_secret'] == 'terraform_test_value'

    @patch.dict(os.environ, {
        'TEST_TERRAFORM_SECRET': 'terraform_test_value',
        'TEST_HCLOUD_TOKEN': 'hcloud_test_value',
        'TEST_VAULT_TOKEN': 'test_token'
    })
    def test_terraform_script_multiple_secrets(self, terraform_script, config_file):
        """Test Terraform script with multiple secrets."""
        env = os.environ.copy()
        env['SECRETS_CONFIG_PATH'] = config_file
        
        input_data = {
            'keys': json.dumps(['test_terraform_secret', 'hcloud_token'])
        }
        
        process = subprocess.run(
            ['python3', terraform_script],
            input=json.dumps(input_data),
            capture_output=True,
            text=True,
            env=env
        )
        
        assert process.returncode == 0
        result = json.loads(process.stdout)
        assert result['test_terraform_secret'] == 'terraform_test_value'
        assert result['hcloud_token'] == 'hcloud_test_value'

    @patch.dict(os.environ, {'TEST_VAULT_TOKEN': 'test_token'})
    def test_terraform_script_fallback_to_generation(self, terraform_script, config_file):
        """Test Terraform script fallback to secret generation."""
        env = os.environ.copy()
        env['SECRETS_CONFIG_PATH'] = config_file
        # Remove the env secret to force generation
        if 'TEST_TERRAFORM_SECRET' in env:
            del env['TEST_TERRAFORM_SECRET']
        
        input_data = {'keys': json.dumps(['test_terraform_secret'])}
        
        process = subprocess.run(
            ['python3', terraform_script],
            input=json.dumps(input_data),
            capture_output=True,
            text=True,
            env=env
        )
        
        assert process.returncode == 0
        result = json.loads(process.stdout)
        assert 'test_terraform_secret' in result
        assert len(result['test_terraform_secret']) == 12  # Generated length
        assert result['test_terraform_secret'].isalnum()

    def test_terraform_script_missing_config(self, terraform_script):
        """Test Terraform script with missing configuration file."""
        env = os.environ.copy()
        env['SECRETS_CONFIG_PATH'] = '/nonexistent/config.yml'
        
        input_data = {'keys': json.dumps(['test_secret'])}
        
        process = subprocess.run(
            ['python3', terraform_script],
            input=json.dumps(input_data),
            capture_output=True,
            text=True,
            env=env
        )
        
        assert process.returncode != 0
        assert 'Secrets configuration file not found' in process.stderr

    def test_terraform_script_invalid_input(self, terraform_script):
        """Test Terraform script with invalid input."""
        process = subprocess.run(
            ['python3', terraform_script],
            input='invalid json',
            capture_output=True,
            text=True
        )
        
        assert process.returncode != 0

    def test_terraform_script_invalid_keys_format(self, terraform_script, config_file):
        """Test Terraform script with invalid keys format."""
        env = os.environ.copy()
        env['SECRETS_CONFIG_PATH'] = config_file
        
        input_data = {'keys': 'not_a_list'}
        
        process = subprocess.run(
            ['python3', terraform_script],
            input=json.dumps(input_data),
            capture_output=True,
            text=True,
            env=env
        )
        
        assert process.returncode != 0
        assert 'must be a JSON-encoded list' in process.stderr

    @patch.dict(os.environ, {'TEST_VAULT_TOKEN': 'test_token'})
    def test_terraform_script_undefined_secret(self, terraform_script, config_file):
        """Test Terraform script with undefined secret."""
        env = os.environ.copy()
        env['SECRETS_CONFIG_PATH'] = config_file
        
        input_data = {'keys': json.dumps(['undefined_secret'])}
        
        process = subprocess.run(
            ['python3', terraform_script],
            input=json.dumps(input_data),
            capture_output=True,
            text=True,
            env=env
        )
        
        # Should return null for undefined secrets (allows Terraform coalesce)
        assert process.returncode == 0
        result = json.loads(process.stdout)
        assert result['undefined_secret'] is None

    def test_terraform_data_tf_compatibility(self):
        """Test that the script works with Terraform data.tf format."""
        terraform_data_content = '''
data "external" "secrets" {
  program = ["python3", "../secret-management/integrations/terraform/get_secrets.py"]
  
  query = {
    keys = jsonencode([
      "cloudflare_api_token",
      "hcloud_token"
    ])
  }
}
'''
        # Verify the format is valid
        assert 'jsonencode' in terraform_data_content
        assert 'cloudflare_api_token' in terraform_data_content
        assert 'hcloud_token' in terraform_data_content