import logging
import logging.handlers
import os
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from PySide6.QtCore import QObject, Signal

class Logger(QObject):
    """Sistema de logging personalizado para Drago-Hub"""
    
    # Señales para mostrar logs en la UI
    log_message = Signal(dict)  # {level, message, timestamp, module}
    
    def __init__(self, log_dir: str = None):
        super().__init__()
        
        # Directorio de logs
        if log_dir is None:
            log_dir = str(Path.home() / ".dragohub" / "logs")
        
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Configurar logging
        self.setup_logging()
        
        # Historial en memoria (para mostrar en UI)
        self.log_history = []
        self.max_history = 1000
    
    def setup_logging(self):
        """Configurar sistema de logging"""
        # Crear logger principal
        self.logger = logging.getLogger("Drago-Hub")
        self.logger.setLevel(logging.DEBUG)
        
        # Evitar propagación al root logger
        self.logger.propagate = False
        
        # Formato de los logs
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(module)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Handler para archivo
        log_file = self.log_dir / f"dragohub_{datetime.now().strftime('%Y%m%d')}.log"
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=10*1024*1024,  # 10 MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        
        # Handler para consola (solo en desarrollo)
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        
        # Añadir handlers
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
    
    def log(self, level: str, message: str, module: str = "system", 
            extra_data: Optional[Dict] = None):
        """Log personalizado con emisión de señal"""
        # Crear entrada de log
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "level": level.upper(),
            "module": module,
            "message": message,
            "data": extra_data or {}
        }
        
        # Añadir al historial
        self.log_history.append(log_entry)
        if len(self.log_history) > self.max_history:
            self.log_history = self.log_history[-self.max_history:]
        
        # Emitir señal para UI
        self.log_message.emit(log_entry)
        
        # Usar logging estándar
        log_method = getattr(self.logger, level.lower(), self.logger.info)
        
        # Añadir datos extra si existen
        if extra_data:
            message = f"{message} | Data: {json.dumps(extra_data)}"
        
        log_method(f"[{module}] {message}")
    
    def info(self, message: str, module: str = "system", data: Optional[Dict] = None):
        """Log de nivel INFO"""
        self.log("info", message, module, data)
    
    def debug(self, message: str, module: str = "system", data: Optional[Dict] = None):
        """Log de nivel DEBUG"""
        self.log("debug", message, module, data)
    
    def warning(self, message: str, module: str = "system", data: Optional[Dict] = None):
        """Log de nivel WARNING"""
        self.log("warning", message, module, data)
    
    def error(self, message: str, module: str = "system", data: Optional[Dict] = None):
        """Log de nivel ERROR"""
        self.log("error", message, module, data)
    
    def critical(self, message: str, module: str = "system", data: Optional[Dict] = None):
        """Log de nivel CRITICAL"""
        self.log("critical", message, module, data)
    
    def get_log_history(self, level: Optional[str] = None, 
                       module: Optional[str] = None, 
                       limit: int = 100) -> list:
        """Obtener historial de logs filtrado"""
        filtered_logs = self.log_history
        
        if level:
            filtered_logs = [log for log in filtered_logs if log["level"] == level.upper()]
        
        if module:
            filtered_logs = [log for log in filtered_logs if log["module"] == module]
        
        return filtered_logs[-limit:] if filtered_logs else []
    
    def clear_log_history(self):
        """Limpiar historial en memoria"""
        self.log_history = []
    
    def export_logs(self, export_path: str, format: str = "json"):
        """Exportar logs a archivo"""
        try:
            logs_to_export = self.log_history.copy()
            
            if format.lower() == "json":
                with open(export_path, 'w', encoding='utf-8') as f:
                    json.dump(logs_to_export, f, indent=2, ensure_ascii=False)
            elif format.lower() == "txt":
                with open(export_path, 'w', encoding='utf-8') as f:
                    for log in logs_to_export:
                        f.write(f"[{log['timestamp']}] {log['level']} - {log['module']}: {log['message']}\n")
                        if log['data']:
                            f.write(f"  Data: {json.dumps(log['data'], ensure_ascii=False)}\n")
                        f.write("\n")
            else:
                return False
            
            return True
        except Exception as e:
            self.error(f"Error exportando logs: {e}", "logger")
            return False
    
    def get_log_stats(self) -> Dict[str, Any]:
        """Obtener estadísticas de logs"""
        if not self.log_history:
            return {"total": 0}
        
        total = len(self.log_history)
        by_level = {}
        by_module = {}
        
        for log in self.log_history:
            # Contar por nivel
            level = log["level"]
            by_level[level] = by_level.get(level, 0) + 1
            
            # Contar por módulo
            module = log["module"]
            by_module[module] = by_module.get(module, 0) + 1
        
        # Log más reciente
        latest = self.log_history[-1] if self.log_history else None
        
        return {
            "total": total,
            "by_level": by_level,
            "by_module": by_module,
            "latest": latest,
            "time_range": {
                "first": self.log_history[0]["timestamp"] if self.log_history else None,
                "last": latest["timestamp"] if latest else None
            }
        }