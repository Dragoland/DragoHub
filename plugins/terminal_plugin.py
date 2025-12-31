"""
Plugin para ejecución segura de comandos de terminal.
"""

from datetime import datetime
import os
import subprocess
import shlex
import platform
import tempfile
import threading
import queue
from typing import Dict, List, Any, Optional
from pathlib import Path
import shutil

from .base_plugin import ToolPlugin, PluginMetadata, PluginType

__plugin_name__ = "Terminal"
__version__ = "1.0.0"
__author__ = "Dragoland"
__description__ = "Ejecución segura de comandos de terminal"
__plugin_type__ = PluginType.TOOL.value
__icon__ = "💻"

class CommandExecutor:
    """Ejecutor seguro de comandos."""
    
    DANGEROUS_COMMANDS = {
        'rm -rf /', 'rm -rf /*', 'rm -rf $HOME',
        'format', 'mkfs', 'dd if=/dev/random',
        'chmod 777 /', 'chown root /',
        'shutdown', 'halt', 'poweroff', 'reboot',
        '> /dev/sda', 'dd of=/dev/sda',
    }
    
    DANGEROUS_PATTERNS = [
        r'rm\s+-rf\s+.*(/|\.\.)',
        r'chmod\s+777\s+.*/',
        r'>\s+/dev/',
        r'dd\s+.*of=/dev/',
    ]
    
    def __init__(self, working_dir: Optional[str] = None):
        self.working_dir = working_dir or os.getcwd()
        self.history: List[Dict] = []
        self.max_history = 100
        
        # Configurar según sistema operativo
        self.system = platform.system()
        
    def is_command_safe(self, command: str) -> tuple[bool, str]:
        """
        Verificar si un comando es seguro.
        
        Returns:
            (is_safe, reason)
        """
        # Comandos explícitamente peligrosos
        for dangerous in self.DANGEROUS_COMMANDS:
            if dangerous in command.lower():
                return False, f"Comando peligroso detectado: {dangerous}"
        
        # Patrones peligrosos
        import re
        for pattern in self.DANGEROUS_PATTERNS:
            if re.search(pattern, command.lower()):
                return False, f"Patrón peligroso detectado: {pattern}"
        
        # Verificar rutas peligrosas
        dangerous_paths = ['/', '/etc', '/boot', '/root', '/sys', '/proc']
        for path in dangerous_paths:
            if path in command and '--safe' not in command:
                return False, f"Acceso a ruta peligrosa: {path}"
        
        # Comandos que requieren elevación
        sudo_commands = ['apt-get', 'dnf', 'yum', 'pacman', 'systemctl']
        if any(cmd in command for cmd in sudo_commands) and 'sudo' in command:
            return False, "Comandos con sudo no permitidos"
        
        return True, "Comando seguro"
    
    def execute(
        self,
        command: str,
        timeout: int = 30,
        capture_output: bool = True
    ) -> Dict[str, Any]:
        """
        Ejecutar comando de forma segura.
        
        Args:
            command: Comando a ejecutar
            timeout: Tiempo máximo en segundos
            capture_output: Capturar salida
        
        Returns:
            Resultado de la ejecución
        """
        try:
            # Verificar seguridad
            is_safe, reason = self.is_command_safe(command)
            if not is_safe:
                return {
                    "success": False,
                    "command": command,
                    "error": f"Comando rechazado: {reason}",
                    "output": "",
                    "return_code": -1
                }
            
            # Preparar comando
            if self.system == "Windows":
                # En Windows, usar shell
                process = subprocess.Popen(
                    command,
                    shell=True,
                    cwd=self.working_dir,
                    stdout=subprocess.PIPE if capture_output else None,
                    stderr=subprocess.PIPE if capture_output else None,
                    text=True,
                    encoding='utf-8',
                    errors='ignore'
                )
            else:
                # En Unix, usar shlex para dividir argumentos
                args = shlex.split(command)
                process = subprocess.Popen(
                    args,
                    cwd=self.working_dir,
                    stdout=subprocess.PIPE if capture_output else None,
                    stderr=subprocess.PIPE if capture_output else None,
                    text=True,
                    encoding='utf-8',
                    errors='ignore'
                )
            
            # Ejecutar con timeout
            try:
                stdout, stderr = process.communicate(timeout=timeout)
                return_code = process.returncode
            except subprocess.TimeoutExpired:
                process.kill()
                stdout, stderr = process.communicate()
                return {
                    "success": False,
                    "command": command,
                    "error": f"Timeout después de {timeout} segundos",
                    "output": stdout or "",
                    "error_output": stderr or "",
                    "return_code": -1
                }
            
            # Registrar en historial
            self._add_to_history(command, return_code, stdout, stderr)
            
            return {
                "success": return_code == 0,
                "command": command,
                "output": stdout or "",
                "error_output": stderr or "",
                "return_code": return_code,
                "working_dir": self.working_dir
            }
            
        except Exception as e:
            return {
                "success": False,
                "command": command,
                "error": f"Error ejecutando comando: {str(e)}",
                "output": "",
                "return_code": -1
            }
    
    def execute_interactive(
        self,
        command: str,
        input_callback=None,
        output_callback=None
    ) -> threading.Thread:
        """
        Ejecutar comando en modo interactivo.
        
        Returns:
            Thread de ejecución
        """
        def run():
            try:
                is_safe, reason = self.is_command_safe(command)
                if not is_safe:
                    if output_callback:
                        output_callback(f"Error: {reason}\n")
                    return
                
                # Ejecutar proceso interactivo
                process = subprocess.Popen(
                    command,
                    shell=True,
                    cwd=self.working_dir,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    bufsize=1,
                    universal_newlines=True
                )
                
                # Hilos para manejar entrada/salida
                def handle_stdout():
                    for line in iter(process.stdout.readline, ''):
                        if output_callback:
                            output_callback(line)
                    process.stdout.close()
                
                def handle_stderr():
                    for line in iter(process.stderr.readline, ''):
                        if output_callback:
                            output_callback(f"ERROR: {line}")
                    process.stderr.close()
                
                stdout_thread = threading.Thread(target=handle_stdout)
                stderr_thread = threading.Thread(target=handle_stderr)
                stdout_thread.start()
                stderr_thread.start()
                
                # Manejar entrada
                if input_callback:
                    input_queue = queue.Queue()
                    
                    def input_handler():
                        while True:
                            try:
                                user_input = input_queue.get(timeout=0.1)
                                if user_input is None:  # Señal para terminar
                                    break
                                process.stdin.write(user_input + '\n')
                                process.stdin.flush()
                            except queue.Empty:
                                if process.poll() is not None:
                                    break
                                continue
                    
                    input_thread = threading.Thread(target=input_handler)
                    input_thread.start()
                    
                    # Callback para recibir entrada
                    def on_input_received(text):
                        input_queue.put(text)
                    
                    input_callback(on_input_received)
                    
                    input_thread.join()
                
                # Esperar a que termine
                process.wait()
                stdout_thread.join()
                stderr_thread.join()
                
                self._add_to_history(command, process.returncode, "", "")
                
            except Exception as e:
                if output_callback:
                    output_callback(f"Error: {str(e)}\n")
        
        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread
    
    def _add_to_history(
        self,
        command: str,
        return_code: int,
        stdout: str,
        stderr: str
    ):
        """Añadir comando al historial."""
        self.history.append({
            "command": command,
            "return_code": return_code,
            "timestamp": datetime.now().isoformat(),
            "output_preview": stdout[:100] if stdout else "",
            "error_preview": stderr[:100] if stderr else ""
        })
        
        # Limitar historial
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history:]
    
    def get_history(self, limit: int = 20) -> List[Dict]:
        """Obtener historial de comandos."""
        return self.history[-limit:] if self.history else []
    
    def change_directory(self, path: str) -> Dict[str, Any]:
        """Cambiar directorio de trabajo."""
        try:
            new_path = os.path.expanduser(path)
            
            # Verificar si existe
            if not os.path.exists(new_path):
                return {
                    "success": False,
                    "error": f"El directorio no existe: {new_path}"
                }
            
            # Verificar si es un directorio
            if not os.path.isdir(new_path):
                return {
                    "success": False,
                    "error": f"No es un directorio: {new_path}"
                }
            
            # Verificar permisos
            if not os.access(new_path, os.R_OK):
                return {
                    "success": False,
                    "error": f"Sin permisos de lectura: {new_path}"
                }
            
            old_dir = self.working_dir
            self.working_dir = new_path
            
            return {
                "success": True,
                "old_directory": old_dir,
                "new_directory": new_path,
                "message": f"Directorio cambiado a: {new_path}"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Error cambiando directorio: {str(e)}"
            }
    
    def get_system_info(self) -> Dict[str, Any]:
        """Obtener información del sistema."""
        try:
            info = {
                "system": platform.system(),
                "release": platform.release(),
                "version": platform.version(),
                "machine": platform.machine(),
                "processor": platform.processor(),
                "python_version": platform.python_version(),
                "current_directory": self.working_dir,
                "home_directory": str(Path.home()),
            }
            
            # Información adicional según sistema
            if self.system == "Linux":
                try:
                    with open('/etc/os-release', 'r') as f:
                        for line in f:
                            if 'PRETTY_NAME' in line:
                                info['distribution'] = line.split('=')[1].strip().strip('"')
                                break
                except:
                    info['distribution'] = "Desconocido"
            
            elif self.system == "Darwin":  # macOS
                info['distribution'] = "macOS"
            
            elif self.system == "Windows":
                info['distribution'] = "Windows"
            
            return {
                "success": True,
                "info": info
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

class TerminalPlugin(ToolPlugin):
    """Plugin de terminal."""
    
    def __init__(self, metadata: PluginMetadata):
        super().__init__(metadata)
        self.executor = CommandExecutor()
        
    def register_tools(self):
        """Registrar herramientas."""
        self.tools = {
            'execute_command': self.execute_command,
            'change_directory': self.change_directory,
            'list_directory': self.list_directory,
            'get_system_info': self.get_system_info,
            'get_command_history': self.get_command_history,
            'create_file': self.create_file,
            'read_file': self.read_file,
            'search_files': self.search_files,
        }
    
    def execute_command(
        self,
        command: str,
        timeout: int = 30
    ) -> Dict[str, Any]:
        """
        Ejecutar comando de terminal.
        
        Args:
            command: Comando a ejecutar
            timeout: Tiempo máximo en segundos
        
        Returns:
            Resultado de la ejecución
        """
        return self.executor.execute(command, timeout)
    
    def change_directory(self, path: str) -> Dict[str, Any]:
        """
        Cambiar directorio de trabajo.
        
        Args:
            path: Ruta del directorio
        
        Returns:
            Resultado de la operación
        """
        return self.executor.change_directory(path)
    
    def list_directory(
        self,
        path: Optional[str] = None,
        show_hidden: bool = False
    ) -> Dict[str, Any]:
        """
        Listar contenido de directorio.
        
        Args:
            path: Ruta del directorio (None = actual)
            show_hidden: Mostrar archivos ocultos
        
        Returns:
            Lista de archivos y directorios
        """
        try:
            target_path = path or self.executor.working_dir
            target_path = os.path.expanduser(target_path)
            
            if not os.path.exists(target_path):
                return {
                    "success": False,
                    "error": f"El directorio no existe: {target_path}"
                }
            
            if not os.path.isdir(target_path):
                return {
                    "success": False,
                    "error": f"No es un directorio: {target_path}"
                }
            
            items = []
            for item in os.listdir(target_path):
                # Filtrar archivos ocultos
                if not show_hidden and item.startswith('.'):
                    continue
                
                item_path = os.path.join(target_path, item)
                stat = os.stat(item_path)
                
                items.append({
                    "name": item,
                    "path": item_path,
                    "is_dir": os.path.isdir(item_path),
                    "is_file": os.path.isfile(item_path),
                    "is_link": os.path.islink(item_path),
                    "size": stat.st_size,
                    "modified": stat.st_mtime,
                    "permissions": oct(stat.st_mode)[-3:],
                })
            
            # Ordenar: directorios primero, luego por nombre
            items.sort(key=lambda x: (not x["is_dir"], x["name"].lower()))
            
            return {
                "success": True,
                "path": target_path,
                "items": items,
                "total": len(items),
                "total_dirs": sum(1 for item in items if item["is_dir"]),
                "total_files": sum(1 for item in items if item["is_file"]),
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_system_info(self) -> Dict[str, Any]:
        """
        Obtener información del sistema.
        
        Returns:
            Información del sistema
        """
        return self.executor.get_system_info()
    
    def get_command_history(self, limit: int = 20) -> Dict[str, Any]:
        """
        Obtener historial de comandos.
        
        Args:
            limit: Número máximo de comandos
        
        Returns:
            Historial de comandos
        """
        history = self.executor.get_history(limit)
        
        return {
            "success": True,
            "history": history,
            "total": len(history)
        }
    
    def create_file(
        self,
        path: str,
        content: str = "",
        overwrite: bool = False
    ) -> Dict[str, Any]:
        """
        Crear archivo.
        
        Args:
            path: Ruta del archivo
            content: Contenido del archivo
            overwrite: Sobrescribir si existe
        
        Returns:
            Resultado de la operación
        """
        try:
            file_path = os.path.expanduser(path)
            
            # Verificar si existe
            if os.path.exists(file_path) and not overwrite:
                return {
                    "success": False,
                    "error": f"El archivo ya existe: {file_path}"
                }
            
            # Crear directorios padres si no existen
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            # Escribir archivo
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            return {
                "success": True,
                "path": file_path,
                "size": len(content),
                "message": f"Archivo creado: {file_path}"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def read_file(
        self,
        path: str,
        max_size: int = 10000
    ) -> Dict[str, Any]:
        """
        Leer archivo.
        
        Args:
            path: Ruta del archivo
            max_size: Tamaño máximo a leer (bytes)
        
        Returns:
            Contenido del archivo
        """
        try:
            file_path = os.path.expanduser(path)
            
            if not os.path.exists(file_path):
                return {
                    "success": False,
                    "error": f"El archivo no existe: {file_path}"
                }
            
            if not os.path.isfile(file_path):
                return {
                    "success": False,
                    "error": f"No es un archivo: {file_path}"
                }
            
            # Verificar tamaño
            file_size = os.path.getsize(file_path)
            if file_size > max_size:
                return {
                    "success": False,
                    "error": f"Archivo demasiado grande ({file_size} > {max_size} bytes)"
                }
            
            # Leer archivo
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            return {
                "success": True,
                "path": file_path,
                "size": file_size,
                "content": content,
                "lines": content.count('\n') + 1
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def search_files(
        self,
        pattern: str,
        root_dir: Optional[str] = None,
        max_results: int = 50
    ) -> Dict[str, Any]:
        """
        Buscar archivos.
        
        Args:
            pattern: Patrón de búsqueda
            root_dir: Directorio raíz (None = actual)
            max_results: Resultados máximos
        
        Returns:
            Archivos encontrados
        """
        try:
            import fnmatch
            
            search_dir = root_dir or self.executor.working_dir
            search_dir = os.path.expanduser(search_dir)
            
            if not os.path.exists(search_dir):
                return {
                    "success": False,
                    "error": f"El directorio no existe: {search_dir}"
                }
            
            results = []
            
            for root, dirs, files in os.walk(search_dir):
                # Limitar profundidad
                if root.count(os.sep) - search_dir.count(os.sep) > 3:
                    continue
                
                # Buscar en archivos
                for file in files:
                    if fnmatch.fnmatch(file, pattern):
                        file_path = os.path.join(root, file)
                        try:
                            stat = os.stat(file_path)
                            results.append({
                                "path": file_path,
                                "name": file,
                                "size": stat.st_size,
                                "modified": stat.st_mtime,
                                "directory": root
                            })
                        except:
                            continue
                
                # Limitar resultados
                if len(results) >= max_results:
                    break
            
            return {
                "success": True,
                "pattern": pattern,
                "root_dir": search_dir,
                "results": results,
                "count": len(results)
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }