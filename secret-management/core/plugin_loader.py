import os
import importlib.util
import inspect
from typing import List, Type

from plugins import SecretSource, AuthMethod, registry


class PluginLoader:
    """Utility class for loading plugins from external modules."""
    
    @staticmethod
    def load_source_plugins_from_directory(directory: str) -> List[Type[SecretSource]]:
        """Load all source plugins from a directory."""
        plugins = []
        
        if not os.path.isdir(directory):
            return plugins
        
        for filename in os.listdir(directory):
            if filename.endswith('.py') and not filename.startswith('_'):
                module_name = filename[:-3]
                try:
                    # Import the module
                    spec = importlib.util.spec_from_file_location(
                        module_name, 
                        os.path.join(directory, filename)
                    )
                    if spec is None or spec.loader is None:
                        continue
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                    
                    # Find all SecretSource subclasses in the module
                    for name, obj in inspect.getmembers(module):
                        if (inspect.isclass(obj) and 
                            issubclass(obj, SecretSource) and 
                            obj != SecretSource):
                            plugins.append(obj)
                            
                except Exception as e:
                    # Log error but continue loading other plugins
                    print(f"Failed to load plugin from {filename}: {e}")
        
        return plugins
    
    @staticmethod
    def load_auth_method_plugins_from_directory(directory: str) -> List[Type[AuthMethod]]:
        """Load all auth method plugins from a directory."""
        plugins = []
        
        if not os.path.isdir(directory):
            return plugins
        
        for filename in os.listdir(directory):
            if filename.endswith('.py') and not filename.startswith('_'):
                module_name = filename[:-3]
                try:
                    # Import the module
                    spec = importlib.util.spec_from_file_location(
                        module_name, 
                        os.path.join(directory, filename)
                    )
                    if spec is None or spec.loader is None:
                        continue
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                    
                    # Find all AuthMethod subclasses in the module
                    for name, obj in inspect.getmembers(module):
                        if (inspect.isclass(obj) and 
                            issubclass(obj, AuthMethod) and 
                            obj != AuthMethod):
                            plugins.append(obj)
                            
                except Exception as e:
                    # Log error but continue loading other plugins
                    print(f"Failed to load plugin from {filename}: {e}")
        
        return plugins
    
    @staticmethod
    def register_plugins_from_directories(sources_dir: str = None, auth_dir: str = None):
        """Load and register plugins from specified directories."""
        # Load source plugins
        if sources_dir and os.path.isdir(sources_dir):
            source_plugins = PluginLoader.load_source_plugins_from_directory(sources_dir)
            for plugin_class in source_plugins:
                try:
                    registry.register_source(plugin_class())
                except Exception as e:
                    print(f"Failed to register source plugin {plugin_class.__name__}: {e}")
        
        # Load auth method plugins
        if auth_dir and os.path.isdir(auth_dir):
            auth_plugins = PluginLoader.load_auth_method_plugins_from_directory(auth_dir)
            for plugin_class in auth_plugins:
                try:
                    registry.register_auth_method(plugin_class())
                except Exception as e:
                    print(f"Failed to register auth method plugin {plugin_class.__name__}: {e}")