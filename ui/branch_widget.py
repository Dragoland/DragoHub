#!/usr/bin/env python3
"""
BranchWidget - Widget de conversaciones ramificadas
"""

import json
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from collections import defaultdict

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTextEdit,
    QTreeWidget, QTreeWidgetItem, QLabel, QSplitter, QGroupBox,
    QFormLayout, QSpinBox, QComboBox, QCheckBox, QLineEdit,
    QListWidget, QListWidgetItem, QMenu, QHeaderView, QScrollArea,
    QMessageBox, QInputDialog, QDialog, QDialogButtonBox,
    QGraphicsView, QGraphicsScene, QGraphicsItem, QGraphicsPathItem,
    QGraphicsTextItem, QStyleOptionGraphicsItem, QTabWidget
)
from PySide6.QtCore import (
    Qt, Signal, Slot, QTimer, QSize, QPointF, QRectF,
    QPropertyAnimation, QEasingCurve, QSequentialAnimationGroup,
    QParallelAnimationGroup, QTimeLine
)
from PySide6.QtGui import (
    QAction, QIcon, QFont, QColor, QBrush, QPen, QPainter,
    QLinearGradient, QRadialGradient, QTextCharFormat,
    QTextCursor, QFontMetrics, QPainterPath, QKeySequence,
    QTransform, QPalette, QTextDocument, QSyntaxHighlighter
)

from config import ConfigManager
from database.db_manager import DatabaseManager
from core.ollama_client import OllamaClient

class BranchNode:
    """Nodo de ramificación de conversación"""
    
    def __init__(self, message_id: str, content: str, role: str, 
                 timestamp: datetime, metadata: Dict = None):
        self.message_id = message_id
        self.content = content
        self.role = role
        self.timestamp = timestamp
        self.metadata = metadata or {}
        self.children = []  # Ramas hijas
        self.parent = None  # Rama padre
        self.branch_name = ""
        self.is_active = False
        self.position = QPointF(0, 0)
        
    def add_child(self, child: 'BranchNode'):
        """Añadir rama hija"""
        child.parent = self
        self.children.append(child)
        
    def to_dict(self) -> Dict:
        """Convertir a diccionario"""
        return {
            'message_id': self.message_id,
            'content': self.content,
            'role': self.role,
            'timestamp': self.timestamp.isoformat(),
            'metadata': self.metadata,
            'branch_name': self.branch_name,
            'children': [child.to_dict() for child in self.children]
        }
        
    @classmethod
    def from_dict(cls, data: Dict) -> 'BranchNode':
        """Crear desde diccionario"""
        node = cls(
            message_id=data['message_id'],
            content=data['content'],
            role=data['role'],
            timestamp=datetime.fromisoformat(data['timestamp']),
            metadata=data.get('metadata', {})
        )
        node.branch_name = data.get('branch_name', '')
        
        for child_data in data.get('children', []):
            child = cls.from_dict(child_data)
            node.add_child(child)
            
        return node


class BranchGraphicsItem(QGraphicsItem):
    """Item gráfico para nodos de ramificación"""
    
    node_clicked = Signal(str)  # message_id
    node_double_clicked = Signal(str)
    
    def __init__(self, node: BranchNode):
        super().__init__()
        self.node = node
        self.setFlag(QGraphicsItem.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setAcceptHoverEvents(True)
        
        # Configurar tamaño
        self.width = 300
        self.height = 120
        
        # Configurar apariencia
        self.setup_appearance()
        
    def setup_appearance(self):
        """Configurar apariencia según rol y estado"""
        # Colores según rol
        role_colors = {
            'user': QColor(70, 130, 180),      # Steel blue
            'assistant': QColor(60, 179, 113),  # Medium sea green
            'system': QColor(255, 140, 0)       # Dark orange
        }
        
        # Colores según estado
        if self.node.is_active:
            border_color = QColor(0, 150, 0)
            border_width = 3
        else:
            border_color = role_colors.get(self.node.role, QColor(100, 100, 100))
            border_width = 2
            
        # Configurar pincel y lápiz
        self.border_pen = QPen(border_color, border_width)
        
        if self.node.role == 'user':
            self.background_brush = QBrush(QColor(240, 248, 255))  # Alice blue
        elif self.node.role == 'assistant':
            self.background_brush = QBrush(QColor(240, 255, 240))  # Honeydew
        else:
            self.background_brush = QBrush(QColor(255, 250, 240))  # Floral white
            
        # Configurar tooltip
        self.setToolTip(f"""
{self.node.role.upper()}
{self.node.timestamp.strftime('%Y-%m-%d %H:%M:%S')}
{self.node.content[:200]}...
        """)
        
    def boundingRect(self) -> QRectF:
        """Rectángulo delimitador"""
        return QRectF(0, 0, self.width, self.height)
        
    def paint(self, painter: QPainter, option: QStyleOptionGraphicsItem, widget=None):
        """Pintar el item"""
        # Configurar renderizado
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)
        
        # Dibujar fondo
        rect = self.boundingRect()
        painter.setPen(self.border_pen)
        painter.setBrush(self.background_brush)
        painter.drawRoundedRect(rect, 10, 10)
        
        # Dibujar cabecera
        header_rect = QRectF(0, 0, self.width, 30)
        painter.setPen(Qt.NoPen)
        
        header_gradient = QLinearGradient(0, 0, 0, 30)
        if self.node.role == 'user':
            header_gradient.setColorAt(0, QColor(100, 150, 200))
            header_gradient.setColorAt(1, QColor(70, 130, 180))
        elif self.node.role == 'assistant':
            header_gradient.setColorAt(0, QColor(80, 190, 120))
            header_gradient.setColorAt(1, QColor(60, 179, 113))
        else:
            header_gradient.setColorAt(0, QColor(255, 160, 20))
            header_gradient.setColorAt(1, QColor(255, 140, 0))
            
        painter.setBrush(header_gradient)
        painter.drawRoundedRect(header_rect, 10, 10)
        
        # Dibujar texto de cabecera
        painter.setPen(QColor(255, 255, 255))
        font = QFont()
        font.setBold(True)
        painter.setFont(font)
        
        header_text = f"{self.node.role.upper()}"
        if self.node.branch_name:
            header_text += f" - {self.node.branch_name}"
            
        painter.drawText(header_rect, Qt.AlignCenter, header_text)
        
        # Dibujar contenido
        content_rect = QRectF(10, 35, self.width - 20, self.height - 45)
        painter.setPen(QColor(50, 50, 50))
        font.setBold(False)
        font.setPointSize(9)
        painter.setFont(font)
        
        # Recortar texto para que quepa
        metrics = QFontMetrics(font)
        elided_text = metrics.elidedText(
            self.node.content,
            Qt.ElideRight,
            content_rect.width() - 10
        )
        
        painter.drawText(content_rect, Qt.AlignLeft | Qt.TextWordWrap, elided_text)
        
        # Dibujar indicador de ramificaciones
        if self.node.children:
            painter.setPen(QColor(100, 100, 100))
            painter.setBrush(QBrush(QColor(200, 200, 200)))
            
            # Círculo con número de hijos
            circle_rect = QRectF(self.width - 30, self.height - 25, 20, 20)
            painter.drawEllipse(circle_rect)
            
            painter.setPen(QColor(50, 50, 50))
            painter.drawText(circle_rect, Qt.AlignCenter, str(len(self.node.children)))
            
        # Dibujar borde de selección
        if option.state & QStyleOptionGraphicsItem.State_Selected:
            painter.setPen(QPen(QColor(0, 0, 255), 3, Qt.DashLine))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(rect.adjusted(-2, -2, 2, 2), 12, 12)
            
    def mousePressEvent(self, event):
        """Manejar clic del mouse"""
        self.node_clicked.emit(self.node.message_id)
        super().mousePressEvent(event)
        
    def mouseDoubleClickEvent(self, event):
        """Manejar doble clic"""
        self.node_double_clicked.emit(self.node.message_id)
        super().mouseDoubleClickEvent(event)
        
    def hoverEnterEvent(self, event):
        """Manejar entrada del hover"""
        self.setScale(1.05)
        super().hoverEnterEvent(event)
        
    def hoverLeaveEvent(self, event):
        """Manejar salida del hover"""
        self.setScale(1.0)
        super().hoverLeaveEvent(event)


class BranchWidget(QWidget):
    """Widget de conversaciones ramificadas"""
    
    branch_selected = Signal(str)  # message_id
    branch_created = Signal(str, str, str)  # parent_id, branch_name, content
    branch_merged = Signal(str, str)  # source_id, target_id
    context_loaded = Signal(str)  # context from selected branch
    
    def __init__(self, config: ConfigManager, db: DatabaseManager, 
                 ollama: OllamaClient, parent=None):
        super().__init__(parent)
        
        self.config = config
        self.db = db
        self.ollama = ollama
        
        # Estado
        self.root_node = None
        self.current_node = None
        self.nodes = {}  # message_id -> BranchNode
        self.graphics_items = {}
        self.conversation_id = None
        
        # Inicializar UI
        self.init_ui()
        
    def init_ui(self):
        """Inicializar interfaz de usuario"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(10)
        
        # Barra de herramientas
        toolbar = self.create_toolbar()
        layout.addWidget(toolbar)
        
        # Panel principal dividido
        self.main_splitter = QSplitter(Qt.Horizontal)
        
        # Panel izquierdo: árbol de ramas
        self.tree_panel = self.create_tree_panel()
        self.main_splitter.addWidget(self.tree_panel)
        
        # Panel central: vista gráfica
        self.graphics_panel = self.create_graphics_panel()
        self.main_splitter.addWidget(self.graphics_panel)
        
        # Panel derecho: gestión y detalles
        self.management_panel = self.create_management_panel()
        self.main_splitter.addWidget(self.management_panel)
        
        # Configurar proporciones
        self.main_splitter.setSizes([250, 500, 250])
        
        layout.addWidget(self.main_splitter)
        
        # Barra de estado
        self.status_bar = QLabel("Selecciona una conversación para ramificar")
        self.status_bar.setStyleSheet("color: #666; font-size: 12px; padding: 2px;")
        layout.addWidget(self.status_bar)
        
        # Conectar señales
        self.connect_signals()
        
    def create_toolbar(self) -> QWidget:
        """Crear barra de herramientas"""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Selector de conversación
        layout.addWidget(QLabel("Conversación:"))
        
        self.conversation_combo = QComboBox()
        self.conversation_combo.currentTextChanged.connect(self.load_conversation)
        layout.addWidget(self.conversation_combo, 3)
        
        layout.addStretch()
        
        # Botones de control
        self.new_branch_button = QPushButton("🌿 Nueva Rama")
        self.new_branch_button.clicked.connect(self.create_branch)
        self.new_branch_button.setEnabled(False)
        layout.addWidget(self.new_branch_button)
        
        self.merge_button = QPushButton("🔄 Fusionar")
        self.merge_button.clicked.connect(self.merge_branches)
        self.merge_button.setEnabled(False)
        layout.addWidget(self.merge_button)
        
        self.delete_branch_button = QPushButton("🗑️ Eliminar")
        self.delete_branch_button.clicked.connect(self.delete_branch)
        self.delete_branch_button.setEnabled(False)
        layout.addWidget(self.delete_branch_button)
        
        self.compare_button = QPushButton("📊 Comparar")
        self.compare_button.clicked.connect(self.compare_branches)
        self.compare_button.setEnabled(False)
        layout.addWidget(self.compare_button)
        
        return widget
        
    def create_tree_panel(self) -> QWidget:
        """Crear panel de árbol de ramas"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Título
        title = QLabel("Árbol de Ramas")
        title.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(title)
        
        # Árbol jerárquico
        self.tree_widget = QTreeWidget()
        self.tree_widget.setHeaderLabels(["Mensaje", "Rama", "Fecha"])
        self.tree_widget.setAlternatingRowColors(True)
        self.tree_widget.itemClicked.connect(self.on_tree_item_clicked)
        self.tree_widget.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree_widget.customContextMenuRequested.connect(self.show_tree_context_menu)
        
        # Configurar header
        header = self.tree_widget.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        
        layout.addWidget(self.tree_widget)
        
        # Estadísticas
        stats_group = QGroupBox("Estadísticas")
        stats_layout = QFormLayout(stats_group)
        
        self.total_branches_label = QLabel("0")
        stats_layout.addRow("Ramas totales:", self.total_branches_label)
        
        self.max_depth_label = QLabel("0")
        stats_layout.addRow("Profundidad máxima:", self.max_depth_label)
        
        self.active_branch_label = QLabel("Ninguna")
        stats_layout.addRow("Rama activa:", self.active_branch_label)
        
        layout.addWidget(stats_group)
        
        return widget
        
    def create_graphics_panel(self) -> QWidget:
        """Crear panel de vista gráfica"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Título
        title = QLabel("Vista de Ramificación")
        title.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(title)
        
        # Escena gráfica
        self.scene = QGraphicsScene()
        self.scene.setSceneRect(-1000, -1000, 2000, 2000)
        
        # Vista gráfica
        self.graphics_view = QGraphicsView(self.scene)
        self.graphics_view.setRenderHint(QPainter.Antialiasing)
        self.graphics_view.setRenderHint(QPainter.TextAntialiasing)
        self.graphics_view.setDragMode(QGraphicsView.RubberBandDrag)
        self.graphics_view.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        
        layout.addWidget(self.graphics_view)
        
        # Controles de vista
        control_layout = QHBoxLayout()
        
        self.zoom_in_button = QPushButton("➕")
        self.zoom_in_button.clicked.connect(self.zoom_in)
        control_layout.addWidget(self.zoom_in_button)
        
        self.zoom_out_button = QPushButton("➖")
        self.zoom_out_button.clicked.connect(self.zoom_out)
        control_layout.addWidget(self.zoom_out_button)
        
        self.fit_view_button = QPushButton("Ajustar")
        self.fit_view_button.clicked.connect(self.fit_view)
        control_layout.addWidget(self.fit_view_button)
        
        self.auto_layout_button = QPushButton("Auto-organizar")
        self.auto_layout_button.clicked.connect(self.auto_layout)
        control_layout.addWidget(self.auto_layout_button)
        
        control_layout.addStretch()
        
        layout.addLayout(control_layout)
        
        return widget
        
    def create_management_panel(self) -> QWidget:
        """Crear panel de gestión"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Detalles de la rama
        details_group = QGroupBox("Detalles de la Rama")
        details_layout = QFormLayout(details_group)
        
        self.branch_name_edit = QLineEdit()
        self.branch_name_edit.textChanged.connect(self.on_branch_name_changed)
        details_layout.addRow("Nombre:", self.branch_name_edit)
        
        self.message_role = QLabel("")
        details_layout.addRow("Rol:", self.message_role)
        
        self.message_time = QLabel("")
        details_layout.addRow("Fecha:", self.message_time)
        
        self.branch_depth = QLabel("0")
        details_layout.addRow("Profundidad:", self.branch_depth)
        
        layout.addWidget(details_group)
        
        # Contenido del mensaje
        content_group = QGroupBox("Contenido")
        content_layout = QVBoxLayout(content_group)
        
        self.message_content = QTextEdit()
        self.message_content.setReadOnly(True)
        self.message_content.setMaximumHeight(200)
        content_layout.addWidget(self.message_content)
        
        layout.addWidget(content_group)
        
        # Acciones de rama
        actions_group = QGroupBox("Acciones")
        actions_layout = QVBoxLayout(actions_group)
        
        self.set_active_button = QPushButton("⭐ Establecer como Activa")
        self.set_active_button.clicked.connect(self.set_active_branch)
        self.set_active_button.setEnabled(False)
        actions_layout.addWidget(self.set_active_button)
        
        self.load_context_button = QPushButton("📥 Cargar Contexto")
        self.load_context_button.clicked.connect(self.load_branch_context)
        self.load_context_button.setEnabled(False)
        actions_layout.addWidget(self.load_context_button)
        
        self.generate_response_button = QPushButton("🤖 Generar Respuesta")
        self.generate_response_button.clicked.connect(self.generate_branch_response)
        actions_layout.addWidget(self.generate_response_button)
        
        actions_layout.addStretch()
        
        layout.addWidget(actions_group)
        
        # Generación automática
        auto_group = QGroupBox("Generación Automática")
        auto_layout = QVBoxLayout(auto_group)
        
        self.auto_branch_check = QCheckBox("Generar ramas automáticamente")
        auto_layout.addWidget(self.auto_branch_check)
        
        self.branch_strategy_combo = QComboBox()
        self.branch_strategy_combo.addItems([
            "Preguntas alternativas",
            "Perspectivas diferentes",
            "Respuestas detalladas vs concisas",
            "Explorar consecuencias"
        ])
        auto_layout.addWidget(self.branch_strategy_combo)
        
        self.generate_branches_button = QPushButton("Generar Ramas IA")
        self.generate_branches_button.clicked.connect(self.generate_ai_branches)
        auto_layout.addWidget(self.generate_branches_button)
        
        layout.addWidget(auto_group)
        
        layout.addStretch()
        
        return widget
        
    def connect_signals(self):
        """Conectar todas las señales"""
        # Señales internas
        pass
        
    def load_conversations(self):
        """Cargar lista de conversaciones"""
        self.conversation_combo.clear()
        
        conversations = self.db.get_all_conversations()
        for conv in conversations:
            self.conversation_combo.addItem(conv['title'], conv['id'])
            
    @Slot(str)
    def load_conversation(self, conversation_title: str):
        """Cargar conversación seleccionada"""
        if not conversation_title:
            return
            
        index = self.conversation_combo.findText(conversation_title)
        if index >= 0:
            self.conversation_id = self.conversation_combo.itemData(index)
            self.load_branch_structure()
            
    def load_branch_structure(self):
        """Cargar estructura de ramas"""
        if not self.conversation_id:
            return
            
        # Limpiar estado anterior
        self.clear_all()
        
        # Cargar mensajes de la conversación
        messages = self.db.get_conversation_messages(self.conversation_id)
        
        # Construir árbol de ramas
        self.build_branch_tree(messages)
        
        # Actualizar UI
        self.update_tree_view()
        self.update_graphics_view()
        self.update_statistics()
        
        # Habilitar controles
        self.new_branch_button.setEnabled(True)
        self.status_message(f"Conversación cargada: {len(messages)} mensajes")
        
    def build_branch_tree(self, messages: List[Dict]):
        """Construir árbol de ramas desde mensajes"""
        if not messages:
            return
            
        # Crear nodo raíz (primer mensaje)
        first_msg = messages[0]
        self.root_node = BranchNode(
            message_id=first_msg['id'],
            content=first_msg['content'],
            role=first_msg['role'],
            timestamp=datetime.fromisoformat(first_msg['timestamp'])
        )
        self.root_node.branch_name = "Principal"
        self.root_node.is_active = True
        
        self.nodes[self.root_node.message_id] = self.root_node
        self.current_node = self.root_node
        
        # Procesar mensajes restantes
        for msg in messages[1:]:
            # Por ahora, añadir como hijo lineal
            # En una implementación real, se cargaría la estructura de ramas guardada
            node = BranchNode(
                message_id=msg['id'],
                content=msg['content'],
                role=msg['role'],
                timestamp=datetime.fromisoformat(msg['timestamp'])
            )
            
            self.current_node.add_child(node)
            self.nodes[node.message_id] = node
            self.current_node = node
            
    def update_tree_view(self):
        """Actualizar vista de árbol"""
        self.tree_widget.clear()
        
        if self.root_node:
            self.add_node_to_tree(self.root_node, None)
            self.tree_widget.expandAll()
            
    def add_node_to_tree(self, node: BranchNode, parent_item: QTreeWidgetItem):
        """Añadir nodo al árbol"""
        if parent_item:
            item = QTreeWidgetItem(parent_item)
        else:
            item = QTreeWidgetItem(self.tree_widget)
            
        # Contenido truncado
        content_preview = node.content[:50] + "..." if len(node.content) > 50 else node.content
        
        item.setText(0, content_preview)
        item.setText(1, node.branch_name or "Principal")
        item.setText(2, node.timestamp.strftime('%H:%M:%S'))
        item.setData(0, Qt.UserRole, node.message_id)
        
        # Color según rol y estado
        if node.role == 'user':
            color = QColor(70, 130, 180)  # Azul
        elif node.role == 'assistant':
            color = QColor(60, 179, 113)  # Verde
        else:
            color = QColor(255, 140, 0)   # Naranja
            
        if node.is_active:
            color = QColor(0, 150, 0)     # Verde activo
            font = QFont()
            font.setBold(True)
            item.setFont(0, font)
            
        item.setForeground(0, QBrush(color))
        item.setForeground(1, QBrush(color))
        
        # Añadir hijos recursivamente
        for child in node.children:
            self.add_node_to_tree(child, item)
            
    def update_graphics_view(self):
        """Actualizar vista gráfica"""
        self.scene.clear()
        self.graphics_items.clear()
        
        if not self.root_node:
            return
            
        # Añadir nodo raíz
        self.add_node_to_graphics(self.root_node, QPointF(0, 0), 0)
        
        # Añadir conexiones
        self.add_connections()
        
    def add_node_to_graphics(self, node: BranchNode, position: QPointF, level: int):
        """Añadir nodo a la vista gráfica"""
        node.position = position
        item = BranchGraphicsItem(node)
        
        # Conectar señales
        item.node_clicked.connect(self.on_graphics_node_clicked)
        item.node_double_clicked.connect(self.on_graphics_node_double_clicked)
        
        self.scene.addItem(item)
        self.graphics_items[node.message_id] = item
        
        # Posicionar hijos
        child_count = len(node.children)
        if child_count > 0:
            spacing = 350
            start_x = position.x() - ((child_count - 1) * spacing) / 2
            
            for i, child in enumerate(node.children):
                child_pos = QPointF(
                    start_x + i * spacing,
                    position.y() + 200
                )
                self.add_node_to_graphics(child, child_pos, level + 1)
                
    def add_connections(self):
        """Añadir conexiones entre nodos"""
        for node_id, item in self.graphics_items.items():
            node = self.nodes[node_id]
            
            for child in node.children:
                if child.message_id in self.graphics_items:
                    child_item = self.graphics_items[child.message_id]
                    
                    # Crear línea de conexión
                    from_pos = item.scenePos() + QPointF(item.width / 2, item.height)
                    to_pos = child_item.scenePos() + QPointF(child_item.width / 2, 0)
                    
                    # Dibujar línea curva
                    path = QPainterPath()
                    path.moveTo(from_pos)
                    
                    # Punto de control para curva
                    control_y = from_pos.y() + (to_pos.y() - from_pos.y()) / 2
                    control1 = QPointF(from_pos.x(), control_y)
                    control2 = QPointF(to_pos.x(), control_y)
                    
                    path.cubicTo(control1, control2, to_pos)
                    
                    line = QGraphicsPathItem(path)
                    
                    # Estilo de línea
                    if node.is_active and child.is_active:
                        pen = QPen(QColor(0, 150, 0), 3)  # Verde para rama activa
                    else:
                        pen = QPen(QColor(100, 100, 100, 150), 2)
                        
                    line.setPen(pen)
                    self.scene.addItem(line)
                    
    def update_statistics(self):
        """Actualizar estadísticas"""
        if not self.root_node:
            return
            
        # Contar ramas
        total_branches = len(self.nodes)
        self.total_branches_label.setText(str(total_branches))
        
        # Calcular profundidad máxima
        max_depth = self.calculate_max_depth(self.root_node)
        self.max_depth_label.setText(str(max_depth))
        
        # Rama activa
        active_node = self.find_active_node(self.root_node)
        if active_node:
            self.active_branch_label.setText(active_node.branch_name or "Principal")
        else:
            self.active_branch_label.setText("Ninguna")
            
    def calculate_max_depth(self, node: BranchNode, current_depth: int = 1) -> int:
        """Calcular profundidad máxima del árbol"""
        if not node.children:
            return current_depth
            
        max_child_depth = current_depth
        for child in node.children:
            child_depth = self.calculate_max_depth(child, current_depth + 1)
            max_child_depth = max(max_child_depth, child_depth)
            
        return max_child_depth
        
    def find_active_node(self, node: BranchNode) -> Optional[BranchNode]:
        """Encontrar nodo activo en el árbol"""
        if node.is_active:
            return node
            
        for child in node.children:
            result = self.find_active_node(child)
            if result:
                return result
                
        return None
        
    @Slot(QTreeWidgetItem, int)
    def on_tree_item_clicked(self, item: QTreeWidgetItem, column: int):
        """Manejar clic en item del árbol"""
        message_id = item.data(0, Qt.UserRole)
        if message_id in self.nodes:
            self.current_node = self.nodes[message_id]
            self.update_detail_view()
            self.highlight_node(message_id)
            self.update_button_states()
            
    def on_graphics_node_clicked(self, message_id: str):
        """Manejar clic en nodo gráfico"""
        if message_id in self.nodes:
            self.current_node = self.nodes[message_id]
            self.update_detail_view()
            self.update_tree_selection(message_id)
            self.update_button_states()
            
    def on_graphics_node_double_clicked(self, message_id: str):
        """Manejar doble clic en nodo gráfico"""
        if message_id in self.nodes:
            # Centrar vista en el nodo
            if message_id in self.graphics_items:
                item = self.graphics_items[message_id]
                self.graphics_view.centerOn(item)
                
    def update_detail_view(self):
        """Actualizar vista de detalles"""
        if not self.current_node:
            self.branch_name_edit.clear()
            self.message_role.setText("")
            self.message_time.setText("")
            self.message_content.clear()
            self.branch_depth.setText("0")
            return
            
        # Nombre de rama
        self.branch_name_edit.setText(self.current_node.branch_name or "")
        
        # Rol y fecha
        self.message_role.setText(self.current_node.role.upper())
        self.message_time.setText(self.current_node.timestamp.strftime('%Y-%m-%d %H:%M:%S'))
        
        # Contenido
        self.message_content.setPlainText(self.current_node.content)
        
        # Profundidad
        depth = self.calculate_node_depth(self.current_node)
        self.branch_depth.setText(str(depth))
        
    def calculate_node_depth(self, node: BranchNode) -> int:
        """Calcular profundidad del nodo"""
        depth = 1
        while node.parent:
            depth += 1
            node = node.parent
        return depth
        
    @Slot()
    def on_branch_name_changed(self):
        """Manejar cambio de nombre de rama"""
        if self.current_node:
            self.current_node.branch_name = self.branch_name_edit.text().strip()
            
            # Actualizar árbol
            self.update_tree_view()
            
            # Actualizar item gráfico
            if self.current_node.message_id in self.graphics_items:
                item = self.graphics_items[self.current_node.message_id]
                item.setup_appearance()
                item.update()
                
    def update_tree_selection(self, message_id: str):
        """Actualizar selección en el árbol"""
        items = self.tree_widget.findItems("", Qt.MatchContains | Qt.MatchRecursive, 0)
        for item in items:
            if item.data(0, Qt.UserRole) == message_id:
                self.tree_widget.setCurrentItem(item)
                break
                
    def highlight_node(self, message_id: str):
        """Resaltar nodo en vista gráfica"""
        # Limpiar selección previa
        for item in self.graphics_items.values():
            item.setSelected(False)
            
        # Seleccionar nodo
        if message_id in self.graphics_items:
            item = self.graphics_items[message_id]
            item.setSelected(True)
            
    def update_button_states(self):
        """Actualizar estados de los botones"""
        has_selection = self.current_node is not None
        has_multiple_selected = len(self.tree_widget.selectedItems()) > 1
        
        self.delete_branch_button.setEnabled(has_selection)
        self.set_active_button.setEnabled(has_selection)
        self.load_context_button.setEnabled(has_selection)
        self.merge_button.setEnabled(has_multiple_selected)
        self.compare_button.setEnabled(has_multiple_selected)
        
    @Slot()
    def create_branch(self):
        """Crear nueva rama"""
        if not self.current_node:
            return
            
        # Pedir nombre de rama
        branch_name, ok = QInputDialog.getText(
            self,
            "Nueva Rama",
            "Nombre de la rama:",
            text=f"Rama {len(self.current_node.children) + 1}"
        )
        
        if not ok or not branch_name:
            return
            
        # Pedir contenido inicial
        content, ok = QInputDialog.getMultiLineText(
            self,
            "Contenido Inicial",
            "Contenido del primer mensaje:",
            "Continuando desde aquí..."
        )
        
        if ok and content:
            # Crear nuevo nodo de rama
            new_message_id = f"branch_{datetime.now().timestamp()}"
            new_node = BranchNode(
                message_id=new_message_id,
                content=content,
                role='user',  # Por defecto es usuario
                timestamp=datetime.now(),
                metadata={'branch_origin': self.current_node.message_id}
            )
            new_node.branch_name = branch_name
            
            # Añadir como hijo del nodo actual
            self.current_node.add_child(new_node)
            self.nodes[new_message_id] = new_node
            
            # Guardar en base de datos
            self.db.create_branch(
                parent_message_id=self.current_node.message_id,
                branch_name=branch_name,
                content=content,
                conversation_id=self.conversation_id
            )
            
            # Actualizar UI
            self.update_tree_view()
            self.update_graphics_view()
            self.update_statistics()
            
            # Emitir señal
            self.branch_created.emit(
                self.current_node.message_id,
                branch_name,
                content
            )
            
            self.status_message(f"Rama '{branch_name}' creada")
            
    @Slot()
    def delete_branch(self):
        """Eliminar rama seleccionada"""
        if not self.current_node or self.current_node == self.root_node:
            return
            
        reply = QMessageBox.question(
            self,
            "Confirmar Eliminación",
            f"¿Eliminar la rama '{self.current_node.branch_name}' y todas sus sub-ramas?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # Eliminar del árbol
            parent = self.current_node.parent
            if parent:
                parent.children.remove(self.current_node)
                
            # Eliminar recursivamente todos los nodos hijos
            self.delete_node_recursive(self.current_node)
            
            # Actualizar current_node
            self.current_node = parent if parent else self.root_node
            
            # Actualizar UI
            self.update_tree_view()
            self.update_graphics_view()
            self.update_statistics()
            self.update_detail_view()
            self.update_button_states()
            
            self.status_message("Rama eliminada")
            
    def delete_node_recursive(self, node: BranchNode):
        """Eliminar nodo y todos sus hijos recursivamente"""
        # Eliminar hijos primero
        for child in node.children[:]:  # Copia de la lista
            self.delete_node_recursive(child)
            
        # Eliminar de nodes y graphics_items
        if node.message_id in self.nodes:
            del self.nodes[node.message_id]
            
        if node.message_id in self.graphics_items:
            item = self.graphics_items[node.message_id]
            self.scene.removeItem(item)
            del self.graphics_items[node.message_id]
            
    @Slot()
    def set_active_branch(self):
        """Establecer rama como activa"""
        if not self.current_node:
            return
            
        # Desactivar todas las ramas
        for node in self.nodes.values():
            node.is_active = False
            
        # Activar rama actual
        self.current_node.is_active = True
        
        # Actualizar UI
        self.update_tree_view()
        self.update_graphics_view()
        self.update_statistics()
        
        self.status_message(f"Rama '{self.current_node.branch_name}' establecida como activa")
        
    @Slot()
    def load_branch_context(self):
        """Cargar contexto de la rama seleccionada"""
        if not self.current_node:
            return
            
        # Obtener ruta completa hasta la raíz
        path = []
        node = self.current_node
        while node:
            path.insert(0, node)
            node = node.parent
            
        # Construir contexto
        context = "CONTEXTO DE RAMA:\n\n"
        for i, path_node in enumerate(path):
            prefix = "  " * i
            context += f"{prefix}[{path_node.role.upper()}] {path_node.content}\n\n"
            
        self.context_loaded.emit(context)
        self.status_message("Contexto cargado")
        
    @Slot()
    def generate_branch_response(self):
        """Generar respuesta para la rama actual"""
        if not self.current_node:
            return
            
        # Obtener contexto
        context = self.get_branch_context(self.current_node)
        
        # Generar respuesta con IA
        async def generate():
            try:
                response = await self.ollama.generate(
                    context + "\n\nContinuar la conversación:",
                    stream=False
                )
                
                # Crear nodo de respuesta
                response_id = f"response_{datetime.now().timestamp()}"
                response_node = BranchNode(
                    message_id=response_id,
                    content=response,
                    role='assistant',
                    timestamp=datetime.now()
                )
                
                self.current_node.add_child(response_node)
                self.nodes[response_id] = response_node
                
                # Actualizar UI en el hilo principal
                self.update_tree_view()
                self.update_graphics_view()
                
                self.status_message("Respuesta generada")
                
            except Exception as e:
                self.status_message(f"Error generando respuesta: {e}")
                
        # Ejecutar async
        import asyncio
        asyncio.create_task(generate())
        
    def get_branch_context(self, node: BranchNode) -> str:
        """Obtener contexto completo de la rama"""
        path = []
        current = node
        while current:
            path.insert(0, current)
            current = current.parent
            
        context = ""
        for path_node in path:
            context += f"{path_node.role.upper()}: {path_node.content}\n\n"
            
        return context
        
    @Slot()
    def merge_branches(self):
        """Fusionar ramas seleccionadas"""
        selected_items = self.tree_widget.selectedItems()
        if len(selected_items) < 2:
            return
            
        # Obtener nodos seleccionados
        selected_nodes = []
        for item in selected_items:
            message_id = item.data(0, Qt.UserRole)
            if message_id in self.nodes:
                selected_nodes.append(self.nodes[message_id])
                
        if len(selected_nodes) < 2:
            return
            
        # Pedir estrategia de fusión
        strategies = ["Combinar contenido", "Sintetizar", "Mantener ambas", "Elegir mejor"]
        strategy, ok = QInputDialog.getItem(
            self,
            "Estrategia de Fusión",
            "Cómo fusionar las ramas:",
            strategies,
            0,
            False
        )
        
        if not ok:
            return
            
        # Fusionar según estrategia
        if strategy == "Combinar contenido":
            self.merge_combine(selected_nodes)
        elif strategy == "Sintetizar":
            self.merge_synthesize(selected_nodes)
            
        self.status_message(f"Ramas fusionadas ({strategy})")
        
    def merge_combine(self, nodes: List[BranchNode]):
        """Combinar contenido de ramas"""
        # Encontrar ancestro común
        common_parent = self.find_common_parent(nodes)
        if not common_parent:
            return
            
        # Combinar contenido
        combined_content = "\n\n---\n\n".join([node.content for node in nodes])
        
        # Crear nueva rama combinada
        new_node = BranchNode(
            message_id=f"merged_{datetime.now().timestamp()}",
            content=combined_content,
            role='user',
            timestamp=datetime.now(),
            metadata={'merged_from': [n.message_id for n in nodes]}
        )
        new_node.branch_name = "Fusión"
        
        # Añadir al ancestro común
        common_parent.add_child(new_node)
        self.nodes[new_node.message_id] = new_node
        
        # Actualizar UI
        self.update_tree_view()
        self.update_graphics_view()
        
    def merge_synthesize(self, nodes: List[BranchNode]):
        """Sintetizar contenido de ramas"""
        # Implementar síntesis con IA
        # Por simplicidad, combinar como arriba
        self.merge_combine(nodes)
        
    def find_common_parent(self, nodes: List[BranchNode]) -> Optional[BranchNode]:
        """Encontrar ancestro común más cercano"""
        if not nodes:
            return None
            
        # Obtener rutas a la raíz
        paths = []
        for node in nodes:
            path = []
            current = node
            while current:
                path.insert(0, current)
                current = current.parent
            paths.append(path)
            
        # Encontrar prefijo común
        common_parent = None
        min_len = min(len(p) for p in paths)
        
        for i in range(min_len):
            current_level = [p[i] for p in paths]
            if all(node == current_level[0] for node in current_level):
                common_parent = current_level[0]
            else:
                break
                
        return common_parent
        
    @Slot()
    def compare_branches(self):
        """Comparar ramas seleccionadas"""
        selected_items = self.tree_widget.selectedItems()
        if len(selected_items) < 2:
            return
            
        # Obtener nodos seleccionados
        selected_nodes = []
        for item in selected_items:
            message_id = item.data(0, Qt.UserRole)
            if message_id in self.nodes:
                selected_nodes.append(self.nodes[message_id])
                
        # Mostrar diálogo de comparación
        dialog = BranchCompareDialog(selected_nodes, self)
        dialog.exec()
        
    @Slot()
    def generate_ai_branches(self):
        """Generar ramas automáticamente con IA"""
        if not self.current_node:
            return
            
        strategy = self.branch_strategy_combo.currentText()
        
        # Generar ramas según estrategia
        async def generate():
            try:
                prompt = self.get_branch_generation_prompt(
                    self.current_node.content,
                    strategy
                )
                
                responses = await self.ollama.generate_branches(
                    prompt,
                    num_branches=3
                )
                
                # Crear ramas
                for i, response in enumerate(responses):
                    branch_name = f"{strategy} {i+1}"
                    
                    new_node = BranchNode(
                        message_id=f"ai_branch_{datetime.now().timestamp()}_{i}",
                        content=response,
                        role='user',
                        timestamp=datetime.now(),
                        metadata={'ai_generated': True, 'strategy': strategy}
                    )
                    new_node.branch_name = branch_name
                    
                    self.current_node.add_child(new_node)
                    self.nodes[new_node.message_id] = new_node
                    
                # Actualizar UI en hilo principal
                self.update_tree_view()
                self.update_graphics_view()
                self.update_statistics()
                
                self.status_message(f"{len(responses)} ramas generadas")
                
            except Exception as e:
                self.status_message(f"Error generando ramas: {e}")
                
        # Ejecutar async
        import asyncio
        asyncio.create_task(generate())
        
    def get_branch_generation_prompt(self, content: str, strategy: str) -> str:
        """Obtener prompt para generación de ramas"""
        prompts = {
            "Preguntas alternativas": f"""
Dado el siguiente mensaje, genera 3 preguntas alternativas que podrían hacerse en su lugar:

"{content}"

Las preguntas deben explorar diferentes aspectos del tema.
            """,
            "Perspectivas diferentes": f"""
Dado el siguiente mensaje, genera 3 respuestas desde diferentes perspectivas:

"{content}"

Cada perspectiva debe tener un enfoque único.
            """,
            "Respuestas detalladas vs concisas": f"""
Dado el siguiente mensaje, genera 3 versiones de respuesta:

"{content}"

1. Respuesta muy detallada y exhaustiva
2. Respuesta concisa y al punto
3. Respuesta balanceada con ejemplos
            """,
            "Explorar consecuencias": f"""
Dado el siguiente mensaje, genera 3 exploraciones de posibles consecuencias:

"{content}"

Cada exploración debe seguir un camino diferente.
            """
        }
        
        return prompts.get(strategy, f"Genera 3 variaciones de: {content}")
        
    @Slot()
    def zoom_in(self):
        """Acercar vista"""
        self.graphics_view.scale(1.2, 1.2)
        
    @Slot()
    def zoom_out(self):
        """Alejar vista"""
        self.graphics_view.scale(0.8, 0.8)
        
    @Slot()
    def fit_view(self):
        """Ajustar vista a todos los nodos"""
        if not self.graphics_items:
            return
            
        # Calcular bounding rect de todos los items
        rect = QRectF()
        for item in self.graphics_items.values():
            rect = rect.united(item.sceneBoundingRect())
            
        # Ajustar margen
        rect.adjust(-50, -50, 50, 50)
        
        # Ajustar vista
        self.graphics_view.fitInView(rect, Qt.KeepAspectRatio)
        
    @Slot()
    def auto_layout(self):
        """Auto-organizar nodos"""
        if not self.root_node:
            return
            
        self.status_message("Organizando nodos...")
        
        # Usar layout jerárquico
        self.layout_hierarchical(self.root_node, QPointF(0, 0), 0)
        self.update_graphics_view()
        
        self.status_message("Nodos organizados")
        
    def layout_hierarchical(self, node: BranchNode, position: QPointF, level: int):
        """Layout jerárquico"""
        node.position = position
        
        if not node.children:
            return
            
        child_count = len(node.children)
        spacing = 350
        start_x = position.x() - ((child_count - 1) * spacing) / 2
        
        for i, child in enumerate(node.children):
            child_pos = QPointF(
                start_x + i * spacing,
                position.y() + 200
            )
            self.layout_hierarchical(child, child_pos, level + 1)
            
    def show_tree_context_menu(self, position):
        """Mostrar menú contextual para árbol"""
        item = self.tree_widget.itemAt(position)
        if not item:
            return
            
        message_id = item.data(0, Qt.UserRole)
        if message_id not in self.nodes:
            return
            
        node = self.nodes[message_id]
        
        menu = QMenu()
        
        # Acciones del menú
        set_active = menu.addAction("⭐ Establecer como Activa")
        load_context = menu.addAction("📥 Cargar Contexto")
        menu.addSeparator()
        rename_branch = menu.addAction("✏️ Renombrar")
        delete_branch = menu.addAction("🗑️ Eliminar")
        menu.addSeparator()
        analyze_branch = menu.addAction("🔍 Analizar")
        export_branch = menu.addAction("📤 Exportar")
        
        # Mostrar menú
        action = menu.exec_(self.tree_widget.mapToGlobal(position))
        
        # Manejar acción seleccionada
        if action == set_active:
            self.current_node = node
            self.set_active_branch()
        elif action == load_context:
            self.current_node = node
            self.load_branch_context()
        elif action == rename_branch:
            self.current_node = node
            self.branch_name_edit.setFocus()
        elif action == delete_branch:
            self.current_node = node
            self.delete_branch()
        elif action == analyze_branch:
            self.current_node = node
            self.analyze_branch()
        elif action == export_branch:
            self.export_branch(node)
            
    def analyze_branch(self):
        """Analizar rama"""
        if not self.current_node:
            return
            
        # Implementar análisis de rama
        # Por ejemplo, calcular coherencia, completitud, etc.
        
        self.status_message(f"Analizando rama '{self.current_node.branch_name}'...")
        
    def export_branch(self, node: BranchNode):
        """Exportar rama"""
        # Implementar exportación
        pass
        
    def clear_all(self):
        """Limpiar todo"""
        self.root_node = None
        self.current_node = None
        self.nodes.clear()
        self.graphics_items.clear()
        self.scene.clear()
        self.tree_widget.clear()
        
        # Limpiar detalles
        self.branch_name_edit.clear()
        self.message_role.setText("")
        self.message_time.setText("")
        self.message_content.clear()
        self.branch_depth.setText("0")
        
        # Deshabilitar botones
        self.new_branch_button.setEnabled(False)
        self.merge_button.setEnabled(False)
        self.delete_branch_button.setEnabled(False)
        self.compare_button.setEnabled(False)
        self.set_active_button.setEnabled(False)
        self.load_context_button.setEnabled(False)
        
    def status_message(self, message: str, duration: int = 3000):
        """Mostrar mensaje de estado"""
        self.status_bar.setText(message)
        
        # Limpiar después de un tiempo
        QTimer.singleShot(duration, lambda: self.status_bar.setText(""))
        
    def get_branch_structure(self) -> Dict:
        """Obtener estructura de ramas como diccionario"""
        if self.root_node:
            return self.root_node.to_dict()
        return {}
        
    def load_branch_structure_from_dict(self, data: Dict):
        """Cargar estructura de ramas desde diccionario"""
        self.clear_all()
        
        try:
            self.root_node = BranchNode.from_dict(data)
            
            # Reconstruir diccionario de nodos
            def add_to_dict(node: BranchNode):
                self.nodes[node.message_id] = node
                for child in node.children:
                    add_to_dict(child)
                    
            add_to_dict(self.root_node)
            
            # Actualizar UI
            self.update_tree_view()
            self.update_graphics_view()
            self.update_statistics()
            
            self.status_message("Estructura de ramas cargada")
            
        except Exception as e:
            self.status_message(f"Error cargando estructura: {e}")


class BranchCompareDialog(QDialog):
    """Diálogo para comparar ramas"""
    
    def __init__(self, nodes: List[BranchNode], parent=None):
        super().__init__(parent)
        
        self.nodes = nodes
        
        self.setWindowTitle("Comparar Ramas")
        self.setMinimumSize(800, 600)
        
        self.init_ui()
        
    def init_ui(self):
        """Inicializar interfaz de usuario"""
        layout = QVBoxLayout(self)
        
        # Pestañas para cada rama
        self.tab_widget = QTabWidget()
        
        for i, node in enumerate(self.nodes):
            tab = QWidget()
            tab_layout = QVBoxLayout(tab)
            
            # Cabecera
            header = QLabel(f"{node.branch_name} ({node.role.upper()})")
            header.setStyleSheet("font-weight: bold; font-size: 14px;")
            tab_layout.addWidget(header)
            
            # Contenido
            content = QTextEdit()
            content.setPlainText(node.content)
            content.setReadOnly(True)
            tab_layout.addWidget(content)
            
            # Metadatos
            metadata = QLabel(f"""
Fecha: {node.timestamp.strftime('%Y-%m-%d %H:%M:%S')}
Profundidad: {self.calculate_depth(node)}
Hijos: {len(node.children)}
            """)
            metadata.setStyleSheet("color: #666; font-size: 12px;")
            tab_layout.addWidget(metadata)
            
            self.tab_widget.addTab(tab, node.branch_name or f"Rama {i+1}")
            
        layout.addWidget(self.tab_widget)
        
        # Análisis comparativo
        analysis_group = QGroupBox("Análisis Comparativo")
        analysis_layout = QVBoxLayout(analysis_group)
        
        self.comparison_text = QTextEdit()
        self.comparison_text.setReadOnly(True)
        self.comparison_text.setMaximumHeight(150)
        analysis_layout.addWidget(self.comparison_text)
        
        layout.addWidget(analysis_group)
        
        # Botones
        buttons = QDialogButtonBox(QDialogButtonBox.Ok)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)
        
        # Generar análisis
        self.generate_comparison()
        
    def calculate_depth(self, node: BranchNode) -> int:
        """Calcular profundidad del nodo"""
        depth = 1
        while node.parent:
            depth += 1
            node = node.parent
        return depth
        
    def generate_comparison(self):
        """Generar análisis comparativo"""
        if len(self.nodes) < 2:
            return
            
        analysis = "ANÁLISIS COMPARATIVO:\n\n"
        
        # Comparar longitudes
        lengths = [len(node.content) for node in self.nodes]
        analysis += f"Longitudes: {', '.join(map(str, lengths))} caracteres\n"
        
        # Encontrar similitudes
        common_words = self.find_common_words([node.content for node in self.nodes])
        if common_words:
            analysis += f"Palabras comunes: {', '.join(common_words[:10])}\n"
            
        # Diferencia en enfoques
        roles = set(node.role for node in self.nodes)
        if len(roles) > 1:
            analysis += f"Diferentes roles: {', '.join(roles)}\n"
            
        # Sugerencias
        analysis += "\nSUGERENCIAS:\n"
        analysis += "- Considerar fusionar las perspectivas más complementarias\n"
        analysis += "- Explorar caminos que combinen diferentes enfoques\n"
        analysis += "- Evaluar cuál rama lleva a conclusiones más sólidas\n"
        
        self.comparison_text.setPlainText(analysis)
        
    def find_common_words(self, texts: List[str], top_n: int = 10) -> List[str]:
        """Encontrar palabras comunes en textos"""
        import re
        from collections import Counter
        
        all_words = []
        for text in texts:
            words = re.findall(r'\b\w+\b', text.lower())
            all_words.extend(words)
            
        word_counts = Counter(all_words)
        common_words = [word for word, count in word_counts.items() 
                       if count == len(texts) and len(word) > 3]
        
        return common_words[:top_n]