"""
Servidor MCP (Model Context Protocol) para Drago-Hub.
"""

import asyncio
import json
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum

from mcp.server import Server, NotificationOptions
from mcp.server.models import (
    Tool, TextContent, ImageContent, EmbeddedResource
)
import mcp.server.stdio

logger = logging.getLogger(__name__)

class PluginType(Enum):
    """Tipos de plugins."""
    TOOL = "tool"
    RESOURCE = "resource"
    PROMOTER = "prompter"

@dataclass
class PluginMetadata:
    """Metadatos del plugin."""
    name: str
    version: str
    description: str
    author: str
    type: PluginType
    enabled: bool = True
    settings: Dict[str, Any] = field(default_factory=dict)

class MCPServer:
    """Servidor MCP para integrar con herramientas externas."""
    
    def __init__(self, host: str = "localhost", port: int = 3000):
        self.host = host
        self.port = port
        self.server = Server("drago-hub")
        
        # Plugins registrados
        self.plugins: Dict[str, PluginMetadata] = {}
        self.tools: Dict[str, Tool] = {}
        
        # Configurar handlers
        self.setup_handlers()
    
    def setup_handlers(self):
        """Configurar handlers del servidor."""
        
        @self.server.list_tools()
        async def handle_list_tools() -> List[Tool]:
            """Listar herramientas disponibles."""
            return list(self.tools.values())
        
        @self.server.call_tool()
        async def handle_call_tool(
            name: str,
            arguments: Optional[Dict[str, Any]] = None
        ) -> List[TextContent]:
            """Ejecutar herramienta."""
            if name not in self.tools:
                raise ValueError(f"Herramienta no encontrada: {name}")
            
            tool = self.tools[name]
            
            try:
                # Ejecutar herramienta
                result = await self.execute_tool(name, arguments or {})
                
                return [
                    TextContent(
                        type="text",
                        text=json.dumps(result, indent=2, ensure_ascii=False)
                    )
                ]
            except Exception as e:
                logger.error(f"Error ejecutando herramienta {name}: {e}")
                raise
    
    def register_tool(self, name: str, description: str, parameters: Dict) -> Tool:
        """Registrar nueva herramienta."""
        tool = Tool(
            name=name,
            description=description,
            inputSchema={
                "type": "object",
                "properties": parameters,
                "required": list(parameters.keys())
            }
        )
        
        self.tools[name] = tool
        logger.info(f"Herramienta registrada: {name}")
        
        return tool
    
    async def execute_tool(self, name: str, arguments: Dict) -> Any:
        """Ejecutar herramienta específica."""
        # Este método debe ser sobrescrito por plugins específicos
        raise NotImplementedError(f"Tool {name} not implemented")
    
    def register_plugin(self, plugin: PluginMetadata):
        """Registrar nuevo plugin."""
        self.plugins[plugin.name] = plugin
        logger.info(f"Plugin registrado: {plugin.name}")
    
    async def start(self):
        """Iniciar servidor MCP."""
        try:
            async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
                await self.server.run(
                    read_stream,
                    write_stream,
                    NotificationOptions()
                )
        except Exception as e:
            logger.error(f"Error iniciando servidor MCP: {e}")
            raise
    
    async def stop(self):
        """Detener servidor MCP."""
        # Cerrar conexiones si es necesario
        pass

class CalculatorPlugin:
    """Plugin de calculadora."""
    
    def __init__(self, mcp_server: MCPServer):
        self.mcp_server = mcp_server
        self.setup_tools()
    
    def setup_tools(self):
        """Configurar herramientas de calculadora."""
        
        # Herramienta de suma
        self.mcp_server.register_tool(
            name="calculator_add",
            description="Sumar dos números",
            parameters={
                "a": {
                    "type": "number",
                    "description": "Primer número"
                },
                "b": {
                    "type": "number", 
                    "description": "Segundo número"
                }
            }
        )
        
        # Herramienta de resta
        self.mcp_server.register_tool(
            name="calculator_subtract",
            description="Restar dos números",
            parameters={
                "a": {
                    "type": "number",
                    "description": "Primer número"
                },
                "b": {
                    "type": "number",
                    "description": "Segundo número"
                }
            }
        )
    
    async def execute_tool(self, name: str, arguments: Dict) -> Any:
        """Ejecutar herramienta de calculadora."""
        if name == "calculator_add":
            return arguments["a"] + arguments["b"]
        elif name == "calculator_subtract":
            return arguments["a"] - arguments["b"]
        else:
            raise ValueError(f"Herramienta desconocida: {name}")

class WebSearchPlugin:
    """Plugin de búsqueda web."""
    
    def __init__(self, mcp_server: MCPServer):
        self.mcp_server = mcp_server
        self.setup_tools()
    
    def setup_tools(self):
        """Configurar herramientas de búsqueda web."""
        
        self.mcp_server.register_tool(
            name="web_search",
            description="Buscar en internet",
            parameters={
                "query": {
                    "type": "string",
                    "description": "Consulta de búsqueda"
                },
                "max_results": {
                    "type": "integer",
                    "description": "Número máximo de resultados",
                    "default": 5
                }
            }
        )
    
    async def execute_tool(self, name: str, arguments: Dict) -> Any:
        """Ejecutar búsqueda web."""
        if name == "web_search":
            from ..core.web_search import WebSearch
            search = WebSearch()
            results = search.search(arguments["query"], arguments.get("max_results", 5))
            return results
        else:
            raise ValueError(f"Herramienta desconocida: {name}")

class FileExplorerPlugin:
    """Plugin de explorador de archivos."""
    
    def __init__(self, mcp_server: MCPServer):
        self.mcp_server = mcp_server
        self.setup_tools()
    
    def setup_tools(self):
        """Configurar herramientas de archivos."""
        
        self.mcp_server.register_tool(
            name="file_list",
            description="Listar archivos en un directorio",
            parameters={
                "directory": {
                    "type": "string",
                    "description": "Ruta del directorio"
                },
                "pattern": {
                    "type": "string",
                    "description": "Patrón de búsqueda",
                    "default": "*"
                }
            }
        )
        
        self.mcp_server.register_tool(
            name="file_read",
            description="Leer contenido de archivo",
            parameters={
                "path": {
                    "type": "string",
                    "description": "Ruta del archivo"
                }
            }
        )
    
    async def execute_tool(self, name: str, arguments: Dict) -> Any:
        """Ejecutar herramienta de archivos."""
        import os
        from pathlib import Path
        
        if name == "file_list":
            directory = Path(arguments["directory"])
            pattern = arguments.get("pattern", "*")
            
            if not directory.exists():
                return {"error": f"Directorio no existe: {directory}"}
            
            files = []
            for file_path in directory.glob(pattern):
                stats = file_path.stat()
                files.append({
                    "name": file_path.name,
                    "path": str(file_path),
                    "size": stats.st_size,
                    "modified": stats.st_mtime,
                    "is_dir": file_path.is_dir()
                })
            
            return {"files": files}
        
        elif name == "file_read":
            file_path = Path(arguments["path"])
            
            if not file_path.exists():
                return {"error": f"Archivo no existe: {file_path}"}
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                return {
                    "path": str(file_path),
                    "size": file_path.stat().st_size,
                    "content": content[:5000]  # Limitar tamaño
                }
            except Exception as e:
                return {"error": f"Error leyendo archivo: {e}"}
        
        else:
            raise ValueError(f"Herramienta desconocida: {name}")

class PluginManager:
    """Gestor de plugins MCP."""
    
    def __init__(self):
        self.mcp_server = MCPServer()
        self.plugins: Dict[str, Any] = {}
        
        # Plugins por defecto
        self.default_plugins = {
            "calculator": CalculatorPlugin,
            "web_search": WebSearchPlugin,
            "file_explorer": FileExplorerPlugin,
        }
    
    def load_plugin(self, plugin_name: str, plugin_class: Any = None):
        """Cargar plugin."""
        if plugin_class is None:
            if plugin_name not in self.default_plugins:
                raise ValueError(f"Plugin no encontrado: {plugin_name}")
            plugin_class = self.default_plugins[plugin_name]
        
        plugin = plugin_class(self.mcp_server)
        self.plugins[plugin_name] = plugin
        
        # Sobrescribir execute_tool del servidor
        original_execute = self.mcp_server.execute_tool
        
        async def new_execute_tool(name: str, arguments: Dict) -> Any:
            # Intentar con cada plugin
            for plugin in self.plugins.values():
                try:
                    result = await plugin.execute_tool(name, arguments)
                    return result
                except (ValueError, NotImplementedError):
                    continue
            
            # Si ningún plugin puede manejar la herramienta
            return await original_execute(name, arguments)
        
        self.mcp_server.execute_tool = new_execute_tool
        
        logger.info(f"Plugin cargado: {plugin_name}")
    
    def load_all_plugins(self):
        """Cargar todos los plugins por defecto."""
        for plugin_name in self.default_plugins:
            try:
                self.load_plugin(plugin_name)
            except Exception as e:
                logger.error(f"Error cargando plugin {plugin_name}: {e}")
    
    async def start_server(self):
        """Iniciar servidor MCP."""
        self.load_all_plugins()
        await self.mcp_server.start()
    
    def get_available_tools(self) -> List[Dict]:
        """Obtener lista de herramientas disponibles."""
        return [
            {
                "name": tool.name,
                "description": tool.description,
                "input_schema": tool.inputSchema
            }
            for tool in self.mcp_server.tools.values()
        ]