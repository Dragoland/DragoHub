import json
import os
import yaml
from typing import Dict, Any, Optional
from pathlib import Path
from PySide6.QtCore import QObject, Signal, Slot
import copy

class ConfigManager(QObject):
    """Gestor de configuración para Drago-Hub"""
    
    # Señales
    config_loaded = Signal(str)           # profile_name
    config_saved = Signal(str)            # profile_name
    config_changed = Signal(str, str)     # key, value
    
    def __init__(self, config_dir: str = None):
        super().__init__()
        
        # Directorio de configuración
        if config_dir is None:
            config_dir = str(Path.home() / ".dragohub")
        
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        # Configuración por defecto
        self.default_config = {
            "app": {
                "name": "Drago-Hub",
                "version": "0.1.0",
                "language": "es",
                "theme": "dark",
                "auto_start": False,
                "check_updates": True,
                "send_analytics": False
            },
            "ai": {
                "default_model": "llama3.2:3b",
                "temperature": 0.7,
                "max_tokens": 2048,
                "context_window": 4096,
                "enable_streaming": True,
                "use_local_models": True,
                "ollama_url": "http://localhost:11434"
            },
            "ui": {
                "font_family": "Segoe UI",
                "font_size": 12,
                "chat_font_size": 13,
                "show_timestamps": True,
                "show_word_count": False,
                "auto_scroll": True,
                "smooth_scrolling": True,
                "animations": True,
                "sidebar_width": 300,
                "input_height": 120
            },
            "chat": {
                "auto_save": True,
                "save_interval": 30,
                "max_history": 100,
                "export_format": "markdown",
                "enable_markdown": True,
                "enable_latex": True,
                "code_highlighting": True
            },
            "voice": {
                "enabled": False,
                "language": "es-ES",
                "stt_engine": "google",  # google, whisper, vosk
                "tts_engine": "pyttsx3", # pyttsx3, google, coqui
                "voice_speed": 150,
                "voice_volume": 0.9,
                "auto_listen": False
            },
            "files": {
                "default_directory": str(Path.home() / "Documents" / "Drago-Hub"),
                "max_file_size": 50,  # MB
                "allowed_extensions": [".txt", ".md", ".pdf", ".docx", ".py", ".js", ".html", ".css", ".json"],
                "auto_extract_text": True,
                "create_backups": True
            },
            "security": {
                "require_confirmation": True,
                "allowed_commands": ["ls", "pwd", "cat", "echo", "git", "python"],
                "dangerous_commands": ["rm -rf", "dd", "mkfs", "shutdown"],
                "encrypt_database": False,
                "auto_lock": False,
                "lock_timeout": 300  # segundos
            },
            "plugins": {
                "enabled": True,
                "auto_update": False,
                "plugins_directory": str(self.config_dir / "plugins"),
                "allowed_sources": ["official", "community"]
            },
            "advanced": {
                "debug_mode": False,
                "log_level": "INFO",  # DEBUG, INFO, WARNING, ERROR
                "max_log_size": 10,  # MB
                "enable_telemetry": False,
                "proxy_url": "",
                "timeout": 30
            }
        }
        
        # Configuración actual
        self.current_config = copy.deepcopy(self.default_config)
        self.current_profile = "default"
        
        # Cargar configuración
        self.load_config()
    
    def load_config(self, profile_name: str = "default"):
        """Cargar configuración de un perfil"""
        config_file = self.config_dir / f"{profile_name}.json"
        
        if config_file.exists():
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    loaded_config = json.load(f)
                
                # Fusionar con configuración por defecto
                self._deep_merge(self.current_config, loaded_config)
                self.current_profile = profile_name
                
                self.config_loaded.emit(profile_name)
                return True
                
            except Exception as e:
                print(f"Error cargando configuración: {e}")
                return False
        else:
            # Crear configuración por defecto
            return self.save_config(profile_name)
    
    def save_config(self, profile_name: Optional[str] = None):
        """Guardar configuración actual"""
        if profile_name:
            self.current_profile = profile_name
        
        config_file = self.config_dir / f"{self.current_profile}.json"
        
        try:
            # Crear directorio si no existe
            config_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(self.current_config, f, indent=2, ensure_ascii=False)
            
            self.config_saved.emit(self.current_profile)
            return True
            
        except Exception as e:
            print(f"Error guardando configuración: {e}")
            return False
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """Obtener valor de configuración por path (ej: 'ai.temperature')"""
        keys = key_path.split('.')
        value = self.current_config
        
        try:
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            return default
    
    def set(self, key_path: str, value: Any, save: bool = True):
        """Establecer valor de configuración"""
        keys = key_path.split('.')
        config = self.current_config
        
        # Navegar hasta el penúltimo nivel
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        
        # Establecer valor
        old_value = config.get(keys[-1])
        config[keys[-1]] = value
        
        # Emitir señal si el valor cambió
        if old_value != value:
            self.config_changed.emit(key_path, value)
        
        # Guardar si se solicita
        if save:
            self.save_config()
    
    def get_profile_list(self) -> list:
        """Obtener lista de perfiles disponibles"""
        profiles = []
        
        for file in self.config_dir.glob("*.json"):
            profile_name = file.stem
            if profile_name != "default":
                profiles.append(profile_name)
        
        return sorted(profiles)
    
    def create_profile(self, profile_name: str, copy_from: str = "default"):
        """Crear nuevo perfil"""
        if profile_name == "default":
            return False
        
        # Cargar configuración base
        if copy_from == "default":
            base_config = copy.deepcopy(self.default_config)
        else:
            # Cargar del perfil especificado
            other_file = self.config_dir / f"{copy_from}.json"
            if other_file.exists():
                try:
                    with open(other_file, 'r', encoding='utf-8') as f:
                        base_config = json.load(f)
                except:
                    base_config = copy.deepcopy(self.default_config)
            else:
                base_config = copy.deepcopy(self.default_config)
        
        # Guardar nuevo perfil
        new_file = self.config_dir / f"{profile_name}.json"
        try:
            with open(new_file, 'w', encoding='utf-8') as f:
                json.dump(base_config, f, indent=2, ensure_ascii=False)
            return True
        except:
            return False
    
    def delete_profile(self, profile_name: str):
        """Eliminar perfil"""
        if profile_name == "default":
            return False
        
        profile_file = self.config_dir / f"{profile_name}.json"
        if profile_file.exists():
            try:
                profile_file.unlink()
                return True
            except:
                return False
        
        return False
    
    def reset_to_default(self):
        """Restablecer configuración a valores por defecto"""
        self.current_config = copy.deepcopy(self.default_config)
        self.save_config()
    
    def export_config(self, export_path: str, format: str = "json"):
        """Exportar configuración a archivo"""
        try:
            if format.lower() == "json":
                with open(export_path, 'w', encoding='utf-8') as f:
                    json.dump(self.current_config, f, indent=2, ensure_ascii=False)
            elif format.lower() == "yaml":
                with open(export_path, 'w', encoding='utf-8') as f:
                    yaml.dump(self.current_config, f, allow_unicode=True)
            else:
                return False
            
            return True
        except Exception as e:
            print(f"Error exportando configuración: {e}")
            return False
    
    def import_config(self, import_path: str, format: str = "json"):
        """Importar configuración desde archivo"""
        try:
            if format.lower() == "json":
                with open(import_path, 'r', encoding='utf-8') as f:
                    imported_config = json.load(f)
            elif format.lower() == "yaml":
                with open(import_path, 'r', encoding='utf-8') as f:
                    imported_config = yaml.safe_load(f)
            else:
                return False
            
            # Fusionar con configuración actual
            self._deep_merge(self.current_config, imported_config)
            self.save_config()
            
            return True
        except Exception as e:
            print(f"Error importando configuración: {e}")
            return False
    
    def _deep_merge(self, base: Dict, update: Dict):
        """Fusión profunda de diccionarios"""
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value
    
    def get_all_settings(self) -> Dict[str, Any]:
        """Obtener toda la configuración"""
        return copy.deepcopy(self.current_config)