import json
import asyncio
import websockets
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import subprocess
import threading
from PySide6.QtCore import QObject, Signal, Slot, QThread
import sys
import os

class MCPMessageType(Enum):
    """Tipos de mensajes MCP"""
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    NOTIFICATION = "notification"
    ERROR = "error"
    HEARTBEAT = "heartbeat"

@dataclass
class MCPTool:
    """Definición de una herramienta MCP"""
    name: str
    description: str
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    execute_func: Callable
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": self.input_schema,
            "outputSchema": self.output_schema
        }

class MCPClient(QObject):
    """Cliente MCP para DragoHub"""
    
    # Señales
    tool_registered = Signal(str)          # tool_name
    tool_unregistered = Signal(str)
    tool_called = Signal(str, Dict)        # tool_name, params
    tool_result = Signal(str, Any)         # tool_name, result
    tool_error = Signal(str, str)          # tool_name, error
    connection_status = Signal(bool)       # connected
    
    def __init__(self):
        super().__init__()
        self.tools: Dict[str, MCPTool] = {}
        self.connected = False
        self.server_process = None
        self.server_port = 3000
        self.websocket = None
        
        # Registrar herramientas por defecto
        self.register_default_tools()
    
    def register_default_tools(self):
        """Registrar herramientas MCP por defecto"""
        from plugins.tools.calculator import CalculatorTool
        from core.web_search import WebSearchTool
        from plugins.tools.file_system import FileSystemTool
        from plugins.tools.weather import WeatherTool
        
        # Calculadora
        calc_tool = MCPTool(
            name="calculator",
            description="Realiza operaciones matemáticas",
            input_schema={
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "Expresión matemática (ej: 2+2, sin(45), sqrt(16))"
                    }
                },
                "required": ["expression"]
            },
            output_schema={
                "type": "object",
                "properties": {
                    "result": {"type": "number"},
                    "expression": {"type": "string"}
                }
            },
            execute_func=CalculatorTool().calculate
        )
        self.register_tool(calc_tool)
        
        # Búsqueda web
        search_tool = MCPTool(
            name="web_search",
            description="Busca información en internet",
            input_schema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Términos de búsqueda"
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Número máximo de resultados",
                        "default": 5
                    }
                },
                "required": ["query"]
            },
            output_schema={
                "type": "object",
                "properties": {
                    "results": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "title": {"type": "string"},
                                "snippet": {"type": "string"},
                                "url": {"type": "string"}
                            }
                        }
                    }
                }
            },
            execute_func=WebSearchTool().search
        )
        self.register_tool(search_tool)
        
        # Sistema de archivos
        fs_tool = MCPTool(
            name="file_system",
            description="Operaciones con el sistema de archivos",
            input_schema={
                "type": "object",
                "properties": {
                    "operation": {
                        "type": "string",
                        "enum": ["list", "read", "write", "delete", "info"],
                        "description": "Operación a realizar"
                    },
                    "path": {
                        "type": "string",
                        "description": "Ruta del archivo o directorio"
                    },
                    "content": {
                        "type": "string",
                        "description": "Contenido para escribir (solo para operación write)"
                    }
                },
                "required": ["operation", "path"]
            },
            output_schema={
                "type": "object",
                "properties": {
                    "success": {"type": "boolean"},
                    "result": {"type": ["string", "object", "array"]},
                    "error": {"type": "string"}
                }
            },
            execute_func=FileSystemTool().execute
        )
        self.register_tool(fs_tool)
        
        # Clima
        weather_tool = MCPTool(
            name="weather",
            description="Obtiene información del clima",
            input_schema={
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "Ciudad o coordenadas (lat,lon)"
                    },
                    "units": {
                        "type": "string",
                        "enum": ["metric", "imperial"],
                        "default": "metric",
                        "description": "Unidades (metric=Celsius, imperial=Fahrenheit)"
                    }
                },
                "required": ["location"]
            },
            output_schema={
                "type": "object",
                "properties": {
                    "location": {"type": "string"},
                    "temperature": {"type": "number"},
                    "description": {"type": "string"},
                    "humidity": {"type": "number"},
                    "wind_speed": {"type": "number"}
                }
            },
            execute_func=WeatherTool().get_weather
        )
        self.register_tool(weather_tool)
    
    def register_tool(self, tool: MCPTool):
        """Registrar una nueva herramienta MCP"""
        self.tools[tool.name] = tool
        self.tool_registered.emit(tool.name)
        print(f"[MCP] Herramienta registrada: {tool.name}")
    
    def unregister_tool(self, tool_name: str):
        """Eliminar registro de herramienta"""
        if tool_name in self.tools:
            del self.tools[tool_name]
            self.tool_unregistered.emit(tool_name)
    
    def get_tool(self, tool_name: str) -> Optional[MCPTool]:
        """Obtener herramienta por nombre"""
        return self.tools.get(tool_name)
    
    def list_tools(self) -> List[Dict[str, Any]]:
        """Listar todas las herramientas disponibles"""
        return [tool.to_dict() for tool in self.tools.values()]
    
    async def call_tool_async(self, tool_name: str, params: Dict[str, Any]) -> Any:
        """Llamar a una herramienta de forma asíncrona"""
        if tool_name not in self.tools:
            raise ValueError(f"Herramienta no encontrada: {tool_name}")
        
        tool = self.tools[tool_name]
        self.tool_called.emit(tool_name, params)
        
        try:
            # Ejecutar herramienta
            result = await asyncio.to_thread(tool.execute_func, params)
            self.tool_result.emit(tool_name, result)
            return result
            
        except Exception as e:
            error_msg = f"Error ejecutando {tool_name}: {str(e)}"
            self.tool_error.emit(tool_name, error_msg)
            raise
    
    def call_tool(self, tool_name: str, params: Dict[str, Any]) -> Any:
        """Llamar a una herramienta (síncrono)"""
        # Para uso síncrono desde código no-asyncio
        import asyncio
        
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        return loop.run_until_complete(self.call_tool_async(tool_name, params))
    
    def start_server(self):
        """Iniciar servidor MCP local"""
        if self.server_process and self.server_process.poll() is None:
            print("[MCP] Servidor ya está ejecutándose")
            return
        
        try:
            # Ejecutar servidor en segundo plano
            self.server_process = subprocess.Popen(
                [sys.executable, "-m", "src.plugins.mcp.mcp_server"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Verificar que el servidor esté listo
            import time
            time.sleep(2)
            
            if self.server_process.poll() is None:
                print("[MCP] Servidor iniciado en puerto", self.server_port)
                self.connection_status.emit(True)
                self.connected = True
            else:
                stdout, stderr = self.server_process.communicate()
                print(f"[MCP] Error iniciando servidor: {stderr}")
                
        except Exception as e:
            print(f"[MCP] Error iniciando servidor: {e}")
    
    def stop_server(self):
        """Detener servidor MCP"""
        if self.server_process:
            self.server_process.terminate()
            try:
                self.server_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.server_process.kill()
            
            self.server_process = None
            self.connected = False
            self.connection_status.emit(False)
            print("[MCP] Servidor detenido")
    
    async def connect_to_server(self, uri: str = "ws://localhost:3000"):
        """Conectar al servidor MCP via WebSocket"""
        try:
            self.websocket = await websockets.connect(uri)
            self.connected = True
            self.connection_status.emit(True)
            print(f"[MCP] Conectado a {uri}")
            
            # Escuchar mensajes
            asyncio.create_task(self._listen_messages())
            
        except Exception as e:
            print(f"[MCP] Error conectando: {e}")
            self.connected = False
            self.connection_status.emit(False)
    
    async def _listen_messages(self):
        """Escuchar mensajes del servidor"""
        while self.connected and self.websocket:
            try:
                message = await self.websocket.recv()
                await self._handle_message(message)
            except websockets.exceptions.ConnectionClosed:
                print("[MCP] Conexión cerrada")
                self.connected = False
                self.connection_status.emit(False)
                break
            except Exception as e:
                print(f"[MCP] Error recibiendo mensaje: {e}")
    
    async def _handle_message(self, message: str):
        """Manejar mensaje recibido"""
        try:
            data = json.loads(message)
            msg_type = data.get("type")
            
            if msg_type == "tool_call":
                tool_name = data.get("tool")
                params = data.get("params", {})
                
                # Ejecutar herramienta
                result = await self.call_tool_async(tool_name, params)
                
                # Enviar resultado
                response = {
                    "type": "tool_result",
                    "tool": tool_name,
                    "result": result,
                    "request_id": data.get("request_id")
                }
                
                if self.websocket:
                    await self.websocket.send(json.dumps(response))
            
            elif msg_type == "notification":
                print(f"[MCP] Notificación: {data.get('message')}")
                
        except json.JSONDecodeError:
            print("[MCP] Mensaje JSON inválido")
        except Exception as e:
            print(f"[MCP] Error manejando mensaje: {e}")
    
    def get_status(self) -> Dict[str, Any]:
        """Obtener estado del cliente MCP"""
        return {
            "connected": self.connected,
            "tools_registered": len(self.tools),
            "server_running": self.server_process is not None and self.server_process.poll() is None,
            "tools": list(self.tools.keys())
        }