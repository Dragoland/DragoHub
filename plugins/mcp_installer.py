import os
import json
import zipfile
import tarfile
import shutil
import requests
from pathlib import Path
from typing import Dict, Any, Optional
from PySide6.QtCore import QObject, Signal, QThread

class MCPInstaller(QObject):
    """Instalador de plugins MCP con un click"""
    
    # Señales
    plugin_download_started = Signal(str)  # plugin_name
    plugin_download_progress = Signal(float)  # progress 0-100
    plugin_download_completed = Signal(str, bool)  # plugin_name, success
    plugin_installed = Signal(str)  # plugin_name
    plugin_error = Signal(str, str)  # plugin_name, error
    
    def __init__(self, plugins_dir: str = "plugins"):
        super().__init__()
        self.plugins_dir = Path(plugins_dir)
        self.plugins_dir.mkdir(parents=True, exist_ok=True)
        
        # Repositorio de plugins
        self.plugin_repository = {
            "calculator": {
                "name": "Calculadora Avanzada",
                "description": "Calculadora científica con funciones avanzadas",
                "author": "DragoHub Team",
                "version": "1.0.0",
                "url": "https://github.com/dragohub/plugins/calculator.zip",
                "type": "mcp",
                "category": "tools"
            },
            "web-search": {
                "name": "Búsqueda Web",
                "description": "Búsqueda en tiempo real en múltiples motores",
                "author": "DragoHub Team",
                "version": "1.0.0",
                "url": "https://github.com/dragohub/plugins/web-search.zip",
                "type": "mcp",
                "category": "web"
            },
            "file-manager": {
                "name": "Gestor de Archivos",
                "description": "Operaciones avanzadas con archivos",
                "author": "DragoHub Team",
                "version": "1.0.0",
                "url": "https://github.com/dragohub/plugins/file-manager.zip",
                "type": "mcp",
                "category": "system"
            },
            "weather": {
                "name": "Clima",
                "description": "Información meteorológica en tiempo real",
                "author": "DragoHub Team",
                "version": "1.0.0",
                "url": "https://github.com/dragohub/plugins/weather.zip",
                "type": "mcp",
                "category": "api"
            }
        }
    
    def get_available_plugins(self) -> Dict[str, Dict[str, Any]]:
        """Obtener lista de plugins disponibles"""
        installed = self.get_installed_plugins()
        
        available = {}
        for plugin_id, plugin_info in self.plugin_repository.items():
            # Verificar si ya está instalado
            is_installed = plugin_id in installed
            
            available[plugin_id] = {
                **plugin_info,
                "installed": is_installed,
                "update_available": False  # Podrías verificar versiones
            }
        
        return available
    
    def get_installed_plugins(self) -> Dict[str, Dict[str, Any]]:
        """Obtener lista de plugins instalados"""
        installed = {}
        
        for plugin_dir in self.plugins_dir.iterdir():
            if plugin_dir.is_dir():
                manifest_path = plugin_dir / "plugin.json"
                if manifest_path.exists():
                    try:
                        with open(manifest_path, 'r', encoding='utf-8') as f:
                            manifest = json.load(f)
                        
                        plugin_id = manifest.get("id", plugin_dir.name)
                        installed[plugin_id] = {
                            **manifest,
                            "path": str(plugin_dir),
                            "enabled": manifest.get("enabled", True)
                        }
                    except:
                        pass
        
        return installed
    
    def install_plugin(self, plugin_id: str, version: str = "latest"):
        """Instalar un plugin"""
        if plugin_id not in self.plugin_repository:
            self.plugin_error.emit(plugin_id, "Plugin no encontrado en el repositorio")
            return False
        
        plugin_info = self.plugin_repository[plugin_id]
        
        # Emitir señal de inicio
        self.plugin_download_started.emit(plugin_id)
        
        # Descargar plugin
        download_thread = DownloadThread(plugin_info["url"], self.plugins_dir / f"{plugin_id}.zip")
        download_thread.progress.connect(self.plugin_download_progress)
        download_thread.completed.connect(
            lambda path, success: self.on_download_complete(plugin_id, path, success)
        )
        download_thread.start()
        
        return True
    
    def on_download_complete(self, plugin_id: str, download_path: str, success: bool):
        """Cuando completa la descarga"""
        self.plugin_download_completed.emit(plugin_id, success)
        
        if success:
            try:
                # Extraer plugin
                plugin_dir = self.plugins_dir / plugin_id
                
                with zipfile.ZipFile(download_path, 'r') as zip_ref:
                    zip_ref.extractall(plugin_dir)
                
                # Eliminar archivo descargado
                os.remove(download_path)
                
                # Verificar estructura
                manifest_path = plugin_dir / "plugin.json"
                if not manifest_path.exists():
                    # Crear manifest básico
                    plugin_info = self.plugin_repository[plugin_id]
                    manifest = {
                        "id": plugin_id,
                        "name": plugin_info["name"],
                        "version": plugin_info["version"],
                        "author": plugin_info["author"],
                        "description": plugin_info["description"],
                        "type": plugin_info["type"],
                        "enabled": True
                    }
                    
                    with open(manifest_path, 'w', encoding='utf-8') as f:
                        json.dump(manifest, f, indent=2, ensure_ascii=False)
                
                self.plugin_installed.emit(plugin_id)
                
            except Exception as e:
                self.plugin_error.emit(plugin_id, f"Error instalando: {str(e)}")
    
    def uninstall_plugin(self, plugin_id: str) -> bool:
        """Desinstalar plugin"""
        plugin_dir = self.plugins_dir / plugin_id
        
        if plugin_dir.exists():
            try:
                shutil.rmtree(plugin_dir)
                return True
            except:
                return False
        
        return False
    
    def enable_plugin(self, plugin_id: str, enabled: bool = True):
        """Habilitar/deshabilitar plugin"""
        plugin_dir = self.plugins_dir / plugin_id
        manifest_path = plugin_dir / "plugin.json"
        
        if manifest_path.exists():
            try:
                with open(manifest_path, 'r', encoding='utf-8') as f:
                    manifest = json.load(f)
                
                manifest["enabled"] = enabled
                
                with open(manifest_path, 'w', encoding='utf-8') as f:
                    json.dump(manifest, f, indent=2, ensure_ascii=False)
                
                return True
            except:
                return False
        
        return False

class DownloadThread(QThread):
    """Hilo para descargar plugins"""
    
    progress = Signal(float)
    completed = Signal(str, bool)  # path, success
    
    def __init__(self, url: str, save_path: str):
        super().__init__()
        self.url = url
        self.save_path = save_path
    
    def run(self):
        """Descargar archivo"""
        try:
            # Para simulación, usamos un sleep
            # En implementación real usarías requests con stream
            import time
            
            # Simular descarga
            for i in range(10):
                time.sleep(0.1)
                self.progress.emit((i + 1) * 10)
            
            # Crear archivo simulado
            with open(self.save_path, 'w') as f:
                f.write("Plugin simulado - implementación real descargaría desde URL")
            
            self.completed.emit(str(self.save_path), True)
            
        except Exception as e:
            print(f"Error en descarga: {e}")
            self.completed.emit(str(self.save_path), False)