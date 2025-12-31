#!/usr/bin/env python3
"""
Drago-Hub - Sidebar Completa
"""

from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QListWidget, QListWidgetItem, QTreeWidget, QTreeWidgetItem,
    QLabel, QFrame, QScrollArea, QSplitter, QToolButton,
    QMenu, QInputDialog, QMessageBox, QProgressBar,
    QSizePolicy, QGraphicsDropShadowEffect, 
)
from PySide6.QtCore import Qt, Signal, Slot, QSize, QTimer, QPoint
from PySide6.QtGui import QIcon, QFont, QColor, QPalette, QAction

from database.db_manager import DatabaseManager
from config import ConfigManager
from core.ollama_client import OllamaClient

class SidebarWidget(QWidget):
    """Widget de sidebar para navegación"""
    
    # Señales
    conversation_selected = Signal(str)
    new_conversation = Signal()
    delete_conversation = Signal(str)
    export_conversation = Signal(str)
    model_changed = Signal(str)
    
    def __init__(self, config: ConfigManager, db: DatabaseManager, 
                 ollama: OllamaClient, parent=None):
        super().__init__(parent)
        
        self.config = config
        self.db = db
        self.ollama = ollama
        
        self.current_conversation = None
        self.conversations = []
        self.models = []
        
        self.init_ui()
        self.load_data()
        
        # Timer para actualizar modelos
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_models)
        self.update_timer.start(30000)  # Cada 30 segundos
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(10)
        
        # Logo y título
        self.create_header(layout)
        
        # Botón nueva conversación
        self.create_new_chat_button(layout)
        
        # Lista de conversaciones
        self.create_conversations_list(layout)
        
        # Panel de modelos
        self.create_models_panel(layout)
        
        # Panel de estadísticas
        self.create_stats_panel(layout)
        
        layout.addStretch()
    
    def create_header(self, layout: QVBoxLayout):
        """Crear cabecera con logo"""
        header_frame = QFrame()
        header_frame.setObjectName("sidebarHeader")
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(10, 10, 10, 10)
        
        # Logo
        logo_label = QLabel("🐉")
        logo_label.setStyleSheet("font-size: 24px;")
        header_layout.addWidget(logo_label)
        
        # Título
        title_label = QLabel("Drago-Hub")
        title_label.setStyleSheet("""
            QLabel {
                font-size: 18px;
                font-weight: bold;
                color: #4CAF50;
            }
        """)
        header_layout.addWidget(title_label)
        
        header_layout.addStretch()
        
        # Botón menú
        menu_btn = QToolButton()
        menu_btn.setIcon(QIcon("assets/icons/menu.png"))
        menu_btn.setPopupMode(QToolButton.InstantPopup)
        
        menu = QMenu()
        refresh_action = QAction("Actualizar", self)
        refresh_action.triggered.connect(self.refresh_all)
        menu.addAction(refresh_action)
        
        settings_action = QAction("Configuración", self)
        settings_action.triggered.connect(self.open_settings)
        menu.addAction(settings_action)
        
        menu_btn.setMenu(menu)
        header_layout.addWidget(menu_btn)
        
        layout.addWidget(header_frame)
    
    def create_new_chat_button(self, layout: QVBoxLayout):
        """Crear botón de nueva conversación"""
        new_chat_btn = QPushButton("Nuevo Chat")
        new_chat_btn.setIcon(QIcon("assets/icons/plus.png"))
        new_chat_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #4CAF50, stop:1 #45a049);
                color: white;
                border: none;
                border-radius: 8px;
                padding: 12px;
                font-weight: bold;
                font-size: 14px;
                text-align: left;
                padding-left: 20px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #45a049, stop:1 #3d8b40);
            }
            QPushButton:pressed {
                background: #388E3C;
            }
        """)
        new_chat_btn.clicked.connect(self.new_conversation.emit)
        layout.addWidget(new_chat_btn)
    
    def create_conversations_list(self, layout: QVBoxLayout):
        """Crear lista de conversaciones"""
        # Título
        conv_label = QLabel("Conversaciones")
        conv_label.setStyleSheet("""
            QLabel {
                color: #aaa;
                font-size: 12px;
                font-weight: bold;
                margin-top: 10px;
                margin-bottom: 5px;
            }
        """)
        layout.addWidget(conv_label)
        
        # Lista
        self.conversations_list = QListWidget()
        self.conversations_list.setObjectName("conversationsList")
        self.conversations_list.setStyleSheet("""
            QListWidget {
                background: transparent;
                border: none;
                outline: none;
            }
            QListWidget::item {
                padding: 8px;
                border-radius: 5px;
                margin: 2px;
            }
            QListWidget::item:selected {
                background: rgba(0, 122, 204, 0.3);
                border-left: 3px solid #007ACC;
            }
            QListWidget::item:hover {
                background: rgba(255, 255, 255, 0.1);
            }
        """)
        self.conversations_list.itemClicked.connect(self.on_conversation_clicked)
        self.conversations_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.conversations_list.customContextMenuRequested.connect(
            self.show_conversation_menu
        )
        layout.addWidget(self.conversations_list)
    
    def create_models_panel(self, layout: QVBoxLayout):
        """Crear panel de modelos"""
        # Título
        models_label = QLabel("Modelos")
        models_label.setStyleSheet("""
            QLabel {
                color: #aaa;
                font-size: 12px;
                font-weight: bold;
                margin-top: 10px;
                margin-bottom: 5px;
            }
        """)
        layout.addWidget(models_label)
        
        # Lista de modelos
        self.models_list = QListWidget()
        self.models_list.setObjectName("modelsList")
        self.models_list.setStyleSheet("""
            QListWidget {
                background: transparent;
                border: none;
                outline: none;
            }
            QListWidget::item {
                padding: 6px;
                border-radius: 5px;
                margin: 2px;
            }
            QListWidget::item:selected {
                background: rgba(76, 175, 80, 0.3);
                border-left: 3px solid #4CAF50;
            }
        """)
        self.models_list.itemClicked.connect(self.on_model_clicked)
        layout.addWidget(self.models_list)
        
        # Botón administrar modelos
        manage_btn = QPushButton("Administrar Modelos")
        manage_btn.setIcon(QIcon("assets/icons/settings.png"))
        manage_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                color: #888;
                border: 1px solid #444;
                border-radius: 5px;
                padding: 8px;
                text-align: left;
                padding-left: 10px;
                margin-top: 5px;
            }
            QPushButton:hover {
                background: rgba(255, 255, 255, 0.1);
                color: #fff;
            }
        """)
        manage_btn.clicked.connect(self.manage_models)
        layout.addWidget(manage_btn)
    
    def create_stats_panel(self, layout: QVBoxLayout):
        """Crear panel de estadísticas"""
        stats_frame = QFrame()
        stats_frame.setObjectName("statsFrame")
        stats_frame.setStyleSheet("""
            QFrame#statsFrame {
                background: rgba(0, 0, 0, 0.2);
                border-radius: 8px;
                border: 1px solid #333;
            }
        """)
        stats_layout = QVBoxLayout(stats_frame)
        stats_layout.setContentsMargins(10, 10, 10, 10)
        
        # Título
        stats_title = QLabel("Estadísticas")
        stats_title.setStyleSheet("""
            QLabel {
                color: #4CAF50;
                font-weight: bold;
                font-size: 13px;
            }
        """)
        stats_layout.addWidget(stats_title)
        
        # Estadísticas
        self.total_chats = QLabel("Chats totales: 0")
        self.total_chats.setStyleSheet("color: #aaa; font-size: 12px;")
        stats_layout.addWidget(self.total_chats)
        
        self.total_tokens = QLabel("Tokens usados: 0")
        self.total_tokens.setStyleSheet("color: #aaa; font-size: 12px;")
        stats_layout.addWidget(self.total_tokens)
        
        self.db_size = QLabel("Base de datos: 0 MB")
        self.db_size.setStyleSheet("color: #aaa; font-size: 12px;")
        stats_layout.addWidget(self.db_size)
        
        layout.addWidget(stats_frame)
    
    def load_data(self):
        """Cargar datos iniciales"""
        self.load_conversations()
        self.load_models()
        self.update_stats()
    
    def load_conversations(self):
        """Cargar conversaciones"""
        self.conversations_list.clear()
        self.conversations = self.db.get_conversations()
        
        for conv in self.conversations:
            item = QListWidgetItem(conv['title'])
            item.setData(Qt.UserRole, conv['id'])
            self.conversations_list.addItem(item)
            
            # Icono según el estado
            if conv.get('unread'):
                item.setIcon(QIcon("assets/icons/unread.png"))
            elif conv.get('pinned'):
                item.setIcon(QIcon("assets/icons/pin.png"))
    
    def load_models(self):
        """Cargar modelos disponibles"""
        self.models_list.clear()
        
        # Modelos predefinidos
        default_models = [
            {"name": "llama3.2:3b", "description": "Llama 3.2 3B - Rápido y eficiente"},
            {"name": "mistral:7b", "description": "Mistral 7B - Buen equilibrio"},
            {"name": "llava:7b", "description": "LLaVA 7B - Con visión"},
            {"name": "phi3:mini", "description": "Phi-3 Mini - Ligero y potente"},
        ]
        
        for model in default_models:
            item = QListWidgetItem(model['name'])
            item.setData(Qt.UserRole, model)
            item.setToolTip(model['description'])
            self.models_list.addItem(item)
        
        # Marcar modelo actual
        current_model = self.config.get("default_model", "llama3.2:3b")
        items = self.models_list.findItems(current_model, Qt.MatchExactly)
        if items:
            self.models_list.setCurrentItem(items[0])
    
    def update_models(self):
        """Actualizar lista de modelos"""
        # TODO: Obtener modelos reales de Ollama
        pass
    
    def update_stats(self):
        """Actualizar estadísticas"""
        total_chats = len(self.conversations)
        self.total_chats.setText(f"Chats totales: {total_chats}")
        
        # Calcular tokens usados
        total_tokens = sum(conv.get('tokens', 0) for conv in self.conversations)
        self.total_tokens.setText(f"Tokens usados: {total_tokens:,}")
        
        # Tamaño de la base de datos
        db_file = Path("database/drago.db")
        if db_file.exists():
            size_mb = db_file.stat().st_size / (1024 * 1024)
            self.db_size.setText(f"Base de datos: {size_mb:.2f} MB")
    
    def add_conversation(self, conversation_id: str, title: str):
        """Añadir conversación a la lista"""
        item = QListWidgetItem(title)
        item.setData(Qt.UserRole, conversation_id)
        self.conversations_list.insertItem(0, item)
        self.conversations_list.setCurrentItem(item)
        
        self.update_stats()
    
    def update_conversation_title(self, conversation_id: str, new_title: str):
        """Actualizar título de conversación"""
        for i in range(self.conversations_list.count()):
            item = self.conversations_list.item(i)
            if item.data(Qt.UserRole) == conversation_id:
                item.setText(new_title)
                break
    
    def remove_conversation(self, conversation_id: str):
        """Eliminar conversación de la lista"""
        for i in range(self.conversations_list.count()):
            item = self.conversations_list.item(i)
            if item.data(Qt.UserRole) == conversation_id:
                self.conversations_list.takeItem(i)
                break
        
        self.update_stats()
    
    # ====================
    # SLOTS
    # ====================
    
    @Slot(QListWidgetItem)
    def on_conversation_clicked(self, item):
        """Manejar clic en conversación"""
        conversation_id = item.data(Qt.UserRole)
        self.current_conversation = conversation_id
        self.conversation_selected.emit(conversation_id)
    
    @Slot(QListWidgetItem)
    def on_model_clicked(self, item):
        """Manejar clic en modelo"""
        model_data = item.data(Qt.UserRole)
        model_name = model_data['name']
        
        # Confirmar cambio de modelo
        reply = QMessageBox.question(
            self,
            "Cambiar modelo",
            f"¿Cambiar al modelo '{model_name}'?\n\n{model_data['description']}",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.config.set("default_model", model_name)
            self.model_changed.emit(model_name)
    
    @Slot()
    def refresh_all(self):
        """Refrescar todos los datos"""
        self.load_conversations()
        self.update_models()
        self.update_stats()
        
        # Mostrar notificación
        QMessageBox.information(self, "Actualizado", "Datos actualizados correctamente")
    
    @Slot()
    def open_settings(self):
        """Abrir configuración"""
        # Emitir señal para que MainWindow maneje esto
        pass
    
    @Slot()
    def manage_models(self):
        """Administrar modelos"""
        # TODO: Implementar diálogo de gestión de modelos
        QMessageBox.information(self, "Gestión de Modelos", 
                              "Aquí podrás descargar, actualizar y eliminar modelos")
    
    @Slot(QPoint)
    def show_conversation_menu(self, position):
        """Mostrar menú contextual para conversaciones"""
        item = self.conversations_list.itemAt(position)
        if not item:
            return
        
        conversation_id = item.data(Qt.UserRole)
        
        menu = QMenu()
        
        # Renombrar
        rename_action = QAction("Renombrar", self)
        rename_action.triggered.connect(lambda: self.rename_conversation(item))
        menu.addAction(rename_action)
        
        # Eliminar
        delete_action = QAction("Eliminar", self)
        delete_action.triggered.connect(lambda: self.delete_conversation.emit(conversation_id))
        menu.addAction(delete_action)
        
        menu.addSeparator()
        
        # Exportar
        export_action = QAction("Exportar", self)
        export_action.triggered.connect(lambda: self.export_conversation.emit(conversation_id))
        menu.addAction(export_action)
        
        # Fijar
        pin_action = QAction("Fijar", self)
        pin_action.setCheckable(True)
        pin_action.triggered.connect(lambda: self.toggle_pin_conversation(item))
        menu.addAction(pin_action)
        
        menu.exec_(self.conversations_list.mapToGlobal(position))
    
    def rename_conversation(self, item):
        """Renombrar conversación"""
        old_title = item.text()
        new_title, ok = QInputDialog.getText(
            self,
            "Renombrar conversación",
            "Nuevo título:",
            text=old_title
        )
        
        if ok and new_title and new_title != old_title:
            conversation_id = item.data(Qt.UserRole)
            self.db.update_conversation_title(conversation_id, new_title)
            item.setText(new_title)
    
    def toggle_pin_conversation(self, item):
        """Fijar/desfijar conversación"""
        conversation_id = item.data(Qt.UserRole)
        is_pinned = not item.icon().isNull()  # Simplificado
        
        if is_pinned:
            item.setIcon(QIcon())
        else:
            item.setIcon(QIcon("assets/icons/pin.png"))
        
        # Mover al principio si se fija
        if not is_pinned:
            row = self.conversations_list.row(item)
            self.conversations_list.takeItem(row)
            self.conversations_list.insertItem(0, item)
            self.conversations_list.setCurrentItem(item)