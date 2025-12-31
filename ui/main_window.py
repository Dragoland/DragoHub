#!/usr/bin/env python3
"""
Drago-Hub - Ventana Principal Completa con todas las características
"""

import asyncio
import sys
import os
import json
from pathlib import Path
from typing import Optional, Dict, List, Any
from datetime import datetime
import markdown
import webbrowser
import psutil

from PySide6.QtWidgets import *
from PySide6.QtCore import *
from PySide6.QtGui import *
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings

# Importaciones locales
from ui.sidebar_widget import SidebarWidget
from ui.chat_widget import EnhancedChatWidget
from ui.file_manager import FileManagerWidget
from ui.plugin_manager import PluginManagerWidget
from ui.profile_manager import ProfileManagerWidget
from ui.settings_dialog import EnhancedSettingsDialog
from ui.voice_widget import VoiceWidget
from ui.vision_widget import VisionWidget
from ui.terminal_widget import TerminalWidget
from ui.model_manager import ModelManagerWidget
from ui.search_widget import SearchWidget
from ui.memory_widget import MemoryWidget
from ui.cot_widget import CoTWidget
from ui.branch_widget import BranchWidget
from ui.artifact_widget import ArtifactWidget
from ui.knowledge_base import KnowledgeBaseWidget
from ui.command_palette import CommandPalette
from ui.web_browser import WebBrowserWidget
from ui.code_editor import CodeEditorWidget
from ui.quick_actions import QuickActionsWidget

from themes.theme_manager import ThemeManager
from utils.shortcut_manager import EnhancedShortcutManager
from utils.markdown_renderer import MarkdownRenderer
from utils.latex_renderer import LaTeXRenderer
from utils.code_highlighter import CodeHighlighter
from utils.animation_manager import AnimationManager
from utils.drag_drop_handler import DragDropHandler
from utils.voice_command_processor import VoiceCommandProcessor
from utils.screenshot_tool import ScreenshotTool
from utils.session_manager import SessionManager

from config import ConfigManager
from database.db_manager import DatabaseManager
from core.ollama_client import OllamaClient
from core.voice_processor import VoiceProcessor
from core.vision_processor import VisionProcessor
from core.mcp_manager import MCPManager
from core.web_search import WebSearchEngine
from core.document_processor import DocumentProcessor
from core.knowledge_base_manager import KnowledgeBaseManager

class DragoHubMainWindow(QMainWindow):
    """Ventana principal completa de DragoHub con todas las características"""
    
    # Señales principales
    new_conversation_created = Signal(str)  # conversation_id
    conversation_deleted = Signal(str)
    profile_changed = Signal(str)
    model_changed = Signal(str)
    theme_changed = Signal(str)
    voice_state_changed = Signal(bool)
    plugin_state_changed = Signal(str, bool)
    cot_view_toggled = Signal(bool)
    branch_created = Signal(str, str)  # parent_id, branch_id
    artifact_generated = Signal(str, str)  # artifact_type, content
    
    def __init__(self, config: ConfigManager, db: DatabaseManager, 
                 ollama: OllamaClient, parent=None):
        super().__init__(parent)
        
        # Inicializar componentes principales
        self.config = config
        self.db = db
        self.ollama = ollama
        
        # Inicializar gestores
        self.voice_processor = VoiceProcessor(config)
        self.vision_processor = VisionProcessor(config, ollama)
        self.mcp_manager = MCPManager(config)
        self.web_search = WebSearchEngine(config)
        self.document_processor = DocumentProcessor(config)
        self.kb_manager = KnowledgeBaseManager(config, db)
        self.session_manager = SessionManager(config)
        
        # Estado de la aplicación
        self.current_conversation_id = None
        self.current_profile = config.get("profile", "default")
        self.current_model = config.get("default_model", "llama3.2:3b")
        self.current_branch_id = None
        self.is_voice_active = False
        self.is_streaming = False
        self.is_cot_visible = False
        self.is_fullscreen = False
        self.zoom_level = 1.0
        
        # Widgets principales
        self.sidebar = None
        self.chat_widget = None
        self.file_manager = None
        self.plugin_manager = None
        self.voice_widget = None
        self.terminal_widget = None
        self.cot_widget = None
        self.branch_widget = None
        self.artifact_widget = None
        self.knowledge_base_widget = None
        self.web_browser = None
        self.code_editor = None
        
        # Gestores
        self.theme_manager = ThemeManager(config)
        self.shortcut_manager = EnhancedShortcutManager()
        self.animation_manager = AnimationManager()
        self.markdown_renderer = MarkdownRenderer()
        self.latex_renderer = LaTeXRenderer()
        self.drag_drop_handler = DragDropHandler()
        self.voice_command_processor = VoiceCommandProcessor(config)
        self.screenshot_tool = ScreenshotTool()
        
        # Inicializar UI
        self.init_ui()
        self.init_menu()
        self.init_toolbars()
        self.init_status_bar()
        self.init_docks()
        self.init_shortcuts()
        self.init_animations()
        
        # Configurar ventana
        self.setWindowTitle("Drago-Hub - Asistente de IA Local")
        self.setWindowIcon(QIcon("assets/icons/logo.png"))
        self.resize(1400, 900)
        
        # Cargar estado guardado
        self.load_window_state()
        
        # Aplicar tema
        self.apply_theme()
        
        # Iniciar servicios
        self.init_services()
        
        # Mostrar animación de inicio
        self.show_startup_animation()
    
    def init_ui(self):
        """Inicializar interfaz de usuario principal"""
        
        # Widget central
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Layout principal
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Barra de herramientas superior
        self.create_top_toolbar()
        
        # Área principal dividida
        self.main_splitter = QSplitter(Qt.Horizontal)
        self.main_splitter.setChildrenCollapsible(False)
        
        # Sidebar izquierda
        self.sidebar = SidebarWidget(self.config, self.db, self.ollama)
        self.sidebar.setMinimumWidth(280)
        self.sidebar.setMaximumWidth(400)
        
        # Widget central de chat
        self.chat_widget = EnhancedChatWidget(self.config, self.db, self.ollama, self.mcp_manager)
        
        # Panel derecho con pestañas
        self.right_panel = self.create_right_panel()
        
        # Añadir widgets al splitter
        self.main_splitter.addWidget(self.sidebar)
        self.main_splitter.addWidget(self.chat_widget)
        self.main_splitter.addWidget(self.right_panel)
        
        # Configurar proporciones iniciales
        self.main_splitter.setSizes([300, 800, 300])
        
        main_layout.addWidget(self.main_splitter)
        
        # Conectar señales
        self.connect_signals()
        
        # Configurar drag & drop
        self.setAcceptDrops(True)
    
    def create_top_toolbar(self):
        """Crear barra de herramientas superior mejorada"""
        self.top_toolbar = QToolBar("Herramientas Principales")
        self.top_toolbar.setIconSize(QSize(24, 24))
        self.top_toolbar.setMovable(False)
        self.addToolBar(Qt.TopToolBarArea, self.top_toolbar)
        
        # Botón nuevo chat
        new_chat_action = self.create_toolbar_action(
            "assets/icons/new-chat.png",
            "Nuevo Chat (Ctrl+N)",
            self.new_conversation,
            "Ctrl+N"
        )
        self.top_toolbar.addAction(new_chat_action)
        
        self.top_toolbar.addSeparator()
        
        # Selector de modelo
        model_label = QLabel(" Modelo:")
        model_label.setStyleSheet("color: #a0aec0; font-weight: bold;")
        self.top_toolbar.addWidget(model_label)
        
        self.model_combo = QComboBox()
        self.model_combo.setMinimumWidth(180)
        self.model_combo.setMaximumWidth(250)
        self.model_combo.setEditable(True)
        self.model_combo.currentTextChanged.connect(self.on_model_changed)
        self.top_toolbar.addWidget(self.model_combo)
        
        # Botón de actualizar modelos
        refresh_models_btn = QToolButton()
        refresh_models_btn.setIcon(QIcon("assets/icons/refresh.png"))
        refresh_models_btn.setToolTip("Actualizar lista de modelos")
        refresh_models_btn.clicked.connect(self.refresh_models)
        self.top_toolbar.addWidget(refresh_models_btn)
        
        self.top_toolbar.addSeparator()
        
        # Botón de CoT (Cadena de Pensamiento)
        self.cot_button = QToolButton()
        self.cot_button.setIcon(QIcon("assets/icons/thinking.png"))
        self.cot_button.setCheckable(True)
        self.cot_button.setToolTip("Ver razonamiento (Ctrl+Shift+T)")
        self.cot_button.toggled.connect(self.toggle_cot_view)
        self.top_toolbar.addWidget(self.cot_button)
        
        # Botón de ramificación
        self.branch_button = QToolButton()
        self.branch_button.setIcon(QIcon("assets/icons/branch.png"))
        self.branch_button.setToolTip("Crear rama de conversación")
        self.branch_button.clicked.connect(self.create_branch)
        self.top_toolbar.addWidget(self.branch_button)
        
        self.top_toolbar.addSeparator()
        
        # Botones de funcionalidades
        self.voice_button = QToolButton()
        self.voice_button.setIcon(QIcon("assets/icons/microphone.png"))
        self.voice_button.setCheckable(True)
        self.voice_button.setToolTip("Voz (Ctrl+Shift+V)")
        self.voice_button.toggled.connect(self.toggle_voice)
        self.top_toolbar.addWidget(self.voice_button)
        
        self.vision_button = QToolButton()
        self.vision_button.setIcon(QIcon("assets/icons/vision.png"))
        self.vision_button.setCheckable(True)
        self.vision_button.setToolTip("Visión (Ctrl+Shift+C)")
        self.vision_button.toggled.connect(self.toggle_vision)
        self.top_toolbar.addWidget(self.vision_button)
        
        self.search_button = QToolButton()
        self.search_button.setIcon(QIcon("assets/icons/search.png"))
        self.search_button.setCheckable(True)
        self.search_button.setToolTip("Búsqueda Web (Ctrl+K)")
        self.search_button.toggled.connect(self.toggle_web_search)
        self.top_toolbar.addWidget(self.search_button)
        
        self.top_toolbar.addSeparator()
        
        # Botón de pantalla completa
        fullscreen_action = self.create_toolbar_action(
            "assets/icons/fullscreen.png",
            "Pantalla Completa (F11)",
            self.toggle_fullscreen,
            "F11"
        )
        self.top_toolbar.addAction(fullscreen_action)
        
        # Botón configuración
        settings_action = self.create_toolbar_action(
            "assets/icons/settings.png",
            "Configuración (Ctrl+,)",
            self.open_settings,
            "Ctrl+,"
        )
        self.top_toolbar.addAction(settings_action)
    
    def create_right_panel(self):
        """Crear panel derecho con pestañas mejorado"""
        right_panel = QTabWidget()
        right_panel.setTabPosition(QTabWidget.West)
        right_panel.setDocumentMode(True)
        right_panel.setMovable(True)
        
        # Pestaña de archivos
        self.file_manager = FileManagerWidget(self.config, self.db, self.document_processor)
        right_panel.addTab(self.file_manager, QIcon("assets/icons/files.png"), " Archivos ")
        
        # Pestaña de plugins
        self.plugin_manager = PluginManagerWidget(self.config, self.mcp_manager)
        right_panel.addTab(self.plugin_manager, QIcon("assets/icons/plugins.png"), " Plugins ")
        
        # Pestaña de terminal
        self.terminal_widget = TerminalWidget(self.config)
        right_panel.addTab(self.terminal_widget, QIcon("assets/icons/terminal.png"), " Terminal ")
        
        # Pestaña de memoria
        self.memory_widget = MemoryWidget(self.config, self.db)
        right_panel.addTab(self.memory_widget, QIcon("assets/icons/memory.png"), " Memoria ")
        
        # Pestaña de conocimiento
        self.knowledge_base_widget = KnowledgeBaseWidget(self.config, self.kb_manager)
        right_panel.addTab(self.knowledge_base_widget, QIcon("assets/icons/knowledge.png"), " Conocimiento ")
        
        # Pestaña de navegador web
        self.web_browser = WebBrowserWidget(self.config, self.web_search)
        right_panel.addTab(self.web_browser, QIcon("assets/icons/web.png"), " Navegador ")
        
        # Pestaña de editor de código
        self.code_editor = CodeEditorWidget(self.config)
        right_panel.addTab(self.code_editor, QIcon("assets/icons/code.png"), " Editor ")
        
        # Pestaña de acciones rápidas
        self.quick_actions = QuickActionsWidget(self.config, self)
        right_panel.addTab(self.quick_actions, QIcon("assets/icons/bolt.png"), " Acciones ")
        
        return right_panel
    
    def init_menu(self):
        """Inicializar menú principal mejorado"""
        menubar = self.menuBar()
        
        # Menú Archivo
        file_menu = menubar.addMenu("&Archivo")
        
        # Submenú Nuevo
        new_menu = file_menu.addMenu("&Nuevo")
        new_menu.setIcon(QIcon("assets/icons/new.png"))
        
        new_conversation = QAction("&Conversación", self)
        new_conversation.setShortcut("Ctrl+N")
        new_conversation.triggered.connect(self.new_conversation)
        new_menu.addAction(new_conversation)
        
        new_window = QAction("&Ventana", self)
        new_window.setShortcut("Ctrl+Shift+N")
        new_window.triggered.connect(self.new_window)
        new_menu.addAction(new_window)
        
        new_project = QAction("&Proyecto", self)
        new_project.setShortcut("Ctrl+Alt+N")
        new_project.triggered.connect(self.new_project)
        new_menu.addAction(new_project)
        
        file_menu.addSeparator()
        
        # Acciones de archivo
        actions = [
            ("&Abrir Conversación...", "Ctrl+O", self.open_conversation),
            ("&Guardar Conversación", "Ctrl+S", self.save_conversation),
            ("Guardar Conversación &Como...", "Ctrl+Shift+S", self.save_conversation_as),
            ("&Importar...", "Ctrl+I", self.import_data),
            ("&Exportar...", "Ctrl+E", self.export_data),
            ("C&errar Conversación", "Ctrl+W", self.close_conversation),
            ("&Imprimir...", "Ctrl+P", self.print_conversation),
            ("Salir", "Ctrl+Q", self.close)
        ]
        
        for text, shortcut, callback in actions:
            action = QAction(text, self)
            if shortcut:
                action.setShortcut(shortcut)
            action.triggered.connect(callback)
            file_menu.addAction(action)
        
        # Menú Editar
        edit_menu = menubar.addMenu("&Editar")
        
        edit_actions = [
            ("&Deshacer", "Ctrl+Z", self.undo_action),
            ("&Rehacer", "Ctrl+Y", self.redo_action),
            ("&Cortar", "Ctrl+X", self.cut_action),
            ("&Copiar", "Ctrl+C", self.copy_action),
            ("&Pegar", "Ctrl+V", self.paste_action),
            ("&Seleccionar Todo", "Ctrl+A", self.select_all),
            ("&Buscar...", "Ctrl+F", self.find_text),
            ("Buscar y &Reemplazar...", "Ctrl+H", self.find_replace)
        ]
        
        for text, shortcut, callback in edit_actions:
            action = QAction(text, self)
            if shortcut:
                action.setShortcut(shortcut)
            action.triggered.connect(callback)
            edit_menu.addAction(action)
        
        # Menú Ver
        view_menu = menubar.addMenu("&Ver")
        
        # Submenú Zoom
        zoom_menu = view_menu.addMenu("&Zoom")
        zoom_actions = [
            ("&Acercar", "Ctrl++", self.zoom_in),
            ("&Alejar", "Ctrl+-", self.zoom_out),
            ("&Restablecer Zoom", "Ctrl+0", self.reset_zoom)
        ]
        
        for text, shortcut, callback in zoom_actions:
            action = QAction(text, self)
            if shortcut:
                action.setShortcut(shortcut)
            action.triggered.connect(callback)
            zoom_menu.addAction(action)
        
        view_menu.addSeparator()
        
        view_toggle_actions = [
            ("&Sidebar", "Ctrl+B", self.toggle_sidebar),
            ("&Herramientas", "Ctrl+T", self.toggle_tools),
            ("&Barra de Estado", None, self.toggle_status_bar),
            ("Pantalla &Completa", "F11", self.toggle_fullscreen)
        ]
        
        for text, shortcut, callback in view_toggle_actions:
            action = QAction(text, self)
            action.setCheckable(True)
            if shortcut:
                action.setShortcut(shortcut)
            action.triggered.connect(callback)
            view_menu.addAction(action)
        
        # Menú Conversación
        conv_menu = menubar.addMenu("&Conversación")
        
        conv_actions = [
            ("&Renombrar...", None, self.rename_conversation),
            ("&Eliminar...", "Del", self.delete_conversation),
            ("&Archivar", None, self.archive_conversation),
            ("&Duplicar", "Ctrl+D", self.duplicate_conversation)
        ]
        
        for text, shortcut, callback in conv_actions:
            action = QAction(text, self)
            if shortcut:
                action.setShortcut(shortcut)
            action.triggered.connect(callback)
            conv_menu.addAction(action)
        
        conv_menu.addSeparator()
        
        # Submenú Exportar
        export_menu = conv_menu.addMenu("&Exportar Como")
        export_formats = [
            ("&Markdown (.md)", self.export_chat_markdown),
            ("&JSON (.json)", self.export_chat_json),
            ("&PDF (.pdf)", self.export_chat_pdf),
            ("&HTML (.html)", self.export_chat_html),
            ("&Texto (.txt)", self.export_chat_text)
        ]
        
        for text, callback in export_formats:
            action = QAction(text, self)
            action.triggered.connect(callback)
            export_menu.addAction(action)
        
        # Menú Herramientas
        tools_menu = menubar.addMenu("&Herramientas")
        
        tools_submenus = [
            ("&Voz", [
                ("Activar/Desactivar", "Ctrl+Shift+V", self.toggle_voice),
                ("Configuración...", None, self.open_voice_settings),
                ("Grabar Audio...", None, self.record_audio)
            ]),
            ("&Visión", [
                ("Activar/Desactivar", "Ctrl+Shift+C", self.toggle_vision),
                ("Capturar Pantalla", "Ctrl+Shift+S", self.capture_screen),
                ("Analizar Imagen...", None, self.analyze_image)
            ]),
            ("&Búsqueda", [
                ("Búsqueda Web", "Ctrl+K", self.toggle_web_search),
                ("Búsqueda en Archivos", "Ctrl+Shift+F", self.search_files),
                ("Búsqueda en Web...", None, self.web_search_dialog)
            ]),
            ("&Desarrollo", [
                ("Consola de Desarrollo", "Ctrl+Shift+I", self.open_dev_console),
                ("Inspeccionar Elementos", "F12", self.inspect_elements),
                ("Logs del Sistema", None, self.show_system_logs)
            ])
        ]
        
        for submenu_name, actions in tools_submenus:
            submenu = tools_menu.addMenu(submenu_name)
            for text, shortcut, callback in actions:
                action = QAction(text, self)
                if shortcut:
                    action.setShortcut(shortcut)
                action.triggered.connect(callback)
                submenu.addAction(action)
        
        # Menú Plugins
        plugins_menu = menubar.addMenu("&Plugins")
        
        plugins_actions = [
            ("&Administrar Plugins...", None, self.open_plugin_manager),
            ("&Instalar Plugin...", None, self.install_plugin),
            ("&Mercado de Plugins...", None, self.open_plugin_marketplace),
            ("&Recargar Plugins", "Ctrl+Shift+R", self.reload_plugins)
        ]
        
        for text, shortcut, callback in plugins_actions:
            action = QAction(text, self)
            if shortcut:
                action.setShortcut(shortcut)
            action.triggered.connect(callback)
            plugins_menu.addAction(action)
        
        # Menú Ayuda
        help_menu = menubar.addMenu("&Ayuda")
        
        help_actions = [
            ("&Documentación", "F1", self.open_documentation),
            ("&Tutoriales", None, self.open_tutorials),
            ("&Foro de la Comunidad", None, self.open_community_forum),
            ("&Reportar Problema", None, self.report_issue),
            ("&Sugerir Característica", None, self.suggest_feature),
            ("&Buscar Actualizaciones", None, self.check_for_updates),
            ("&Acerca de Drago-Hub", None, self.show_about)
        ]
        
        for text, shortcut, callback in help_actions:
            action = QAction(text, self)
            if shortcut:
                action.setShortcut(shortcut)
            action.triggered.connect(callback)
            help_menu.addAction(action)
    
    def init_toolbars(self):
        """Inicializar barras de herramientas adicionales"""
        
        # Barra de herramientas de formato
        self.format_toolbar = QToolBar("Formato")
        self.format_toolbar.setIconSize(QSize(20, 20))
        self.addToolBar(Qt.TopToolBarArea, self.format_toolbar)
        
        # Botones de formato
        format_actions = [
            ("assets/icons/bold.png", "Negrita (Ctrl+B)", "Ctrl+B", self.format_bold),
            ("assets/icons/italic.png", "Cursiva (Ctrl+I)", "Ctrl+I", self.format_italic),
            ("assets/icons/underline.png", "Subrayado (Ctrl+U)", "Ctrl+U", self.format_underline),
            ("assets/icons/strikethrough.png", "Tachado", None, self.format_strikethrough),
            ("assets/icons/code.png", "Código (Ctrl+`)", "Ctrl+`", self.format_code),
            ("assets/icons/link.png", "Enlace (Ctrl+L)", "Ctrl+L", self.format_link),
            ("assets/icons/image.png", "Imagen", None, self.insert_image),
            ("assets/icons/list.png", "Lista", None, self.insert_list),
            ("assets/icons/table.png", "Tabla", None, self.insert_table)
        ]
        
        for icon, tooltip, shortcut, callback in format_actions:
            action = QAction(QIcon(icon), tooltip, self)
            if shortcut:
                action.setShortcut(shortcut)
            action.triggered.connect(callback)
            self.format_toolbar.addAction(action)
        
        self.format_toolbar.addSeparator()
        
        # Selector de fuente
        self.font_combo = QFontComboBox()
        self.font_combo.setMaximumWidth(150)
        self.font_combo.currentFontChanged.connect(self.change_font)
        self.format_toolbar.addWidget(self.font_combo)
        
        # Tamaño de fuente
        self.font_size = QComboBox()
        self.font_size.setMaximumWidth(60)
        self.font_size.addItems(["8", "9", "10", "11", "12", "14", "16", "18", "20", "22", "24"])
        self.font_size.setCurrentText("12")
        self.font_size.currentTextChanged.connect(self.change_font_size)
        self.format_toolbar.addWidget(self.font_size)
        
        # Color de texto
        self.text_color = QToolButton()
        self.text_color.setIcon(QIcon("assets/icons/color.png"))
        self.text_color.setToolTip("Color de texto")
        self.text_color.clicked.connect(self.change_text_color)
        self.format_toolbar.addWidget(self.text_color)
    
    def init_status_bar(self):
        """Inicializar barra de estado mejorada"""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # Etiquetas de estado
        self.connection_status = QLabel("🟢 Conectado")
        self.connection_status.setToolTip("Estado de conexión con Ollama")
        
        self.model_status = QLabel(f"Modelo: {self.current_model}")
        self.model_status.setToolTip("Modelo activo actualmente")
        
        self.token_status = QLabel("Tokens: 0/4096")
        self.token_status.setToolTip("Uso de tokens en el contexto actual")
        
        self.memory_status = QLabel("RAM: 0%")
        self.memory_status.setToolTip("Uso de memoria del sistema")
        
        self.cpu_status = QLabel("CPU: 0%")
        self.cpu_status.setToolTip("Uso de CPU del sistema")
        
        self.network_status = QLabel("🌐")
        self.network_status.setToolTip("Estado de red")
        
        # Barra de progreso para streaming
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(150)
        self.progress_bar.setVisible(False)
        self.progress_bar.setFormat("Procesando... %p%")
        
        # Reloj
        self.clock_label = QLabel()
        self.update_clock()
        self.clock_timer = QTimer()
        self.clock_timer.timeout.connect(self.update_clock)
        self.clock_timer.start(1000)  # Actualizar cada segundo
        
        # Añadir widgets a la barra de estado
        self.status_bar.addPermanentWidget(self.connection_status)
        self.status_bar.addPermanentWidget(self.model_status)
        self.status_bar.addPermanentWidget(self.token_status)
        self.status_bar.addPermanentWidget(self.memory_status)
        self.status_bar.addPermanentWidget(self.cpu_status)
        self.status_bar.addPermanentWidget(self.network_status)
        self.status_bar.addPermanentWidget(self.progress_bar)
        self.status_bar.addPermanentWidget(self.clock_label)
        
        # Mensaje temporal
        self.status_bar.showMessage("Drago-Hub inicializado y listo", 3000)
    
    def init_docks(self):
        """Inicializar paneles acoplables mejorados"""
        
        # Dock de voz
        self.voice_dock = QDockWidget("🎤 Voz", self)
        self.voice_widget = VoiceWidget(self.config, self.voice_processor)
        self.voice_dock.setWidget(self.voice_widget)
        self.voice_dock.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        self.addDockWidget(Qt.RightDockWidgetArea, self.voice_dock)
        self.voice_dock.hide()
        
        # Dock de visión
        self.vision_dock = QDockWidget("👁️ Visión", self)
        self.vision_widget = VisionWidget(self.config, self.vision_processor)
        self.vision_dock.setWidget(self.vision_widget)
        self.vision_dock.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        self.addDockWidget(Qt.RightDockWidgetArea, self.vision_dock)
        self.vision_dock.hide()
        
        # Dock de terminal
        self.terminal_dock = QDockWidget("💻 Terminal", self)
        self.terminal_dock.setWidget(self.terminal_widget)
        self.terminal_dock.setAllowedAreas(Qt.BottomDockWidgetArea)
        self.addDockWidget(Qt.BottomDockWidgetArea, self.terminal_dock)
        
        # Dock de CoT (Cadena de Pensamiento)
        self.cot_dock = QDockWidget("🤔 Razonamiento", self)
        self.cot_widget = CoTWidget()
        self.cot_dock.setWidget(self.cot_widget)
        self.cot_dock.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        self.addDockWidget(Qt.RightDockWidgetArea, self.cot_dock)
        self.cot_dock.hide()
        
        # Dock de ramas
        self.branch_dock = QDockWidget("🌿 Ramas", self)
        self.branch_widget = BranchWidget(self.db)
        self.branch_dock.setWidget(self.branch_widget)
        self.branch_dock.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        self.addDockWidget(Qt.RightDockWidgetArea, self.branch_dock)
        self.branch_dock.hide()
        
        # Dock de artefactos
        self.artifact_dock = QDockWidget("🎨 Artefactos", self)
        self.artifact_widget = ArtifactWidget()
        self.artifact_dock.setWidget(self.artifact_widget)
        self.artifact_dock.setAllowedAreas(Qt.BottomDockWidgetArea)
        self.addDockWidget(Qt.BottomDockWidgetArea, self.artifact_dock)
        self.artifact_dock.hide()
        
        # Configurar estilo de docks
        for dock in [self.voice_dock, self.vision_dock, self.terminal_dock, 
                     self.cot_dock, self.branch_dock, self.artifact_dock]:
            dock.setStyleSheet("""
                QDockWidget {
                    titlebar-close-icon: url(assets/icons/close.png);
                    titlebar-normal-icon: url(assets/icons/restore.png);
                }
                QDockWidget::title {
                    background: #2d3748;
                    padding: 4px;
                    border: 1px solid #4a5568;
                }
            """)
    
    def init_shortcuts(self):
        """Inicializar atajos de teclado mejorados"""
        
        shortcuts = {
            # Navegación y chat
            "new_conversation": "Ctrl+N",
            "open_conversation": "Ctrl+O",
            "save_conversation": "Ctrl+S",
            "save_conversation_as": "Ctrl+Shift+S",
            "close_conversation": "Ctrl+W",
            "send_message": "Ctrl+Enter",
            "focus_input": "Ctrl+I",
            "quick_search": "Ctrl+K",
            
            # Voz y visión
            "toggle_voice": "Ctrl+Shift+V",
            "toggle_vision": "Ctrl+Shift+C",
            "capture_screen": "Ctrl+Shift+S",
            
            # Navegación de interfaz
            "toggle_sidebar": "Ctrl+B",
            "toggle_tools": "Ctrl+T",
            "toggle_cot_view": "Ctrl+Shift+T",
            "command_palette": "Ctrl+P",
            "fullscreen": "F11",
            "escape": "Escape",
            
            # Formato
            "format_bold": "Ctrl+B",
            "format_italic": "Ctrl+I",
            "format_underline": "Ctrl+U",
            "format_code": "Ctrl+`",
            "insert_link": "Ctrl+L",
            
            # Desarrollo
            "dev_console": "Ctrl+Shift+I",
            "inspect_elements": "F12",
            
            # Archivos
            "export_chat": "Ctrl+Shift+E",
            "import_file": "Ctrl+Shift+O",
            
            # Zoom
            "zoom_in": "Ctrl++",
            "zoom_out": "Ctrl+-",
            "reset_zoom": "Ctrl+0"
        }
        
        for name, shortcut in shortcuts.items():
            self.shortcut_manager.register_shortcut(name, shortcut, getattr(self, f"on_{name}"))
        
        # Atajos globales
        self.shortcut_manager.register_global_shortcut("screenshot", "Print", self.capture_screen)
    
    def init_animations(self):
        """Inicializar animaciones mejoradas"""
        
        # Animación de entrada
        self.enter_animation = QPropertyAnimation(self, b"windowOpacity")
        self.enter_animation.setDuration(500)
        self.enter_animation.setStartValue(0)
        self.enter_animation.setEndValue(1)
        self.enter_animation.setEasingCurve(QEasingCurve.OutCubic)
        
        # Animación de notificaciones
        self.notification_animation = QPropertyAnimation(self, b"geometry")
        self.notification_animation.setDuration(500)
        self.notification_animation.setEasingCurve(QEasingCurve.OutBack)
        
        # Animación de cambio de tema
        self.theme_animation = QPropertyAnimation(self, b"windowOpacity")
        self.theme_animation.setDuration(300)
        self.theme_animation.setEasingCurve(QEasingCurve.InOutQuad)
    
    def init_services(self):
        """Inicializar servicios en segundo plano"""
        
        # Cargar modelos disponibles
        self.refresh_models()
        
        # Inicializar sesión
        self.session_manager.start_session()
        
        # Inicializar procesador de comandos de voz
        self.voice_command_processor.start()
        
        # Conectar señales de servicios
        self.voice_command_processor.command_received.connect(self.handle_voice_command)
        self.screenshot_tool.screenshot_taken.connect(self.handle_screenshot)
    
    def connect_signals(self):
        """Conectar todas las señales"""
        
        # Sidebar signals
        self.sidebar.conversation_selected.connect(self.load_conversation)
        self.sidebar.new_conversation.connect(self.new_conversation)
        self.sidebar.delete_conversation.connect(self.delete_conversation)
        self.sidebar.export_conversation.connect(self.export_chat)
        self.sidebar.search_triggered.connect(self.search_files)
        
        # Chat signals
        self.chat_widget.message_sent.connect(self.on_message_sent)
        self.chat_widget.file_attached.connect(self.on_file_attached)
        self.chat_widget.voice_activated.connect(self.toggle_voice)
        self.chat_widget.vision_activated.connect(self.toggle_vision)
        self.chat_widget.streaming_started.connect(self.on_streaming_started)
        self.chat_widget.streaming_finished.connect(self.on_streaming_finished)
        self.chat_widget.message_edited.connect(self.on_message_edited)
        self.chat_widget.message_deleted.connect(self.on_message_deleted)
        self.chat_widget.code_executed.connect(self.on_code_executed)
        
        # File manager signals
        self.file_manager.file_selected.connect(self.on_file_selected)
        self.file_manager.folder_selected.connect(self.on_folder_selected)
        self.file_manager.file_analyzed.connect(self.on_file_analyzed)
        
        # Plugin manager signals
        self.plugin_manager.plugin_toggled.connect(self.on_plugin_toggled)
        self.plugin_manager.plugin_installed.connect(self.on_plugin_installed)
        
        # Voice signals
        self.voice_widget.voice_input_received.connect(self.on_voice_input)
        self.voice_widget.voice_output_started.connect(self.on_voice_output_started)
        self.voice_widget.voice_output_finished.connect(self.on_voice_output_finished)
        
        # Web browser signals
        self.web_browser.url_loaded.connect(self.on_url_loaded)
        self.web_browser.content_extracted.connect(self.on_content_extracted)
        
        # Knowledge base signals
        self.knowledge_base_widget.document_added.connect(self.on_document_added)
        self.knowledge_base_widget.query_executed.connect(self.on_knowledge_query)
        
        # Config signals
        self.config.theme_changed.connect(self.apply_theme)
        self.config.model_changed.connect(self.on_config_model_changed)
        
        # CoT signals
        self.cot_widget.cot_generated.connect(self.on_cot_generated)
        
        # Branch signals
        self.branch_widget.branch_created.connect(self.on_branch_created)
        self.branch_widget.branch_switched.connect(self.on_branch_switched)
        
        # Artifact signals
        self.artifact_widget.artifact_generated.connect(self.on_artifact_generated)
        
        # Quick actions signals
        self.quick_actions.action_triggered.connect(self.on_quick_action)
    
    def apply_theme(self):
        """Aplicar tema actual con animación"""
        theme = self.config.get("theme", "dark")
        
        # Animación de cambio de tema
        self.theme_animation.setStartValue(0.7)
        self.theme_animation.setEndValue(1.0)
        self.theme_animation.start()
        
        self.theme_manager.apply_theme(self)
        
        # Actualizar íconos según tema
        icon_theme = "dark" if theme == "dark" else "light"
        self.update_icons(icon_theme)
        
        # Aplicar estilo a widgets específicos
        self.update_widget_styles()
    
    def update_widget_styles(self):
        """Actualizar estilos de widgets específicos"""
        theme = self.config.get("theme", "dark")
        
        if theme == "dark":
            style = """
                QMainWindow {
                    background-color: #1a1a2e;
                }
                QToolBar {
                    background-color: #2d3748;
                    border-bottom: 1px solid #4a5568;
                }
                QStatusBar {
                    background-color: #2d3748;
                    color: #e2e8f0;
                }
                QSplitter::handle {
                    background-color: #4a5568;
                }
            """
        else:
            style = """
                QMainWindow {
                    background-color: #f7fafc;
                }
                QToolBar {
                    background-color: #edf2f7;
                    border-bottom: 1px solid #e2e8f0;
                }
                QStatusBar {
                    background-color: #edf2f7;
                    color: #2d3748;
                }
                QSplitter::handle {
                    background-color: #e2e8f0;
                }
            """
        
        self.setStyleSheet(style)
    
    def show_startup_animation(self):
        """Mostrar animación de inicio mejorada"""
        self.enter_animation.start()
        
        # Mostrar mensaje de bienvenida personalizado
        welcome_msg = self.get_welcome_message()
        self.chat_widget.add_welcome_message(welcome_msg)
        
        # Mostrar notificación de inicio
        self.show_notification("Drago-Hub está listo", "success", 2000)
    
    def get_welcome_message(self):
        """Obtener mensaje de bienvenida personalizado"""
        hour = datetime.now().hour
        
        if 5 <= hour < 12:
            greeting = "Buenos días"
        elif 12 <= hour < 18:
            greeting = "Buenas tardes"
        else:
            greeting = "Buenas noches"
        
        return f"""
# 🐉 ¡{greeting}! Bienvenido a Drago-Hub
        
**Tu asistente de IA local y privado**
        
## 🚀 Comienza ahora:
        
1. **Escribe** tu pregunta en el campo de abajo
2. **Presiona** Ctrl+Enter para enviar
3. **Usa** Ctrl+Shift+V para activar voz
4. **Arrastra** archivos para analizarlos
        
## ⚡ Características destacadas:
        
- 🤖 **IA Local**: 100% privada, sin internet necesario
- 📁 **Gestor de archivos**: Chat con cualquier documento
- 🎤 **Voz**: Habla y escucha respuestas en tiempo real
- 👁️ **Visión**: Analiza imágenes y capturas de pantalla
- 🔌 **Plugins**: Extiende funcionalidades con MCP
- 🌿 **Ramas**: Explora diferentes caminos de conversación
- 🤔 **Razonamiento**: Ve el proceso de pensamiento de la IA
- 🎨 **Artefactos**: Genera código, diagramas y documentos
        
### 📊 Estado del sistema:
- Modelos cargados: {len(self.models) if hasattr(self, 'models') else 'Cargando...'}
- Memoria disponible: {psutil.virtual_memory().available // (1024**3)} GB
- Perfil activo: {self.current_profile}
        
¡Disfruta de tu experiencia! 🚀
        """
    
    # ====================
    # MÉTODOS DE UTILIDAD MEJORADOS
    # ====================
    
    def show_notification(self, message: str, type_: str = "info", duration: int = 3000):
        """Mostrar notificación mejorada"""
        color_map = {
            "success": "#10B981",  # Verde
            "warning": "#F59E0B",  # Amarillo
            "error": "#EF4444",    # Rojo
            "info": "#3B82F6"      # Azul
        }
        
        # Crear widget de notificación
        notification = QLabel(message)
        notification.setStyleSheet(f"""
            QLabel {{
                background-color: {color_map.get(type_, "#3B82F6")};
                color: white;
                padding: 12px 16px;
                border-radius: 8px;
                margin: 4px;
                font-weight: bold;
                border-left: 4px solid rgba(255, 255, 255, 0.3);
            }}
        """)
        notification.setAlignment(Qt.AlignCenter)
        notification.setGraphicsEffect(self.create_shadow_effect())
        
        # Añadir a la barra de estado temporalmente
        self.status_bar.addWidget(notification)
        
        # Remover después de la duración especificada
        QTimer.singleShot(duration, lambda: self.status_bar.removeWidget(notification))
    
    def create_shadow_effect(self):
        """Crear efecto de sombra para widgets"""
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(10)
        shadow.setColor(QColor(0, 0, 0, 100))
        shadow.setOffset(2, 2)
        return shadow
    
    def update_clock(self):
        """Actualizar reloj en la barra de estado"""
        current_time = datetime.now().strftime("%H:%M:%S")
        self.clock_label.setText(f"🕒 {current_time}")
    
    def refresh_models(self):
        """Actualizar lista de modelos"""
        try:
            models = asyncio.run(self.ollama.list_models())
            self.model_combo.clear()
            
            # Agrupar modelos por familia
            model_families = {}
            for model_info in models:
                family = model_info.family.capitalize()
                if family not in model_families:
                    model_families[family] = []
                model_families[family].append(model_info)
            
            # Añadir modelos agrupados
            for family, models in model_families.items():
                self.model_combo.addItem(f"📁 {family}")
                for model_info in models:
                    size_gb = model_info.size / (1024**3)
                    display_text = f"   🧠 {model_info.name} ({size_gb:.1f}GB)"
                    self.model_combo.addItem(display_text)
            
            # Seleccionar modelo actual
            current_index = self.model_combo.findText(self.current_model, Qt.MatchContains)
            if current_index >= 0:
                self.model_combo.setCurrentIndex(current_index)
            
            self.show_notification(f"Modelos actualizados: {len(models)} disponibles", "success")
            
        except Exception as e:
            self.show_notification(f"Error actualizando modelos: {str(e)}", "error")
    
    def load_window_state(self):
        """Cargar estado guardado de la ventana"""
        try:
            # Cargar geometría
            geometry = self.config.get("window_geometry")
            if geometry:
                self.restoreGeometry(QByteArray.fromHex(geometry.encode()))
            
            # Cargar estado
            state = self.config.get("window_state")
            if state:
                self.restoreState(QByteArray.fromHex(state.encode()))
            
            # Cargar otros estados
            sidebar_visible = self.config.get("sidebar_visible", True)
            tools_visible = self.config.get("tools_visible", True)
            zoom_level = self.config.get("zoom_level", 1.0)
            
            self.sidebar.setVisible(sidebar_visible)
            self.right_panel.setVisible(tools_visible)
            self.zoom_level = zoom_level
            self.apply_zoom()
            
        except Exception as e:
            print(f"Error cargando estado de ventana: {e}")
    
    def save_window_state(self):
        """Guardar estado actual de la ventana"""
        try:
            self.config.set("window_geometry", self.saveGeometry().toHex().data().decode())
            self.config.set("window_state", self.saveState().toHex().data().decode())
            self.config.set("sidebar_visible", self.sidebar.isVisible())
            self.config.set("tools_visible", self.right_panel.isVisible())
            self.config.set("zoom_level", self.zoom_level)
            
        except Exception as e:
            print(f"Error guardando estado de ventana: {e}")
    
    def apply_zoom(self):
        """Aplicar nivel de zoom actual"""
        if hasattr(self, 'chat_widget'):
            self.chat_widget.set_zoom(self.zoom_level)
    
    # ====================
    # SLOTS PRINCIPALES MEJORADOS
    # ====================
    
    @Slot()
    def new_conversation(self):
        """Crear nueva conversación con nombre inteligente"""
        conversation_id = self.db.create_conversation("Nueva conversación")
        self.current_conversation_id = conversation_id
        
        # Generar nombre inteligente basado en hora y perfil
        timestamp = datetime.now().strftime("%H:%M")
        conversation_name = f"Chat {timestamp} - {self.current_profile}"
        
        self.db.update_conversation_title(conversation_id, conversation_name)
        self.sidebar.add_conversation(conversation_id, conversation_name)
        self.chat_widget.clear()
        
        # Animación
        self.animation_manager.pulse_widget(self.sidebar, 500)
        
        self.show_notification(f"Nueva conversación creada: {conversation_name}", "success")
    
    @Slot(str)
    def load_conversation(self, conversation_id: str):
        """Cargar conversación con animación"""
        if self.current_conversation_id == conversation_id:
            return
        
        # Animación de transición
        self.animation_manager.fade_widget(self.chat_widget, 200, 0.7, 1.0)
        
        self.current_conversation_id = conversation_id
        messages = self.db.get_conversation_messages(conversation_id)
        self.chat_widget.load_messages(messages)
        
        # Actualizar título
        title = self.db.get_conversation_title(conversation_id)
        self.setWindowTitle(f"Drago-Hub - {title}")
        
        # Cargar ramas si existen
        branches = self.db.get_conversation_branches(conversation_id)
        if branches:
            self.branch_widget.load_branches(conversation_id, branches)
        
        self.show_notification(f"Conversación cargada: {title}", "info")
    
    @Slot(str)
    def delete_conversation(self, conversation_id: str):
        """Eliminar conversación con confirmación"""
        if conversation_id == self.current_conversation_id:
            self.current_conversation_id = None
            self.chat_widget.clear()
        
        # Preguntar confirmación
        reply = QMessageBox.question(
            self,
            "Eliminar conversación",
            "¿Estás seguro de que deseas eliminar esta conversación?\nEsta acción no se puede deshacer.",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.db.delete_conversation(conversation_id)
            self.sidebar.remove_conversation(conversation_id)
            
            self.show_notification("Conversación eliminada", "success")
    
    @Slot(str)
    def on_message_sent(self, message: str):
        """Manejar mensaje enviado con procesamiento avanzado"""
        if not self.current_conversation_id:
            self.new_conversation()
        
        # Guardar mensaje
        self.db.add_message(self.current_conversation_id, "user", message)
        
        # Verificar si es un comando especial
        if message.startswith('/'):
            self.handle_command(message)
            return
        
        # Verificar si es una URL
        if message.startswith('http://') or message.startswith('https://'):
            self.web_browser.load_url(message)
            return
        
        # Actualizar título si es el primer mensaje
        if len(self.db.get_conversation_messages(self.current_conversation_id)) == 1:
            # Generar título automático con IA
            title = self.generate_conversation_title(message)
            self.db.update_conversation_title(self.current_conversation_id, title)
            self.sidebar.update_conversation_title(self.current_conversation_id, title)
        
        # Procesar mensaje con IA
        self.process_message_with_ai(message)
    
    @Slot(str)
    def process_message_with_ai(self, message: str):
        """Procesar mensaje con IA incluyendo todas las capacidades"""
        try:
            # Preparar contexto
            context = self.get_current_context()
            
            # Verificar si hay archivos adjuntos
            attachments = self.file_manager.get_current_files()
            
            # Verificar si hay búsqueda web habilitada
            if self.search_button.isChecked() and self.web_search.is_available():
                # Realizar búsqueda web
                search_results = asyncio.run(self.web_search.search(message))
                if search_results:
                    context.append({
                        "role": "system",
                        "content": f"Información de búsqueda web:\n{search_results}"
                    })
            
            # Generar respuesta
            response = asyncio.run(
                self.ollama.chat(
                    model=self.current_model,
                    messages=context,
                    stream=True
                )
            )
            
            # Mostrar respuesta en tiempo real
            self.chat_widget.show_streaming_response(response)
            
        except Exception as e:
            self.show_notification(f"Error procesando mensaje: {str(e)}", "error")
    
    @Slot(bool)
    def toggle_voice(self, enabled: bool):
        """Activar/desactivar voz mejorado"""
        self.is_voice_active = enabled
        self.voice_button.setChecked(enabled)
        
        if enabled:
            self.voice_dock.show()
            self.voice_widget.start_listening()
            
            # Mostrar indicador visual
            self.voice_button.setStyleSheet("background-color: #10B981; border-radius: 4px;")
            self.show_notification("Voz activada - Habla ahora", "success", 2000)
        else:
            self.voice_widget.stop_listening()
            self.voice_dock.hide()
            
            self.voice_button.setStyleSheet("")
            self.show_notification("Voz desactivada", "info", 2000)
    
    @Slot(bool)
    def toggle_vision(self, enabled: bool):
        """Activar/desactivar visión mejorado"""
        self.vision_button.setChecked(enabled)
        
        if enabled:
            self.vision_dock.show()
            
            # Mostrar indicador visual
            self.vision_button.setStyleSheet("background-color: #3B82F6; border-radius: 4px;")
            self.show_notification("Visión activada", "success", 2000)
        else:
            self.vision_dock.hide()
            
            self.vision_button.setStyleSheet("")
            self.show_notification("Visión desactivada", "info", 2000)
    
    @Slot(bool)
    def toggle_cot_view(self, enabled: bool):
        """Activar/desactivar vista de razonamiento"""
        self.is_cot_visible = enabled
        self.cot_button.setChecked(enabled)
        
        if enabled:
            self.cot_dock.show()
            self.show_notification("Vista de razonamiento activada", "info")
        else:
            self.cot_dock.hide()
            self.show_notification("Vista de razonamiento desactivada", "info")
    
    @Slot(bool)
    def toggle_web_search(self, enabled: bool):
        """Activar/desactivar búsqueda web"""
        self.search_button.setChecked(enabled)
        self.config.set("enable_web_search", enabled)
        
        if enabled:
            self.search_button.setStyleSheet("background-color: #F59E0B; border-radius: 4px;")
            self.show_notification("Búsqueda web activada", "success", 2000)
        else:
            self.search_button.setStyleSheet("")
            self.show_notification("Búsqueda web desactivada", "info", 2000)
    
    @Slot()
    def toggle_fullscreen(self):
        """Alternar pantalla completa"""
        if self.is_fullscreen:
            self.showNormal()
            self.is_fullscreen = False
        else:
            self.showFullScreen()
            self.is_fullscreen = True
        
        self.show_notification(
            f"Pantalla completa {'activada' if self.is_fullscreen else 'desactivada'}",
            "info",
            1500
        )
    
    @Slot()
    def zoom_in(self):
        """Acercar zoom"""
        self.zoom_level = min(2.0, self.zoom_level + 0.1)
        self.apply_zoom()
        self.show_notification(f"Zoom: {int(self.zoom_level * 100)}%", "info", 1000)
    
    @Slot()
    def zoom_out(self):
        """Alejar zoom"""
        self.zoom_level = max(0.5, self.zoom_level - 0.1)
        self.apply_zoom()
        self.show_notification(f"Zoom: {int(self.zoom_level * 100)}%", "info", 1000)
    
    @Slot()
    def reset_zoom(self):
        """Restablecer zoom"""
        self.zoom_level = 1.0
        self.apply_zoom()
        self.show_notification("Zoom restablecido", "success", 1000)
    
    @Slot()
    def open_settings(self):
        """Abrir configuración mejorada"""
        dialog = EnhancedSettingsDialog(self.config, self)
        if dialog.exec():
            # Aplicar cambios
            self.apply_theme()
            self.update_status()
            
            # Mostrar confirmación
            self.show_notification("Configuración guardada exitosamente", "success", 2000)
    
    @Slot()
    def open_model_manager(self):
        """Abrir gestor de modelos"""
        dialog = ModelManagerWidget(self.ollama, self)
        dialog.model_downloaded.connect(self.on_model_downloaded)
        dialog.exec()
    
    @Slot()
    def open_plugin_manager(self):
        """Abrir gestor de plugins"""
        self.plugin_manager.show()
        self.right_panel.setCurrentWidget(self.plugin_manager)
        self.show_notification("Gestor de plugins abierto", "info")
    
    @Slot()
    def open_profile_manager(self):
        """Abrir gestor de perfiles"""
        dialog = ProfileManagerWidget(self.config, self.db, self)
        dialog.profile_changed.connect(self.on_profile_changed)
        dialog.exec()
    
    @Slot()
    def export_chat(self):
        """Exportar conversación actual (múltiples formatos)"""
        if not self.current_conversation_id:
            self.show_notification("No hay conversación activa", "warning")
            return
        
        # Mostrar diálogo de selección de formato
        formats = "Markdown (*.md);;JSON (*.json);;PDF (*.pdf);;HTML (*.html);;Texto (*.txt)"
        
        file_path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Exportar Conversación",
            f"conversacion_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            formats
        )
        
        if file_path:
            messages = self.db.get_conversation_messages(self.current_conversation_id)
            
            if file_path.endswith('.md') or "Markdown" in selected_filter:
                self.export_to_markdown(messages, file_path)
            elif file_path.endswith('.json') or "JSON" in selected_filter:
                self.export_to_json(messages, file_path)
            elif file_path.endswith('.pdf') or "PDF" in selected_filter:
                self.export_to_pdf(messages, file_path)
            elif file_path.endswith('.html') or "HTML" in selected_filter:
                self.export_to_html(messages, file_path)
            else:
                self.export_to_text(messages, file_path)
            
            self.show_notification(f"Conversación exportada a {file_path}", "success")
    
    @Slot()
    def update_status(self):
        """Actualizar estado de la aplicación mejorado"""
        try:
            # Actualizar conexión
            if self.ollama.is_connected():
                self.connection_status.setText("🟢 Conectado")
                self.connection_status.setStyleSheet("color: #10B981; font-weight: bold;")
            else:
                self.connection_status.setText("🔴 Desconectado")
                self.connection_status.setStyleSheet("color: #EF4444; font-weight: bold;")
            
            # Actualizar memoria y CPU
            memory = psutil.virtual_memory()
            cpu = psutil.cpu_percent()
            
            self.memory_status.setText(f"RAM: {memory.percent}%")
            self.cpu_status.setText(f"CPU: {cpu}%")
            
            # Actualizar estado de red
            network_status = "🌐"
            try:
                # Intentar conexión simple
                import socket
                socket.create_connection(("8.8.8.8", 53), timeout=2)
                network_status = "🌐 ✓"
            except:
                network_status = "🌐 ✗"
            
            self.network_status.setText(network_status)
            
            # Actualizar tokens
            if self.current_conversation_id:
                tokens = self.db.get_conversation_tokens(self.current_conversation_id)
                self.token_status.setText(f"Tokens: {tokens}/4096")
                
                # Color según uso
                if tokens > 3500:
                    self.token_status.setStyleSheet("color: #EF4444; font-weight: bold;")
                elif tokens > 3000:
                    self.token_status.setStyleSheet("color: #F59E0B; font-weight: bold;")
                else:
                    self.token_status.setStyleSheet("color: #10B981; font-weight: bold;")
            
        except Exception as e:
            print(f"Error actualizando estado: {e}")
    
    # ====================
    # MÉTODOS DE EXPORTACIÓN
    # ====================
    
    def export_to_markdown(self, messages: List[Dict], file_path: str):
        """Exportar conversación a Markdown mejorado"""
        with open(file_path, 'w', encoding='utf-8') as f:
            # Cabecera
            f.write(f"# Conversación Drago-Hub\n\n")
            f.write(f"**Fecha:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"**Modelo:** {self.current_model}\n")
            f.write(f"**Perfil:** {self.current_profile}\n\n")
            f.write("---\n\n")
            
            # Mensajes
            for i, msg in enumerate(messages):
                role_icon = "👤" if msg['role'] == 'user' else "🤖"
                role_text = "**Usuario**" if msg['role'] == 'user' else "**Drago-Hub**"
                time = msg['timestamp'].strftime('%H:%M:%S')
                
                f.write(f"### {role_icon} {role_text} - {time}\n\n")
                f.write(f"{msg['content']}\n\n")
                
                if msg.get('attachments'):
                    f.write("**Archivos adjuntos:**\n")
                    for att in msg['attachments']:
                        f.write(f"- `{att}`\n")
                    f.write("\n")
                
                if i < len(messages) - 1:
                    f.write("---\n\n")
    
    def export_to_pdf(self, messages: List[Dict], file_path: str):
        """Exportar conversación a PDF"""
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch
            from reportlab.lib import colors
            
            doc = SimpleDocTemplate(file_path, pagesize=letter)
            story = []
            styles = getSampleStyleSheet()
            
            # Estilos personalizados
            title_style = ParagraphStyle(
                'Title',
                parent=styles['Heading1'],
                fontSize=16,
                spaceAfter=12,
                textColor=colors.HexColor('#1a1a2e')
            )
            
            user_style = ParagraphStyle(
                'User',
                parent=styles['Normal'],
                fontSize=10,
                textColor=colors.HexColor('#4299e1'),
                leftIndent=20
            )
            
            assistant_style = ParagraphStyle(
                'Assistant',
                parent=styles['Normal'],
                fontSize=10,
                textColor=colors.HexColor('#38a169'),
                leftIndent=20
            )
            
            # Título
            title = f"Conversación Drago-Hub - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            story.append(Paragraph(title, title_style))
            story.append(Spacer(1, 12))
            
            # Mensajes
            for msg in messages:
                role = "Usuario" if msg['role'] == 'user' else "Drago-Hub"
                time = msg['timestamp'].strftime('%H:%M:%S')
                
                header = f"<b>{role}</b> - {time}"
                story.append(Paragraph(header, styles['Heading3']))
                story.append(Spacer(1, 6))
                
                content = msg['content'].replace('\n', '<br/>')
                style = user_style if msg['role'] == 'user' else assistant_style
                story.append(Paragraph(content, style))
                story.append(Spacer(1, 12))
            
            doc.build(story)
            
        except ImportError:
            self.show_notification("Para exportar PDF instala: pip install reportlab", "warning")
        except Exception as e:
            self.show_notification(f"Error exportando PDF: {str(e)}", "error")
    
    def export_to_html(self, messages: List[Dict], file_path: str):
        """Exportar conversación a HTML"""
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write("""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="utf-8">
                <title>Conversación Drago-Hub</title>
                <style>
                    body {
                        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                        line-height: 1.6;
                        max-width: 800px;
                        margin: 0 auto;
                        padding: 20px;
                        background-color: #1a1a2e;
                        color: #e2e8f0;
                    }
                    .header {
                        text-align: center;
                        margin-bottom: 30px;
                        padding-bottom: 20px;
                        border-bottom: 2px solid #4299e1;
                    }
                    .message {
                        margin-bottom: 20px;
                        padding: 15px;
                        border-radius: 8px;
                        background-color: #2d3748;
                    }
                    .user {
                        border-left: 4px solid #4299e1;
                    }
                    .assistant {
                        border-left: 4px solid #38a169;
                    }
                    .role {
                        font-weight: bold;
                        margin-bottom: 5px;
                        color: #a0aec0;
                    }
                    .time {
                        font-size: 0.8em;
                        color: #718096;
                        float: right;
                    }
                    .content {
                        white-space: pre-wrap;
                    }
                    pre {
                        background-color: #4a5568;
                        padding: 10px;
                        border-radius: 4px;
                        overflow-x: auto;
                    }
                    code {
                        font-family: 'Courier New', monospace;
                        background-color: #4a5568;
                        padding: 2px 4px;
                        border-radius: 3px;
                    }
                </style>
            </head>
            <body>
            """)
            
            f.write(f'<div class="header">')
            f.write(f'<h1>Conversación Drago-Hub</h1>')
            f.write(f'<p>Fecha: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>')
            f.write(f'<p>Modelo: {self.current_model} | Perfil: {self.current_profile}</p>')
            f.write(f'</div>')
            
            for msg in messages:
                role_class = 'user' if msg['role'] == 'user' else 'assistant'
                role_text = 'Usuario' if msg['role'] == 'user' else 'Drago-Hub'
                time = msg['timestamp'].strftime('%H:%M:%S')
                
                f.write(f'<div class="message {role_class}">')
                f.write(f'<div class="role">{role_text} <span class="time">{time}</span></div>')
                f.write(f'<div class="content">{msg["content"]}</div>')
                f.write(f'</div>')
            
            f.write('</body></html>')
    
    # ====================
    # MANEJO DE EVENTOS MEJORADO
    # ====================
    
    def closeEvent(self, event):
        """Manejar cierre de la aplicación mejorado"""
        # Confirmar si hay cambios sin guardar
        if self.chat_widget.has_unsaved_changes():
            reply = QMessageBox.question(
                self,
                "Guardar cambios",
                "¿Deseas guardar los cambios antes de salir?",
                QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel,
                QMessageBox.Save
            )
            
            if reply == QMessageBox.Save:
                self.save_conversation()
            elif reply == QMessageBox.Cancel:
                event.ignore()
                return
        
        # Guardar estado
        self.save_window_state()
        
        # Guardar sesión
        self.session_manager.end_session()
        
        # Detener todos los procesos
        self.voice_widget.stop_listening()
        self.vision_widget.stop_processing()
        self.terminal_widget.stop_processes()
        self.voice_command_processor.stop()
        
        # Cerrar conexiones
        asyncio.run(self.ollama.close())
        self.db.close()
        
        event.accept()
    
    def dragEnterEvent(self, event):
        """Manejar arrastre de archivos mejorado"""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.show_drag_drop_overlay(True)
    
    def dragLeaveEvent(self, event):
        """Manejar fin de arrastre"""
        self.show_drag_drop_overlay(False)
    
    def dropEvent(self, event):
        """Manejar soltado de archivos mejorado"""
        self.show_drag_drop_overlay(False)
        
        files = []
        for url in event.mimeData().urls():
            file_path = url.toLocalFile()
            files.append(file_path)
        
        if files:
            # Mostrar diálogo de opciones
            self.handle_dropped_files(files)
        
        event.acceptProposedAction()
    
    def handle_dropped_files(self, files: List[str]):
        """Manejar archivos arrastrados"""
        dialog = QDialog(self)
        dialog.setWindowTitle("¿Qué deseas hacer con los archivos?")
        layout = QVBoxLayout(dialog)
        
        label = QLabel(f"Se han soltado {len(files)} archivo(s):")
        layout.addWidget(label)
        
        # Lista de archivos
        file_list = QListWidget()
        for file in files:
            item = QListWidgetItem(Path(file).name)
            item.setToolTip(file)
            file_list.addItem(item)
        layout.addWidget(file_list)
        
        # Opciones
        options = QButtonGroup(dialog)
        
        option1 = QRadioButton("Añadir a la conversación actual")
        option2 = QRadioButton("Analizar con IA")
        option3 = QRadioButton("Abrir en gestor de archivos")
        option4 = QRadioButton("Añadir a base de conocimiento")
        
        option1.setChecked(True)
        
        layout.addWidget(option1)
        layout.addWidget(option2)
        layout.addWidget(option3)
        layout.addWidget(option4)
        
        # Botones
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(dialog.accept)
        button_box.rejected.connect(dialog.reject)
        layout.addWidget(button_box)
        
        if dialog.exec():
            if option1.isChecked():
                for file in files:
                    self.chat_widget.add_attachment(file)
            elif option2.isChecked():
                self.analyze_files_with_ai(files)
            elif option3.isChecked():
                for file in files:
                    self.file_manager.add_file(file)
            elif option4.isChecked():
                for file in files:
                    self.knowledge_base_widget.add_document(file)
    
    def analyze_files_with_ai(self, files: List[str]):
        """Analizar archivos con IA"""
        for file in files:
            if self.is_image_file(file):
                self.vision_widget.load_image(file)
                self.show_notification(f"Imagen cargada para análisis: {Path(file).name}", "success")
            else:
                # Extraer texto del documento
                text = self.document_processor.extract_text(file)
                if text:
                    prompt = f"Analiza el siguiente contenido del archivo '{Path(file).name}':\n\n{text[:2000]}..."
                    self.chat_widget.set_input_text(prompt)
                    self.show_notification(f"Archivo listo para análisis: {Path(file).name}", "success")
    
    def show_drag_drop_overlay(self, show: bool):
        """Mostrar/ocultar overlay de arrastrar y soltar mejorado"""
        if hasattr(self, 'drag_overlay'):
            if show:
                self.drag_overlay.show()
            else:
                self.drag_overlay.hide()
        elif show:
            self.drag_overlay = QLabel("📂 Suelta archivos aquí", self)
            self.drag_overlay.setAlignment(Qt.AlignCenter)
            self.drag_overlay.setStyleSheet("""
                QLabel {
                    background-color: rgba(66, 153, 225, 0.9);
                    color: white;
                    font-size: 24px;
                    font-weight: bold;
                    border: 3px dashed white;
                    border-radius: 15px;
                    padding: 40px;
                }
            """)
            self.drag_overlay.setGeometry(self.rect())
            
            # Efecto de sombra
            shadow = QGraphicsDropShadowEffect()
            shadow.setBlurRadius(30)
            shadow.setColor(QColor(0, 0, 0, 200))
            shadow.setOffset(0, 0)
            self.drag_overlay.setGraphicsEffect(shadow)
            
            self.drag_overlay.show()
            
            # Animación de pulso
            self.animation_manager.pulse_widget(self.drag_overlay, 1000, scale=1.05)
    
    # ====================
    # MÉTODOS PÚBLICOS MEJORADOS
    # ====================
    
    def start_streaming(self):
        """Iniciar streaming de respuesta mejorado"""
        self.is_streaming = True
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Progress bar indeterminada
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid #4299e1;
                border-radius: 5px;
                text-align: center;
                background-color: #2d3748;
            }
            QProgressBar::chunk {
                background-color: qlineargradient(
                    spread:pad, x1:0, y1:0, x2:1, y2:0,
                    stop:0 #4299e1, stop:1 #38a169
                );
                border-radius: 3px;
            }
        """)
    
    def stop_streaming(self):
        """Detener streaming de respuesta"""
        self.is_streaming = False
        self.progress_bar.setVisible(False)
    
    def get_current_context(self) -> List[Dict]:
        """Obtener contexto actual para la IA mejorado"""
        messages = []
        
        if self.current_conversation_id:
            messages = self.db.get_conversation_messages(self.current_conversation_id, limit=10)
        
        # Añadir contexto del sistema
        system_message = {
            "role": "system",
            "content": self.get_system_prompt()
        }
        
        # Añadir contexto de conocimiento si está disponible
        if self.knowledge_base_widget.has_context():
            knowledge_context = self.knowledge_base_widget.get_relevant_context(
                self.get_last_user_message()
            )
            if knowledge_context:
                system_message["content"] += f"\n\nContexto relevante:\n{knowledge_context}"
        
        return [system_message] + messages
    
    def get_system_prompt(self) -> str:
        """Obtener prompt del sistema mejorado"""
        capabilities = []
        
        if self.voice_button.isChecked():
            capabilities.append("Voz activa")
        if self.vision_button.isChecked():
            capabilities.append("Visión activa")
        if self.search_button.isChecked():
            capabilities.append("Búsqueda web activa")
        
        plugins = self.mcp_manager.get_active_plugins()
        if plugins:
            capabilities.append(f"Plugins activos: {', '.join(plugins)}")
        
        capabilities_text = "\n".join([f"- {cap}" for cap in capabilities])
        
        return f"""
        Eres Drago-Hub, un asistente de IA local, privado y multimodal.
        
        INFORMACIÓN DEL SISTEMA:
        - Modelo: {self.current_model}
        - Usuario: {self.current_profile}
        - Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        - Hora local: {datetime.now().strftime('%H:%M')}
        
        CARACTERÍSTICAS DISPONIBLES:
        {capabilities_text}
        
        INSTRUCCIONES:
        1. Sé conciso pero completo en tus respuestas
        2. Usa markdown para formatear cuando sea apropiado
        3. Resalta código con bloques de código
        4. Usa emojis moderadamente para hacer la conversación amigable
        5. Si no sabes algo, admítelo honestamente
        6. Mantén un tono amigable, profesional y servicial
        7. Ofrece múltiples soluciones cuando sea posible
        8. Pide clarificación si algo no está claro
        
        ESTILO DE RESPUESTA:
        - Comienza con un saludo amigable si es el primer mensaje
        - Estructura respuestas largas con encabezados
        - Usa listas para pasos o elementos múltiples
        - Incluye ejemplos prácticos cuando sea útil
        - Termina preguntando si necesitas más ayuda
        
        NOTA: Todos los datos se mantienen localmente. El usuario valora su privacidad.
        """
    
    def get_last_user_message(self) -> str:
        """Obtener el último mensaje del usuario"""
        if self.current_conversation_id:
            messages = self.db.get_conversation_messages(self.current_conversation_id, limit=1)
            for msg in reversed(messages):
                if msg['role'] == 'user':
                    return msg['content']
        return ""
    
    # ====================
    # MÉTODOS ADICIONALES NUEVOS
    # ====================
    
    def create_branch(self):
        """Crear una nueva rama de conversación"""
        if not self.current_conversation_id:
            self.show_notification("Primero crea o carga una conversación", "warning")
            return
        
        # Crear diálogo para nombre de rama
        name, ok = QInputDialog.getText(
            self,
            "Crear Rama",
            "Nombre de la rama:",
            text=f"Rama {datetime.now().strftime('%H:%M:%S')}"
        )
        
        if ok and name:
            branch_id = self.db.create_branch(self.current_conversation_id, name)
            self.branch_widget.add_branch(branch_id, name)
            self.show_notification(f"Rama creada: {name}", "success")
    
    def capture_screen(self):
        """Capturar pantalla"""
        screenshot = self.screenshot_tool.capture()
        if screenshot:
            self.vision_widget.load_image_from_data(screenshot)
            self.show_notification("Captura de pantalla tomada", "success")
    
    def open_command_palette(self):
        """Abrir paleta de comandos"""
        palette = CommandPalette(self)
        palette.command_selected.connect(self.handle_command_palette)
        palette.show()
    
    def handle_command_palette(self, command: str):
        """Manejar comando de la paleta"""
        if command.startswith("model:"):
            model = command.split(":")[1]
            self.on_model_changed(model)
        elif command.startswith("theme:"):
            theme = command.split(":")[1]
            self.config.set("theme", theme)
            self.apply_theme()
        elif command == "new_conversation":
            self.new_conversation()
        elif command == "export_chat":
            self.export_chat()
    
    def handle_voice_command(self, command: str):
        """Manejar comando de voz"""
        commands = {
            "nueva conversación": self.new_conversation,
            "activar voz": lambda: self.toggle_voice(True),
            "desactivar voz": lambda: self.toggle_voice(False),
            "pantalla completa": self.toggle_fullscreen,
            "capturar pantalla": self.capture_screen,
            "abrir configuración": self.open_settings,
            "cerrar aplicación": self.close
        }
        
        for cmd, action in commands.items():
            if cmd in command.lower():
                action()
                self.show_notification(f"Comando ejecutado: {cmd}", "success")
                return
        
        # Si no es un comando especial, enviar como mensaje
        self.chat_widget.set_input_text(command)
    
    def is_image_file(self, file_path: str) -> bool:
        """Verificar si el archivo es una imagen"""
        image_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp', '.svg', '.tiff'}
        return Path(file_path).suffix.lower() in image_extensions
    
    def create_toolbar_action(self, icon_path: str, tooltip: str, callback, shortcut: str = None):
        """Crear acción para barra de herramientas"""
        action = QAction(QIcon(icon_path), tooltip, self)
        action.triggered.connect(callback)
        if shortcut:
            action.setShortcut(shortcut)
        return action
    
    def handle_command(self, command: str):
        """Manejar comandos especiales"""
        commands = {
            "/clear": self.chat_widget.clear,
            "/help": self.show_help,
            "/stats": self.show_stats,
            "/models": self.open_model_manager,
            "/plugins": self.open_plugin_manager,
            "/profile": self.open_profile_manager,
            "/settings": self.open_settings,
            "/voice": lambda: self.toggle_voice(True),
            "/vision": lambda: self.toggle_vision(True),
            "/search": lambda: self.toggle_web_search(True),
            "/fullscreen": self.toggle_fullscreen,
            "/export": self.export_chat,
            "/branch": self.create_branch,
            "/cot": lambda: self.toggle_cot_view(True),
            "/screenshot": self.capture_screen
        }
        
        cmd = command.split()[0].lower()
        if cmd in commands:
            commands[cmd]()
            self.show_notification(f"Comando ejecutado: {cmd}", "info")
        else:
            self.show_notification(f"Comando no reconocido: {cmd}", "warning")
    
    def show_help(self):
        """Mostrar ayuda de comandos"""
        help_text = """
        # 📚 Comandos disponibles:
        
        ## 🤖 Conversación
        - `/clear` - Limpiar chat actual
        - `/branch` - Crear nueva rama
        - `/export` - Exportar conversación
        
        ## ⚙️ Configuración
        - `/settings` - Abrir configuración
        - `/profile` - Gestionar perfiles
        - `/models` - Gestionar modelos
        - `/plugins` - Gestionar plugins
        
        ## 🎨 Funciones
        - `/voice` - Activar voz
        - `/vision` - Activar visión
        - `/search` - Activar búsqueda web
        - `/cot` - Mostrar razonamiento
        - `/screenshot` - Capturar pantalla
        
        ## 🖥️ Sistema
        - `/fullscreen` - Pantalla completa
        - `/stats` - Mostrar estadísticas
        - `/help` - Mostrar esta ayuda
        
        **Tip:** También puedes usar la paleta de comandos (Ctrl+P)
        """
        
        self.chat_widget.add_system_message(help_text)
    
    def show_stats(self):
        """Mostrar estadísticas del sistema"""
        stats = self.ollama.get_stats()
        memory = psutil.virtual_memory()
        cpu = psutil.cpu_percent()
        
        stats_text = f"""
        # 📊 Estadísticas del Sistema
        
        ## 🤖 Ollama
        - Total peticiones: {stats.get('total_requests', 0)}
        - Peticiones exitosas: {stats.get('successful_requests', 0)}
        - Tokens generados: {stats.get('total_tokens', 0)}
        - Tiempo promedio: {stats.get('avg_response_time', 0):.2f}s
        
        ## 💻 Sistema
        - CPU: {cpu}%
        - RAM: {memory.percent}% ({memory.used // (1024**3)}GB/{memory.total // (1024**3)}GB)
        - Almacenamiento: {psutil.disk_usage('/').percent}%
        
        ## 🗣️ Voz
        - Estado: {'🟢 Activo' if self.is_voice_active else '🔴 Inactivo'}
        - Comandos procesados: {self.voice_command_processor.command_count}
        
        ## 📁 Base de datos
        - Conversaciones: {len(self.db.get_all_conversations())}
        - Mensajes totales: {self.db.get_total_messages()}
        """
        
        self.chat_widget.add_system_message(stats_text)