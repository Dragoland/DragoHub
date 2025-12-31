#!/usr/bin/env python3
"""
MCPManager - Gestor de Model Context Protocol para plugins
"""

import asyncio
import json
import importlib
import inspect
import sys
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable, Type
from dataclasses import dataclass, field
from enum import Enum
import logging
import threading
import concurrent.futures

# Protocolo MCP
from mcp import ClientSession, StdioServerParameters
from mcp.client import stdio
from mcp.types import (
    Tool, Argument, TextContent, ImageContent,
    ListToolsResult, CallToolResult, GetPromptResult
)

logger = logging.getLogger(__name__)

class PluginStatus(Enum):
    """Estado de un plugin"""
    DISABLED = "disabled"
    LOADING = "loading"
    ACTIVE = "active"
    ERROR = "error"

@dataclass
class PluginInfo:
    """Información de un plugin MCP"""
    name: str
    version: str
    description: str
    author: str
    path: str
    status: PluginStatus = PluginStatus.DISABLED
    tools: List[Tool] = field(default_factory=list)
    prompts: List[Dict] = field(default_factory=list)
    resources: List[Dict] = field(default_factory=list)
    error: Optional[str] = None
    config: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ToolCall:
    """Llamada a una herramienta"""
    tool_name: str
    arguments: Dict[str, Any]
    session_id: Optional[str] = None
    timeout: float = 30.0

@dataclass
class ToolResult:
    """Resultado de una herramienta"""
    success: bool
    content: List[Any]
    error: Optional[str] = None
    execution_time: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)

class MCPManager:
    """Gestor del Model Context Protocol"""
    
    def __init__(self, config_manager):
        self.config = config_manager
        self.plugins: Dict[str, PluginInfo] = {}
        self.sessions: Dict[str, ClientSession] = {}
        self.plugin_directory = Path("plugins")
        self.running = False
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=10)
        
        # Callbacks
        self.on_plugin_loaded = None
        self.on_plugin_error = None
        self.on_tool_called = None
        
        # Inicializar directorio de plugins
        self.plugin_directory.mkdir(exist_ok=True)
        
        # Cargar configuración
        self.load_config()
        
    def load_config(self):
        """Cargar configuración de plugins"""
        self.enabled_plugins = self.config.get("mcp_plugins", [])
        self.auto_discover = self.config.get("mcp_auto_discover", True)
        self.max_concurrent_tools = self.config.get("mcp_max_concurrent", 5)
        
    async def initialize(self):
        """Inicializar el gestor MCP"""
        self.running = True
        
        # Cargar plugins habilitados
        await self.load_enabled_plugins()
        
        # Iniciar sesiones para plugins activos
        await self.start_sessions()
        
        logger.info("MCP Manager inicializado")
        
    async def load_enabled_plugins(self):
        """Cargar plugins habilitados"""
        for plugin_name in self.enabled_plugins:
            await self.load_plugin(plugin_name)
            
    async def load_plugin(self, plugin_name: str) -> bool:
        """Cargar un plugin específico"""
        try:
            # Buscar el plugin
            plugin_path = self.find_plugin(plugin_name)
            if not plugin_path:
                logger.error(f"Plugin no encontrado: {plugin_name}")
                return False
                
            # Cargar información del plugin
            plugin_info = await self.load_plugin_info(plugin_path, plugin_name)
            if not plugin_info:
                return False
                
            # Actualizar estado
            plugin_info.status = PluginStatus.LOADING
            self.plugins[plugin_name] = plugin_info
            
            # Cargar herramientas del plugin
            await self.load_plugin_tools(plugin_info)
            
            # Actualizar estado a activo
            plugin_info.status = PluginStatus.ACTIVE
            
            logger.info(f"Plugin cargado: {plugin_name}")
            
            # Notificar callback
            if self.on_plugin_loaded:
                self.on_plugin_loaded(plugin_info)
                
            return True
            
        except Exception as e:
            logger.error(f"Error cargando plugin {plugin_name}: {e}")
            
            # Actualizar estado de error
            if plugin_name in self.plugins:
                self.plugins[plugin_name].status = PluginStatus.ERROR
                self.plugins[plugin_name].error = str(e)
                
            # Notificar error
            if self.on_plugin_error:
                self.on_plugin_error(plugin_name, str(e))
                
            return False
    
    def find_plugin(self, plugin_name: str) -> Optional[Path]:
        """Encontrar ruta del plugin"""
        # Buscar en directorio de plugins
        for path in self.plugin_directory.iterdir():
            if path.is_dir() and path.name == plugin_name:
                return path
                
            # Verificar si hay un archivo de configuración
            config_file = path / "mcp_config.json"
            if config_file.exists():
                try:
                    with open(config_file, 'r') as f:
                        config = json.load(f)
                    if config.get("name") == plugin_name:
                        return path
                except:
                    continue
                    
        return None
        
    async def load_plugin_info(self, plugin_path: Path, plugin_name: str) -> Optional[PluginInfo]:
        """Cargar información del plugin"""
        try:
            # Intentar cargar desde archivo de configuración
            config_file = plugin_path / "mcp_config.json"
            if config_file.exists():
                with open(config_file, 'r') as f:
                    config = json.load(f)
            else:
                # Configuración por defecto
                config = {
                    "name": plugin_name,
                    "version": "1.0.0",
                    "description": f"Plugin {plugin_name}",
                    "author": "Unknown",
                    "command": None,
                    "args": [],
                    "env": {}
                }
                
            # Verificar comando de ejecución
            if not config.get("command"):
                logger.warning(f"Plugin {plugin_name} no tiene comando definido")
                
            return PluginInfo(
                name=config["name"],
                version=config.get("version", "1.0.0"),
                description=config.get("description", ""),
                author=config.get("author", "Unknown"),
                path=str(plugin_path),
                config=config
            )
            
        except Exception as e:
            logger.error(f"Error cargando información del plugin {plugin_name}: {e}")
            return None
            
    async def load_plugin_tools(self, plugin_info: PluginInfo):
        """Cargar herramientas del plugin"""
        try:
            # Iniciar sesión temporal para obtener herramientas
            session = await self.create_session(plugin_info)
            if session:
                # Obtener herramientas del plugin
                tools_result = await session.list_tools()
                plugin_info.tools = tools_result.tools
                
                # Obtener prompts del plugin
                # Nota: Esto depende de la implementación del plugin
                
                # Cerrar sesión temporal
                await session._close()
                
        except Exception as e:
            logger.error(f"Error cargando herramientas del plugin {plugin_info.name}: {e}")
            
    async def create_session(self, plugin_info: PluginInfo) -> Optional[ClientSession]:
        """Crear sesión MCP para un plugin"""
        try:
            config = plugin_info.config
            
            # Configurar parámetros del servidor
            server_params = StdioServerParameters(
                command=config["command"],
                args=config.get("args", []),
                env=config.get("env", {}),
                cwd=plugin_info.path
            )
            
            # Crear sesión
            async with stdio.stdio_client(server_params) as (read, write):
                session = ClientSession(read, write)
                await session.initialize()
                
                return session
                
        except Exception as e:
            logger.error(f"Error creando sesión para {plugin_info.name}: {e}")
            return None
            
    async def start_sessions(self):
        """Iniciar sesiones para plugins activos"""
        for plugin_name, plugin_info in self.plugins.items():
            if plugin_info.status == PluginStatus.ACTIVE:
                await self.start_plugin_session(plugin_info)
                
    async def start_plugin_session(self, plugin_info: PluginInfo):
        """Iniciar sesión para un plugin"""
        try:
            session = await self.create_session(plugin_info)
            if session:
                self.sessions[plugin_info.name] = session
                logger.info(f"Sesión iniciada para plugin: {plugin_info.name}")
        except Exception as e:
            logger.error(f"Error iniciando sesión para {plugin_info.name}: {e}")
            plugin_info.status = PluginStatus.ERROR
            plugin_info.error = str(e)
            
    async def call_tool(self, plugin_name: str, tool_call: ToolCall) -> ToolResult:
        """Llamar a una herramienta del plugin"""
        start_time = asyncio.get_event_loop().time()
        
        try:
            # Verificar que el plugin exista y esté activo
            if plugin_name not in self.plugins:
                return ToolResult(
                    success=False,
                    content=[],
                    error=f"Plugin no encontrado: {plugin_name}"
                )
                
            plugin_info = self.plugins[plugin_name]
            if plugin_info.status != PluginStatus.ACTIVE:
                return ToolResult(
                    success=False,
                    content=[],
                    error=f"Plugin no activo: {plugin_name}"
                )
                
            # Verificar que la herramienta exista
            tool_exists = any(tool.name == tool_call.tool_name for tool in plugin_info.tools)
            if not tool_exists:
                return ToolResult(
                    success=False,
                    content=[],
                    error=f"Herramienta no encontrada: {tool_call.tool_name}"
                )
                
            # Verificar sesión
            if plugin_name not in self.sessions:
                await self.start_plugin_session(plugin_info)
                
            session = self.sessions.get(plugin_name)
            if not session:
                return ToolResult(
                    success=False,
                    content=[],
                    error=f"No se pudo establecer sesión con {plugin_name}"
                )
                
            # Notificar llamada a herramienta
            if self.on_tool_called:
                self.on_tool_called(plugin_name, tool_call)
                
            # Ejecutar herramienta
            result = await session.call_tool(
                tool_call.tool_name,
                arguments=tool_call.arguments
            )
            
            execution_time = asyncio.get_event_loop().time() - start_time
            
            return ToolResult(
                success=True,
                content=result.content,
                execution_time=execution_time,
                metadata={
                    "plugin": plugin_name,
                    "tool": tool_call.tool_name
                }
            )
            
        except asyncio.TimeoutError:
            execution_time = asyncio.get_event_loop().time() - start_time
            return ToolResult(
                success=False,
                content=[],
                error=f"Timeout llamando a herramienta {tool_call.tool_name}",
                execution_time=execution_time
            )
            
        except Exception as e:
            execution_time = asyncio.get_event_loop().time() - start_time
            return ToolResult(
                success=False,
                content=[],
                error=f"Error llamando a herramienta: {str(e)}",
                execution_time=execution_time
            )
            
    async def get_prompt(self, plugin_name: str, prompt_name: str, **kwargs) -> Optional[GetPromptResult]:
        """Obtener prompt de un plugin"""
        try:
            if plugin_name not in self.sessions:
                return None
                
            session = self.sessions[plugin_name]
            result = await session.get_prompt(prompt_name, **kwargs)
            return result
            
        except Exception as e:
            logger.error(f"Error obteniendo prompt {prompt_name} de {plugin_name}: {e}")
            return None
            
    async def list_resources(self, plugin_name: str) -> List[Dict]:
        """Listar recursos de un plugin"""
        try:
            if plugin_name not in self.sessions:
                return []
                
            session = self.sessions[plugin_name]
            result = await session.list_resources()
            return [resource.dict() for resource in result.resources]
            
        except Exception as e:
            logger.error(f"Error listando recursos de {plugin_name}: {e}")
            return []
            
    async def read_resource(self, plugin_name: str, resource_name: str, **kwargs) -> Optional[Any]:
        """Leer recurso de un plugin"""
        try:
            if plugin_name not in self.sessions:
                return None
                
            session = self.sessions[plugin_name]
            result = await session.read_resource(resource_name, **kwargs)
            return result
            
        except Exception as e:
            logger.error(f"Error leyendo recurso {resource_name} de {plugin_name}: {e}")
            return None
            
    async def discover_plugins(self) -> List[str]:
        """Descubrir plugins automáticamente"""
        discovered = []
        
        for path in self.plugin_directory.iterdir():
            if path.is_dir():
                # Verificar si tiene archivo de configuración
                config_file = path / "mcp_config.json"
                if config_file.exists():
                    try:
                        with open(config_file, 'r') as f:
                            config = json.load(f)
                        plugin_name = config.get("name", path.name)
                        discovered.append(plugin_name)
                    except:
                        discovered.append(path.name)
                        
        return discovered
        
    async def enable_plugin(self, plugin_name: str) -> bool:
        """Habilitar un plugin"""
        try:
            # Verificar si ya está cargado
            if plugin_name in self.plugins:
                if self.plugins[plugin_name].status == PluginStatus.ACTIVE:
                    return True
                    
            # Cargar plugin
            success = await self.load_plugin(plugin_name)
            if success:
                # Añadir a configuración
                if plugin_name not in self.enabled_plugins:
                    self.enabled_plugins.append(plugin_name)
                    self.config.set("mcp_plugins", self.enabled_plugins)
                    
            return success
            
        except Exception as e:
            logger.error(f"Error habilitando plugin {plugin_name}: {e}")
            return False
            
    async def disable_plugin(self, plugin_name: str) -> bool:
        """Deshabilitar un plugin"""
        try:
            # Verificar si está cargado
            if plugin_name not in self.plugins:
                return True
                
            # Cerrar sesión si existe
            if plugin_name in self.sessions:
                session = self.sessions[plugin_name]
                await session._close()
                del self.sessions[plugin_name]
                
            # Actualizar estado
            self.plugins[plugin_name].status = PluginStatus.DISABLED
            
            # Remover de configuración
            if plugin_name in self.enabled_plugins:
                self.enabled_plugins.remove(plugin_name)
                self.config.set("mcp_plugins", self.enabled_plugins)
                
            return True
            
        except Exception as e:
            logger.error(f"Error deshabilitando plugin {plugin_name}: {e}")
            return False
            
    async def install_plugin(self, plugin_source: str) -> bool:
        """Instalar un plugin desde una fuente"""
        try:
            # Esto es un esqueleto - en implementación real,
            # se descargaría e instalaría el plugin
            logger.info(f"Instalando plugin desde: {plugin_source}")
            
            # Por ahora, solo simulamos la instalación
            await asyncio.sleep(1)
            
            return True
            
        except Exception as e:
            logger.error(f"Error instalando plugin: {e}")
            return False
            
    async def uninstall_plugin(self, plugin_name: str) -> bool:
        """Desinstalar un plugin"""
        try:
            # Deshabilitar primero
            await self.disable_plugin(plugin_name)
            
            # Remover del directorio
            plugin_path = self.find_plugin(plugin_name)
            if plugin_path:
                import shutil
                shutil.rmtree(plugin_path)
                
            # Remover de plugins
            if plugin_name in self.plugins:
                del self.plugins[plugin_name]
                
            logger.info(f"Plugin desinstalado: {plugin_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error desinstalando plugin {plugin_name}: {e}")
            return False
            
    def get_plugin_info(self, plugin_name: str) -> Optional[PluginInfo]:
        """Obtener información de un plugin"""
        return self.plugins.get(plugin_name)
        
    def list_plugins(self) -> List[PluginInfo]:
        """Listar todos los plugins"""
        return list(self.plugins.values())
        
    def list_tools(self, plugin_name: Optional[str] = None) -> List[Tool]:
        """Listar herramientas de plugins"""
        tools = []
        
        if plugin_name:
            if plugin_name in self.plugins:
                tools.extend(self.plugins[plugin_name].tools)
        else:
            for plugin_info in self.plugins.values():
                if plugin_info.status == PluginStatus.ACTIVE:
                    tools.extend(plugin_info.tools)
                    
        return tools
        
    async def shutdown(self):
        """Apagar el gestor MCP"""
        self.running = False
        
        # Cerrar todas las sesiones
        for plugin_name, session in self.sessions.items():
            try:
                await session._close()
            except Exception as e:
                logger.error(f"Error cerrando sesión de {plugin_name}: {e}")
                
        self.sessions.clear()
        
        # Apagar ejecutor
        self.executor.shutdown(wait=True)
        
        logger.info("MCP Manager apagado")
        
    def get_status(self) -> Dict[str, Any]:
        """Obtener estado del gestor"""
        active_plugins = sum(1 for p in self.plugins.values() if p.status == PluginStatus.ACTIVE)
        total_tools = sum(len(p.tools) for p in self.plugins.values())
        
        return {
            "running": self.running,
            "total_plugins": len(self.plugins),
            "active_plugins": active_plugins,
            "total_tools": total_tools,
            "enabled_plugins": self.enabled_plugins
        }
        
    async def validate_tool_call(self, plugin_name: str, tool_name: str, arguments: Dict) -> List[str]:
        """Validar llamada a herramienta"""
        errors = []
        
        # Buscar herramienta
        tool = None
        for t in self.plugins.get(plugin_name, PluginInfo).tools:
            if t.name == tool_name:
                tool = t
                break
                
        if not tool:
            errors.append(f"Herramienta '{tool_name}' no encontrada en plugin '{plugin_name}'")
            return errors
            
        # Validar argumentos requeridos
        for arg in tool.inputSchema.get("required", []):
            if arg not in arguments:
                errors.append(f"Argumento requerido faltante: {arg}")
                
        # Validar tipos de argumentos (simplificado)
        # En implementación real, se haría una validación más completa
        properties = tool.inputSchema.get("properties", {})
        for arg_name, arg_value in arguments.items():
            if arg_name in properties:
                prop = properties[arg_name]
                expected_type = prop.get("type")
                
                if expected_type:
                    # Validación básica de tipo
                    if expected_type == "string" and not isinstance(arg_value, str):
                        errors.append(f"Argumento '{arg_name}' debe ser string")
                    elif expected_type == "number" and not isinstance(arg_value, (int, float)):
                        errors.append(f"Argumento '{arg_name}' debe ser número")
                    elif expected_type == "boolean" and not isinstance(arg_value, bool):
                        errors.append(f"Argumento '{arg_name}' debe ser booleano")
                    elif expected_type == "array" and not isinstance(arg_value, list):
                        errors.append(f"Argumento '{arg_name}' debe ser array")
                    elif expected_type == "object" and not isinstance(arg_value, dict):
                        errors.append(f"Argumento '{arg_name}' debe ser objeto")
                        
        return errors