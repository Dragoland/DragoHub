from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem,
    QPushButton, QLabel, QTextEdit, QProgressBar, QGroupBox,
    QScrollArea, QFrame, QDialog, QMessageBox, QLineEdit, QComboBox
)
from PySide6.QtCore import Qt, Signal, Slot
from PySide6.QtGui import QIcon, QPixmap, QFont

class PluginStore(QDialog):
    """Tienda de plugins MCP con instalación 1-click"""
    
    plugin_install_requested = Signal(str)  # plugin_id
    
    def __init__(self, mcp_installer, parent=None):
        super().__init__(parent)
        self.mcp_installer = mcp_installer
        self.setWindowTitle("Tienda de Plugins MCP")
        self.setMinimumSize(800, 600)
        
        self.setup_ui()
        self.load_plugins()
        
        # Conectar señales
        self.mcp_installer.plugin_download_progress.connect(self.on_download_progress)
        self.mcp_installer.plugin_installed.connect(self.on_plugin_installed)
    
    def setup_ui(self):
        """Configurar interfaz"""
        layout = QVBoxLayout(self)
        
        # Barra de búsqueda
        search_bar = QHBoxLayout()
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar plugins...")
        self.search_input.textChanged.connect(self.filter_plugins)
        
        self.combo_category = QComboBox()
        self.combo_category.addItems(["Todos", "Herramientas", "Web", "API", "Sistema", "Utilidades"])
        self.combo_category.currentTextChanged.connect(self.filter_plugins)
        
        search_bar.addWidget(QLabel("Categoría:"))
        search_bar.addWidget(self.combo_category)
        search_bar.addWidget(self.search_input)
        
        layout.addLayout(search_bar)
        
        # Area de plugins
        plugins_area = QHBoxLayout()
        
        # Lista de plugins
        self.plugins_list = QListWidget()
        self.plugins_list.setMinimumWidth(300)
        self.plugins_list.itemClicked.connect(self.on_plugin_selected)
        
        # Detalles del plugin
        details_frame = QFrame()
        details_frame.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
        details_layout = QVBoxLayout(details_frame)
        
        self.plugin_title = QLabel("Selecciona un plugin")
        self.plugin_title.setStyleSheet("font-weight: bold; font-size: 16px;")
        
        self.plugin_author = QLabel("")
        self.plugin_author.setStyleSheet("color: #666; font-size: 12px;")
        
        self.plugin_description = QTextEdit()
        self.plugin_description.setReadOnly(True)
        self.plugin_description.setMaximumHeight(150)
        
        # Información adicional
        info_group = QGroupBox("Información")
        info_layout = QVBoxLayout(info_group)
        
        self.plugin_version = QLabel("Versión: --")
        self.plugin_category = QLabel("Categoría: --")
        self.plugin_status = QLabel("Estado: No instalado")
        
        info_layout.addWidget(self.plugin_version)
        info_layout.addWidget(self.plugin_category)
        info_layout.addWidget(self.plugin_status)
        
        # Botones de acción
        button_layout = QHBoxLayout()
        
        self.btn_install = QPushButton("⬇️ Instalar")
        self.btn_install.clicked.connect(self.install_selected_plugin)
        self.btn_install.setEnabled(False)
        
        self.btn_uninstall = QPushButton("🗑️ Desinstalar")
        self.btn_uninstall.clicked.connect(self.uninstall_selected_plugin)
        self.btn_uninstall.setEnabled(False)
        
        self.btn_refresh = QPushButton("🔄 Actualizar")
        self.btn_refresh.clicked.connect(self.load_plugins)
        
        button_layout.addWidget(self.btn_install)
        button_layout.addWidget(self.btn_uninstall)
        button_layout.addStretch()
        button_layout.addWidget(self.btn_refresh)
        
        # Barra de progreso
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        
        # Ensamblar detalles
        details_layout.addWidget(self.plugin_title)
        details_layout.addWidget(self.plugin_author)
        details_layout.addWidget(QLabel("Descripción:"))
        details_layout.addWidget(self.plugin_description)
        details_layout.addWidget(info_group)
        details_layout.addLayout(button_layout)
        details_layout.addWidget(self.progress_bar)
        details_layout.addStretch()
        
        # Añadir a layout principal
        plugins_area.addWidget(self.plugins_list)
        plugins_area.addWidget(details_frame)
        
        layout.addLayout(plugins_area)
        
        # Barra de estado
        self.status_label = QLabel("Listo")
        self.status_label.setStyleSheet("color: #888; font-size: 11px;")
        layout.addWidget(self.status_label)
    
    def load_plugins(self):
        """Cargar lista de plugins"""
        self.plugins_list.clear()
        self.plugins = self.mcp_installer.get_available_plugins()
        
        for plugin_id, plugin_info in self.plugins.items():
            item = QListWidgetItem(plugin_info["name"])
            item.setData(Qt.UserRole, plugin_id)
            
            # Icono según estado
            if plugin_info.get("installed"):
                item.setIcon(QIcon.fromTheme("emblem-default"))
                item.setText(f"✓ {plugin_info['name']}")
            else:
                item.setIcon(QIcon.fromTheme("download"))
            
            self.plugins_list.addItem(item)
    
    def filter_plugins(self):
        """Filtrar plugins por categoría y búsqueda"""
        search_text = self.search_input.text().lower()
        category = self.combo_category.currentText()
        
        for i in range(self.plugins_list.count()):
            item = self.plugins_list.item(i)
            plugin_id = item.data(Qt.UserRole)
            
            if plugin_id in self.plugins:
                plugin_info = self.plugins[plugin_id]
                
                # Filtrar por categoría
                plugin_category = plugin_info.get("category", "Utilidades")
                category_match = (category == "Todos" or plugin_category == category)
                
                # Filtrar por búsqueda
                search_match = (search_text in plugin_info["name"].lower() or 
                               search_text in plugin_info["description"].lower())
                
                item.setHidden(not (category_match and search_match))
    
    def on_plugin_selected(self, item):
        """Cuando se selecciona un plugin"""
        plugin_id = item.data(Qt.UserRole)
        
        if plugin_id in self.plugins:
            plugin_info = self.plugins[plugin_id]
            
            # Actualizar UI con detalles
            self.plugin_title.setText(plugin_info["name"])
            self.plugin_author.setText(f"por {plugin_info['author']}")
            self.plugin_description.setPlainText(plugin_info["description"])
            self.plugin_version.setText(f"Versión: {plugin_info['version']}")
            self.plugin_category.setText(f"Categoría: {plugin_info.get('category', 'General')}")
            
            # Estado
            if plugin_info.get("installed"):
                self.plugin_status.setText("Estado: ✅ Instalado")
                self.btn_install.setEnabled(False)
                self.btn_uninstall.setEnabled(True)
            else:
                self.plugin_status.setText("Estado: No instalado")
                self.btn_install.setEnabled(True)
                self.btn_uninstall.setEnabled(False)
            
            # Guardar plugin seleccionado
            self.selected_plugin_id = plugin_id
            self.selected_plugin_info = plugin_info
    
    def install_selected_plugin(self):
        """Instalar plugin seleccionado"""
        if hasattr(self, 'selected_plugin_id'):
            self.btn_install.setEnabled(False)
            self.progress_bar.setVisible(True)
            self.status_label.setText(f"Instalando {self.selected_plugin_info['name']}...")
            
            # Instalar plugin
            self.mcp_installer.install_plugin(self.selected_plugin_id)
    
    def uninstall_selected_plugin(self):
        """Desinstalar plugin seleccionado"""
        if hasattr(self, 'selected_plugin_id'):
            reply = QMessageBox.question(
                self, "Confirmar",
                f"¿Desinstalar {self.selected_plugin_info['name']}?",
                QMessageBox.Yes | QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                success = self.mcp_installer.uninstall_plugin(self.selected_plugin_id)
                if success:
                    self.status_label.setText(f"Plugin desinstalado: {self.selected_plugin_info['name']}")
                    self.load_plugins()
                else:
                    self.status_label.setText(f"Error desinstalando plugin")
    
    @Slot(float)
    def on_download_progress(self, progress: float):
        """Actualizar barra de progreso"""
        self.progress_bar.setValue(int(progress))
    
    @Slot(str)
    def on_plugin_installed(self, plugin_id: str):
        """Cuando se instala un plugin"""
        self.progress_bar.setVisible(False)
        self.btn_install.setEnabled(True)
        self.status_label.setText(f"Plugin instalado: {plugin_id}")
        self.load_plugins()