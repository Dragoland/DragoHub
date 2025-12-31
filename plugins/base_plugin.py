"""
Sistema base de plugins para Drago-Hub.
"""

import importlib
import inspect
import json
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Dict, List, Any, Optional, Callable, Type
import sys

logger = logging.getLogger(__name__)

class PluginType(Enum):
    """Tipos de plugins."""
    TOOL = "tool"           # Herramientas (calculadora, búsqueda, etc.)
    MODEL = "model"         # Modelos de IA adicionales
    UI = "ui"              # Extensiones de interfaz
    INTEGRATION = "integration"  # Integraciones con servicios externos
    THEME = "theme"        # Temas visuales
    VOICE = "voice"        # Voces o motores de STT/TTS

class PluginStatus(Enum):
    """Estados del plugin."""
    INSTALLED = "installed"
    ENABLED = "enabled"
    DISABLED = "disabled"
    UPDATING = "updating"
    ERROR = "error"

@dataclass
class PluginMetadata:
    """Metadatos del plugin."""
    name: str
    version: str
    author: str
    description: str
    plugin_type: PluginType
    dependencies: List[str] = field(default_factory=list)
    requirements: List[str] = field(default_factory=list)
    settings_schema: Optional[Dict] = None
    icon: Optional[str] = None
    repo_url: Optional[str] = None
    min_app_version: str = "1.0.0"
    max_app_version: Optional[str] = None

@dataclass
class PluginInstance:
    """Instancia de plugin cargada."""
    metadata: PluginMetadata
    module: Any
    instance: Any
    status: PluginStatus = PluginStatus.ENABLED
    settings: Dict[str, Any] = field(default_factory=dict)

class BasePlugin(ABC):
    """Clase base para todos los plugins."""
    
    def __init__(self, metadata: PluginMetadata):
        self.metadata = metadata
        self.settings = {}
        self.logger = logging.getLogger(f"plugin.{metadata.name}")
    
    @abstractmethod
    def initialize(self):
        """Inicializar el plugin."""
        pass
    
    @abstractmethod
    def cleanup(self):
        """Limpiar recursos del plugin."""
        pass
    
    def get_settings_schema(self) -> Optional[Dict]:
        """Obtener esquema de configuración."""
        return self.metadata.settings_schema
    
    def update_settings(self, settings: Dict[str, Any]):
        """Actualizar configuración."""
        self.settings.update(settings)
        self.on_settings_updated()
    
    def on_settings_updated(self):
        """Llamado cuando se actualizan las configuraciones."""
        pass
    
    def register_tool(self, name: str, func: Callable, description: str = ""):
        """Registrar herramienta del plugin."""
        # Este método será implementado por el gestor de plugins
        pass

class ToolPlugin(BasePlugin):
    """Plugin que proporciona herramientas."""
    
    def __init__(self, metadata: PluginMetadata):
        super().__init__(metadata)
        self.tools: Dict[str, Callable] = {}
    
    def initialize(self):
        """Inicializar herramientas."""
        self.register_tools()
    
    def register_tools(self):
        """Registrar herramientas (debe ser sobrescrito)."""
        pass
    
    def get_tools(self) -> Dict[str, Callable]:
        """Obtener todas las herramientas."""
        return self.tools
    
    def execute_tool(self, tool_name: str, *args, **kwargs) -> Any:
        """Ejecutar una herramienta."""
        if tool_name in self.tools:
            try:
                return self.tools[tool_name](*args, **kwargs)
            except Exception as e:
                self.logger.error(f"Error ejecutando herramienta {tool_name}: {e}")
                raise
        else:
            raise KeyError(f"Herramienta no encontrada: {tool_name}")

class PluginManager:
    """Gestor de plugins."""
    
    def __init__(self, plugins_dir: Optional[Path] = None):
        if plugins_dir is None:
            plugins_dir = Path.home() / ".drago-hub" / "plugins"
        
        self.plugins_dir = plugins_dir
        self.plugins_dir.mkdir(parents=True, exist_ok=True)
        
        self.plugins: Dict[str, PluginInstance] = {}
        self.tools: Dict[str, Dict] = {}  # nombre_tool -> {plugin, función}
        
        # Cargar plugins al inicio
        self.load_all_plugins()
    
    def load_all_plugins(self):
        """Cargar todos los plugins disponibles."""
        # Cargar plugins del directorio
        for plugin_file in self.plugins_dir.glob("*.py"):
            if plugin_file.name.startswith("_"):
                continue
            
            try:
                self.load_plugin_from_file(plugin_file)
            except Exception as e:
                logger.error(f"Error cargando plugin {plugin_file}: {e}")
        
        # Cargar plugins integrados
        self.load_builtin_plugins()
    
    def load_builtin_plugins(self):
        """Cargar plugins integrados."""
        builtin_plugins = [
            "src.plugins.calculator",
            "src.plugins.web_search",
            "src.plugins.file_explorer",
            "src.plugins.terminal",
        ]
        
        for plugin_path in builtin_plugins:
            try:
                self.load_plugin_from_module(plugin_path)
            except Exception as e:
                logger.error(f"Error cargando plugin integrado {plugin_path}: {e}")
    
    def load_plugin_from_file(self, file_path: Path) -> Optional[PluginInstance]:
        """Cargar plugin desde archivo."""
        try:
            # Crear nombre de módulo único
            module_name = f"drago_plugin_{file_path.stem}"
            
            # Leer el archivo
            spec = importlib.util.spec_from_file_location(module_name, file_path)
            if spec is None or spec.loader is None:
                raise ImportError(f"No se pudo cargar especificación para {file_path}")
            
            module = importlib.util.module_from_spec(spec)
            sys.modules[module_name] = module
            spec.loader.exec_module(module)
            
            # Buscar la clase del plugin
            plugin_class = None
            for name, obj in inspect.getmembers(module):
                if (inspect.isclass(obj) and 
                    issubclass(obj, BasePlugin) and 
                    obj != BasePlugin):
                    plugin_class = obj
                    break
            
            if plugin_class is None:
                raise ValueError(f"No se encontró clase de plugin en {file_path}")
            
            # Crear instancia
            metadata = self._extract_metadata(module, plugin_class)
            plugin_instance = plugin_class(metadata)
            plugin_instance.initialize()
            
            # Registrar
            instance = PluginInstance(
                metadata=metadata,
                module=module,
                instance=plugin_instance,
                status=PluginStatus.ENABLED
            )
            
            self.plugins[metadata.name] = instance
            
            # Registrar herramientas si es un ToolPlugin
            if isinstance(plugin_instance, ToolPlugin):
                self.register_tools_from_plugin(plugin_instance)
            
            logger.info(f"Plugin cargado: {metadata.name} v{metadata.version}")
            return instance
            
        except Exception as e:
            logger.error(f"Error cargando plugin {file_path}: {e}")
            return None
    
    def load_plugin_from_module(self, module_path: str) -> Optional[PluginInstance]:
        """Cargar plugin desde módulo Python."""
        try:
            module = importlib.import_module(module_path)
            
            # Buscar la clase del plugin
            plugin_class = None
            for name, obj in inspect.getmembers(module):
                if (inspect.isclass(obj) and 
                    issubclass(obj, BasePlugin) and 
                    obj != BasePlugin):
                    plugin_class = obj
                    break
            
            if plugin_class is None:
                raise ValueError(f"No se encontró clase de plugin en {module_path}")
            
            # Crear instancia
            metadata = self._extract_metadata(module, plugin_class)
            plugin_instance = plugin_class(metadata)
            plugin_instance.initialize()
            
            # Registrar
            instance = PluginInstance(
                metadata=metadata,
                module=module,
                instance=plugin_instance,
                status=PluginStatus.ENABLED
            )
            
            self.plugins[metadata.name] = instance
            
            # Registrar herramientas si es un ToolPlugin
            if isinstance(plugin_instance, ToolPlugin):
                self.register_tools_from_plugin(plugin_instance)
            
            logger.info(f"Plugin integrado cargado: {metadata.name}")
            return instance
            
        except Exception as e:
            logger.error(f"Error cargando plugin {module_path}: {e}")
            return None
    
    def _extract_metadata(self, module: Any, plugin_class: Type[BasePlugin]) -> PluginMetadata:
        """Extraer metadatos del plugin."""
        # Buscar atributos en el módulo
        metadata_dict = {
            'name': getattr(module, '__plugin_name__', plugin_class.__name__),
            'version': getattr(module, '__version__', '1.0.0'),
            'author': getattr(module, '__author__', 'Desconocido'),
            'description': getattr(module, '__description__', ''),
            'plugin_type': PluginType(getattr(module, '__plugin_type__', 'tool')),
            'dependencies': getattr(module, '__dependencies__', []),
            'requirements': getattr(module, '__requirements__', []),
            'settings_schema': getattr(module, '__settings_schema__', None),
            'icon': getattr(module, '__icon__', None),
            'repo_url': getattr(module, '__repo_url__', None),
            'min_app_version': getattr(module, '__min_app_version__', '1.0.0'),
            'max_app_version': getattr(module, '__max_app_version__', None),
        }
        
        return PluginMetadata(**metadata_dict)
    
    def register_tools_from_plugin(self, plugin: ToolPlugin):
        """Registrar herramientas de un plugin."""
        tools = plugin.get_tools()
        for tool_name, tool_func in tools.items():
            full_name = f"{plugin.metadata.name}.{tool_name}"
            self.tools[full_name] = {
                'plugin': plugin,
                'function': tool_func,
                'description': tool_func.__doc__ or ""
            }
    
    def get_available_tools(self) -> Dict[str, Dict]:
        """Obtener todas las herramientas disponibles."""
        return self.tools
    
    def execute_tool(self, tool_name: str, *args, **kwargs) -> Any:
        """Ejecutar una herramienta."""
        if tool_name in self.tools:
            tool_info = self.tools[tool_name]
            try:
                return tool_info['function'](*args, **kwargs)
            except Exception as e:
                logger.error(f"Error ejecutando herramienta {tool_name}: {e}")
                raise
        else:
            raise KeyError(f"Herramienta no encontrada: {tool_name}")
    
    def enable_plugin(self, plugin_name: str):
        """Habilitar plugin."""
        if plugin_name in self.plugins:
            plugin = self.plugins[plugin_name]
            plugin.status = PluginStatus.ENABLED
            plugin.instance.initialize()
            logger.info(f"Plugin habilitado: {plugin_name}")
    
    def disable_plugin(self, plugin_name: str):
        """Deshabilitar plugin."""
        if plugin_name in self.plugins:
            plugin = self.plugins[plugin_name]
            plugin.status = PluginStatus.DISABLED
            plugin.instance.cleanup()
            logger.info(f"Plugin deshabilitado: {plugin_name}")
    
    def uninstall_plugin(self, plugin_name: str):
        """Desinstalar plugin."""
        if plugin_name in self.plugins:
            plugin = self.plugins[plugin_name]
            plugin.instance.cleanup()
            del self.plugins[plugin_name]
            
            # Eliminar herramientas asociadas
            tools_to_remove = [
                name for name in self.tools 
                if name.startswith(f"{plugin_name}.")
            ]
            for tool_name in tools_to_remove:
                del self.tools[tool_name]
            
            logger.info(f"Plugin desinstalado: {plugin_name}")
    
    def get_plugin_info(self, plugin_name: str) -> Optional[Dict]:
        """Obtener información de un plugin."""
        if plugin_name in self.plugins:
            plugin = self.plugins[plugin_name]
            return {
                'name': plugin.metadata.name,
                'version': plugin.metadata.version,
                'author': plugin.metadata.author,
                'description': plugin.metadata.description,
                'type': plugin.metadata.plugin_type.value,
                'status': plugin.status.value,
                'settings': plugin.settings
            }
        return None
    
    def list_plugins(self) -> List[Dict]:
        """Listar todos los plugins."""
        plugins_list = []
        for plugin_name, plugin in self.plugins.items():
            plugins_list.append({
                'name': plugin.metadata.name,
                'version': plugin.metadata.version,
                'author': plugin.metadata.author,
                'description': plugin.metadata.description,
                'type': plugin.metadata.plugin_type.value,
                'status': plugin.status.value,
                'enabled': plugin.status == PluginStatus.ENABLED
            })
        return plugins_list
    
    def cleanup_all(self):
        """Limpiar todos los plugins."""
        for plugin_name, plugin in self.plugins.items():
            try:
                plugin.instance.cleanup()
            except Exception as e:
                logger.error(f"Error limpiando plugin {plugin_name}: {e}")