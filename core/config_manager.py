"""
Gestor de configuración de Drago-Hub.
"""

import json
import os
import logging
from pathlib import Path
from typing import Any, Dict, Optional, List
from dataclasses import dataclass, field, asdict
from enum import Enum

logger = logging.getLogger(__name__)

class Theme(Enum):
    """Temas disponibles."""
    DARK = "dark"
    LIGHT = "light"
    AUTO = "auto"
    DRACULA = "dracula"
    NORD = "nord"
    SOLARIZED = "solarized"

class VoiceEngine(Enum):
    """Motores de voz disponibles."""
    PYTTSX3 = "pyttsx3"
    GOOGLE = "google"
    WHISPER = "whisper"
    VOSK = "vosk"

@dataclass
class OllamaConfig:
    """Configuración de Ollama."""
    host: str = "http://localhost:11434"
    default_model: str = "llama3.2:3b"
    vision_model: str = "llava:latest"
    timeout: int = 300
    verify_ssl: bool = False
    
@dataclass
class UIConfig:
    """Configuración de interfaz de usuario."""
    theme: Theme = Theme.DARK
    font_family: str = "Segoe UI"
    font_size: int = 12
    enable_animations: bool = True
    compact_mode: bool = False
    sidebar_width: int = 250
    chat_width: int = 600
    
@dataclass
class VoiceConfig:
    """Configuración de voz."""
    enabled: bool = True
    engine: VoiceEngine = VoiceEngine.PYTTSX3
    language: str = "es-ES"
    speed: int = 150
    volume: float = 0.8
    voice_gender: str = "female"
    auto_listen: bool = False
    
@dataclass
class ChatConfig:
    """Configuración de chat."""
    max_history: int = 50
    context_window: int = 4096
    temperature: float = 0.7
    top_p: float = 0.9
    top_k: int = 40
    repeat_penalty: float = 1.1
    enable_streaming: bool = True
    show_timestamps: bool = True
    
@dataclass
class SearchConfig:
    """Configuración de búsqueda."""
    enabled: bool = True
    engine: str = "duckduckgo"
    max_results: int = 5
    safe_search: bool = True
    timeout: int = 10
    
@dataclass
class PluginConfig:
    """Configuración de plugins."""
    enabled: bool = True
    auto_update: bool = True
    sandboxed: bool = True
    allowed_domains: List[str] = field(default_factory=list)

@dataclass
class AppConfig:
    """Configuración completa de la aplicación."""
    version: str = "1.0.0"
    ollama: OllamaConfig = field(default_factory=OllamaConfig)
    ui: UIConfig = field(default_factory=UIConfig)
    voice: VoiceConfig = field(default_factory=VoiceConfig)
    chat: ChatConfig = field(default_factory=ChatConfig)
    search: SearchConfig = field(default_factory=SearchConfig)
    plugins: PluginConfig = field(default_factory=PluginConfig)
    custom_settings: Dict[str, Any] = field(default_factory=dict)

class ConfigManager:
    """Gestor de configuración."""
    
    def __init__(self, config_path: Optional[Path] = None):
        if config_path is None:
            config_path = self.get_default_config_path()
        
        self.config_path = config_path
        self.config = self.load_config()
        
        # Crear directorio si no existe
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
    
    def get_default_config_path(self) -> Path:
        """Obtener ruta por defecto para configuración."""
        if os.name == 'nt':  # Windows
            base_path = Path(os.environ.get('APPDATA', Path.home()))
            return base_path / "DragoHub" / "config.json"
        elif os.name == 'posix':  # Linux/macOS
            if 'darwin' in os.sys.platform:  # macOS
                base_path = Path.home() / "Library" / "Application Support"
            else:  # Linux
                base_path = Path.home() / ".config"
            return base_path / "drago-hub" / "config.json"
        else:
            return Path.home() / ".drago-hub" / "config.json"
    
    def load_config(self) -> AppConfig:
        """Cargar configuración desde archivo."""
        try:
            if self.config_path.exists():
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Convertir datos a AppConfig
                return self._dict_to_config(data)
            else:
                # Configuración por defecto
                return AppConfig()
        except Exception as e:
            logger.error(f"Error cargando configuración: {e}")
            return AppConfig()
    
    def save_config(self):
        """Guardar configuración a archivo."""
        try:
            # Convertir a diccionario
            data = self._config_to_dict(self.config)
            
            # Guardar
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            
            logger.info(f"Configuración guardada en: {self.config_path}")
        except Exception as e:
            logger.error(f"Error guardando configuración: {e}")
            raise
    
    def _config_to_dict(self, config: AppConfig) -> Dict[str, Any]:
        """Convertir AppConfig a diccionario."""
        def serialize(obj):
            if isinstance(obj, Enum):
                return obj.value
            elif hasattr(obj, '__dict__'):
                return {k: serialize(v) for k, v in asdict(obj).items()}
            elif isinstance(obj, dict):
                return {k: serialize(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [serialize(item) for item in obj]
            else:
                return obj
        
        return serialize(config)
    
    def _dict_to_config(self, data: Dict[str, Any]) -> AppConfig:
        """Convertir diccionario a AppConfig."""
        def deserialize(obj, target_type):
            if target_type == Theme:
                return Theme(obj)
            elif target_type == VoiceEngine:
                return VoiceEngine(obj)
            elif hasattr(target_type, '__dataclass_fields__'):
                # Es un dataclass
                fields = target_type.__dataclass_fields__
                kwargs = {}
                for field_name, field_type in fields.items():
                    if field_name in obj:
                        kwargs[field_name] = deserialize(obj[field_name], field_type.type)
                return target_type(**kwargs)
            elif isinstance(obj, dict):
                return {k: deserialize(v, type(v)) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [deserialize(item, type(item)) for item in obj]
            else:
                return obj
        
        return deserialize(data, AppConfig)
    
    # ========== MÉTODOS DE ACCESO ==========
    
    def get(self, key: str, default: Any = None) -> Any:
        """Obtener valor de configuración por clave."""
        try:
            keys = key.split('.')
            value = self.config
            
            for k in keys:
                if hasattr(value, k):
                    value = getattr(value, k)
                elif isinstance(value, dict) and k in value:
                    value = value[k]
                else:
                    return default
            
            return value
        except Exception:
            return default
    
    def set(self, key: str, value: Any):
        """Establecer valor de configuración."""
        try:
            keys = key.split('.')
            config_obj = self.config
            
            # Navegar hasta el penúltimo nivel
            for k in keys[:-1]:
                if hasattr(config_obj, k):
                    config_obj = getattr(config_obj, k)
                elif isinstance(config_obj, dict):
                    if k not in config_obj:
                        config_obj[k] = {}
                    config_obj = config_obj[k]
                else:
                    raise KeyError(f"Clave no encontrada: {k}")
            
            # Establecer valor
            last_key = keys[-1]
            if hasattr(config_obj, last_key):
                setattr(config_obj, last_key, value)
            elif isinstance(config_obj, dict):
                config_obj[last_key] = value
            else:
                raise KeyError(f"Clave no encontrada: {last_key}")
            
            # Guardar cambios
            self.save_config()
            
        except Exception as e:
            logger.error(f"Error estableciendo configuración {key}: {e}")
            raise
    
    # ========== MÉTODOS ESPECÍFICOS ==========
    
    def get_ollama_config(self) -> OllamaConfig:
        """Obtener configuración de Ollama."""
        return self.config.ollama
    
    def get_ui_config(self) -> UIConfig:
        """Obtener configuración de UI."""
        return self.config.ui
    
    def get_voice_config(self) -> VoiceConfig:
        """Obtener configuración de voz."""
        return self.config.voice
    
    def get_chat_config(self) -> ChatConfig:
        """Obtener configuración de chat."""
        return self.config.chat
    
    def get_search_config(self) -> SearchConfig:
        """Obtener configuración de búsqueda."""
        return self.config.search
    
    def get_plugin_config(self) -> PluginConfig:
        """Obtener configuración de plugins."""
        return self.config.plugins
    
    # ========== MÉTODOS DE UTILIDAD ==========
    
    def reset_to_defaults(self):
        """Restablecer configuración por defecto."""
        self.config = AppConfig()
        self.save_config()
    
    def export_config(self, export_path: Path):
        """Exportar configuración a archivo."""
        try:
            data = self._config_to_dict(self.config)
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            logger.info(f"Configuración exportada a: {export_path}")
        except Exception as e:
            logger.error(f"Error exportando configuración: {e}")
            raise
    
    def import_config(self, import_path: Path):
        """Importar configuración desde archivo."""
        try:
            with open(import_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.config = self._dict_to_config(data)
            self.save_config()
            logger.info(f"Configuración importada desde: {import_path}")
        except Exception as e:
            logger.error(f"Error importando configuración: {e}")
            raise
    
    def create_profile(self, name: str) -> str:
        """Crear nuevo perfil de configuración."""
        profile_path = self.config_path.parent / f"config_{name}.json"
        
        if profile_path.exists():
            raise FileExistsError(f"El perfil {name} ya existe")
        
        # Guardar configuración actual en el perfil
        self.export_config(profile_path)
        return str(profile_path)
    
    def load_profile(self, name: str):
        """Cargar perfil de configuración."""
        profile_path = self.config_path.parent / f"config_{name}.json"
        
        if not profile_path.exists():
            raise FileNotFoundError(f"El perfil {name} no existe")
        
        self.import_config(profile_path)
    
    def list_profiles(self) -> List[str]:
        """Listar perfiles disponibles."""
        profiles = []
        config_dir = self.config_path.parent
        
        for file in config_dir.glob("config_*.json"):
            profile_name = file.stem.replace("config_", "")
            profiles.append(profile_name)
        
        return profiles
    
    def delete_profile(self, name: str):
        """Eliminar perfil de configuración."""
        profile_path = self.config_path.parent / f"config_{name}.json"
        
        if not profile_path.exists():
            raise FileNotFoundError(f"El perfil {name} no existe")
        
        profile_path.unlink()
        logger.info(f"Perfil eliminado: {name}")
    
    def validate_config(self) -> List[str]:
        """Validar configuración y devolver errores."""
        errors = []
        
        # Validar Ollama
        if not self.config.ollama.host.startswith(('http://', 'https://')):
            errors.append("Host de Ollama debe ser una URL válida")
        
        # Validar UI
        if self.config.ui.font_size < 8 or self.config.ui.font_size > 24:
            errors.append("Tamaño de fuente debe estar entre 8 y 24")
        
        # Validar voz
        if self.config.voice.volume < 0 or self.config.voice.volume > 1:
            errors.append("Volumen debe estar entre 0 y 1")
        
        if self.config.voice.speed < 50 or self.config.voice.speed > 300:
            errors.append("Velocidad de voz debe estar entre 50 y 300")
        
        return errors