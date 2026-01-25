
import os
import yaml

class ConfigLoader:
    def __init__(self):
        self._config = {}
        self.load_config()

    def load_config(self):
        # Determine paths
        base_dir = os.path.dirname(os.path.abspath(__file__))
        default_path = os.path.join(base_dir, 'default.yaml')
        
        # Load YAML
        if os.path.exists(default_path):
            with open(default_path, 'r') as f:
                self._config = yaml.safe_load(f)
        else:
            print(f"Warning: Config file not found at {default_path}")

    def get(self, key, default=None):
        """
        Get a value using dot notation (e.g., 'database.files_db').
        Supports environment variable expansion syntax ${VAR:-default} in YAML.
        """
        keys = key.split('.')
        value = self._config
        
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return default
        
        if value is None:
            return default
            
        # Handle Env Var Substitution if value is a string looking like ${VAR:-val}
        if isinstance(value, str) and value.startswith('${') and value.endswith('}'):
            content = value[2:-1]
            if ':-' in content:
                var_name, var_default = content.split(':-', 1)
                return os.environ.get(var_name, var_default)
            else:
                return os.environ.get(content, default)
                
        return value

config = ConfigLoader()
