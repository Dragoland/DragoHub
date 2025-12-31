# utils/drag_drop_handler.py
"""
DragDropHandler - Maneja eventos de arrastrar y soltar en la aplicación.
"""

import os
from pathlib import Path
from typing import List, Callable, Optional
from PySide6.QtCore import QMimeData, Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent

class DragDropHandler:
    """
    Maneja eventos de arrastrar y soltar para widgets.
    Soporta archivos y carpetas.
    """
    
    def __init__(self, allowed_extensions: Optional[List[str]] = None):
        """
        Inicializa el manejador de arrastrar y soltar.
        
        Args:
            allowed_extensions: Lista de extensiones permitidas (ej: ['.txt', '.pdf']).
                                Si es None, se permiten todos los archivos.
        """
        self.allowed_extensions = allowed_extensions
        self.drop_callback: Optional[Callable[[List[str]], None]] = None
    
    def set_drop_callback(self, callback: Callable[[List[str]], None]):
        """Establece la función a llamar cuando se sueltan archivos."""
        self.drop_callback = callback
    
    def drag_enter_event(self, event: QDragEnterEvent):
        """Maneja el evento de arrastrar sobre el widget."""
        if event.mimeData().hasUrls():
            # Verificar extensiones si se especificaron
            if self.allowed_extensions:
                urls = event.mimeData().urls()
                for url in urls:
                    file_path = url.toLocalFile()
                    if os.path.isfile(file_path):
                        ext = Path(file_path).suffix.lower()
                        if ext not in self.allowed_extensions:
                            event.ignore()
                            return
            event.acceptProposedAction()
        else:
            event.ignore()
    
    def drop_event(self, event: QDropEvent):
        """Maneja el evento de soltar en el widget."""
        if event.mimeData().hasUrls() and self.drop_callback:
            urls = event.mimeData().urls()
            file_paths = []
            for url in urls:
                file_path = url.toLocalFile()
                if os.path.exists(file_path):
                    file_paths.append(file_path)
            
            if file_paths:
                self.drop_callback(file_paths)
            
            event.acceptProposedAction()
        else:
            event.ignore()
    
    def filter_files_by_extension(self, file_paths: List[str]) -> List[str]:
        """Filtra una lista de archivos por las extensiones permitidas."""
        if not self.allowed_extensions:
            return file_paths
        
        filtered = []
        for file_path in file_paths:
            if os.path.isfile(file_path):
                ext = Path(file_path).suffix.lower()
                if ext in self.allowed_extensions:
                    filtered.append(file_path)
        return filtered