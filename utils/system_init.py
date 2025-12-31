import sys
import os
from pathlib import Path
from typing import Dict, Any

# Añadir src al path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from database.db_manager import DatabaseManager
from core.ollama_client import OllamaClient
from core.plugin_manager import PluginManager
from core.voice_manager import VoiceManager
from core.web_search import WebSearch
from utils.file_processor import FileProcessor
from core.command_executor import CommandExecutor
from utils.config_manager import ConfigManager
from utils.logger import Logger

class SystemInitializer:
    """Inicializador del sistema Drago-Hub"""
    
    def __init__(self):
        self.components = {}
        self.initialized = False
        self.logger = None
    
    def initialize(self) -> Dict[str, Any]:
        """Inicializar todos los componentes del sistema"""
        if self.initialized:
            return {"status": "already_initialized"}
        
        init_results = {}
        
        try:
            # 1. Inicializar logger primero
            self.logger = Logger()
            self.components["logger"] = self.logger
            self.logger.info("Iniciando Drago-Hub System", "system_init")
            init_results["logger"] = "OK"
            
            # 2. Cargar configuración
            try:
                self.config = ConfigManager()
                self.components["config"] = self.config
                init_results["config"] = "OK"
                self.logger.info("Configuración cargada", "system_init")
            except Exception as e:
                self.logger.error(f"Error cargando configuración: {e}", "system_init")
                init_results["config"] = f"ERROR: {e}"
            
            # 3. Inicializar base de datos
            try:
                self.db = DatabaseManager()
                self.components["database"] = self.db
                init_results["database"] = "OK"
                self.logger.info("Base de datos inicializada", "system_init")
            except Exception as e:
                self.logger.error(f"Error inicializando base de datos: {e}", "system_init")
                init_results["database"] = f"ERROR: {e}"
            
            # 4. Cliente Ollama
            try:
                ollama_url = self.config.get("ai.ollama_url", "http://localhost:11434")
                self.ollama = OllamaClient(ollama_url)
                self.components["ollama"] = self.ollama
                init_results["ollama"] = "OK"
                self.logger.info(f"Cliente Ollama inicializado en {ollama_url}", "system_init")
            except Exception as e:
                self.logger.error(f"Error inicializando Ollama: {e}", "system_init")
                init_results["ollama"] = f"ERROR: {e}"
            
            # 5. Sistema de plugins
            try:
                plugins_dir = self.config.get("plugins.plugins_directory", "plugins")
                self.plugins = PluginManager(plugins_dir)
                self.components["plugins"] = self.plugins
                init_results["plugins"] = "OK"
                self.logger.info("Sistema de plugins inicializado", "system_init")
            except Exception as e:
                self.logger.error(f"Error inicializando plugins: {e}", "system_init")
                init_results["plugins"] = f"ERROR: {e}"
            
            # 6. Sistema de voz
            try:
                if self.config.get("voice.enabled", False):
                    self.voice = VoiceManager()
                    self.components["voice"] = self.voice
                    init_results["voice"] = "OK"
                    self.logger.info("Sistema de voz inicializado", "system_init")
                else:
                    self.voice = None
                    init_results["voice"] = "DISABLED"
                    self.logger.info("Sistema de voz deshabilitado", "system_init")
            except Exception as e:
                self.logger.error(f"Error inicializando voz: {e}", "system_init")
                init_results["voice"] = f"ERROR: {e}"
            
            # 7. Búsqueda web
            try:
                self.web_search = WebSearch()
                self.components["web_search"] = self.web_search
                init_results["web_search"] = "OK"
                self.logger.info("Búsqueda web inicializada", "system_init")
            except Exception as e:
                self.logger.error(f"Error inicializando búsqueda web: {e}", "system_init")
                init_results["web_search"] = f"ERROR: {e}"
            
            # 8. Procesador de archivos
            try:
                self.file_processor = FileProcessor()
                self.components["file_processor"] = self.file_processor
                init_results["file_processor"] = "OK"
                self.logger.info("Procesador de archivos inicializado", "system_init")
            except Exception as e:
                self.logger.error(f"Error inicializando procesador de archivos: {e}", "system_init")
                init_results["file_processor"] = f"ERROR: {e}"
            
            # 9. Ejecutor de comandos
            try:
                self.command_executor = CommandExecutor()
                self.components["command_executor"] = self.command_executor
                init_results["command_executor"] = "OK"
                self.logger.info("Ejecutor de comandos inicializado", "system_init")
            except Exception as e:
                self.logger.error(f"Error inicializando ejecutor de comandos: {e}", "system_init")
                init_results["command_executor"] = f"ERROR: {e}"
            
            # 10. Verificar Ollama
            try:
                if hasattr(self, 'ollama'):
                    is_connected = self.ollama.check_connection()
                    init_results["ollama_connection"] = "CONNECTED" if is_connected else "DISCONNECTED"
                    
                    if is_connected:
                        models = self.ollama.list_models()
                        init_results["ollama_models"] = len(models)
                        self.logger.info(f"Ollama conectado, {len(models)} modelos disponibles", "system_init")
                    else:
                        self.logger.warning("Ollama no conectado", "system_init")
            except Exception as e:
                init_results["ollama_connection"] = f"ERROR: {e}"
                self.logger.error(f"Error verificando Ollama: {e}", "system_init")
            
            self.initialized = True
            self.logger.info("Sistema Drago-Hub inicializado correctamente", "system_init")
            
            return {
                "status": "success",
                "components": init_results,
                "message": "Drago-Hub inicializado correctamente"
            }
            
        except Exception as e:
            self.logger.critical(f"Error crítico inicializando sistema: {e}", "system_init")
            return {
                "status": "error",
                "error": str(e),
                "components": init_results
            }
    
    def get_component(self, component_name: str):
        """Obtener un componente del sistema"""
        return self.components.get(component_name)
    
    def shutdown(self):
        """Apagar el sistema"""
        if not self.initialized:
            return
        
        self.logger.info("Apagando sistema Drago-Hub", "system_init")
        
        # Cerrar base de datos
        if hasattr(self, 'db'):
            try:
                self.db.close()
                self.logger.info("Base de datos cerrada", "system_init")
            except Exception as e:
                self.logger.error(f"Error cerrando base de datos: {e}", "system_init")
        
        # Apagar plugins
        if hasattr(self, 'plugins'):
            try:
                # Apagar todos los plugins
                for plugin_id in list(self.plugins.plugins.keys()):
                    self.plugins.unload_plugin(plugin_id)
                self.logger.info("Plugins apagados", "system_init")
            except Exception as e:
                self.logger.error(f"Error apagando plugins: {e}", "system_init")
        
        self.logger.info("Sistema DragoHub apagado", "system_init")
        self.initialized = False
    
    def get_status(self) -> Dict[str, Any]:
        """Obtener estado del sistema"""
        if not self.initialized:
            return {"status": "not_initialized"}
        
        status = {
            "status": "initialized",
            "components": {}
        }
        
        # Verificar estado de cada componente
        for name, component in self.components.items():
            if name == "ollama":
                status["components"][name] = {
                    "connected": component.check_connection() if hasattr(component, 'check_connection') else False,
                    "current_model": component.current_model if hasattr(component, 'current_model') else None
                }
            elif name == "database":
                try:
                    stats = component.get_statistics()
                    status["components"][name] = {
                        "chats": stats.get('total_chats', 0),
                        "messages": stats.get('total_messages', 0)
                    }
                except:
                    status["components"][name] = {"error": "No se pudo obtener estadísticas"}
            elif name == "voice":
                status["components"][name] = component.get_status() if hasattr(component, 'get_status') else {"available": False}
            else:
                status["components"][name] = {"available": True}
        
        return status

# Instancia global del sistema
_system_instance = None

def get_system() -> SystemInitializer:
    """Obtener instancia única del sistema"""
    global _system_instance
    if _system_instance is None:
        _system_instance = SystemInitializer()
    return _system_instance