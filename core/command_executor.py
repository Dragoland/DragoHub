import subprocess
import shlex
import os
import sys
import tempfile
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import platform
from PySide6.QtCore import QObject, Signal, Slot, QThread

class CommandExecutor(QObject):
    """Ejecutor seguro de comandos de terminal"""
    
    # Señales
    command_started = Signal(dict)      # Información del comando
    command_output = Signal(str)        # Salida en tiempo real
    command_completed = Signal(dict)    # Resultado final
    command_error = Signal(str)         # Error
    
    def __init__(self):
        super().__init__()
        
        # Directorio de trabajo seguro
        self.safe_directories = [
            str(Path.home() / "Documents"),
            str(Path.home() / "Downloads"),
            str(Path.home() / "Desktop"),
            os.getcwd()
        ]
        
        # Comandos permitidos (lista blanca)
        self.allowed_commands = [
            "ls", "dir", "pwd", "cd", "echo", "cat", "head", "tail",
            "find", "grep", "wc", "sort", "uniq", "diff", "mkdir",
            "rmdir", "touch", "cp", "mv", "rm", "chmod", "chown",
            "df", "du", "ps", "top", "kill", "ping", "curl", "wget",
            "git", "python", "python3", "pip", "pip3", "node", "npm",
            "docker", "docker-compose"
        ]
        
        # Comandos peligrosos que requieren confirmación
        self.dangerous_commands = [
            "rm -rf", "rm -r", "rm -f", "dd", "mkfs", "fdisk",
            "chmod -R 777", "chown -R", "format", "shutdown",
            "reboot", "halt", "poweroff", "init 0"
        ]
        
        # Variables de entorno seguras
        self.safe_env = os.environ.copy()
        
        # Historial de comandos
        self.command_history = []
        self.max_history = 100
    
    def execute(self, command: str, working_dir: Optional[str] = None, 
                timeout: int = 30) -> Dict[str, Any]:
        """Ejecutar comando de forma segura"""
        
        # Validar comando
        validation_result = self.validate_command(command)
        if not validation_result["allowed"]:
            self.command_error.emit(validation_result["message"])
            return {
                "success": False,
                "error": validation_result["message"],
                "command": command
            }
        
        # Preparar directorio de trabajo
        if working_dir:
            safe_dir = self.validate_working_dir(working_dir)
            if not safe_dir:
                error_msg = f"Directorio no permitido: {working_dir}"
                self.command_error.emit(error_msg)
                return {
                    "success": False,
                    "error": error_msg,
                    "command": command
                }
        else:
            safe_dir = self.safe_directories[0]
        
        # Emitir señal de inicio
        cmd_info = {
            "command": command,
            "working_dir": safe_dir,
            "timestamp": self._get_timestamp()
        }
        self.command_started.emit(cmd_info)
        
        try:
            # Ejecutar comando
            result = self._run_command(command, safe_dir, timeout)
            
            # Añadir al historial
            self._add_to_history({
                **cmd_info,
                **result,
                "success": result["exit_code"] == 0
            })
            
            # Emitir señal de finalización
            self.command_completed.emit(result)
            
            return result
            
        except subprocess.TimeoutExpired:
            error_msg = f"Comando expiró después de {timeout} segundos"
            self.command_error.emit(error_msg)
            return {
                "success": False,
                "error": error_msg,
                "command": command,
                "output": "",
                "exit_code": -1
            }
        except Exception as e:
            error_msg = f"Error ejecutando comando: {str(e)}"
            self.command_error.emit(error_msg)
            return {
                "success": False,
                "error": error_msg,
                "command": command,
                "output": "",
                "exit_code": -1
            }
    
    def execute_async(self, command: str, working_dir: Optional[str] = None,
                     timeout: int = 30):
        """Ejecutar comando de forma asíncrona"""
        thread = CommandThread(self, command, working_dir, timeout)
        thread.command_output.connect(self.command_output)
        thread.command_completed.connect(self.command_completed)
        thread.command_error.connect(self.command_error)
        thread.start()
    
    def validate_command(self, command: str) -> Dict[str, Any]:
        """Validar si un comando es seguro para ejecutar"""
        
        # Comprobar comandos vacíos
        if not command.strip():
            return {
                "allowed": False,
                "message": "Comando vacío",
                "danger_level": "low"
            }
        
        # Separar comando y argumentos
        parts = shlex.split(command)
        if not parts:
            return {
                "allowed": False,
                "message": "Comando no válido",
                "danger_level": "low"
            }
        
        base_command = parts[0].lower()
        
        # Comprobar si está en lista blanca
        if base_command not in self.allowed_commands:
            return {
                "allowed": False,
                "message": f"Comando no permitido: {base_command}",
                "danger_level": "high",
                "command": base_command
            }
        
        # Comprobar comandos peligrosos
        for dangerous in self.dangerous_commands:
            if dangerous in command.lower():
                return {
                    "allowed": True,  # Permitido pero requiere confirmación
                    "message": f"Comando potencialmente peligroso: {dangerous}",
                    "danger_level": "high",
                    "requires_confirmation": True,
                    "dangerous_part": dangerous
                }
        
        # Comprobar redirecciones peligrosas
        dangerous_patterns = ["> /dev/sd", "> /dev/hd", "of=/dev/", "dd if="]
        for pattern in dangerous_patterns:
            if pattern in command:
                return {
                    "allowed": False,
                    "message": f"Redirección peligrosa detectada",
                    "danger_level": "critical"
                }
        
        # Comprobar inyección de comandos
        injection_patterns = [";", "&&", "||", "`", "$(", "|"]
        for pattern in injection_patterns:
            if pattern in command and base_command not in ["echo", "cat"]:
                # Algunos comandos legítimos usan pipes
                if pattern == "|" and "grep" in command or "sort" in command:
                    continue
                return {
                    "allowed": False,
                    "message": f"Posible inyección de comandos detectada",
                    "danger_level": "high"
                }
        
        return {
            "allowed": True,
            "message": "Comando seguro",
            "danger_level": "low",
            "requires_confirmation": False
        }
    
    def validate_working_dir(self, directory: str) -> Optional[str]:
        """Validar si un directorio es seguro para usar"""
        try:
            abs_dir = os.path.abspath(os.path.expanduser(directory))
            
            # Comprobar que existe
            if not os.path.exists(abs_dir):
                return None
            
            # Comprobar que es un directorio
            if not os.path.isdir(abs_dir):
                return None
            
            # Comprobar que está en lista de directorios seguros
            for safe_dir in self.safe_directories:
                safe_abs = os.path.abspath(os.path.expanduser(safe_dir))
                if abs_dir.startswith(safe_abs):
                    return abs_dir
            
            # Comprobar directorios del sistema (no permitidos)
            system_dirs = ["/bin", "/sbin", "/usr/bin", "/usr/sbin", 
                          "/etc", "/root", "/boot", "/sys", "/proc"]
            for sys_dir in system_dirs:
                if abs_dir.startswith(sys_dir):
                    return None
            
            return None  # Por defecto, no permitir directorios no listados
            
        except:
            return None
    
    def _run_command(self, command: str, working_dir: str, timeout: int) -> Dict[str, Any]:
        """Ejecutar el comando y capturar salida"""
        try:
            # Configurar proceso
            process = subprocess.Popen(
                command,
                shell=True,
                cwd=working_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                stdin=subprocess.PIPE,
                env=self.safe_env,
                text=True,
                encoding='utf-8',
                errors='replace'
            )
            
            # Capturar salida en tiempo real
            output_lines = []
            
            # Leer stdout y stderr
            import select
            import fcntl
            import os
            
            # Hacer los pipes no bloqueantes
            fcntl.fcntl(process.stdout, fcntl.F_SETFL, os.O_NONBLOCK)
            fcntl.fcntl(process.stderr, fcntl.F_SETFL, os.O_NONBLOCK)
            
            while True:
                # Comprobar si el proceso terminó
                return_code = process.poll()
                if return_code is not None:
                    # Leer cualquier salida restante
                    try:
                        stdout = process.stdout.read()
                        if stdout:
                            output_lines.append(stdout)
                            self.command_output.emit(stdout)
                    except:
                        pass
                    
                    try:
                        stderr = process.stderr.read()
                        if stderr:
                            output_lines.append(stderr)
                            self.command_output.emit(stderr)
                    except:
                        pass
                    
                    break
                
                # Leer salida disponible
                try:
                    stdout = process.stdout.read()
                    if stdout:
                        output_lines.append(stdout)
                        self.command_output.emit(stdout)
                except:
                    pass
                
                try:
                    stderr = process.stderr.read()
                    if stderr:
                        output_lines.append(stderr)
                        self.command_output.emit(stderr)
                except:
                    pass
                
                # Pequeña pausa para no sobrecargar CPU
                import time
                time.sleep(0.1)
            
            # Esperar a que el proceso termine completamente
            process.wait(timeout=timeout)
            
            # Combinar salida
            full_output = "".join(output_lines)
            
            return {
                "command": command,
                "output": full_output.strip(),
                "exit_code": process.returncode,
                "working_dir": working_dir,
                "success": process.returncode == 0,
                "timestamp": self._get_timestamp()
            }
            
        except subprocess.TimeoutExpired:
            # Terminar proceso si expira
            process.terminate()
            try:
                process.wait(timeout=5)
            except:
                process.kill()
            
            raise
    
    def _add_to_history(self, command_result: Dict[str, Any]):
        """Añadir comando al historial"""
        self.command_history.append(command_result)
        
        # Mantener límite de historial
        if len(self.command_history) > self.max_history:
            self.command_history = self.command_history[-self.max_history:]
    
    def get_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Obtener historial de comandos"""
        return self.command_history[-limit:] if self.command_history else []
    
    def clear_history(self):
        """Limpiar historial de comandos"""
        self.command_history = []
    
    def get_system_info(self) -> Dict[str, Any]:
        """Obtener información del sistema"""
        system_info = {
            "platform": platform.system(),
            "platform_release": platform.release(),
            "platform_version": platform.version(),
            "architecture": platform.machine(),
            "processor": platform.processor(),
            "python_version": platform.python_version(),
            "current_directory": os.getcwd(),
            "home_directory": str(Path.home()),
            "safe_directories": self.safe_directories
        }
        
        # Información específica por plataforma
        if platform.system() == "Linux":
            try:
                # Información de distribución Linux
                import distro
                system_info.update({
                    "distribution": distro.name(),
                    "distribution_version": distro.version(),
                    "distribution_id": distro.id()
                })
            except:
                pass
        
        return system_info
    
    def _get_timestamp(self) -> str:
        """Obtener timestamp formateado"""
        from datetime import datetime
        return datetime.now().isoformat()

class CommandThread(QThread):
    """Hilo para ejecución asíncrona de comandos"""
    
    command_output = Signal(str)
    command_completed = Signal(dict)
    command_error = Signal(str)
    
    def __init__(self, executor: CommandExecutor, command: str, 
                 working_dir: Optional[str], timeout: int):
        super().__init__()
        self.executor = executor
        self.command = command
        self.working_dir = working_dir
        self.timeout = timeout
    
    def run(self):
        """Ejecutar comando en el hilo"""
        try:
            result = self.executor.execute(
                self.command, 
                self.working_dir, 
                self.timeout
            )
            
            if result["success"]:
                self.command_completed.emit(result)
            else:
                self.command_error.emit(result.get("error", "Error desconocido"))
                
        except Exception as e:
            self.command_error.emit(f"Error en ejecución: {str(e)}")