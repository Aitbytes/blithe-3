import boto3
from typing import Any, Dict, Optional

from plugins import SecretSource


class S3Source(SecretSource):
    """AWS S3 secret source."""
    
    @property
    def name(self) -> str:
        return "s3"
    
    def fetch(self, config: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Optional[str]:
        logger = context.get('logger') if context else None
        
        bucket = config['bucket']
        key = config['key']
        secret_key = config.get('secret_key', 'value')
        
        try:
            # Get AWS credentials from config or environment
            aws_config = config.get('aws', {})
            session = boto3.Session(
                aws_access_key_id=aws_config.get('access_key_id') or os.environ.get('AWS_ACCESS_KEY_ID'),
                aws_secret_access_key=aws_config.get('secret_access_key') or os.environ.get('AWS_SECRET_ACCESS_KEY'),
                region_name=aws_config.get('region') or os.environ.get('AWS_DEFAULT_REGION', 'us-east-1')
            )
            
            s3_client = session.client('s3')
            
            # Download and parse the secret file
            response = s3_client.get_object(Bucket=bucket, Key=key)
            content = response['Body'].read().decode('utf-8')
            
            # If the content is JSON/YAML, extract the specific key
            if secret_key != 'raw':
                import yaml
                try:
                    data = yaml.safe_load(content)
                    value = data.get(secret_key)
                except yaml.YAMLError:
                    # If parsing fails, treat as raw content
                    value = content
            else:
                value = content
            
            if value and logger:
                logger(f"Found secret '{secret_key}' in S3 bucket '{bucket}' at key '{key}'", 'vv')
            
            return value
            
        except Exception as e:
            if logger:
                logger(f"Failed to fetch secret from S3: {e}", 'vv')
            return None
    
    def can_provision(self) -> bool:
        return True
    
    def _do_provision(self, config: Dict[str, Any], value: str, context: Optional[Dict[str, Any]] = None) -> bool:
        logger = context.get('logger') if context else None
        
        bucket = config['bucket']
        key = config['key']
        secret_key = config.get('secret_key', 'value')
        
        try:
            # Get AWS credentials
            aws_config = config.get('aws', {})
            session = boto3.Session(
                aws_access_key_id=aws_config.get('access_key_id') or os.environ.get('AWS_ACCESS_KEY_ID'),
                aws_secret_access_key=aws_config.get('secret_access_key') or os.environ.get('AWS_SECRET_ACCESS_KEY'),
                region_name=aws_config.get('region') or os.environ.get('AWS_DEFAULT_REGION', 'us-east-1')
            )
            
            s3_client = session.client('s3')
            
            # Try to download existing content
            try:
                response = s3_client.get_object(Bucket=bucket, Key=key)
                existing_content = response['Body'].read().decode('utf-8')
                
                # Parse existing content if it's structured
                if secret_key != 'raw':
                    import yaml
                    try:
                        data = yaml.safe_load(existing_content) or {}
                        data[secret_key] = value
                        content = yaml.dump(data)
                    except yaml.YAMLError:
                        content = value
                else:
                    content = value
            except Exception:
                # File doesn't exist or can't be parsed, create new
                if secret_key != 'raw':
                    import yaml
                    data = {secret_key: value}
                    content = yaml.dump(data)
                else:
                    content = value
            
            # Upload the updated content
            s3_client.put_object(Bucket=bucket, Key=key, Body=content.encode('utf-8'))
            
            if logger:
                logger(f"Successfully provisioned secret to S3 bucket '{bucket}' at key '{key}'", 'vv')
            
            return True
            
        except Exception as e:
            if logger:
                logger(f"Failed to provision secret to S3: {e}")
            return False