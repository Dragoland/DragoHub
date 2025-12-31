#!/usr/bin/env python3
"""
Drago-Hub - Gestor de Plugins MCP
"""

import json
import asyncio
from typing import List, Dict, Optional
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget,
    QListWidgetItem, QPushButton, QLabel, QTextEdit,
    QGroupBox, QFormLayout, QCheckBox, QLineEdit,
    QSpinBox, QComboBox, QTreeWidget, QTreeWidgetItem,
    QTabWidget, QSplitter, QScrollArea, QFrame,
    QMessageBox, QInputDialog, QFileDialog, QDialog,
    QProgressBar, QProgressDialog, QMenu, QDialogButtonBox
)
from PySide6.QtCore import (
    Qt, Signal, Slot, QTimer, QThread, pyqtSignal,
    QSize, QUrl, QMimeData
)
from PySide6.QtGui import (
    QIcon, QFont, QColor, QDesktopServices,
    QAction, QShortcut, QTextCursor, QSyntaxHighlighter
)

from core.mcp_manager import MCPManager, PluginInfo
from config import ConfigManager

class PluginCard(QFrame):
    """Tarjeta de plugin individual"""
    
    def __init__(self, plugin_info: PluginInfo, parent=None):
        super().__init__(parent)
        self.plugin_info = plugin_info
        
        self.setObjectName("pluginCard")
        self.setStyleSheet("""
            QFrame#pluginCard {
                background: #2d2d30;
                border: 1px solid #3e3e42;
                border-radius: 8px;
                padding: 15px;
            }
            QFrame#pluginCard:hover {
                border-color: #007acc;
                background: #323234;
            }
        """)
        
        self.init_ui()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        
        # Cabecera
        header_layout = QHBoxLayout()
        
        # Icono y nombre
        icon_label = QLabel()
        icon_label.setPixmap(QIcon("assets/icons/plugin.png").pixmap(24, 24))
        header_layout.addWidget(icon_label)
        
        name_label = QLabel(self.plugin_info.name)
        name_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        header_layout.addWidget(name_label)
        
        header_layout.addStretch()
        
        # Estado
        self.status_indicator = QLabel("●")
        self.status_indicator.setStyleSheet(
            f"color: {'#4CAF50' if self.plugin_info.enabled else '#F44336'};"
            "font-size: 16px;"
        )
        header_layout.addWidget(self.status_indicator)
        
        layout.addLayout(header_layout)
        
        # Descripción
        if self.plugin_info.description:
            desc_label = QLabel(self.plugin_info.description)
            desc_label.setWordWrap(True)
            desc_label.setStyleSheet("color: #aaa; font-size: 12px; margin-top: 5px;")
            layout.addWidget(desc_label)
        
        # Metadatos
        meta_layout = QHBoxLayout()
        
        if self.plugin_info.version:
            version_label = QLabel(f"v{self.plugin_info.version}")
            version_label.setStyleSheet("color: #888; font-size: 11px;")
            meta_layout.addWidget(version_label)
        
        meta_layout.addStretch()
        
        if self.plugin_info.author:
            author_label = QLabel(f"por {self.plugin_info.author}")
            author_label.setStyleSheet("color: #888; font-size: 11px;")
            meta_layout.addWidget(author_label)
        
        layout.addLayout(meta_layout)
        
        # Botones de acción
        self.create_action_buttons(layout)
    
    def create_action_buttons(self, layout: QVBoxLayout):
        """Crear botones de acción"""
        button_layout = QHBoxLayout()
        
        # Botón habilitar/deshabilitar
        self.toggle_btn = QPushButton(
            "Deshabilitar" if self.plugin_info.enabled else "Habilitar"
        )
        self.toggle_btn.setStyleSheet("""
            QPushButton {
                background: #007acc;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 5px 10px;
                font-size: 12px;
            }
            QPushButton:hover {
                background: #005a9e;
            }
        """)
        self.toggle_btn.clicked.connect(self.toggle_plugin)
        button_layout.addWidget(self.toggle_btn)
        
        # Botón configuración
        config_btn = QPushButton("Configurar")
        config_btn.setStyleSheet("""
            QPushButton {
                background: #555;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 5px 10px;
                font-size: 12px;
            }
            QPushButton:hover {
                background: #666;
            }
        """)
        config_btn.clicked.connect(self.configure_plugin)
        button_layout.addWidget(config_btn)
        
        button_layout.addStretch()
        
        # Botón eliminar
        delete_btn = QPushButton("Eliminar")
        delete_btn.setStyleSheet("""
            QPushButton {
                background: #f44336;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 5px 10px;
                font-size: 12px;
            }
            QPushButton:hover {
                background: #d32f2f;
            }
        """)
        delete_btn.clicked.connect(self.delete_plugin)
        button_layout.addWidget(delete_btn)
        
        layout.addLayout(button_layout)
    
    @Slot()
    def toggle_plugin(self):
        """Alternar estado del plugin"""
        self.plugin_info.enabled = not self.plugin_info.enabled
        self.status_indicator.setStyleSheet(
            f"color: {'#4CAF50' if self.plugin_info.enabled else '#F44336'};"
            "font-size: 16px;"
        )
        self.toggle_btn.setText(
            "Deshabilitar" if self.plugin_info.enabled else "Habilitar"
        )
        
        # Emitir señal
        if hasattr(self.parent(), 'plugin_toggled'):
            self.parent().plugin_toggled.emit(
                self.plugin_info.name,
                self.plugin_info.enabled
            )
    
    @Slot()
    def configure_plugin(self):
        """Configurar plugin"""
        dialog = PluginConfigDialog(self.plugin_info, self)
        if dialog.exec():
            # Guardar configuración
            self.plugin_info.config = dialog.get_config()
    
    @Slot()
    def delete_plugin(self):
        """Eliminar plugin"""
        reply = QMessageBox.question(
            self,
            "Eliminar plugin",
            f"¿Eliminar el plugin '{self.plugin_info.name}'?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # Emitir señal
            if hasattr(self.parent(), 'plugin_deleted'):
                self.parent().plugin_deleted.emit(self.plugin_info.name)
            
            # Eliminar widget
            self.deleteLater()

class PluginConfigDialog(QDialog):
    """Diálogo de configuración de plugin"""
    
    def __init__(self, plugin_info: PluginInfo, parent=None):
        super().__init__(parent)
        self.plugin_info = plugin_info
        
        self.setWindowTitle(f"Configurar {plugin_info.name}")
        self.resize(500, 400)
        
        self.init_ui()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        
        # Formulario de configuración
        form_layout = QFormLayout()
        
        # Campos según tipo de plugin
        if self.plugin_info.config_schema:
            for field_name, field_schema in self.plugin_info.config_schema.items():
                widget = self.create_config_widget(field_name, field_schema)
                form_layout.addRow(field_schema.get('label', field_name), widget)
        
        layout.addLayout(form_layout)
        
        # Botones
        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
    
    def create_config_widget(self, field_name: str, schema: Dict):
        """Crear widget de configuración según esquema"""
        field_type = schema.get('type', 'string')
        default_value = schema.get('default', '')
        current_value = self.plugin_info.config.get(field_name, default_value)
        
        if field_type == 'boolean':
            widget = QCheckBox()
            widget.setChecked(bool(current_value))
            return widget
        elif field_type == 'integer':
            widget = QSpinBox()
            widget.setRange(
                schema.get('minimum', 0),
                schema.get('maximum', 100)
            )
            widget.setValue(int(current_value))
            return widget
        elif field_type == 'enum':
            widget = QComboBox()
            widget.addItems(schema.get('enum', []))
            widget.setCurrentText(str(current_value))
            return widget
        else:  # string
            widget = QLineEdit()
            widget.setText(str(current_value))
            if schema.get('secret', False):
                widget.setEchoMode(QLineEdit.Password)
            return widget
    
    def get_config(self) -> Dict:
        """Obtener configuración del diálogo"""
        config = {}
        
        if self.plugin_info.config_schema:
            for field_name, field_schema in self.plugin_info.config_schema.items():
                widget = self.sender().layout().itemAt(
                    self.plugin_info.config_schema.keys().index(field_name)
                ).widget()
                
                if isinstance(widget, QCheckBox):
                    config[field_name] = widget.isChecked()
                elif isinstance(widget, QSpinBox):
                    config[field_name] = widget.value()
                elif isinstance(widget, QComboBox):
                    config[field_name] = widget.currentText()
                else:  # QLineEdit
                    config[field_name] = widget.text()
        
        return config

class PluginStoreBrowser(QWidget):
    """Navegador de tienda de plugins"""
    
    plugin_install_requested = Signal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.plugins = []
        
        self.init_ui()
        self.load_plugin_store()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        
        # Barra de búsqueda
        search_layout = QHBoxLayout()
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar plugins...")
        self.search_input.textChanged.connect(self.filter_plugins)
        search_layout.addWidget(self.search_input)
        
        category_combo = QComboBox()
        category_combo.addItems(["Todos", "Utilidades", "Productividad", "IA", "Desarrollo"])
        category_combo.currentTextChanged.connect(self.filter_by_category)
        search_layout.addWidget(category_combo)
        
        layout.addLayout(search_layout)
        
        # Lista de plugins
        self.plugin_list = QListWidget()
        self.plugin_list.setViewMode(QListWidget.IconMode)
        self.plugin_list.setResizeMode(QListWidget.Adjust)
        self.plugin_list.setGridSize(QSize(200, 200))
        self.plugin_list.setSpacing(10)
        layout.addWidget(self.plugin_list)
    
    def load_plugin_store(self):
        """Cargar tienda de plugins"""
        # Plugins de ejemplo
        sample_plugins = [
            {
                "name": "Búsqueda Web",
                "description": "Búsqueda en internet en tiempo real",
                "version": "1.0.0",
                "author": "Drago-Hub",
                "category": "Utilidades"
            },
            {
                "name": "Calculadora Avanzada",
                "description": "Calculadora científica y de programación",
                "version": "1.2.0",
                "author": "Drago-Hub",
                "category": "Utilidades"
            },
            {
                "name": "GitHub Integración",
                "description": "Accede a tus repositorios de GitHub",
                "version": "2.1.0",
                "author": "GitHub",
                "category": "Desarrollo"
            },
            {
                "name": "Clima",
                "description": "Información meteorológica en tiempo real",
                "version": "1.0.0",
                "author": "OpenWeather",
                "category": "Utilidades"
            },
            {
                "name": "Traductor",
                "description": "Traducción en tiempo real con DeepL",
                "version": "1.5.0",
                "author": "DeepL",
                "category": "Productividad"
            },
            {
                "name": "Notion",
                "description": "Integración con Notion",
                "version": "1.0.0",
                "author": "Notion",
                "category": "Productividad"
            }
        ]
        
        self.plugins = sample_plugins
        self.display_plugins(sample_plugins)
    
    def display_plugins(self, plugins: List[Dict]):
        """Mostrar plugins en la lista"""
        self.plugin_list.clear()
        
        for plugin in plugins:
            item = QListWidgetItem()
            item.setData(Qt.UserRole, plugin)
            
            # Crear widget personalizado
            widget = QWidget()
            layout = QVBoxLayout(widget)
            
            # Nombre
            name_label = QLabel(plugin["name"])
            name_label.setAlignment(Qt.AlignCenter)
            name_label.setStyleSheet("font-weight: bold;")
            layout.addWidget(name_label)
            
            # Descripción
            desc_label = QLabel(plugin["description"])
            desc_label.setWordWrap(True)
            desc_label.setAlignment(Qt.AlignCenter)
            desc_label.setStyleSheet("color: #888; font-size: 12px;")
            layout.addWidget(desc_label)
            
            # Botón instalar
            install_btn = QPushButton("Instalar")
            install_btn.clicked.connect(
                lambda checked, p=plugin["name"]: self.install_plugin(p)
            )
            layout.addWidget(install_btn)
            
            item.setSizeHint(widget.sizeHint())
            self.plugin_list.addItem(item)
            self.plugin_list.setItemWidget(item, widget)
    
    def filter_plugins(self):
        """Filtrar plugins por búsqueda"""
        query = self.search_input.text().lower()
        filtered = [
            p for p in self.plugins
            if query in p["name"].lower() or query in p["description"].lower()
        ]
        self.display_plugins(filtered)
    
    def filter_by_category(self, category: str):
        """Filtrar plugins por categoría"""
        if category == "Todos":
            self.display_plugins(self.plugins)
        else:
            filtered = [p for p in self.plugins if p.get("category") == category]
            self.display_plugins(filtered)
    
    def install_plugin(self, plugin_name: str):
        """Instalar plugin"""
        reply = QMessageBox.question(
            self,
            "Instalar plugin",
            f"¿Instalar el plugin '{plugin_name}'?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.plugin_install_requested.emit(plugin_name)

class PluginManagerWidget(QWidget):
    """Widget principal del gestor de plugins"""
    
    plugin_toggled = Signal(str, bool)
    plugin_installed = Signal(str)
    plugin_deleted = Signal(str)
    
    def __init__(self, config: ConfigManager, mcp_manager: MCPManager, parent=None):
        super().__init__(parent)
        
        self.config = config
        self.mcp_manager = mcp_manager
        self.plugins = []
        
        self.init_ui()
        self.load_plugins()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Barra de herramientas
        self.create_toolbar(layout)
        
        # Pestañas
        self.tab_widget = QTabWidget()
        
        # Pestaña de plugins instalados
        self.installed_tab = self.create_installed_tab()
        self.tab_widget.addTab(self.installed_tab, "Instalados")
        
        # Pestaña de tienda
        self.store_tab = PluginStoreBrowser()
        self.store_tab.plugin_install_requested.connect(self.install_plugin)
        self.tab_widget.addTab(self.store_tab, "Tienda")
        
        # Pestaña de configuración MCP
        self.mcp_tab = self.create_mcp_config_tab()
        self.tab_widget.addTab(self.mcp_tab, "Configuración MCP")
        
        layout.addWidget(self.tab_widget)
    
    def create_toolbar(self, layout: QVBoxLayout):
        """Crear barra de herramientas"""
        toolbar = QHBoxLayout()
        
        # Botón refrescar
        refresh_btn = QPushButton("Refrescar")
        refresh_btn.setIcon(QIcon("assets/icons/refresh.png"))
        refresh_btn.clicked.connect(self.refresh_plugins)
        toolbar.addWidget(refresh_btn)
        
        # Botón instalar desde archivo
        install_file_btn = QPushButton("Instalar desde archivo")
        install_file_btn.setIcon(QIcon("assets/icons/upload.png"))
        install_file_btn.clicked.connect(self.install_from_file)
        toolbar.addWidget(install_file_btn)
        
        # Botón instalar desde URL
        install_url_btn = QPushButton("Instalar desde URL")
        install_url_btn.setIcon(QIcon("assets/icons/link.png"))
        install_url_btn.clicked.connect(self.install_from_url)
        toolbar.addWidget(install_url_btn)
        
        toolbar.addStretch()
        
        # Estadísticas
        self.stats_label = QLabel("0 plugins instalados")
        self.stats_label.setStyleSheet("color: #888;")
        toolbar.addWidget(self.stats_label)
        
        layout.addLayout(toolbar)
    
    def create_installed_tab(self) -> QWidget:
        """Crear pestaña de plugins instalados"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Filtros
        filter_layout = QHBoxLayout()
        
        self.filter_input = QLineEdit()
        self.filter_input.setPlaceholderText("Filtrar plugins...")
        self.filter_input.textChanged.connect(self.filter_installed_plugins)
        filter_layout.addWidget(self.filter_input)
        
        self.enabled_filter = QComboBox()
        self.enabled_filter.addItems(["Todos", "Habilitados", "Deshabilitados"])
        self.enabled_filter.currentTextChanged.connect(self.filter_installed_plugins)
        filter_layout.addWidget(self.enabled_filter)
        
        layout.addLayout(filter_layout)
        
        # Área de scroll para plugins
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        
        self.plugins_container = QWidget()
        self.plugins_layout = QVBoxLayout(self.plugins_container)
        self.plugins_layout.addStretch()
        
        scroll_area.setWidget(self.plugins_container)
        layout.addWidget(scroll_area)
        
        return widget
    
    def create_mcp_config_tab(self) -> QWidget:
        """Crear pestaña de configuración MCP"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Configuración del servidor MCP
        server_group = QGroupBox("Servidor MCP")
        server_layout = QFormLayout()
        
        self.mcp_host = QLineEdit(self.config.get("mcp_host", "localhost"))
        server_layout.addRow("Host:", self.mcp_host)
        
        self.mcp_port = QSpinBox()
        self.mcp_port.setRange(1, 65535)
        self.mcp_port.setValue(self.config.get("mcp_port", 3000))
        server_layout.addRow("Puerto:", self.mcp_port)
        
        server_group.setLayout(server_layout)
        layout.addWidget(server_group)
        
        # Configuración avanzada
        advanced_group = QGroupBox("Configuración Avanzada")
        advanced_layout = QFormLayout()
        
        self.auto_start = QCheckBox("Iniciar automáticamente")
        self.auto_start.setChecked(self.config.get("mcp_auto_start", True))
        advanced_layout.addRow(self.auto_start)
        
        self.log_requests = QCheckBox("Registrar solicitudes")
        self.log_requests.setChecked(self.config.get("mcp_log_requests", False))
        advanced_layout.addRow(self.log_requests)
        
        advanced_group.setLayout(advanced_layout)
        layout.addWidget(advanced_group)
        
        layout.addStretch()
        
        # Botones de acción
        button_layout = QHBoxLayout()
        
        save_btn = QPushButton("Guardar Configuración")
        save_btn.clicked.connect(self.save_mcp_config)
        button_layout.addWidget(save_btn)
        
        restart_btn = QPushButton("Reiniciar Servidor")
        restart_btn.clicked.connect(self.restart_mcp_server)
        button_layout.addWidget(restart_btn)
        
        layout.addLayout(button_layout)
        
        return widget
    
    def load_plugins(self):
        """Cargar plugins instalados"""
        self.plugins = self.mcp_manager.get_plugins()
        self.display_plugins(self.plugins)
        self.update_stats()
    
    def display_plugins(self, plugins: List[PluginInfo]):
        """Mostrar plugins en la interfaz"""
        # Limpiar layout
        while self.plugins_layout.count() > 1:
            item = self.plugins_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # Añadir plugins
        for plugin in plugins:
            card = PluginCard(plugin)
            card.plugin_toggled.connect(self.plugin_toggled)
            card.plugin_deleted.connect(self.delete_plugin)
            self.plugins_layout.insertWidget(self.plugins_layout.count() - 1, card)
    
    def filter_installed_plugins(self):
        """Filtrar plugins instalados"""
        query = self.filter_input.text().lower()
        status_filter = self.enabled_filter.currentText()
        
        filtered = []
        for plugin in self.plugins:
            # Filtrar por búsqueda
            if query and query not in plugin.name.lower() and query not in plugin.description.lower():
                continue
            
            # Filtrar por estado
            if status_filter == "Habilitados" and not plugin.enabled:
                continue
            if status_filter == "Deshabilitados" and plugin.enabled:
                continue
            
            filtered.append(plugin)
        
        self.display_plugins(filtered)
    
    def update_stats(self):
        """Actualizar estadísticas"""
        enabled = sum(1 for p in self.plugins if p.enabled)
        total = len(self.plugins)
        self.stats_label.setText(f"{enabled}/{total} plugins habilitados")
    
    @Slot()
    def refresh_plugins(self):
        """Refrescar lista de plugins"""
        self.mcp_manager.refresh_plugins()
        self.load_plugins()
        QMessageBox.information(self, "Plugins", "Lista de plugins actualizada")
    
    @Slot()
    def install_from_file(self):
        """Instalar plugin desde archivo"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar plugin",
            "",
            "Archivos de plugin (*.zip *.tar.gz);;Todos los archivos (*)"
        )
        
        if file_path:
            try:
                plugin_name = self.mcp_manager.install_plugin_from_file(file_path)
                self.plugin_installed.emit(plugin_name)
                self.load_plugins()
                QMessageBox.information(self, "Plugin instalado", f"Plugin '{plugin_name}' instalado correctamente")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo instalar el plugin: {e}")
    
    @Slot()
    def install_from_url(self):
        """Instalar plugin desde URL"""
        url, ok = QInputDialog.getText(
            self,
            "Instalar desde URL",
            "URL del plugin:"
        )
        
        if ok and url:
            try:
                plugin_name = self.mcp_manager.install_plugin_from_url(url)
                self.plugin_installed.emit(plugin_name)
                self.load_plugins()
                QMessageBox.information(self, "Plugin instalado", f"Plugin '{plugin_name}' instalado correctamente")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo instalar el plugin: {e}")
    
    @Slot(str)
    def install_plugin(self, plugin_name: str):
        """Instalar plugin desde la tienda"""
        # Simular instalación
        plugin_info = PluginInfo(
            name=plugin_name,
            description="Plugin instalado desde la tienda",
            version="1.0.0",
            enabled=True,
            config={}
        )
        
        self.mcp_manager.register_plugin(plugin_info)
        self.load_plugins()
        self.plugin_installed.emit(plugin_name)
        
        QMessageBox.information(
            self,
            "Plugin instalado",
            f"Plugin '{plugin_name}' instalado correctamente"
        )
    
    @Slot(str)
    def delete_plugin(self, plugin_name: str):
        """Eliminar plugin"""
        try:
            self.mcp_manager.uninstall_plugin(plugin_name)
            self.load_plugins()
            self.plugin_deleted.emit(plugin_name)
            
            QMessageBox.information(
                self,
                "Plugin eliminado",
                f"Plugin '{plugin_name}' eliminado correctamente"
            )
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo eliminar el plugin: {e}")
    
    @Slot()
    def save_mcp_config(self):
        """Guardar configuración MCP"""
        self.config.set("mcp_host", self.mcp_host.text())
        self.config.set("mcp_port", self.mcp_port.value())
        self.config.set("mcp_auto_start", self.auto_start.isChecked())
        self.config.set("mcp_log_requests", self.log_requests.isChecked())
        
        QMessageBox.information(self, "Configuración", "Configuración MCP guardada")
    
    @Slot()
    def restart_mcp_server(self):
        """Reiniciar servidor MCP"""
        reply = QMessageBox.question(
            self,
            "Reiniciar servidor",
            "¿Reiniciar el servidor MCP? Los plugins se recargarán.",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                self.mcp_manager.restart_server()
                QMessageBox.information(self, "Servidor", "Servidor MCP reiniciado")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo reiniciar el servidor: {e}")