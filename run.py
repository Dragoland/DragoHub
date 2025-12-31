#!/usr/bin/env python3
"""
Punto de entrada para DragoHub
"""

import sys
import asyncio
import os
from pathlib import Path

# Añadir directorio actual al path
sys.path.insert(0, str(Path(__file__).parent))

# Configurar asyncio para Windows si es necesario
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

def main():
    """Función principal"""
    try:
        from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import QTimer
        from PySide6.QtGui import QFont
        
        from ui.main_window import DragoHubMainWindow
        from config import ConfigManager
        from database.db_manager import DatabaseManager
        from core.ollama_client import OllamaClient
        
        # Crear aplicación Qt
        app = QApplication(sys.argv)
        app.setApplicationName("DragoHub")
        app.setOrganizationName("DragoHub")
        app.setApplicationDisplayName("DragoHub - Asistente de IA Local")
        
        # Configurar fuente por defecto
        font = QFont("Segoe UI", 10)
        app.setFont(font)
        
        # Inicializar componentes
        config = ConfigManager()
        db = DatabaseManager()
        ollama = OllamaClient(config.get("ollama_url", "http://localhost:11434"))
        
        # Crear ventana principal
        window = DragoHubMainWindow(config, db, ollama)
        window.show()
        
        # Integrar asyncio con Qt
        from qasync import QEventLoop
        loop = QEventLoop(app)
        asyncio.set_event_loop(loop)
        
        # Función de inicialización asíncrona
        async def initialize():
            await ollama.initialize()
            await window.initialize_async()
            
        # Ejecutar inicialización
        loop.create_task(initialize())
        
        # Ejecutar aplicación
        with loop:
            loop.run_forever()
            
    except Exception as e:
        print(f"Error crítico: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()