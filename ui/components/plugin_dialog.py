from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QWidget,
    QLabel, QListWidget, QListWidgetItem, QPushButton,
    QTextEdit, QGroupBox, QFormLayout, QCheckBox,
    QMessageBox, QTabWidget, QTreeWidget, QTreeWidgetItem,
    QHeaderView, QProgressBar, QLineEdit
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QFont, QIcon, QColor

class PluginsDialog(QDialog):
    """Diálogo de gestión de plugins"""
    
    plugin_toggled = Signal(str, bool)  # plugin_id, enabled
    plugin_installed = Signal(str)      # plugin_id
    plugin_removed = Signal(str)        # plugin_id
    
    def __init__(self, plugin_manager, parent=None):
        super().__init__(parent)
        self.plugin_manager = plugin_manager
        
        self.setWindowTitle("Gestión de Plugins")
        self.setMinimumSize(900, 600)
        
        self.setup_ui()
        self.load_plugins()
    
    def setup_ui(self):
        """Configurar interfaz del diálogo"""
        layout = QVBoxLayout(self)
        
        # Pestañas
        self.tabs = QTabWidget()
        
        # Pestaña de plugins instalados
        self.installed_tab = self.create_installed_tab()
        self.tabs.addTab(self.installed_tab, "Instalados")
        
        # Pestaña de descubrir plugins
        self.discover_tab = self.create_discover_tab()
        self.tabs.addTab(self.discover_tab, "Descubrir")
        
        # Pestaña de configuración
        self.settings_tab = self.create_settings_tab()
        self.tabs.addTab(self.settings_tab, "Configuración")
        
        layout.addWidget(self.tabs)
        
        # Botones
        button_layout = QHBoxLayout()
        
        self.refresh_btn = QPushButton("🔄 Actualizar")
        self.refresh_btn.clicked.connect(self.refresh_plugins)
        
        self.install_btn = QPushButton("📦 Instalar plugin...")
        self.install_btn.clicked.connect(self.install_plugin)
        
        button_layout.addWidget(self.refresh_btn)
        button_layout.addWidget(self.install_btn)
        button_layout.addStretch()
        
        self.close_btn = QPushButton("Cerrar")
        self.close_btn.clicked.connect(self.accept)
        
        button_layout.addWidget(self.close_btn)
        
        layout.addLayout(button_layout)
    
    def create_installed_tab(self):
        """Crear pestaña de plugins instalados"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Lista de plugins
        self.plugins_list = QTreeWidget()
        self.plugins_list.setHeaderLabels(["Plugin", "Estado", "Versión", "Autor"])
        self.plugins_list.setColumnWidth(0, 200)
        self.plugins_list.setColumnWidth(1, 100)
        self.plugins_list.setColumnWidth(2, 80)
        self.plugins_list.header().setStretchLastSection(True)
        
        # Detalles del plugin seleccionado
        details_group = QGroupBox("Detalles del plugin")
        details_layout = QVBoxLayout()
        
        self.plugin_name_label = QLabel()
        self.plugin_name_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        
        self.plugin_description = QTextEdit()
        self.plugin_description.setReadOnly(True)
        self.plugin_description.setMaximumHeight(100)
        
        self.plugin_author = QLabel()
        self.plugin_version = QLabel()
        self.plugin_status = QLabel()
        
        details_layout.addWidget(self.plugin_name_label)
        details_layout.addWidget(self.plugin_description)
        details_layout.addWidget(self.plugin_author)
        details_layout.addWidget(self.plugin_version)
        details_layout.addWidget(self.plugin_status)
        
        # Botones de acción
        action_layout = QHBoxLayout()
        
        self.enable_btn = QPushButton("Activar")
        self.enable_btn.clicked.connect(self.toggle_plugin)
        
        self.disable_btn = QPushButton("Desactivar")
        self.disable_btn.clicked.connect(self.toggle_plugin)
        
        self.configure_btn = QPushButton("Configurar")
        self.configure_btn.clicked.connect(self.configure_plugin)
        
        self.remove_btn = QPushButton("Eliminar")
        self.remove_btn.clicked.connect(self.remove_plugin)
        
        action_layout.addWidget(self.enable_btn)
        action_layout.addWidget(self.disable_btn)
        action_layout.addWidget(self.configure_btn)
        action_layout.addWidget(self.remove_btn)
        
        details_layout.addLayout(action_layout)
        details_group.setLayout(details_layout)
        
        layout.addWidget(self.plugins_list, 70)
        layout.addWidget(details_group, 30)
        
        # Conectar selección
        self.plugins_list.itemClicked.connect(self.on_plugin_selected)
        
        return widget
    
    def create_discover_tab(self):
        """Crear pestaña de descubrir plugins"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Lista de plugins disponibles
        self.available_list = QTreeWidget()
        self.available_list.setHeaderLabels(["Plugin", "Valoración", "Descargas", "Autor"])
        
        # Barra de búsqueda
        search_layout = QHBoxLayout()
        search_layout.addWidget(QLabel("Buscar:"))
        
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Buscar plugins...")
        search_layout.addWidget(self.search_edit)
        
        self.search_btn = QPushButton("🔍 Buscar")
        self.search_btn.clicked.connect(self.search_plugins)
        search_layout.addWidget(self.search_btn)
        
        layout.addLayout(search_layout)
        layout.addWidget(self.available_list)
        
        # Botón de instalación
        install_layout = QHBoxLayout()
        install_layout.addStretch()
        
        self.install_selected_btn = QPushButton("📥 Instalar seleccionado")
        self.install_selected_btn.clicked.connect(self.install_selected_plugin)
        install_layout.addWidget(self.install_selected_btn)
        
        layout.addLayout(install_layout)
        
        return widget
    
    def create_settings_tab(self):
        """Crear pestaña de configuración de plugins"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Configuración general
        general_group = QGroupBox("Configuración general")
        general_form = QFormLayout()
        
        self.auto_update_check = QCheckBox("Actualizar automáticamente")
        general_form.addRow(self.auto_update_check)
        
        self.safe_mode_check = QCheckBox("Modo seguro")
        general_form.addRow(self.safe_mode_check)
        
        general_group.setLayout(general_form)
        layout.addWidget(general_group)
        
        # Directorio de plugins
        dir_group = QGroupBox("Directorios")
        dir_form = QFormLayout()
        
        self.plugins_dir_label = QLabel()
        dir_form.addRow("Directorio de plugins:", self.plugins_dir_label)
        
        self.change_dir_btn = QPushButton("Cambiar directorio...")
        self.change_dir_btn.clicked.connect(self.change_plugins_dir)
        dir_form.addRow("", self.change_dir_btn)
        
        dir_group.setLayout(dir_form)
        layout.addWidget(dir_group)
        
        # Estadísticas
        stats_group = QGroupBox("Estadísticas")
        stats_form = QFormLayout()
        
        self.total_plugins_label = QLabel("0")
        stats_form.addRow("Total de plugins:", self.total_plugins_label)
        
        self.enabled_plugins_label = QLabel("0")
        stats_form.addRow("Plugins activados:", self.enabled_plugins_label)
        
        stats_group.setLayout(stats_form)
        layout.addWidget(stats_group)
        
        layout.addStretch()
        return widget
    
    def load_plugins(self):
        """Cargar lista de plugins"""
        self.plugins_list.clear()
        
        # Obtener plugins del gestor
        plugin_info_list = self.plugin_manager.get_all_plugins()
        
        for plugin_info in plugin_info_list:
            item = QTreeWidgetItem(self.plugins_list)
            item.setText(0, plugin_info["name"])
            item.setText(1, "✅ Activado" if plugin_info["enabled"] else "❌ Desactivado")
            item.setText(2, plugin_info.get("version", "1.0.0"))
            item.setText(3, plugin_info.get("author", "Desconocido"))
            
            # Guardar datos del plugin en el item
            item.setData(0, Qt.UserRole, plugin_info)
            
            # Color según estado
            if plugin_info["enabled"]:
                item.setForeground(1, QColor("#44ff44"))
            else:
                item.setForeground(1, QColor("#ff4444"))
        
        # Actualizar estadísticas
        self.update_statistics()
    
    def update_statistics(self):
        """Actualizar estadísticas"""
        total = self.plugins_list.topLevelItemCount()
        enabled = 0
        
        for i in range(total):
            item = self.plugins_list.topLevelItem(i)
            if "✅" in item.text(1):
                enabled += 1
        
        self.total_plugins_label.setText(str(total))
        self.enabled_plugins_label.setText(str(enabled))
    
    def on_plugin_selected(self, item, column):
        """Manejar selección de plugin"""
        plugin_info = item.data(0, Qt.UserRole)
        
        if plugin_info:
            self.plugin_name_label.setText(plugin_info["name"])
            self.plugin_description.setText(plugin_info.get("description", "Sin descripción"))
            self.plugin_author.setText(f"Autor: {plugin_info.get('author', 'Desconocido')}")
            self.plugin_version.setText(f"Versión: {plugin_info.get('version', '1.0.0')}")
            self.plugin_status.setText(f"Estado: {'Activado' if plugin_info['enabled'] else 'Desactivado'}")
            
            # Actualizar botones según estado
            self.enable_btn.setVisible(not plugin_info["enabled"])
            self.disable_btn.setVisible(plugin_info["enabled"])
    
    def toggle_plugin(self):
        """Activar/desactivar plugin"""
        current_item = self.plugins_list.currentItem()
        if not current_item:
            return
        
        plugin_info = current_item.data(0, Qt.UserRole)
        if not plugin_info:
            return
        
        plugin_id = plugin_info["id"]
        currently_enabled = plugin_info["enabled"]
        
        if currently_enabled:
            # Desactivar
            self.plugin_manager.disable_plugin(plugin_id)
            current_item.setText(1, "❌ Desactivado")
            current_item.setForeground(1, QColor("#ff4444"))
        else:
            # Activar
            self.plugin_manager.enable_plugin(plugin_id)
            current_item.setText(1, "✅ Activado")
            current_item.setForeground(1, QColor("#44ff44"))
        
        # Actualizar datos
        plugin_info["enabled"] = not currently_enabled
        current_item.setData(0, Qt.UserRole, plugin_info)
        
        # Emitir señal
        self.plugin_toggled.emit(plugin_id, not currently_enabled)
        
        # Actualizar detalles
        self.on_plugin_selected(current_item, 0)
        self.update_statistics()
    
    def configure_plugin(self):
        """Configurar plugin"""
        current_item = self.plugins_list.currentItem()
        if not current_item:
            return
        
        plugin_info = current_item.data(0, Qt.UserRole)
        if not plugin_info:
            return
        
        # Aquí abrirías un diálogo de configuración específico del plugin
        QMessageBox.information(self, "Configuración", 
                              f"Configuración de {plugin_info['name']}\n\n"
                              "Esta funcionalidad estará disponible en una futura versión.")
    
    def remove_plugin(self):
        """Eliminar plugin"""
        current_item = self.plugins_list.currentItem()
        if not current_item:
            return
        
        plugin_info = current_item.data(0, Qt.UserRole)
        if not plugin_info:
            return
        
        reply = QMessageBox.question(
            self, "Eliminar plugin",
            f"¿Estás seguro de que quieres eliminar el plugin '{plugin_info['name']}'?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            plugin_id = plugin_info["id"]
            
            # Eliminar del gestor
            self.plugin_manager.unload_plugin(plugin_id)
            
            # Eliminar de la lista
            index = self.plugins_list.indexOfTopLevelItem(current_item)
            self.plugins_list.takeTopLevelItem(index)
            
            # Emitir señal
            self.plugin_removed.emit(plugin_id)
            
            # Actualizar estadísticas
            self.update_statistics()
            
            QMessageBox.information(self, "Plugin eliminado", 
                                  f"El plugin '{plugin_info['name']}' ha sido eliminado.")
    
    def refresh_plugins(self):
        """Actualizar lista de plugins"""
        # Escanear nuevos plugins
        self.plugin_manager.scan_plugins()
        
        # Recargar lista
        self.load_plugins()
        
        QMessageBox.information(self, "Actualizado", 
                              "Lista de plugins actualizada.")
    
    def install_plugin(self):
        """Instalar nuevo plugin"""
        # Aquí implementarías la instalación desde URL o archivo
        QMessageBox.information(self, "Instalar plugin", 
                              "Esta funcionalidad estará disponible en una futura versión.")
    
    def search_plugins(self):
        """Buscar plugins disponibles"""
        query = self.search_edit.text().strip()
        
        if not query:
            return
        
        # Aquí implementarías la búsqueda en un repositorio
        QMessageBox.information(self, "Búsqueda", 
                              f"Buscando plugins: '{query}'\n\n"
                              "Esta funcionalidad estará disponible en una futura versión.")
    
    def install_selected_plugin(self):
        """Instalar plugin seleccionado"""
        current_item = self.available_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "Selección requerida", 
                              "Por favor, selecciona un plugin para instalar.")
            return
        
        # Aquí implementarías la instalación
        plugin_name = current_item.text(0)
        QMessageBox.information(self, "Instalación", 
                              f"Instalando plugin: {plugin_name}\n\n"
                              "Esta funcionalidad estará disponible en una futura versión.")
    
    def change_plugins_dir(self):
        """Cambiar directorio de plugins"""
        QMessageBox.information(self, "Cambiar directorio", 
                              "Esta funcionalidad estará disponible en una futura versión.")