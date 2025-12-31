# ui/command_palette.py
"""
CommandPalette - Paleta de comandos para ejecutar acciones rápidas.
"""

from typing import Dict, List, Callable
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QLineEdit, QListWidget, QListWidgetItem
)
from PySide6.QtCore import Qt, Signal, pyqtSlot
from PySide6.QtGui import QKeyEvent, QFont

class CommandPalette(QDialog):
    """Paleta de comandos al estilo VS Code."""
    
    command_selected = Signal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.commands: Dict[str, Callable] = {}
        self.filtered_commands: List[str] = []
        
        self.init_ui()
        self.register_default_commands()
    
    def init_ui(self):
        """Inicializa la interfaz de usuario."""
        self.setWindowTitle("Paleta de Comandos")
        self.setFixedSize(600, 400)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Popup)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # Campo de búsqueda
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Escribe un comando...")
        self.search_input.textChanged.connect(self.filter_commands)
        layout.addWidget(self.search_input)
        
        # Lista de comandos
        self.commands_list = QListWidget()
        self.commands_list.itemDoubleClicked.connect(self.execute_selected_command)
        layout.addWidget(self.commands_list)
        
        # Estilos
        self.setStyleSheet("""
            QDialog {
                background-color: #2d3748;
                border: 2px solid #4a5568;
                border-radius: 8px;
            }
            QLineEdit {
                background-color: #4a5568;
                color: white;
                border: 1px solid #718096;
                border-radius: 4px;
                padding: 8px;
                font-size: 14px;
            }
            QListWidget {
                background-color: #4a5568;
                color: white;
                border: 1px solid #718096;
                border-radius: 4px;
                font-size: 12px;
            }
            QListWidget::item {
                padding: 8px;
            }
            QListWidget::item:selected {
                background-color: #4299e1;
            }
        """)
    
    def register_default_commands(self):
        """Registra comandos por defecto."""
        default_commands = {
            "Nueva conversación": "new_conversation",
            "Abrir configuración": "open_settings",
            "Exportar chat": "export_chat",
            "Capturar pantalla": "capture_screen",
            "Activar voz": "enable_voice",
            "Desactivar voz": "disable_voice",
            "Buscar en web": "web_search",
            "Abrir terminal": "open_terminal",
            "Gestionar plugins": "manage_plugins",
            "Cambiar tema": "change_theme",
            "Pantalla completa": "toggle_fullscreen",
            "Zoom in": "zoom_in",
            "Zoom out": "zoom_out",
        }
        
        for name, command in default_commands.items():
            self.register_command(name, command)
    
    def register_command(self, name: str, command: str):
        """Registra un nuevo comando."""
        self.commands[name] = command
        self.filtered_commands.append(name)
        self.update_commands_list()
    
    def filter_commands(self, text: str):
        """Filtra comandos basándose en el texto de búsqueda."""
        if not text:
            self.filtered_commands = list(self.commands.keys())
        else:
            text_lower = text.lower()
            self.filtered_commands = [
                name for name in self.commands.keys()
                if text_lower in name.lower()
            ]
        
        self.update_commands_list()
    
    def update_commands_list(self):
        """Actualiza la lista de comandos mostrados."""
        self.commands_list.clear()
        
        for command_name in self.filtered_commands:
            item = QListWidgetItem(command_name)
            item.setData(Qt.UserRole, self.commands[command_name])
            self.commands_list.addItem(item)
        
        if self.commands_list.count() > 0:
            self.commands_list.setCurrentRow(0)
    
    def execute_selected_command(self):
        """Ejecuta el comando seleccionado."""
        current_item = self.commands_list.currentItem()
        if current_item:
            command = current_item.data(Qt.UserRole)
            self.command_selected.emit(command)
            self.accept()
    
    def keyPressEvent(self, event: QKeyEvent):
        """Maneja eventos de teclado."""
        if event.key() == Qt.Key_Escape:
            self.reject()
        elif event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            self.execute_selected_command()
        elif event.key() == Qt.Key_Up:
            current_row = self.commands_list.currentRow()
            if current_row > 0:
                self.commands_list.setCurrentRow(current_row - 1)
        elif event.key() == Qt.Key_Down:
            current_row = self.commands_list.currentRow()
            if current_row < self.commands_list.count() - 1:
                self.commands_list.setCurrentRow(current_row + 1)
        else:
            super().keyPressEvent(event)
    
    def showEvent(self, event):
        """Muestra la paleta y pone foco en la búsqueda."""
        super().showEvent(event)
        self.search_input.setFocus()
        self.filter_commands("")