#!/usr/bin/env python3
"""
CoTWidget - Widget de Cadena de Pensamiento (Chain of Thought)
"""

import json
from datetime import datetime
import math
from typing import Dict, List, Optional, Any
from enum import Enum

from PySide6.QtWidgets import *
from PySide6.QtCore import *
from PySide6.QtGui import *

from config import ConfigManager


class ThoughtNodeType(Enum):
    """Tipos de nodos en la cadena de pensamiento"""
    QUESTION = "question"
    OBSERVATION = "observation"
    ANALYSIS = "analysis"
    HYPOTHESIS = "hypothesis"
    REASONING = "reasoning"
    CONCLUSION = "conclusion"
    EVIDENCE = "evidence"
    COUNTER_ARGUMENT = "counter_argument"
    FINAL_ANSWER = "final_answer"


class ThoughtNode:
    """Nodo en la cadena de pensamiento"""
    
    def __init__(self, id: str, content: str, node_type: ThoughtNodeType, 
                 confidence: float = 0.5, metadata: Dict = None):
        self.id = id
        self.content = content
        self.node_type = node_type
        self.confidence = confidence
        self.metadata = metadata or {}
        self.children = []
        self.parent = None
        self.position = QPointF(0, 0)
        self.size = QSizeF(200, 100)
        
    def add_child(self, child: 'ThoughtNode'):
        """Añadir nodo hijo"""
        child.parent = self
        self.children.append(child)
        
    def to_dict(self) -> Dict:
        """Convertir a diccionario"""
        return {
            'id': self.id,
            'content': self.content,
            'node_type': self.node_type.value,
            'confidence': self.confidence,
            'metadata': self.metadata,
            'children': [child.to_dict() for child in self.children]
        }
        
    @classmethod
    def from_dict(cls, data: Dict) -> 'ThoughtNode':
        """Crear desde diccionario"""
        node = cls(
            id=data['id'],
            content=data['content'],
            node_type=ThoughtNodeType(data['node_type']),
            confidence=data.get('confidence', 0.5),
            metadata=data.get('metadata', {})
        )
        
        for child_data in data.get('children', []):
            child = cls.from_dict(child_data)
            node.add_child(child)
            
        return node


class ThoughtGraphicsItem(QGraphicsRectItem):
    """Item gráfico para nodos de pensamiento"""
    
    node_clicked = Signal(str)  # node_id
    node_double_clicked = Signal(str)
    
    def __init__(self, node: ThoughtNode):
        super().__init__(0, 0, node.size.width(), node.size.height())
        self.node = node
        self.setFlag(QGraphicsItem.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.ItemSendsGeometryChanges, True)
        self.setAcceptHoverEvents(True)
        
        # Configurar apariencia según tipo
        self.setup_appearance()
        
        # Crear texto
        self.text_item = QGraphicsTextItem(self.node.content[:100], self)
        self.text_item.setPos(10, 10)
        self.text_item.setTextWidth(self.rect().width() - 20)
        
        # Actualizar posición
        self.setPos(self.node.position)
        
    def setup_appearance(self):
        """Configurar apariencia según tipo de nodo"""
        colors = {
            ThoughtNodeType.QUESTION: QColor(70, 130, 180),      # Steel blue
            ThoughtNodeType.OBSERVATION: QColor(60, 179, 113),   # Medium sea green
            ThoughtNodeType.ANALYSIS: QColor(255, 140, 0),       # Dark orange
            ThoughtNodeType.HYPOTHESIS: QColor(186, 85, 211),    # Medium orchid
            ThoughtNodeType.REASONING: QColor(220, 20, 60),      # Crimson
            ThoughtNodeType.CONCLUSION: QColor(46, 139, 87),     # Sea green
            ThoughtNodeType.EVIDENCE: QColor(210, 105, 30),      # Chocolate
            ThoughtNodeType.COUNTER_ARGUMENT: QColor(178, 34, 34),  # Firebrick
            ThoughtNodeType.FINAL_ANSWER: QColor(0, 128, 0)      # Green
        }
        
        brushes = {
            ThoughtNodeType.QUESTION: QBrush(QColor(240, 248, 255)),  # Alice blue
            ThoughtNodeType.OBSERVATION: QBrush(QColor(240, 255, 240)),  # Honeydew
            ThoughtNodeType.ANALYSIS: QBrush(QColor(255, 250, 240)),  # Floral white
            ThoughtNodeType.HYPOTHESIS: QBrush(QColor(248, 248, 255)),  # Ghost white
            ThoughtNodeType.REASONING: QBrush(QColor(255, 240, 245)),  # Lavender blush
            ThoughtNodeType.CONCLUSION: QBrush(QColor(240, 255, 240)),  # Honeydew
            ThoughtNodeType.EVIDENCE: QBrush(QColor(255, 250, 250)),  # Snow
            ThoughtNodeType.COUNTER_ARGUMENT: QBrush(QColor(255, 240, 245)),  # Lavender blush
            ThoughtNodeType.FINAL_ANSWER: QBrush(QColor(240, 255, 240))  # Honeydew
        }
        
        color = colors.get(self.node.node_type, QColor(100, 100, 100))
        brush = brushes.get(self.node.node_type, QBrush(QColor(240, 240, 240)))
        
        # Configurar pincel y lápiz
        pen = QPen(color, 2)
        if self.node.confidence > 0.7:
            pen.setStyle(Qt.SolidLine)
        elif self.node.confidence > 0.4:
            pen.setStyle(Qt.DashLine)
        else:
            pen.setStyle(Qt.DotLine)
            
        self.setPen(pen)
        self.setBrush(brush)
        
        # Configurar tooltip
        self.setToolTip(f"""
{self.node.node_type.value.upper()}
Confianza: {self.node.confidence:.2f}
Contenido: {self.node.content[:200]}...
        """)
        
    def mousePressEvent(self, event):
        """Manejar clic del mouse"""
        self.node_clicked.emit(self.node.id)
        super().mousePressEvent(event)
        
    def mouseDoubleClickEvent(self, event):
        """Manejar doble clic"""
        self.node_double_clicked.emit(self.node.id)
        super().mouseDoubleClickEvent(event)
        
    def hoverEnterEvent(self, event):
        """Manejar entrada del hover"""
        self.setScale(1.05)
        super().hoverEnterEvent(event)
        
    def hoverLeaveEvent(self, event):
        """Manejar salida del hover"""
        self.setScale(1.0)
        super().hoverLeaveEvent(event)
        
    def paint(self, painter, option, widget=None):
        """Pintar el item"""
        # Pintar fondo
        painter.setPen(self.pen())
        painter.setBrush(self.brush())
        
        # Dibujar rectángulo con esquinas redondeadas
        rect = self.rect()
        painter.drawRoundedRect(rect, 10, 10)
        
        # Dibujar barra de confianza
        confidence_width = rect.width() * self.node.confidence
        confidence_rect = QRectF(rect.left(), rect.bottom() - 5, 
                               confidence_width, 5)
        
        confidence_color = QColor(0, 255, 0) if self.node.confidence > 0.7 \
                         else QColor(255, 255, 0) if self.node.confidence > 0.4 \
                         else QColor(255, 0, 0)
                         
        painter.fillRect(confidence_rect, QBrush(confidence_color))
        
        # Dibujar borde de selección
        if option.state & QStyleOptionGraphicsItem.State_Selected:
            painter.setPen(QPen(QColor(0, 0, 255), 3, Qt.DashLine))
            painter.drawRoundedRect(rect.adjusted(-2, -2, 2, 2), 12, 12)


class CoTWidget(QWidget):
    """Widget de Cadena de Pensamiento"""
    
    node_selected = Signal(dict)  # node data
    analysis_completed = Signal(dict)  # analysis results
    export_requested = Signal(str, str)  # format, file_path
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Estado
        self.root_node = None
        self.current_node = None
        self.nodes = {}
        self.graphics_items = {}
        self.is_animating = False
        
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
        
        # Panel izquierdo: árbol de pensamiento
        self.tree_panel = self.create_tree_panel()
        self.main_splitter.addWidget(self.tree_panel)
        
        # Panel central: vista gráfica
        self.graphics_panel = self.create_graphics_panel()
        self.main_splitter.addWidget(self.graphics_panel)
        
        # Panel derecho: detalles y edición
        self.detail_panel = self.create_detail_panel()
        self.main_splitter.addWidget(self.detail_panel)
        
        # Configurar proporciones
        self.main_splitter.setSizes([250, 500, 250])
        
        layout.addWidget(self.main_splitter)
        
        # Barra de estado
        self.status_bar = QLabel("Listo")
        self.status_bar.setStyleSheet("color: #666; font-size: 12px; padding: 2px;")
        layout.addWidget(self.status_bar)
        
        # Conectar señales
        self.connect_signals()
        
    def create_toolbar(self) -> QWidget:
        """Crear barra de herramientas"""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Botones de control
        self.new_cot_button = QPushButton("Nueva CoT")
        self.new_cot_button.clicked.connect(self.create_new_cot)
        layout.addWidget(self.new_cot_button)
        
        self.add_node_button = QPushButton("➕ Añadir Nodo")
        self.add_node_button.clicked.connect(self.add_node)
        layout.addWidget(self.add_node_button)
        
        self.delete_node_button = QPushButton("🗑️ Eliminar")
        self.delete_node_button.clicked.connect(self.delete_node)
        self.delete_node_button.setEnabled(False)
        layout.addWidget(self.delete_node_button)
        
        layout.addStretch()
        
        # Controles de visualización
        self.zoom_slider = QSlider(Qt.Horizontal)
        self.zoom_slider.setRange(50, 200)
        self.zoom_slider.setValue(100)
        self.zoom_slider.valueChanged.connect(self.zoom_view)
        layout.addWidget(QLabel("Zoom:"))
        layout.addWidget(self.zoom_slider)
        
        self.auto_layout_button = QPushButton("🔄 Auto-organizar")
        self.auto_layout_button.clicked.connect(self.auto_layout)
        layout.addWidget(self.auto_layout_button)
        
        self.animate_button = QPushButton("🎬 Animación")
        self.animate_button.clicked.connect(self.toggle_animation)
        layout.addWidget(self.animate_button)
        
        return widget
        
    def create_tree_panel(self) -> QWidget:
        """Crear panel de árbol de pensamiento"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Título
        title = QLabel("Árbol de Pensamiento")
        title.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(title)
        
        # Árbol jerárquico
        self.tree_widget = QTreeWidget()
        self.tree_widget.setHeaderLabels(["Nodo", "Tipo", "Confianza"])
        self.tree_widget.setAlternatingRowColors(True)
        self.tree_widget.itemClicked.connect(self.on_tree_item_clicked)
        self.tree_widget.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree_widget.customContextMenuRequested.connect(self.show_tree_context_menu)
        layout.addWidget(self.tree_widget)
        
        # Filtros
        filter_group = QGroupBox("Filtros")
        filter_layout = QVBoxLayout(filter_group)
        
        # Filtro por tipo
        type_layout = QHBoxLayout()
        type_layout.addWidget(QLabel("Tipo:"))
        
        self.type_filter = QComboBox()
        self.type_filter.addItem("Todos")
        for node_type in ThoughtNodeType:
            self.type_filter.addItem(node_type.value.capitalize())
        self.type_filter.currentTextChanged.connect(self.filter_nodes)
        type_layout.addWidget(self.type_filter)
        
        filter_layout.addLayout(type_layout)
        
        # Filtro por confianza
        confidence_layout = QHBoxLayout()
        confidence_layout.addWidget(QLabel("Confianza mínima:"))
        
        self.confidence_slider = QSlider(Qt.Horizontal)
        self.confidence_slider.setRange(0, 100)
        self.confidence_slider.setValue(0)
        self.confidence_slider.valueChanged.connect(self.filter_nodes)
        confidence_layout.addWidget(self.confidence_slider)
        
        self.confidence_label = QLabel("0%")
        confidence_layout.addWidget(self.confidence_label)
        
        filter_layout.addLayout(confidence_layout)
        
        layout.addWidget(filter_group)
        
        return widget
        
    def create_graphics_panel(self) -> QWidget:
        """Crear panel de vista gráfica"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Título
        title = QLabel("Vista Gráfica")
        title.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(title)
        
        # Escena gráfica
        self.scene = QGraphicsScene()
        self.scene.setSceneRect(-1000, -1000, 2000, 2000)
        
        # Vista gráfica
        self.graphics_view = QGraphicsView(self.scene)
        self.graphics_view.setRenderHint(QPainter.Antialiasing)
        self.graphics_view.setRenderHint(QPainter.TextAntialiasing)
        self.graphics_view.setRenderHint(QPainter.SmoothPixmapTransform)
        self.graphics_view.setDragMode(QGraphicsView.RubberBandDrag)
        self.graphics_view.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        
        layout.addWidget(self.graphics_view)
        
        # Controles de vista
        control_layout = QHBoxLayout()
        
        self.fit_view_button = QPushButton("Ajustar a Vista")
        self.fit_view_button.clicked.connect(self.fit_view)
        control_layout.addWidget(self.fit_view_button)
        
        self.show_connections = QCheckBox("Mostrar Conexiones")
        self.show_connections.setChecked(True)
        self.show_connections.stateChanged.connect(self.toggle_connections)
        control_layout.addWidget(self.show_connections)
        
        self.show_labels = QCheckBox("Mostrar Etiquetas")
        self.show_labels.setChecked(True)
        self.show_labels.stateChanged.connect(self.toggle_labels)
        control_layout.addWidget(self.show_labels)
        
        control_layout.addStretch()
        
        layout.addLayout(control_layout)
        
        return widget
        
    def create_detail_panel(self) -> QWidget:
        """Crear panel de detalles"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Título
        title = QLabel("Detalles del Nodo")
        title.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(title)
        
        # Formulario de detalles
        form_group = QGroupBox("Propiedades")
        form_layout = QFormLayout(form_group)
        
        # Tipo de nodo
        self.node_type_combo = QComboBox()
        for node_type in ThoughtNodeType:
            self.node_type_combo.addItem(node_type.value.capitalize())
        form_layout.addRow("Tipo:", self.node_type_combo)
        
        # Confianza
        self.confidence_slider_detail = QSlider(Qt.Horizontal)
        self.confidence_slider_detail.setRange(0, 100)
        self.confidence_slider_detail.valueChanged.connect(self.on_confidence_changed)
        form_layout.addRow("Confianza:", self.confidence_slider_detail)
        
        self.confidence_value = QLabel("50%")
        form_layout.addRow("", self.confidence_value)
        
        # Color personalizado
        self.color_button = QPushButton("Seleccionar Color")
        self.color_button.clicked.connect(self.select_color)
        form_layout.addRow("Color:", self.color_button)
        
        layout.addWidget(form_group)
        
        # Contenido
        content_group = QGroupBox("Contenido")
        content_layout = QVBoxLayout(content_group)
        
        self.content_editor = QTextEdit()
        self.content_editor.textChanged.connect(self.on_content_changed)
        content_layout.addWidget(self.content_editor)
        
        layout.addWidget(content_group)
        
        # Metadatos
        metadata_group = QGroupBox("Metadatos")
        metadata_layout = QVBoxLayout(metadata_group)
        
        self.metadata_editor = QTextEdit()
        self.metadata_editor.setMaximumHeight(100)
        metadata_layout.addWidget(self.metadata_editor)
        
        layout.addWidget(metadata_group)
        
        # Botones de acción
        action_layout = QHBoxLayout()
        
        self.save_button = QPushButton("💾 Guardar")
        self.save_button.clicked.connect(self.save_node_changes)
        self.save_button.setEnabled(False)
        action_layout.addWidget(self.save_button)
        
        self.analyze_button = QPushButton("🔍 Analizar")
        self.analyze_button.clicked.connect(self.analyze_node)
        action_layout.addWidget(self.analyze_button)
        
        self.add_child_button = QPushButton("➕ Hijo")
        self.add_child_button.clicked.connect(self.add_child_node)
        action_layout.addWidget(self.add_child_button)
        
        layout.addLayout(action_layout)
        
        layout.addStretch()
        
        return widget
        
    def connect_signals(self):
        """Conectar todas las señales"""
        # Señales internas
        pass
        
    @Slot()
    def create_new_cot(self):
        """Crear nueva cadena de pensamiento"""
        self.clear_all()
        
        # Crear nodo raíz
        self.root_node = ThoughtNode(
            id="root",
            content="Pensamiento inicial...",
            node_type=ThoughtNodeType.QUESTION,
            confidence=0.5
        )
        
        self.nodes["root"] = self.root_node
        self.current_node = self.root_node
        
        # Actualizar UI
        self.update_tree_view()
        self.update_graphics_view()
        self.update_detail_view()
        
        self.status_message("Nueva CoT creada")
        
    @Slot()
    def add_node(self):
        """Añadir nuevo nodo"""
        if not self.root_node:
            self.create_new_cot()
            return
            
        # Crear nodo
        node_id = f"node_{len(self.nodes) + 1}"
        node = ThoughtNode(
            id=node_id,
            content="Nuevo pensamiento...",
            node_type=ThoughtNodeType.OBSERVATION,
            confidence=0.5
        )
        
        # Añadir al nodo actual si existe
        if self.current_node:
            self.current_node.add_child(node)
        else:
            self.root_node.add_child(node)
            
        self.nodes[node_id] = node
        self.current_node = node
        
        # Actualizar UI
        self.update_tree_view()
        self.update_graphics_view()
        self.update_detail_view()
        
        self.status_message(f"Nodo {node_id} añadido")
        
    @Slot()
    def add_child_node(self):
        """Añadir nodo hijo al nodo actual"""
        if not self.current_node:
            return
            
        node_id = f"node_{len(self.nodes) + 1}"
        node = ThoughtNode(
            id=node_id,
            content="Pensamiento derivado...",
            node_type=ThoughtNodeType.REASONING,
            confidence=0.5
        )
        
        self.current_node.add_child(node)
        self.nodes[node_id] = node
        
        # Actualizar UI
        self.update_tree_view()
        self.update_graphics_view()
        
        self.status_message(f"Nodo hijo añadido a {self.current_node.id}")
        
    @Slot()
    def delete_node(self):
        """Eliminar nodo actual"""
        if not self.current_node or self.current_node.id == "root":
            return
            
        # Eliminar de la estructura
        if self.current_node.parent:
            self.current_node.parent.children.remove(self.current_node)
            
        # Eliminar de nodes y graphics_items
        node_id = self.current_node.id
        del self.nodes[node_id]
        
        if node_id in self.graphics_items:
            item = self.graphics_items[node_id]
            self.scene.removeItem(item)
            del self.graphics_items[node_id]
            
        # Actualizar current_node
        if self.current_node.parent:
            self.current_node = self.current_node.parent
        else:
            self.current_node = self.root_node
            
        # Actualizar UI
        self.update_tree_view()
        self.update_graphics_view()
        self.update_detail_view()
        
        self.delete_node_button.setEnabled(False)
        self.status_message(f"Nodo {node_id} eliminado")
        
    @Slot(QTreeWidgetItem, int)
    def on_tree_item_clicked(self, item: QTreeWidgetItem, column: int):
        """Manejar clic en item del árbol"""
        node_id = item.data(0, Qt.UserRole)
        if node_id in self.nodes:
            self.current_node = self.nodes[node_id]
            self.update_detail_view()
            self.highlight_node(node_id)
            self.delete_node_button.setEnabled(node_id != "root")
            
    def on_graphics_node_clicked(self, node_id: str):
        """Manejar clic en nodo gráfico"""
        if node_id in self.nodes:
            self.current_node = self.nodes[node_id]
            self.update_detail_view()
            self.update_tree_selection(node_id)
            self.delete_node_button.setEnabled(node_id != "root")
            
    def on_graphics_node_double_clicked(self, node_id: str):
        """Manejar doble clic en nodo gráfico"""
        if node_id in self.nodes:
            # Centrar vista en el nodo
            if node_id in self.graphics_items:
                item = self.graphics_items[node_id]
                self.graphics_view.centerOn(item)
                
    def update_tree_view(self):
        """Actualizar vista de árbol"""
        self.tree_widget.clear()
        
        if self.root_node:
            self.add_node_to_tree(self.root_node, None)
            self.tree_widget.expandAll()
            
    def add_node_to_tree(self, node: ThoughtNode, parent_item: QTreeWidgetItem):
        """Añadir nodo al árbol"""
        if parent_item:
            item = QTreeWidgetItem(parent_item)
        else:
            item = QTreeWidgetItem(self.tree_widget)
            
        item.setText(0, node.id)
        item.setText(1, node.node_type.value.capitalize())
        item.setText(2, f"{node.confidence:.2f}")
        item.setData(0, Qt.UserRole, node.id)
        
        # Color según tipo
        colors = {
            ThoughtNodeType.QUESTION: QColor(70, 130, 180),
            ThoughtNodeType.OBSERVATION: QColor(60, 179, 113),
            ThoughtNodeType.ANALYSIS: QColor(255, 140, 0),
            ThoughtNodeType.HYPOTHESIS: QColor(186, 85, 211),
            ThoughtNodeType.REASONING: QColor(220, 20, 60),
            ThoughtNodeType.CONCLUSION: QColor(46, 139, 87),
            ThoughtNodeType.EVIDENCE: QColor(210, 105, 30),
            ThoughtNodeType.COUNTER_ARGUMENT: QColor(178, 34, 34),
            ThoughtNodeType.FINAL_ANSWER: QColor(0, 128, 0)
        }
        
        color = colors.get(node.node_type, QColor(100, 100, 100))
        for i in range(3):
            item.setForeground(i, QBrush(color))
            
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
        self.add_node_to_graphics(self.root_node, QPointF(0, 0))
        
        # Añadir conexiones
        if self.show_connections.isChecked():
            self.add_connections()
            
    def add_node_to_graphics(self, node: ThoughtNode, position: QPointF):
        """Añadir nodo a la vista gráfica"""
        node.position = position
        item = ThoughtGraphicsItem(node)
        
        # Conectar señales
        item.node_clicked.connect(self.on_graphics_node_clicked)
        item.node_double_clicked.connect(self.on_graphics_node_double_clicked)
        
        self.scene.addItem(item)
        self.graphics_items[node.id] = item
        
        # Posicionar hijos
        child_count = len(node.children)
        if child_count > 0:
            start_x = position.x() - (child_count * 150) / 2
            for i, child in enumerate(node.children):
                child_pos = QPointF(start_x + i * 150, position.y() + 150)
                self.add_node_to_graphics(child, child_pos)
                
    def add_connections(self):
        """Añadir conexiones entre nodos"""
        for node_id, item in self.graphics_items.items():
            node = self.nodes[node_id]
            
            for child in node.children:
                if child.id in self.graphics_items:
                    child_item = self.graphics_items[child.id]
                    
                    # Crear línea de conexión
                    from_pos = item.scenePos() + item.boundingRect().center()
                    to_pos = child_item.scenePos() + child_item.boundingRect().center()
                    
                    # Dibujar línea con flecha
                    line = self.scene.addLine(
                        from_pos.x(), from_pos.y(),
                        to_pos.x(), to_pos.y(),
                        QPen(QColor(100, 100, 100, 150), 2)
                    )
                    
                    # Añadir flecha
                    self.add_arrow_head(from_pos, to_pos)
                    
    def add_arrow_head(self, from_pos: QPointF, to_pos: QPointF):
        """Añadir cabeza de flecha a la línea"""
        # Calcular ángulo
        dx = to_pos.x() - from_pos.x()
        dy = to_pos.y() - from_pos.y()
        angle = math.atan2(dy, dx)
        
        # Puntos de la flecha
        arrow_size = 10
        arrow_points = [
            to_pos,
            to_pos - QPointF(
                arrow_size * math.cos(angle - math.pi/6),
                arrow_size * math.sin(angle - math.pi/6)
            ),
            to_pos - QPointF(
                arrow_size * math.cos(angle + math.pi/6),
                arrow_size * math.sin(angle + math.pi/6)
            )
        ]
        
        # Dibujar flecha
        arrow = QGraphicsPolygonItem(QPolygonF(arrow_points))
        arrow.setBrush(QBrush(QColor(100, 100, 100, 150)))
        arrow.setPen(QPen(Qt.NoPen))
        self.scene.addItem(arrow)
        
    def update_detail_view(self):
        """Actualizar vista de detalles"""
        if not self.current_node:
            self.content_editor.clear()
            self.metadata_editor.clear()
            self.save_button.setEnabled(False)
            return
            
        # Tipo
        index = self.node_type_combo.findText(
            self.current_node.node_type.value.capitalize()
        )
        if index >= 0:
            self.node_type_combo.setCurrentIndex(index)
            
        # Confianza
        confidence_value = int(self.current_node.confidence * 100)
        self.confidence_slider_detail.setValue(confidence_value)
        self.confidence_value.setText(f"{confidence_value}%")
        
        # Contenido
        self.content_editor.setPlainText(self.current_node.content)
        
        # Metadatos
        if self.current_node.metadata:
            self.metadata_editor.setPlainText(
                json.dumps(self.current_node.metadata, indent=2)
            )
        else:
            self.metadata_editor.clear()
            
        self.save_button.setEnabled(False)
        
    @Slot()
    def on_confidence_changed(self, value: int):
        """Manejar cambio de confianza"""
        self.confidence_value.setText(f"{value}%")
        if self.current_node:
            self.current_node.confidence = value / 100.0
            self.save_button.setEnabled(True)
            
            # Actualizar item gráfico
            if self.current_node.id in self.graphics_items:
                item = self.graphics_items[self.current_node.id]
                item.setup_appearance()
                item.update()
                
    @Slot()
    def on_content_changed(self):
        """Manejar cambio de contenido"""
        if self.current_node:
            self.current_node.content = self.content_editor.toPlainText()
            self.save_button.setEnabled(True)
            
            # Actualizar item gráfico
            if self.current_node.id in self.graphics_items:
                item = self.graphics_items[self.current_node.id]
                item.text_item.setPlainText(self.current_node.content[:100])
                
    @Slot()
    def save_node_changes(self):
        """Guardar cambios del nodo"""
        if not self.current_node:
            return
            
        # Actualizar tipo
        node_type_str = self.node_type_combo.currentText().lower()
        self.current_node.node_type = ThoughtNodeType(node_type_str)
        
        # Actualizar metadatos
        try:
            metadata_text = self.metadata_editor.toPlainText()
            if metadata_text.strip():
                self.current_node.metadata = json.loads(metadata_text)
        except:
            pass
            
        # Actualizar UI
        self.update_tree_view()
        
        if self.current_node.id in self.graphics_items:
            item = self.graphics_items[self.current_node.id]
            item.setup_appearance()
            item.update()
            
        self.save_button.setEnabled(False)
        self.status_message(f"Cambios guardados en nodo {self.current_node.id}")
        
    @Slot()
    def select_color(self):
        """Seleccionar color personalizado para el nodo"""
        if not self.current_node:
            return
            
        from PySide6.QtWidgets import QColorDialog
        
        color = QColorDialog.getColor()
        if color.isValid():
            self.current_node.metadata['color'] = color.name()
            self.save_button.setEnabled(True)
            
    @Slot()
    def analyze_node(self):
        """Analizar nodo con IA"""
        if not self.current_node:
            return
            
        # Implementar análisis con IA
        # Por ejemplo, generar preguntas relacionadas, verificar lógica, etc.
        
        self.status_message(f"Analizando nodo {self.current_node.id}...")
        
        # Simular análisis
        QTimer.singleShot(1000, lambda: self.on_analysis_completed({
            'node_id': self.current_node.id,
            'analysis': {
                'coherence': 0.85,
                'completeness': 0.72,
                'relevance': 0.91,
                'suggestions': [
                    "Considerar evidencia adicional",
                    "Explorar contra-argumentos",
                    "Conectar con conclusiones previas"
                ]
            }
        }))
        
    @Slot(dict)
    def on_analysis_completed(self, results: Dict):
        """Manejar análisis completado"""
        self.analysis_completed.emit(results)
        self.status_message(f"Análisis completado para nodo {results['node_id']}")
        
    @Slot()
    def zoom_view(self, value: int):
        """Zoom de la vista gráfica"""
        scale = value / 100.0
        transform = QTransform()
        transform.scale(scale, scale)
        self.graphics_view.setTransform(transform)
        
    @Slot()
    def auto_layout(self):
        """Auto-organizar nodos"""
        if not self.root_node:
            return
            
        self.status_message("Organizando nodos...")
        
        # Implementar algoritmo de layout (force-directed, tree, etc.)
        # Por simplicidad, usar layout jerárquico
        
        self.layout_hierarchical(self.root_node, QPointF(0, 0), 0)
        self.update_graphics_view()
        
        self.status_message("Nodos organizados")
        
    def layout_hierarchical(self, node: ThoughtNode, position: QPointF, level: int):
        """Layout jerárquico"""
        node.position = position
        
        if not node.children:
            return
            
        child_count = len(node.children)
        start_x = position.x() - (child_count * 200) / 2
        
        for i, child in enumerate(node.children):
            child_pos = QPointF(
                start_x + i * 200,
                position.y() + 200
            )
            self.layout_hierarchical(child, child_pos, level + 1)
            
    @Slot()
    def toggle_animation(self):
        """Alternar animación"""
        self.is_animating = not self.is_animating
        
        if self.is_animating:
            self.animate_button.setText("⏹️ Detener")
            self.start_animation()
        else:
            self.animate_button.setText("🎬 Animación")
            self.stop_animation()
            
    def start_animation(self):
        """Iniciar animación"""
        if not self.root_node:
            return
            
        # Crear animaciones para cada nodo
        for node_id, item in self.graphics_items.items():
            node = self.nodes[node_id]
            
            # Animación de pulso
            pulse_anim = QPropertyAnimation(item, b"scale")
            pulse_anim.setDuration(2000)
            pulse_anim.setStartValue(1.0)
            pulse_anim.setEndValue(1.1)
            pulse_anim.setEasingCurve(QEasingCurve.InOutSine)
            pulse_anim.setLoopCount(-1)
            pulse_anim.start()
            
            # Guardar referencia
            item.pulse_animation = pulse_anim
            
    def stop_animation(self):
        """Detener animación"""
        for item in self.graphics_items.values():
            if hasattr(item, 'pulse_animation'):
                item.pulse_animation.stop()
                item.setScale(1.0)
                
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
        
    @Slot(int)
    def toggle_connections(self, state: int):
        """Alternar mostrar conexiones"""
        self.update_graphics_view()
        
    @Slot(int)
    def toggle_labels(self, state: int):
        """Alternar mostrar etiquetas"""
        for item in self.graphics_items.values():
            item.text_item.setVisible(state == Qt.Checked)
            
    @Slot(str)
    def filter_nodes(self):
        """Filtrar nodos por tipo y confianza"""
        filter_type = self.type_filter.currentText().lower()
        min_confidence = self.confidence_slider.value() / 100.0
        
        self.confidence_label.setText(f"{self.confidence_slider.value()}%")
        
        # Recorrer árbol
        self.filter_tree_item(self.tree_widget.invisibleRootItem(), 
                            filter_type, min_confidence)
                            
    def filter_tree_item(self, parent_item: QTreeWidgetItem, 
                        filter_type: str, min_confidence: float):
        """Filtrar item del árbol"""
        for i in range(parent_item.childCount()):
            item = parent_item.child(i)
            node_id = item.data(0, Qt.UserRole)
            
            if node_id in self.nodes:
                node = self.nodes[node_id]
                
                # Verificar filtros
                type_ok = (filter_type == "todos" or 
                          node.node_type.value == filter_type)
                confidence_ok = node.confidence >= min_confidence
                
                # Mostrar/ocultar
                item.setHidden(not (type_ok and confidence_ok))
                
                # Filtrar hijos recursivamente
                self.filter_tree_item(item, filter_type, min_confidence)
                
    def update_tree_selection(self, node_id: str):
        """Actualizar selección en el árbol"""
        items = self.tree_widget.findItems(node_id, Qt.MatchExactly | Qt.MatchRecursive, 0)
        if items:
            self.tree_widget.setCurrentItem(items[0])
            
    def highlight_node(self, node_id: str):
        """Resaltar nodo en vista gráfica"""
        # Limpiar selección previa
        for item in self.graphics_items.values():
            item.setSelected(False)
            
        # Seleccionar nodo
        if node_id in self.graphics_items:
            item = self.graphics_items[node_id]
            item.setSelected(True)
            self.graphics_view.centerOn(item)
            
    def show_tree_context_menu(self, position):
        """Mostrar menú contextual para árbol"""
        item = self.tree_widget.itemAt(position)
        if not item:
            return
            
        node_id = item.data(0, Qt.UserRole)
        if node_id not in self.nodes:
            return
            
        menu = QMenu()
        
        # Acciones del menú
        expand_all = menu.addAction("Expandir Todo")
        collapse_all = menu.addAction("Colapsar Todo")
        menu.addSeparator()
        export_branch = menu.addAction("Exportar Rama")
        analyze_branch = menu.addAction("Analizar Rama")
        
        # Mostrar menú
        action = menu.exec_(self.tree_widget.mapToGlobal(position))
        
        # Manejar acción seleccionada
        if action == expand_all:
            self.tree_widget.expandAll()
        elif action == collapse_all:
            self.tree_widget.collapseAll()
        elif action == export_branch:
            self.export_branch(node_id)
        elif action == analyze_branch:
            self.analyze_branch(node_id)
            
    def export_branch(self, node_id: str):
        """Exportar rama del árbol"""
        if node_id not in self.nodes:
            return
            
        node = self.nodes[node_id]
        
        # Crear estructura para exportar
        branch_data = node.to_dict()
        
        # Mostrar diálogo de exportación
        from PySide6.QtWidgets import QFileDialog
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar Rama",
            f"cot_branch_{node_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "JSON (*.json);;Text (*.txt);;Markdown (*.md)"
        )
        
        if file_path:
            self.export_requested.emit(file_path, json.dumps(branch_data, indent=2))
            self.status_message(f"Rama {node_id} exportada")
            
    def analyze_branch(self, node_id: str):
        """Analizar rama completa"""
        if node_id not in self.nodes:
            return
            
        self.status_message(f"Analizando rama {node_id}...")
        
        # Implementar análisis de rama
        # Por ejemplo, verificar coherencia, completitud, etc.
        
    def clear_all(self):
        """Limpiar toda la CoT"""
        self.root_node = None
        self.current_node = None
        self.nodes.clear()
        self.graphics_items.clear()
        self.scene.clear()
        self.tree_widget.clear()
        self.content_editor.clear()
        self.metadata_editor.clear()
        
        self.delete_node_button.setEnabled(False)
        self.save_button.setEnabled(False)
        
    def status_message(self, message: str, duration: int = 3000):
        """Mostrar mensaje de estado"""
        self.status_bar.setText(message)
        
        # Limpiar después de un tiempo
        QTimer.singleShot(duration, lambda: self.status_bar.setText(""))
        
    def get_current_cot(self) -> Dict:
        """Obtener CoT actual como diccionario"""
        if self.root_node:
            return self.root_node.to_dict()
        return {}
        
    def load_cot(self, data: Dict):
        """Cargar CoT desde diccionario"""
        self.clear_all()
        
        try:
            self.root_node = ThoughtNode.from_dict(data)
            
            # Reconstruir diccionario de nodos
            def add_to_dict(node: ThoughtNode):
                self.nodes[node.id] = node
                for child in node.children:
                    add_to_dict(child)
                    
            add_to_dict(self.root_node)
            
            # Actualizar UI
            self.update_tree_view()
            self.update_graphics_view()
            self.update_detail_view()
            
            self.status_message("CoT cargada exitosamente")
            
        except Exception as e:
            self.status_message(f"Error cargando CoT: {e}")
            
    def get_analysis_text(self) -> str:
        """Obtener texto de análisis para IA"""
        if not self.root_node:
            return ""
            
        text = "CADENA DE PENSAMIENTO:\n\n"
        
        def add_node_text(node: ThoughtNode, level: int = 0):
            nonlocal text
            indent = "  " * level
            text += f"{indent}- [{node.node_type.value.upper()}] {node.content[:200]}"
            if node.confidence < 0.5:
                text += f" (Confianza baja: {node.confidence:.2f})"
            text += "\n"
            
            for child in node.children:
                add_node_text(child, level + 1)
                
        add_node_text(self.root_node)
        return text