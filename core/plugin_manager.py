import os
import sys
import json
import importlib
import inspect
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import threading
from PySide6.QtCore import QObject, Signal, Slot

class PluginType(Enum):
    """Tipos de plugins disponibles"""
    MCP = "mcp"           # Model Context Protocol
    WEB_SEARCH = "web_search"
    FILE_PROCESSOR = "file_processor"
    VOICE = "voice"
    COMMAND = "command"
    UI = "ui"
    CUSTOM = "custom"

@dataclass
class PluginInfo:
    """Información de un plugin"""
    id: str
    name: str
    version: str
    author: str
    description: str
    plugin_type: PluginType
    enabled: bool = True
    settings: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)
    icon: Optional[str] = None
    path: Optional[str] = None

class PluginBase(QObject):
    """Clase base para todos los plugins"""
    
    # Señales estándar para plugins
    plugin_loaded = Signal(str)  # plugin_id
    plugin_unloaded = Signal(str)
    message_received = Signal(dict)  # Mensajes entre plugins
    error_occurred = Signal(str)  # Errores del plugin
    
    def __init__(self, plugin_info: PluginInfo):
        super().__init__()
        self.info = plugin_info
        self.initialized = False
    
    def initialize(self):
        """Inicializar el plugin"""
        try:
            self.on_initialize()
            self.initialized = True
            self.plugin_loaded.emit(self.info.id)
        except Exception as e:
            self.error_occurred.emit(f"Error inicializando plugin {self.info.name}: {str(e)}")
    
    def shutdown(self):
        """Apagar el plugin"""
        try:
            self.on_shutdown()
            self.plugin_unloaded.emit(self.info.id)
        except Exception as e:
            self.error_occurred.emit(f"Error apagando plugin {self.info.name}: {str(e)}")
    
    def get_settings(self) -> Dict[str, Any]:
        """Obtener configuración del plugin"""
        return self.info.settings
    
    def update_settings(self, settings: Dict[str, Any]):
        """Actualizar configuración del plugin"""
        self.info.settings.update(settings)
        self.on_settings_updated(settings)
    
    # Métodos para sobreescribir por los plugins
    def on_initialize(self):
        """Sobreescribir para inicialización personalizada"""
        pass
    
    def on_shutdown(self):
        """Sobreescribir para apagado personalizado"""
        pass
    
    def on_settings_updated(self, settings: Dict[str, Any]):
        """Sobreescribir para manejar cambios de configuración"""
        pass
    
    def on_message(self, message: Dict[str, Any]):
        """Sobreescribir para manejar mensajes de otros plugins"""
        pass

class PluginManager(QObject):
    """Gestor central de plugins"""
    
    # Señales del gestor
    plugin_registered = Signal(PluginInfo)
    plugin_enabled = Signal(str)  # plugin_id
    plugin_disabled = Signal(str)
    all_plugins_loaded = Signal()
    
    def __init__(self, plugins_dir: str = "plugins"):
        super().__init__()
        self.plugins_dir = plugins_dir
        self.plugins: Dict[str, PluginBase] = {}
        self.plugin_info: Dict[str, PluginInfo] = {}
        self.available_plugins: List[PluginInfo] = []
        
        # Crear directorio de plugins si no existe
        os.makedirs(plugins_dir, exist_ok=True)
    
    def scan_plugins(self):
        """Escanear directorio de plugins"""
        self.available_plugins.clear()
        
        for item in os.listdir(self.plugins_dir):
            plugin_path = os.path.join(self.plugins_dir, item)
            
            # Verificar si es un directorio de plugin
            if os.path.isdir(plugin_path):
                manifest_path = os.path.join(plugin_path, "plugin.json")
                if os.path.exists(manifest_path):
                    try:
                        with open(manifest_path, 'r', encoding='utf-8') as f:
                            manifest = json.load(f)
                        
                        plugin_info = PluginInfo(
                            id=manifest.get("id", item),
                            name=manifest.get("name", item),
                            version=manifest.get("version", "1.0.0"),
                            author=manifest.get("author", "Unknown"),
                            description=manifest.get("description", ""),
                            plugin_type=PluginType(manifest.get("type", "custom")),
                            enabled=manifest.get("enabled", True),
                            settings=manifest.get("settings", {}),
                            dependencies=manifest.get("dependencies", []),
                            icon=manifest.get("icon"),
                            path=plugin_path
                        )
                        
                        self.available_plugins.append(plugin_info)
                        
                    except Exception as e:
                        print(f"Error cargando plugin {item}: {e}")
        
        return self.available_plugins
    
    def load_plugin(self, plugin_id: str) -> bool:
        """Cargar un plugin por ID"""
        # Buscar información del plugin
        plugin_info = None
        for info in self.available_plugins:
            if info.id == plugin_id:
                plugin_info = info
                break
        
        if not plugin_info:
            print(f"Plugin {plugin_id} no encontrado")
            return False
        
        # Verificar dependencias
        for dep_id in plugin_info.dependencies:
            if dep_id not in self.plugins:
                print(f"Plugin {plugin_id} requiere {dep_id}")
                return False
        
        try:
            # Añadir directorio del plugin al path
            if plugin_info.path and plugin_info.path not in sys.path:
                sys.path.insert(0, plugin_info.path)
            
            # Importar el módulo principal del plugin
            module_name = f"plugin_{plugin_id}"
            module = importlib.import_module("main", package=plugin_info.path)
            
            # Buscar la clase del plugin (debe heredar de PluginBase)
            plugin_class = None
            for name, obj in inspect.getmembers(module):
                if (inspect.isclass(obj) and 
                    issubclass(obj, PluginBase) and 
                    obj != PluginBase):
                    plugin_class = obj
                    break
            
            if not plugin_class:
                print(f"No se encontró clase PluginBase en {plugin_id}")
                return False
            
            # Instanciar el plugin
            plugin_instance = plugin_class(plugin_info)
            
            # Registrar el plugin
            self.plugins[plugin_id] = plugin_instance
            self.plugin_info[plugin_id] = plugin_info
            
            # Conectar señales
            plugin_instance.plugin_loaded.connect(self.on_plugin_loaded)
            plugin_instance.plugin_unloaded.connect(self.on_plugin_unloaded)
            plugin_instance.error_occurred.connect(self.on_plugin_error)
            
            # Inicializar el plugin
            if plugin_info.enabled:
                plugin_instance.initialize()
            
            self.plugin_registered.emit(plugin_info)
            return True
            
        except Exception as e:
            print(f"Error cargando plugin {plugin_id}: {e}")
            return False
    
    def unload_plugin(self, plugin_id: str):
        """Descargar un plugin"""
        if plugin_id in self.plugins:
            plugin = self.plugins[plugin_id]
            plugin.shutdown()
            del self.plugins[plugin_id]
            del self.plugin_info[plugin_id]
    
    def enable_plugin(self, plugin_id: str):
        """Activar un plugin"""
        if plugin_id in self.plugins:
            plugin = self.plugins[plugin_id]
            plugin.info.enabled = True
            plugin.initialize()
            self.plugin_enabled.emit(plugin_id)
        elif plugin_id in [p.id for p in self.available_plugins]:
            self.load_plugin(plugin_id)
    
    def disable_plugin(self, plugin_id: str):
        """Desactivar un plugin"""
        if plugin_id in self.plugins:
            plugin = self.plugins[plugin_id]
            plugin.info.enabled = False
            plugin.shutdown()
            self.plugin_disabled.emit(plugin_id)
    
    def get_plugin(self, plugin_id: str) -> Optional[PluginBase]:
        """Obtener instancia de un plugin"""
        return self.plugins.get(plugin_id)
    
    def get_plugin_info(self, plugin_id: str) -> Optional[PluginInfo]:
        """Obtener información de un plugin"""
        return self.plugin_info.get(plugin_id)
    
    def send_message(self, target_plugin_id: str, message: Dict[str, Any]):
        """Enviar mensaje a un plugin"""
        if target_plugin_id in self.plugins:
            self.plugins[target_plugin_id].on_message(message)
    
    def broadcast_message(self, message: Dict[str, Any], exclude: List[str] = None):
        """Enviar mensaje a todos los plugins"""
        exclude = exclude or []
        for plugin_id, plugin in self.plugins.items():
            if plugin_id not in exclude:
                plugin.on_message(message)
    
    def get_plugins_by_type(self, plugin_type: PluginType) -> List[PluginInfo]:
        """Obtener plugins por tipo"""
        return [info for info in self.plugin_info.values() 
                if info.plugin_type == plugin_type]
    
    @Slot(str)
    def on_plugin_loaded(self, plugin_id: str):
        """Manejar carga de plugin"""
        print(f"Plugin {plugin_id} cargado")
    
    @Slot(str)
    def on_plugin_unloaded(self, plugin_id: str):
        """Manejar descarga de plugin"""
        print(f"Plugin {plugin_id} descargado")
    
    @Slot(str)
    def on_plugin_error(self, error_msg: str):
        """Manejar error de plugin"""
        print(f"Error en plugin: {error_msg}")