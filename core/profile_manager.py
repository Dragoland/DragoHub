import json
import os
import shutil
from pathlib import Path
from typing import List, Dict, Any, Optional
from PySide6.QtCore import QObject, Signal

class ProfileManager(QObject):
    """Gestor de perfiles de DragoHub"""
    
    # Señales
    profile_created = Signal(str)   # nombre del perfil
    profile_updated = Signal(str)
    profile_deleted = Signal(str)
    profile_loaded = Signal(str)    # perfil cargado
    
    def __init__(self, profiles_dir: str = None):
        super().__init__()
        
        # Directorio de perfiles
        if profiles_dir is None:
            profiles_dir = str(Path.home() / ".dragohub" / "profiles")
        
        self.profiles_dir = Path(profiles_dir)
        self.profiles_dir.mkdir(parents=True, exist_ok=True)
        
        # Perfil actual
        self.current_profile = None
        self.current_profile_data = {}
        
        # Cargar lista de perfiles
        self.profiles = self._scan_profiles()
    
    def _scan_profiles(self) -> List[str]:
        """Escanear directorio de perfiles"""
        profiles = []
        
        for item in self.profiles_dir.iterdir():
            if item.is_dir():
                profile_name = item.name
                config_file = item / "profile.json"
                if config_file.exists():
                    profiles.append(profile_name)
        
        return sorted(profiles)
    
    def get_profile_list(self) -> List[str]:
        """Obtener lista de perfiles"""
        return self.profiles.copy()
    
    def profile_exists(self, profile_name: str) -> bool:
        """Verificar si un perfil existe"""
        return profile_name in self.profiles
    
    def create_profile(self, profile_name: str, 
                      template_profile: Optional[str] = None) -> bool:
        """Crear nuevo perfil"""
        if self.profile_exists(profile_name):
            return False
        
        # Crear directorio del perfil
        profile_path = self.profiles_dir / profile_name
        profile_path.mkdir(exist_ok=True)
        
        # Crear subdirectorios
        (profile_path / "chats").mkdir(exist_ok=True)
        (profile_path / "files").mkdir(exist_ok=True)
        (profile_path / "cache").mkdir(exist_ok=True)
        
        # Configuración por defecto
        config = {
            "name": profile_name,
            "created": self._get_timestamp(),
            "modified": self._get_timestamp(),
            "settings": self._get_default_settings()
        }
        
        # Si se especifica un perfil plantilla, copiar su configuración
        if template_profile and self.profile_exists(template_profile):
            template_config = self.load_profile_config(template_profile)
            if template_config:
                config["settings"] = template_config.get("settings", config["settings"])
        
        # Guardar configuración
        config_file = profile_path / "profile.json"
        try:
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            self.profiles.append(profile_name)
            self.profiles.sort()
            
            self.profile_created.emit(profile_name)
            return True
            
        except Exception as e:
            print(f"Error creando perfil: {e}")
            # Limpiar en caso de error
            if profile_path.exists():
                shutil.rmtree(profile_path)
            return False
    
    def delete_profile(self, profile_name: str) -> bool:
        """Eliminar perfil"""
        if not self.profile_exists(profile_name):
            return False
        
        # No permitir eliminar el perfil actual
        if self.current_profile == profile_name:
            return False
        
        profile_path = self.profiles_dir / profile_name
        
        try:
            shutil.rmtree(profile_path)
            self.profiles.remove(profile_name)
            self.profile_deleted.emit(profile_name)
            return True
        except Exception as e:
            print(f"Error eliminando perfil: {e}")
            return False
    
    def load_profile(self, profile_name: str) -> Optional[Dict[str, Any]]:
        """Cargar un perfil"""
        if not self.profile_exists(profile_name):
            return None
        
        config = self.load_profile_config(profile_name)
        if config:
            self.current_profile = profile_name
            self.current_profile_data = config
            self.profile_loaded.emit(profile_name)
        
        return config
    
    def load_profile_config(self, profile_name: str) -> Optional[Dict[str, Any]]:
        """Cargar configuración de un perfil"""
        config_file = self.profiles_dir / profile_name / "profile.json"
        
        if not config_file.exists():
            return None
        
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            return config
        except Exception as e:
            print(f"Error cargando perfil {profile_name}: {e}")
            return None
    
    def save_profile_config(self, profile_name: str, config: Dict[str, Any]) -> bool:
        """Guardar configuración de perfil"""
        if not self.profile_exists(profile_name):
            return False
        
        config_file = self.profiles_dir / profile_name / "profile.json"
        
        # Actualizar timestamp de modificación
        config["modified"] = self._get_timestamp()
        
        try:
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            # Si es el perfil actual, actualizar datos
            if self.current_profile == profile_name:
                self.current_profile_data = config
            
            self.profile_updated.emit(profile_name)
            return True
            
        except Exception as e:
            print(f"Error guardando perfil {profile_name}: {e}")
            return False
    
    def update_profile_settings(self, profile_name: str, 
                               settings: Dict[str, Any]) -> bool:
        """Actualizar configuración de un perfil"""
        config = self.load_profile_config(profile_name)
        if not config:
            return False
        
        # Actualizar settings
        if "settings" not in config:
            config["settings"] = {}
        
        config["settings"].update(settings)
        return self.save_profile_config(profile_name, config)
    
    def duplicate_profile(self, source_profile: str, 
                         new_profile_name: str) -> bool:
        """Duplicar un perfil"""
        if not self.profile_exists(source_profile):
            return False
        
        if self.profile_exists(new_profile_name):
            return False
        
        source_path = self.profiles_dir / source_profile
        target_path = self.profiles_dir / new_profile_name
        
        try:
            # Copiar directorio
            shutil.copytree(source_path, target_path)
            
            # Actualizar configuración del nuevo perfil
            config = self.load_profile_config(new_profile_name)
            if config:
                config["name"] = new_profile_name
                config["created"] = self._get_timestamp()
                config["modified"] = self._get_timestamp()
                self.save_profile_config(new_profile_name, config)
            
            self.profiles.append(new_profile_name)
            self.profiles.sort()
            self.profile_created.emit(new_profile_name)
            return True
            
        except Exception as e:
            print(f"Error duplicando perfil: {e}")
            # Limpiar en caso de error
            if target_path.exists():
                shutil.rmtree(target_path)
            return False
    
    def export_profile(self, profile_name: str, export_path: str) -> bool:
        """Exportar perfil a archivo ZIP"""
        if not self.profile_exists(profile_name):
            return False
        
        profile_path = self.profiles_dir / profile_name
        
        try:
            # Crear archivo ZIP
            shutil.make_archive(export_path.replace('.zip', ''), 
                               'zip', profile_path)
            return True
        except Exception as e:
            print(f"Error exportando perfil: {e}")
            return False
    
    def import_profile(self, import_path: str, 
                      profile_name: Optional[str] = None) -> bool:
        """Importar perfil desde archivo ZIP"""
        import zipfile
        
        try:
            # Determinar nombre del perfil
            if not profile_name:
                # Extraer nombre del archivo ZIP
                profile_name = Path(import_path).stem
            
            if self.profile_exists(profile_name):
                # Si ya existe, agregar sufijo
                counter = 1
                while self.profile_exists(f"{profile_name}_{counter}"):
                    counter += 1
                profile_name = f"{profile_name}_{counter}"
            
            # Crear directorio para el perfil
            profile_path = self.profiles_dir / profile_name
            profile_path.mkdir(exist_ok=True)
            
            # Extraer archivo ZIP
            with zipfile.ZipFile(import_path, 'r') as zip_ref:
                zip_ref.extractall(profile_path)
            
            # Verificar que existe profile.json
            config_file = profile_path / "profile.json"
            if not config_file.exists():
                # Si no existe, crear configuración básica
                config = {
                    "name": profile_name,
                    "created": self._get_timestamp(),
                    "modified": self._get_timestamp(),
                    "settings": self._get_default_settings()
                }
                with open(config_file, 'w', encoding='utf-8') as f:
                    json.dump(config, f, indent=2, ensure_ascii=False)
            
            # Añadir a la lista de perfiles
            self.profiles.append(profile_name)
            self.profiles.sort()
            
            self.profile_created.emit(profile_name)
            return True
            
        except Exception as e:
            print(f"Error importando perfil: {e}")
            # Limpiar en caso de error
            if 'profile_path' in locals() and profile_path.exists():
                shutil.rmtree(profile_path)
            return False
    
    def get_profile_path(self, profile_name: str) -> Optional[Path]:
        """Obtener ruta del directorio de un perfil"""
        if not self.profile_exists(profile_name):
            return None
        return self.profiles_dir / profile_name
    
    def get_chats_path(self, profile_name: str) -> Optional[Path]:
        """Obtener ruta del directorio de chats de un perfil"""
        profile_path = self.get_profile_path(profile_name)
        if not profile_path:
            return None
        return profile_path / "chats"
    
    def get_files_path(self, profile_name: str) -> Optional[Path]:
        """Obtener ruta del directorio de archivos de un perfil"""
        profile_path = self.get_profile_path(profile_name)
        if not profile_path:
            return None
        return profile_path / "files"
    
    def get_current_profile(self) -> Optional[str]:
        """Obtener perfil actual"""
        return self.current_profile
    
    def get_current_profile_data(self) -> Dict[str, Any]:
        """Obtener datos del perfil actual"""
        return self.current_profile_data.copy()
    
    def _get_default_settings(self) -> Dict[str, Any]:
        """Obtener configuración por defecto para un perfil"""
        return {
            "ai": {
                "default_model": "llama3.2:3b",
                "temperature": 0.7,
                "max_tokens": 2048
            },
            "ui": {
                "theme": "dark",
                "font_size": 12
            },
            "features": {
                "web_search": True,
                "voice_input": False,
                "auto_save": True
            }
        }
    
    def _get_timestamp(self) -> str:
        """Obtener timestamp formateado"""
        from datetime import datetime
        return datetime.now().isoformat()