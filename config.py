"""
Manejador de configuración de DragoHub
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
from enum import Enum

class ThemeMode(Enum):
    DARK = "dark"
    LIGHT = "light"
    AUTO = "auto"

class VoiceProvider(Enum):
    PYTTSX3 = "pyttsx3"
    GOOGLE = "google"
    SYSTEM = "system"

@dataclass
class AppConfig:
    """Configuración principal de la aplicación"""
    theme: ThemeMode = ThemeMode.DARK
    language: str = "es"
    font_size: int = 13
    font_family: str = "Segoe UI"
    
    # Ollama
    ollama_url: str = "http://localhost:11434"
    default_model: str = "llama3.2:3b"
    context_length: int = 4096
    
    # Voz
    voice_enabled: bool = False
    voice_provider: VoiceProvider = VoiceProvider.PYTTSX3
    voice_rate: int = 150
    voice_volume: float = 1.0
    
    # Memoria
    memory_enabled: bool = True
    max_history: int = 1000
    
    # Archivos
    auto_save: bool = True
    save_location: str = "exports"
    
    # Red
    enable_web_search: bool = False
    web_search_provider: str = "duckduckgo"
    
    # Privacidad
    telemetry: bool = False
    data_collection: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {k: v.value if isinstance(v, Enum) else v 
                for k, v in asdict(self).items()}
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AppConfig':
        return cls(**data)

class ConfigManager:
    """Gestor de configuración"""
    
    def __init__(self, config_path: str = "config/settings.json"):
        self.config_path = Path(config_path)
        self.config_path.parent.mkdir(exist_ok=True)
        
        # Configuración por defecto
        self.config = AppConfig()
        
        # Cargar configuración si existe
        self.load()
    
    def load(self) -> None:
        """Cargar configuración desde archivo"""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.config = AppConfig.from_dict(data)
            except Exception as e:
                print(f"Error cargando configuración: {e}")
                self.save()  # Crear archivo con valores por defecto
    
    def save(self) -> None:
        """Guardar configuración en archivo"""
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config.to_dict(), f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error guardando configuración: {e}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """Obtener valor de configuración"""
        return getattr(self.config, key, default)
    
    def set(self, key: str, value: Any) -> None:
        """Establecer valor de configuración"""
        setattr(self.config, key, value)
        self.save()
    
    def get_profile(self, profile_name: str) -> Optional[Dict[str, Any]]:
        """Obtener configuración de perfil"""
        profile_path = Path(f"config/profiles/{profile_name}.json")
        if profile_path.exists():
            with open(profile_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return None
    
    def save_profile(self, profile_name: str, settings: Dict[str, Any]) -> None:
        """Guardar configuración de perfil"""
        profile_path = Path(f"config/profiles/{profile_name}.json")
        profile_path.parent.mkdir(exist_ok=True)
        with open(profile_path, 'w', encoding='utf-8') as f:
            json.dump(settings, f, indent=2, ensure_ascii=False)