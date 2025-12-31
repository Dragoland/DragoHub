#!/usr/bin/env python3
"""
DragoHub - Asistente de IA Local Multimodal
"""

import sys
import asyncio
import os
from pathlib import Path

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QFontDatabase

from ui.main_window import MainWindow
from config import ConfigManager
from core.ollama_client import OllamaClient
from database.db_manager import DatabaseManager

class DragoHubApp:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.app.setApplicationName("DragoHub")
        self.app.setOrganizationName("DragoHub")
        
        # Configurar directorios
        self.setup_directories()
        
        # Cargar configuración
        self.config = ConfigManager()
        
        # Cargar fuentes personalizadas
        self.load_fonts()
        
        # Inicializar base de datos
        self.db = DatabaseManager()
        
        # Inicializar cliente Ollama
        self.ollama = OllamaClient()
        
        # Crear ventana principal
        self.window = MainWindow(self.config, self.db, self.ollama)
        
    def setup_directories(self):
        """Crear estructura de directorios necesaria"""
        directories = [
            "config/profiles",
            "database",
            "cache",
            "plugins",
            "assets/voices",
            "assets/icons",
            "exports"
        ]
        
        for directory in directories:
            Path(directory).mkdir(parents=True, exist_ok=True)
    
    def load_fonts(self):
        """Cargar fuentes personalizadas"""
        font_dir = Path("assets/fonts")
        if font_dir.exists():
            for font_file in font_dir.glob("*.ttf"):
                QFontDatabase.addApplicationFont(str(font_file))
    
    async def initialize_async(self):
        """Inicialización asíncrona"""
        await self.ollama.initialize()
        await self.window.initialize_async()
    
    def run(self):
        """Ejecutar aplicación"""
        # Configurar asyncio para Qt
        from qasync import QEventLoop
        loop = QEventLoop(self.app)
        asyncio.set_event_loop(loop)
        
        # Inicialización asíncrona
        loop.create_task(self.initialize_async())
        
        # Mostrar ventana
        self.window.show()
        
        # Ejecutar loop de eventos
        with loop:
            loop.run_forever()

def main():
    """Punto de entrada principal"""
    app = DragoHubApp()
    app.run()

if __name__ == "__main__":
    main()