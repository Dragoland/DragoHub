from typing import Any
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem,
    QPushButton, QLabel, QGroupBox, QTextEdit, QSplitter,
    QTreeWidget, QTreeWidgetItem, QTabWidget, QFormLayout,
    QLineEdit, QComboBox, QCheckBox, QSpinBox
)
from PySide6.QtCore import Qt, Signal, Slot
from PySide6.QtGui import QIcon, QFont

class MCPManager(QWidget):
    """Interfaz para gestionar herramientas MCP"""
    
    tool_selected = Signal(str)  # tool_name
    tool_executed = Signal(str, dict, dict)  # tool_name, params, result
    
    def __init__(self, mcp_client):
        super().__init__()
        self.mcp_client = mcp_client
        self.setup_ui()
        self.setup_connections()
        self.load_tools()
    
    def setup_ui(self):
        """Configurar interfaz"""
        main_layout = QHBoxLayout(self)
        
        # Splitter para paneles
        splitter = QSplitter(Qt.Horizontal)
        
        # Panel izquierdo: Lista de herramientas
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        # Título
        title_label = QLabel("🛠️ Herramientas MCP")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        left_layout.addWidget(title_label)
        
        # Lista de herramientas
        self.tools_list = QListWidget()
        self.tools_list.setMinimumWidth(200)
        left_layout.addWidget(self.tools_list)
        
        # Botones de acción
        btn_layout = QHBoxLayout()
        
        self.btn_refresh = QPushButton("🔄 Actualizar")
        self.btn_execute = QPushButton("⚡ Ejecutar")
        self.btn_stop = QPushButton("⏹️ Detener")
        
        btn_layout.addWidget(self.btn_refresh)
        btn_layout.addWidget(self.btn_execute)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_stop)
        
        left_layout.addLayout(btn_layout)
        
        # Estado del servidor
        self.status_label = QLabel("● Desconectado")
        self.status_label.setStyleSheet("color: #ff4444; font-weight: bold;")
        left_layout.addWidget(self.status_label)
        
        splitter.addWidget(left_panel)
        
        # Panel derecho: Detalles y ejecución
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        # Pestañas
        self.tabs = QTabWidget()
        
        # Pestaña de información
        info_tab = QWidget()
        info_layout = QVBoxLayout(info_tab)
        
        self.tool_name_label = QLabel("Selecciona una herramienta")
        self.tool_name_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        info_layout.addWidget(self.tool_name_label)
        
        self.tool_desc_label = QLabel("")
        self.tool_desc_label.setWordWrap(True)
        info_layout.addWidget(self.tool_desc_label)
        
        # Esquema de entrada
        input_group = QGroupBox("Parámetros de entrada")
        input_layout = QFormLayout()
        
        self.input_widgets = {}  # Para almacenar widgets de entrada
        input_group.setLayout(input_layout)
        info_layout.addWidget(input_group)
        
        info_layout.addStretch()
        self.tabs.addTab(info_tab, "Información")
        
        # Pestaña de resultados
        result_tab = QWidget()
        result_layout = QVBoxLayout(result_tab)
        
        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        result_layout.addWidget(self.result_text)
        
        self.tabs.addTab(result_tab, "Resultados")
        
        right_layout.addWidget(self.tabs)
        splitter.addWidget(right_panel)
        
        # Configurar proporciones
        splitter.setSizes([300, 500])
        main_layout.addWidget(splitter)
    
    def setup_connections(self):
        """Configurar conexiones"""
        self.tools_list.itemClicked.connect(self.on_tool_selected)
        self.btn_refresh.clicked.connect(self.load_tools)
        self.btn_execute.clicked.connect(self.execute_tool)
        self.btn_stop.clicked.connect(self.mcp_client.stop_server)
        
        # Conectar señales MCP
        self.mcp_client.tool_registered.connect(self.on_tool_registered)
        self.mcp_client.tool_result.connect(self.on_tool_result)
        self.mcp_client.tool_error.connect(self.on_tool_error)
        self.mcp_client.connection_status.connect(self.on_connection_status)
    
    def load_tools(self):
        """Cargar lista de herramientas"""
        self.tools_list.clear()
        
        tools = self.mcp_client.list_tools()
        for tool_info in tools:
            item = QListWidgetItem(f"🔧 {tool_info['name']}")
            item.setData(Qt.UserRole, tool_info)
            self.tools_list.addItem(item)
    
    @Slot(str)
    def on_tool_registered(self, tool_name: str):
        """Cuando se registra una nueva herramienta"""
        self.load_tools()
    
    @Slot()
    def on_tool_selected(self):
        """Cuando se selecciona una herramienta"""
        item = self.tools_list.currentItem()
        if not item:
            return
        
        tool_info = item.data(Qt.UserRole)
        self.show_tool_info(tool_info)
    
    def show_tool_info(self, tool_info: dict):
        """Mostrar información de la herramienta"""
        self.tool_name_label.setText(f"🔧 {tool_info['name']}")
        self.tool_desc_label.setText(tool_info['description'])
        
        # Limpiar widgets anteriores
        for widget in self.input_widgets.values():
            widget.setParent(None)
        self.input_widgets.clear()
        
        # Crear formulario dinámico
        input_group = self.findChild(QGroupBox, "Parámetros de entrada")
        if not input_group:
            return
        
        layout = input_group.layout()
        if not layout:
            layout = QFormLayout()
            input_group.setLayout(layout)
        else:
            # Limpiar layout
            while layout.count():
                item = layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
        
        # Crear campos según el esquema
        schema = tool_info.get('inputSchema', {})
        properties = schema.get('properties', {})
        required = schema.get('required', [])
        
        for field_name, field_schema in properties.items():
            field_type = field_schema.get('type', 'string')
            description = field_schema.get('description', '')
            default = field_schema.get('default')
            
            # Crear etiqueta
            label = field_name
            if field_name in required:
                label += " *"
            
            # Crear widget según el tipo
            if field_type == "string":
                widget = QLineEdit()
                if default:
                    widget.setText(str(default))
                if 'enum' in field_schema:
                    # Usar ComboBox para valores enumerados
                    widget = QComboBox()
                    widget.addItems(field_schema['enum'])
            elif field_type == "integer":
                widget = QSpinBox()
                widget.setRange(-999999, 999999)
                if default:
                    widget.setValue(int(default))
            elif field_type == "boolean":
                widget = QCheckBox()
                if default:
                    widget.setChecked(bool(default))
            else:
                widget = QLineEdit()
            
            # Guardar referencia
            self.input_widgets[field_name] = widget
            
            # Añadir tooltip con descripción
            if description:
                widget.setToolTip(description)
            
            layout.addRow(label, widget)
    
    @Slot()
    def execute_tool(self):
        """Ejecutar herramienta seleccionada"""
        item = self.tools_list.currentItem()
        if not item:
            return
        
        tool_info = item.data(Qt.UserRole)
        tool_name = tool_info['name']
        
        # Recoger parámetros
        params = {}
        for field_name, widget in self.input_widgets.items():
            if isinstance(widget, QLineEdit):
                value = widget.text()
                if value:
                    params[field_name] = value
            elif isinstance(widget, QComboBox):
                params[field_name] = widget.currentText()
            elif isinstance(widget, QSpinBox):
                params[field_name] = widget.value()
            elif isinstance(widget, QCheckBox):
                params[field_name] = widget.isChecked()
        
        # Ejecutar herramienta
        try:
            result = self.mcp_client.call_tool(tool_name, params)
            self.show_result(result)
            self.tool_executed.emit(tool_name, params, result)
        except Exception as e:
            self.show_error(f"Error ejecutando {tool_name}: {str(e)}")
    
    @Slot(str, Any)
    def on_tool_result(self, tool_name: str, result: Any):
        """Mostrar resultado de herramienta"""
        self.show_result(result)
        self.tabs.setCurrentIndex(1)  # Cambiar a pestaña de resultados
    
    @Slot(str, str)
    def on_tool_error(self, tool_name: str, error: str):
        """Mostrar error de herramienta"""
        self.show_error(f"Error en {tool_name}: {error}")
    
    @Slot(bool)
    def on_connection_status(self, connected: bool):
        """Actualizar estado de conexión"""
        if connected:
            self.status_label.setText("● Conectado")
            self.status_label.setStyleSheet("color: #44ff44; font-weight: bold;")
        else:
            self.status_label.setText("● Desconectado")
            self.status_label.setStyleSheet("color: #ff4444; font-weight: bold;")
    
    def show_result(self, result: Any):
        """Mostrar resultado en la UI"""
        import json
        try:
            if isinstance(result, dict):
                formatted = json.dumps(result, indent=2, ensure_ascii=False)
            else:
                formatted = str(result)
            
            self.result_text.setPlainText(formatted)
        except:
            self.result_text.setPlainText(str(result))
    
    def show_error(self, error: str):
        """Mostrar error en la UI"""
        self.result_text.setPlainText(f"❌ ERROR:\n{error}")
        self.tabs.setCurrentIndex(1)