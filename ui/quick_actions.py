# ui/quick_actions.py
"""
QuickActionsWidget - Widget para acciones rápidas predefinidas.
"""

from typing import List, Dict, Callable
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QPushButton, QLabel, QScrollArea, QGroupBox
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon, QFont

class QuickActionButton(QPushButton):
    """Botón personalizado para acciones rápidas."""
    
    def __init__(self, text: str, icon: str, tooltip: str, parent=None):
        super().__init__(parent)
        self.setText(text)
        self.setIcon(QIcon(icon))
        self.setToolTip(tooltip)
        self.setMinimumHeight(60)
        
        # Estilo
        self.setStyleSheet("""
            QPushButton {
                background-color: #4a5568;
                color: white;
                border: 1px solid #718096;
                border-radius: 8px;
                padding: 10px;
                font-weight: bold;
                text-align: center;
            }
            QPushButton:hover {
                background-color: #2d3748;
                border-color: #4299e1;
            }
            QPushButton:pressed {
                background-color: #1a202c;
            }
        """)

class QuickActionsWidget(QWidget):
    """Widget con botones para acciones rápidas."""
    
    action_triggered = Signal(str)  # action_id
    
    def __init__(self, config, main_window):
        super().__init__()
        self.config = config
        self.main_window = main_window
        self.actions: Dict[str, Dict] = {}
        
        self.init_ui()
        self.load_actions()
    
    def init_ui(self):
        """Inicializa la interfaz de usuario."""
        layout = QVBoxLayout(self)
        
        # Título
        title = QLabel("⚡ Acciones Rápidas")
        title.setFont(QFont("Arial", 14, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        
        # Área de desplazamiento
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        # Contenedor de acciones
        self.actions_container = QWidget()
        self.actions_layout = QGridLayout(self.actions_container)
        self.actions_layout.setSpacing(10)
        
        scroll.setWidget(self.actions_container)
        layout.addWidget(scroll)
    
    def load_actions(self):
        """Carga las acciones rápidas."""
        # Acciones por defecto
        default_actions = [
            {
                "id": "new_chat",
                "name": "Nuevo Chat",
                "icon": "assets/icons/new-chat.png",
                "tooltip": "Crear nueva conversación",
                "shortcut": "Ctrl+N"
            },
            {
                "id": "voice_input",
                "name": "Voz",
                "icon": "assets/icons/microphone.png",
                "tooltip": "Activar entrada por voz",
                "shortcut": "Ctrl+Shift+V"
            },
            {
                "id": "screenshot",
                "name": "Capturar",
                "icon": "assets/icons/camera.png",
                "tooltip": "Capturar pantalla",
                "shortcut": "Ctrl+Shift+S"
            },
            {
                "id": "search_web",
                "name": "Buscar Web",
                "icon": "assets/icons/search.png",
                "tooltip": "Búsqueda en internet",
                "shortcut": "Ctrl+K"
            },
            {
                "id": "analyze_image",
                "name": "Analizar Imagen",
                "icon": "assets/icons/vision.png",
                "tooltip": "Analizar imagen con IA",
                "shortcut": "Ctrl+Shift+C"
            },
            {
                "id": "export_chat",
                "name": "Exportar",
                "icon": "assets/icons/export.png",
                "tooltip": "Exportar conversación",
                "shortcut": "Ctrl+Shift+E"
            },
            {
                "id": "run_code",
                "name": "Ejecutar Código",
                "icon": "assets/icons/run.png",
                "tooltip": "Ejecutar código en terminal",
                "shortcut": "F5"
            },
            {
                "id": "open_terminal",
                "name": "Terminal",
                "icon": "assets/icons/terminal.png",
                "tooltip": "Abrir terminal integrado",
                "shortcut": "Ctrl+`"
            },
            {
                "id": "command_palette",
                "name": "Comandos",
                "icon": "assets/icons/command.png",
                "tooltip": "Abrir paleta de comandos",
                "shortcut": "Ctrl+P"
            }
        ]
        
        for i, action_data in enumerate(default_actions):
            self.add_action(action_data, i)
    
    def add_action(self, action_data: Dict, position: int):
        """Añade una acción al widget."""
        action_id = action_data["id"]
        self.actions[action_id] = action_data
        
        # Crear botón
        btn = QuickActionButton(
            action_data["name"],
            action_data["icon"],
            f"{action_data['tooltip']} ({action_data['shortcut']})"
        )
        
        btn.clicked.connect(lambda checked, a_id=action_id: self.trigger_action(a_id))
        
        # Posición en la cuadrícula
        row = position // 2
        col = position % 2
        
        self.actions_layout.addWidget(btn, row, col)
    
    def trigger_action(self, action_id: str):
        """Ejecuta una acción."""
        if action_id in self.actions:
            self.action_triggered.emit(action_id)
    
    def get_action(self, action_id: str) -> Dict:
        """Obtiene información de una acción."""
        return self.actions.get(action_id, {})
    
    def update_action(self, action_id: str, updates: Dict):
        """Actualiza una acción existente."""
        if action_id in self.actions:
            self.actions[action_id].update(updates)