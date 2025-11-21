from kubernetes import client, config
from typing import Any, Dict, Optional
import base64

from plugins import SecretSource


class KubernetesSource(SecretSource):
    """Kubernetes secret source."""
    
    @property
    def name(self) -> str:
        return "kubernetes"
    
    def fetch(self, config: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Optional[str]:
        logger = context.get('logger') if context else None
        
        namespace = config.get('namespace', 'default')
        secret_name = config['secret_name']
        secret_key = config.get('secret_key', 'value')
        
        try:
            # Load Kubernetes configuration
            if config.get('kubeconfig'):
                config.load_kube_config(config_file=config['kubeconfig'])
            else:
                # Try in-cluster config first, then fallback to default kubeconfig
                try:
                    config.load_incluster_config()
                except:
                    config.load_kube_config()
            
            # Create API client
            v1 = client.CoreV1Api()
            
            # Get the secret
            secret = v1.read_namespaced_secret(name=secret_name, namespace=namespace)
            
            # Decode the secret value
            if secret_key in secret.data:
                value = base64.b64decode(secret.data[secret_key]).decode('utf-8')
            else:
                value = None
            
            if value and logger:
                logger(f"Found secret '{secret_key}' in Kubernetes secret '{secret_name}' in namespace '{namespace}'", 'vv')
            elif logger:
                logger(f"Key '{secret_key}' not found in Kubernetes secret '{secret_name}'", 'vv')
            
            return value
            
        except Exception as e:
            if logger:
                logger(f"Failed to fetch secret from Kubernetes: {e}", 'vv')
            return None
    
    def can_provision(self) -> bool:
        return True
    
    def _do_provision(self, config: Dict[str, Any], value: str, context: Optional[Dict[str, Any]] = None) -> bool:
        logger = context.get('logger') if context else None
        
        namespace = config.get('namespace', 'default')
        secret_name = config['secret_name']
        secret_key = config.get('secret_key', 'value')
        
        try:
            # Load Kubernetes configuration
            if config.get('kubeconfig'):
                config.load_kube_config(config_file=config['kubeconfig'])
            else:
                try:
                    config.load_incluster_config()
                except:
                    config.load_kube_config()
            
            # Create API client
            v1 = client.CoreV1Api()
            
            # Try to get existing secret
            try:
                secret = v1.read_namespaced_secret(name=secret_name, namespace=namespace)
                # Update existing secret
                if secret.data is None:
                    secret.data = {}
                secret.data[secret_key] = base64.b64encode(value.encode('utf-8')).decode('utf-8')
                v1.patch_namespaced_secret(name=secret_name, namespace=namespace, body=secret)
            except:
                # Create new secret
                secret = client.V1Secret(
                    metadata=client.V1ObjectMeta(name=secret_name),
                    data={secret_key: base64.b64encode(value.encode('utf-8')).decode('utf-8')}
                )
                v1.create_namespaced_secret(namespace=namespace, body=secret)
            
            if logger:
                logger(f"Successfully provisioned secret to Kubernetes '{secret_name}' in namespace '{namespace}'", 'vv')
            
            return True
            
        except Exception as e:
            if logger:
                logger(f"Failed to provision secret to Kubernetes: {e}")
            return False