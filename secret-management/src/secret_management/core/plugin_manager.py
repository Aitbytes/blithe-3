
import os
import importlib.util
import inspect
from typing import Dict, List, Optional, Type, Any
from secret_management.core.plugins import SecretSource, AuthMethod, PluginRegistry
from secret_management.core.exceptions import PluginError, PluginLoadError


class PluginManager:
    """Central coordinator for plugin loading, registration, and lifecycle management."""
    
    def __init__(self, registry: Optional[PluginRegistry] = None):
        self.registry = registry if registry is not None else PluginRegistry()
        self._loaded_plugins: Dict[str, List[str]] = {
            'sources': [],
            'auth_methods': []
        }
        self._plugin_directories: Dict[str, Optional[str]] = {
            'sources': None,
            'auth_methods': None
        }
    
    def register_builtin_plugins(self):
        """Register all built-in source and auth method plugins."""
        from .sources import (
            VaultKvV2Source, FileSource, EnvironmentSource, 
            GenerateSource, GenerateHtpasswdSource
        )
        from .auth_methods import TokenAuthMethod, AppRoleAuthMethod
        
        builtin_sources = [
            VaultKvV2Source(),
            FileSource(),
            EnvironmentSource(),
            GenerateSource(),
            GenerateHtpasswdSource()
        ]
        
        builtin_auth_methods = [
            TokenAuthMethod(),
            AppRoleAuthMethod()
        ]
        
        for source in builtin_sources:
            self.registry.register_source(source)
            self._loaded_plugins['sources'].append(source.__class__.__name__)
        
        for auth_method in builtin_auth_methods:
            self.registry.register_auth_method(auth_method)
            self._loaded_plugins['auth_methods'].append(auth_method.__class__.__name__)
    
    def load_external_plugins(self, sources_dir: str = None, auth_dir: str = None):
        """Load external plugins from configured directories."""
        if sources_dir:
            self._plugin_directories['sources'] = sources_dir
            self._load_plugins_from_directory(sources_dir, 'source')
        
        if auth_dir:
            self._plugin_directories['auth_methods'] = auth_dir
            self._load_plugins_from_directory(auth_dir, 'auth_method')
    
    def _load_plugins_from_directory(self, directory: str, plugin_type: str):
        """Load plugins from a directory based on type."""
        if not os.path.isdir(directory):
            return
        
        for filename in os.listdir(directory):
            if filename.endswith('.py') and not filename.startswith('_'):
                self._load_plugin_file(os.path.join(directory, filename), plugin_type)
    
    def _load_plugin_file(self, filepath: str, plugin_type: str):
        """Load a single plugin file."""
        module_name = os.path.basename(filepath)[:-3]
        
        try:
            spec = importlib.util.spec_from_file_location(module_name, filepath)
            if spec is None or spec.loader is None:
                return
            
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            if plugin_type == 'source':
                self._register_source_plugins_from_module(module)
            elif plugin_type == 'auth_method':
                self._register_auth_method_plugins_from_module(module)
                
        except Exception as e:
            raise PluginLoadError(f"Failed to load plugin from {filepath}: {e}")
    
    def _register_source_plugins_from_module(self, module: Any):
        """Find and register all SecretSource subclasses in a module."""
        for name, obj in inspect.getmembers(module):
            if (inspect.isclass(obj) and 
                issubclass(obj, SecretSource) and 
                obj != SecretSource):
                try:
                    plugin_instance = obj()
                    self.registry.register_source(plugin_instance)
                    self._loaded_plugins['sources'].append(obj.__name__)
                except Exception as e:
                    raise PluginError(f"Failed to register source plugin {obj.__name__}: {e}")
    
    def _register_auth_method_plugins_from_module(self, module: Any):
        """Find and register all AuthMethod subclasses in a module."""
        for name, obj in inspect.getmembers(module):
            if (inspect.isclass(obj) and 
                issubclass(obj, AuthMethod) and 
                obj != AuthMethod):
                try:
                    plugin_instance = obj()
                    self.registry.register_auth_method(plugin_instance)
                    self._loaded_plugins['auth_methods'].append(obj.__name__)
                except Exception as e:
                    raise PluginError(f"Failed to register auth method plugin {obj.__name__}: {e}")
    
    def get_loaded_plugins(self) -> Dict[str, List[str]]:
        """Get list of loaded plugin names by type."""
        return self._loaded_plugins.copy()
    
    def get_plugin_directories(self) -> Dict[str, Optional[str]]:
        """Get configured plugin directories."""
        return self._plugin_directories.copy()
    
    def health_check(self) -> Dict[str, Any]:
        """Perform health checks on all registered plugins."""
        health_status = {
            'sources': {},
            'auth_methods': {},
            'overall_status': 'healthy'
        }
        
        for name in self.registry.list_sources():
            source = self.registry.get_source(name)
            try:
                is_healthy = source.health_check() if hasattr(source, 'health_check') else True
                health_status['sources'][name] = {
                    'status': 'healthy' if is_healthy else 'unhealthy',
                    'loaded': True
                }
                if not is_healthy:
                    health_status['overall_status'] = 'degraded'
            except Exception as e:
                health_status['sources'][name] = {
                    'status': 'error',
                    'error': str(e),
                    'loaded': True
                }
                health_status['overall_status'] = 'degraded'
        
        for name in self.registry.list_auth_methods():
            auth_method = self.registry.get_auth_method(name)
            try:
                is_healthy = auth_method.health_check() if hasattr(auth_method, 'health_check') else True
                health_status['auth_methods'][name] = {
                    'status': 'healthy' if is_healthy else 'unhealthy',
                    'loaded': True
                }
                if not is_healthy:
                    health_status['overall_status'] = 'degraded'
            except Exception as e:
                health_status['auth_methods'][name] = {
                    'status': 'error',
                    'error': str(e),
                    'loaded': True
                }
                health_status['overall_status'] = 'degraded'
        
        return health_status
    
    def validate_plugin_dependencies(self) -> List[str]:
        """Validate that all plugin dependencies are satisfied."""
        errors = []
        
        for name in self.registry.list_sources():
            source = self.registry.get_source(name)
            if hasattr(source, 'dependencies'):
                for dep in source.dependencies:
                    if dep not in self.registry.list_sources():
                        errors.append(f"Source plugin '{name}' depends on missing plugin '{dep}'")
        
        for name in self.registry.list_auth_methods():
            auth_method = self.registry.get_auth_method(name)
            if hasattr(auth_method, 'dependencies'):
                for dep in auth_method.dependencies:
                    if dep not in self.registry.list_auth_methods():
                        errors.append(f"Auth method plugin '{name}' depends on missing plugin '{dep}'")
        
        return errors
