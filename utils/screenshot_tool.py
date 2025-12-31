# utils/screenshot_tool.py
"""
ScreenshotTool - Captura la pantalla o ventanas específicas.
"""

import os
from datetime import datetime
from pathlib import Path
from typing import Optional, Union
from PySide6.QtCore import QObject, Signal, QTimer, QRect
from PySide6.QtGui import QScreen, QPixmap, QGuiApplication, QPainter, QPen, QColor
from PySide6.QtWidgets import QApplication, QWidget

class ScreenshotTool(QObject):
    """Herramienta para capturar pantallas."""
    
    screenshot_taken = Signal(str)  # path de la imagen
    
    def __init__(self, save_dir: Optional[str] = None):
        super().__init__()
        self.save_dir = save_dir or str(Path.home() / "Pictures" / "DragoHub")
        os.makedirs(self.save_dir, exist_ok=True)
        
        # Modos de captura
        self.FULL_SCREEN = "full"
        self.ACTIVE_WINDOW = "window"
        self.SELECTION = "selection"
    
    def capture_full_screen(self) -> Optional[str]:
        """Captura toda la pantalla."""
        screen = QGuiApplication.primaryScreen()
        if screen:
            pixmap = screen.grabWindow(0)
            return self.save_pixmap(pixmap, "fullscreen")
        return None
    
    def capture_active_window(self) -> Optional[str]:
        """Captura la ventana activa."""
        active_window = QApplication.activeWindow()
        if active_window:
            pixmap = active_window.grab()
            return self.save_pixmap(pixmap, "window")
        return None
    
    def capture_selection(self, rect: QRect) -> Optional[str]:
        """Captura una región específica de la pantalla."""
        screen = QGuiApplication.primaryScreen()
        if screen:
            pixmap = screen.grabWindow(0, rect.x(), rect.y(), rect.width(), rect.height())
            return self.save_pixmap(pixmap, "selection")
        return None
    
    def capture_with_delay(self, delay: int = 3, mode: str = "full") -> str:
        """
        Captura con retardo.
        
        Args:
            delay: Segundos de retardo
            mode: Modo de captura ('full', 'window', 'selection')
        
        Returns:
            Ruta del archivo guardado
        """
        # Mostrar cuenta regresiva
        for i in range(delay, 0, -1):
            print(f"Capturando en {i}...")
            time.sleep(1)
        
        if mode == self.FULL_SCREEN:
            return self.capture_full_screen()
        elif mode == self.ACTIVE_WINDOW:
            return self.capture_active_window()
        else:
            raise ValueError(f"Modo no válido: {mode}")
    
    def save_pixmap(self, pixmap: QPixmap, prefix: str = "screenshot") -> str:
        """Guarda un pixmap en disco."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{prefix}_{timestamp}.png"
        filepath = os.path.join(self.save_dir, filename)
        
        if pixmap.save(filepath, "PNG"):
            self.screenshot_taken.emit(filepath)
            return filepath
        else:
            raise Exception("No se pudo guardar la captura")
    
    def annotate_screenshot(self, image_path: str, annotations: list) -> str:
        """
        Añade anotaciones a una captura.
        
        Args:
            image_path: Ruta de la imagen original
            annotations: Lista de anotaciones (texto, rectángulos, etc.)
        
        Returns:
            Ruta de la imagen anotada
        """
        pixmap = QPixmap(image_path)
        if pixmap.isNull():
            raise ValueError("No se pudo cargar la imagen")
        
        painter = QPainter(pixmap)
        painter.setPen(QPen(QColor(255, 0, 0), 3))
        
        for annotation in annotations:
            if annotation['type'] == 'rectangle':
                rect = annotation['rect']
                painter.drawRect(rect)
            elif annotation['type'] == 'text':
                pos = annotation['position']
                text = annotation['text']
                painter.drawText(pos, text)
        
        painter.end()
        
        # Guardar imagen anotada
        annotated_path = image_path.replace('.png', '_annotated.png')
        if pixmap.save(annotated_path, "PNG"):
            return annotated_path
        else:
            raise Exception("No se pudo guardar la imagen anotada")