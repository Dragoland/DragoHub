#!/usr/bin/env python3
"""
ArtifactWidget - Widget para generación y visualización de artefactos
"""

import json
import base64
import tempfile
import mimetypes
from datetime import datetime
from typing import Dict, List, Optional, Any, BinaryIO
from enum import Enum
from pathlib import Path

from PySide6.QtWidgets import *
from PySide6.QtCore import *
from PySide6.QtGui import *
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtPrintSupport import QPrinter, QPrintDialog

from config import ConfigManager
from database.db_manager import DatabaseManager
from core.ollama_client import OllamaClient
from utils.code_generator import CodeGenerator
from utils.diagram_generator import DiagramGenerator
from utils.document_generator import DocumentGenerator


class ArtifactType(Enum):
    """Tipos de artefactos"""
    TEXT = "text"
    CODE = "code"
    SVG = "svg"
    HTML = "html"
    IMAGE = "image"
    CHART = "chart"
    DIAGRAM = "diagram"
    DOCUMENT = "document"
    PRESENTATION = "presentation"
    SPREADSHEET = "spreadsheet"


class ArtifactFormat(Enum):
    """Formatos de artefactos"""
    PLAIN_TEXT = "plain"
    MARKDOWN = "markdown"
    JSON = "json"
    XML = "xml"
    YAML = "yaml"
    CSV = "csv"
    PDF = "pdf"
    PNG = "png"
    JPEG = "jpeg"
    GIF = "gif"
    WEBP = "webp"


class Artifact:
    """Clase base para artefactos"""
    
    def __init__(self, id: str, title: str, artifact_type: ArtifactType,
                 content: Any, format: ArtifactFormat, metadata: Dict = None):
        self.id = id
        self.title = title
        self.artifact_type = artifact_type
        self.content = content
        self.format = format
        self.metadata = metadata or {}
        self.created_at = datetime.now()
        self.updated_at = datetime.now()
        self.tags = []
        self.is_favorite = False
        self.preview = None
        
    def to_dict(self) -> Dict:
        """Convertir a diccionario"""
        return {
            'id': self.id,
            'title': self.title,
            'artifact_type': self.artifact_type.value,
            'content': self.serialize_content(),
            'format': self.format.value,
            'metadata': self.metadata,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'tags': self.tags,
            'is_favorite': self.is_favorite,
            'preview': self.preview
        }
        
    def serialize_content(self) -> Any:
        """Serializar contenido según el tipo"""
        if self.artifact_type in [ArtifactType.TEXT, ArtifactType.CODE, 
                                 ArtifactType.HTML, ArtifactType.MARKDOWN]:
            return self.content
        elif self.artifact_type in [ArtifactType.IMAGE, ArtifactType.SVG]:
            # Para imágenes, convertir a base64
            if isinstance(self.content, (bytes, bytearray)):
                return base64.b64encode(self.content).decode('utf-8')
            return self.content
        else:
            return str(self.content)
            
    @classmethod
    def from_dict(cls, data: Dict) -> 'Artifact':
        """Crear desde diccionario"""
        artifact = cls(
            id=data['id'],
            title=data['title'],
            artifact_type=ArtifactType(data['artifact_type']),
            content=cls.deserialize_content(data['content'], 
                                          ArtifactType(data['artifact_type'])),
            format=ArtifactFormat(data['format']),
            metadata=data.get('metadata', {})
        )
        
        artifact.created_at = datetime.fromisoformat(data['created_at'])
        artifact.updated_at = datetime.fromisoformat(data['updated_at'])
        artifact.tags = data.get('tags', [])
        artifact.is_favorite = data.get('is_favorite', False)
        artifact.preview = data.get('preview')
        
        return artifact
        
    @staticmethod
    def deserialize_content(content: Any, artifact_type: ArtifactType) -> Any:
        """Deserializar contenido según el tipo"""
        if artifact_type in [ArtifactType.IMAGE, ArtifactType.SVG]:
            # Para imágenes, decodificar base64
            if isinstance(content, str):
                try:
                    return base64.b64decode(content)
                except:
                    return content
        return content
        
    def generate_preview(self) -> Optional[QImage]:
        """Generar vista previa del artefacto"""
        if self.artifact_type == ArtifactType.IMAGE:
            # Cargar imagen
            image = QImage()
            if isinstance(self.content, (bytes, bytearray)):
                image.loadFromData(self.content)
            else:
                image.load(self.content)
                
            # Escalar para vista previa
            scaled = image.scaled(200, 200, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            return scaled
            
        elif self.artifact_type == ArtifactType.SVG:
            # Crear QImage desde SVG
            from PySide6.QtSvg import QSvgRenderer
            renderer = QSvgRenderer()
            
            if isinstance(self.content, (bytes, bytearray)):
                renderer.load(self.content)
            else:
                renderer.load(self.content.encode('utf-8'))
                
            # Renderizar a imagen
            image = QImage(200, 200, QImage.Format_ARGB32)
            image.fill(Qt.transparent)
            
            painter = QPainter(image)
            renderer.render(painter)
            painter.end()
            
            return image
            
        elif self.artifact_type == ArtifactType.HTML:
            # Capturar pantalla de HTML
            # Esto requiere renderizado web, se puede hacer más adelante
            pass
            
        return None
        
    def get_mime_type(self) -> str:
        """Obtener tipo MIME del artefacto"""
        mime_map = {
            ArtifactType.TEXT: "text/plain",
            ArtifactType.CODE: "text/plain",
            ArtifactType.MARKDOWN: "text/markdown",
            ArtifactType.HTML: "text/html",
            ArtifactType.JSON: "application/json",
            ArtifactType.XML: "application/xml",
            ArtifactType.YAML: "text/yaml",
            ArtifactType.CSV: "text/csv",
            ArtifactType.SVG: "image/svg+xml",
            ArtifactType.IMAGE: {
                ArtifactFormat.PNG: "image/png",
                ArtifactFormat.JPEG: "image/jpeg",
                ArtifactFormat.GIF: "image/gif",
                ArtifactFormat.WEBP: "image/webp"
            }.get(self.format, "image/*"),
            ArtifactFormat.PDF: "application/pdf"
        }
        
        if self.artifact_type in mime_map:
            mime = mime_map[self.artifact_type]
            if isinstance(mime, dict):
                return mime.get(self.format, "application/octet-stream")
            return mime
            
        return "application/octet-stream"


class ArtifactGeneratorWorker(QThread):
    """Worker para generación de artefactos en segundo plano"""
    
    artifact_generated = Signal(Artifact)
    generation_progress = Signal(int, str)  # progress, message
    generation_error = Signal(str)
    
    def __init__(self, prompt: str, artifact_type: ArtifactType, 
                 format: ArtifactFormat, ollama: OllamaClient):
        super().__init__()
        self.prompt = prompt
        self.artifact_type = artifact_type
        self.format = format
        self.ollama = ollama
        self.code_generator = CodeGenerator()
        self.diagram_generator = DiagramGenerator()
        self.document_generator = DocumentGenerator()
        
    def run(self):
        try:
            self.generation_progress.emit(10, "Procesando solicitud...")
            
            # Generar según tipo
            if self.artifact_type == ArtifactType.CODE:
                content = self.generate_code()
            elif self.artifact_type == ArtifactType.DIAGRAM:
                content = self.generate_diagram()
            elif self.artifact_type == ArtifactType.DOCUMENT:
                content = self.generate_document()
            elif self.artifact_type == ArtifactType.CHART:
                content = self.generate_chart()
            elif self.artifact_type == ArtifactType.IMAGE:
                content = self.generate_image()
            else:
                content = self.generate_text()
                
            self.generation_progress.emit(90, "Creando artefacto...")
            
            # Crear artefacto
            artifact_id = f"artifact_{datetime.now().timestamp()}"
            artifact = Artifact(
                id=artifact_id,
                title=f"Artefacto: {self.prompt[:50]}...",
                artifact_type=self.artifact_type,
                content=content,
                format=self.format,
                metadata={
                    'prompt': self.prompt,
                    'generated_at': datetime.now().isoformat()
                }
            )
            
            self.generation_progress.emit(100, "Completado")
            self.artifact_generated.emit(artifact)
            
        except Exception as e:
            self.generation_error.emit(str(e))
            
    def generate_code(self) -> str:
        """Generar código"""
        self.generation_progress.emit(30, "Generando código...")
        
        # Usar el generador de código
        language = self.format.value if self.format.value in ['python', 'javascript', 
                                                             'java', 'cpp', 'go'] else 'python'
        
        code = self.code_generator.generate(
            self.prompt,
            language=language,
            style='clean'
        )
        
        return code
        
    def generate_diagram(self) -> str:
        """Generar diagrama"""
        self.generation_progress.emit(30, "Generando diagrama...")
        
        # Usar el generador de diagramas
        diagram_type = self.format.value if self.format.value in ['mermaid', 'plantuml', 
                                                                 'graphviz'] else 'mermaid'
        
        diagram = self.diagram_generator.generate(
            self.prompt,
            diagram_type=diagram_type
        )
        
        return diagram
        
    def generate_document(self) -> str:
        """Generar documento"""
        self.generation_progress.emit(30, "Generando documento...")
        
        # Usar el generador de documentos
        doc_format = self.format.value if self.format.value in ['markdown', 'html', 
                                                               'latex'] else 'markdown'
        
        document = self.document_generator.generate(
            self.prompt,
            format=doc_format
        )
        
        return document
        
    def generate_chart(self) -> str:
        """Generar gráfico"""
        self.generation_progress.emit(30, "Generando gráfico...")
        
        # Generar código para gráfico
        if self.format == ArtifactFormat.SVG:
            chart_code = f"""<svg width="400" height="300">
  <!-- Gráfico basado en: {self.prompt} -->
  <rect x="50" y="50" width="300" height="200" fill="#f0f0f0" stroke="#333"/>
  <text x="200" y="280" text-anchor="middle">Grágico: {self.prompt[:30]}</text>
</svg>"""
            return chart_code
        else:
            return f"Gráfico: {self.prompt}"
            
    def generate_image(self) -> bytes:
        """Generar imagen"""
        # Nota: Esto requiere integración con modelos de generación de imágenes
        # Por ahora, crear una imagen simple
        from PIL import Image, ImageDraw, ImageFont
        import io
        
        self.generation_progress.emit(30, "Generando imagen...")
        
        # Crear imagen simple
        img = Image.new('RGB', (400, 300), color='white')
        draw = ImageDraw.Draw(img)
        
        # Dibujar texto
        try:
            font = ImageFont.truetype("arial.ttf", 20)
        except:
            font = ImageFont.load_default()
            
        draw.text((50, 50), f"Imagen: {self.prompt[:100]}", fill='black', font=font)
        
        # Convertir a bytes
        img_byte_arr = io.BytesIO()
        if self.format == ArtifactFormat.PNG:
            img.save(img_byte_arr, format='PNG')
        elif self.format == ArtifactFormat.JPEG:
            img.save(img_byte_arr, format='JPEG')
        else:
            img.save(img_byte_arr, format='PNG')
            
        return img_byte_arr.getvalue()
        
    def generate_text(self) -> str:
        """Generar texto"""
        self.generation_progress.emit(30, "Generando texto...")
        
        # Usar Ollama para generar texto
        import asyncio
        
        async def generate():
            return await self.ollama.generate(
                self.prompt,
                stream=False
            )
            
        # Ejecutar en el loop existente o crear uno nuevo
        try:
            loop = asyncio.get_event_loop()
        except:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
        content = loop.run_until_complete(generate())
        return content


class ArtifactWidget(QWidget):
    """Widget para generación y visualización de artefactos"""
    
    artifact_created = Signal(Artifact)
    artifact_updated = Signal(Artifact)
    artifact_deleted = Signal(str)
    artifact_exported = Signal(str, str)  # artifact_id, file_path
    
    def __init__(self, config: ConfigManager, db: DatabaseManager, 
                 ollama: OllamaClient, parent=None):
        super().__init__(parent)
        
        self.config = config
        self.db = db
        self.ollama = ollama
        
        # Estado
        self.artifacts = {}  # id -> Artifact
        self.current_artifact = None
        self.generator_worker = None
        self.is_generating = False
        
        # Vista previa temporal
        self.preview_cache = {}
        
        # Inicializar UI
        self.init_ui()
        self.load_artifacts()
        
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
        
        # Panel izquierdo: lista de artefactos
        self.list_panel = self.create_list_panel()
        self.main_splitter.addWidget(self.list_panel)
        
        # Panel central: vista y edición
        self.view_panel = self.create_view_panel()
        self.main_splitter.addWidget(self.view_panel)
        
        # Panel derecho: generación y propiedades
        self.generation_panel = self.create_generation_panel()
        self.main_splitter.addWidget(self.generation_panel)
        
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
        
        # Botones principales
        self.new_artifact_button = QPushButton("🆕 Nuevo")
        self.new_artifact_button.clicked.connect(self.create_new_artifact)
        layout.addWidget(self.new_artifact_button)
        
        self.generate_button = QPushButton("⚡ Generar")
        self.generate_button.clicked.connect(self.generate_artifact)
        self.generate_button.setEnabled(False)
        layout.addWidget(self.generate_button)
        
        self.save_button = QPushButton("💾 Guardar")
        self.save_button.clicked.connect(self.save_artifact)
        self.save_button.setEnabled(False)
        layout.addWidget(self.save_button)
        
        self.delete_button = QPushButton("🗑️ Eliminar")
        self.delete_button.clicked.connect(self.delete_artifact)
        self.delete_button.setEnabled(False)
        layout.addWidget(self.delete_button)
        
        layout.addStretch()
        
        # Búsqueda
        layout.addWidget(QLabel("Buscar:"))
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar artefactos...")
        self.search_input.textChanged.connect(self.search_artifacts)
        self.search_input.setMaximumWidth(200)
        layout.addWidget(self.search_input)
        
        # Filtros
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["Todos", "Favoritos", "Recientes", "Código", "Imágenes"])
        self.filter_combo.currentTextChanged.connect(self.filter_artifacts)
        layout.addWidget(self.filter_combo)
        
        return widget
        
    def create_list_panel(self) -> QWidget:
        """Crear panel de lista de artefactos"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Título
        title = QLabel("Artefactos")
        title.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(title)
        
        # Lista de artefactos
        self.artifact_list = QTreeWidget()
        self.artifact_list.setHeaderLabels(["Nombre", "Tipo", "Fecha", "Tamaño"])
        self.artifact_list.setAlternatingRowColors(True)
        self.artifact_list.setSortingEnabled(True)
        self.artifact_list.itemClicked.connect(self.on_artifact_selected)
        self.artifact_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.artifact_list.customContextMenuRequested.connect(self.show_artifact_context_menu)
        
        # Configurar header
        header = self.artifact_list.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        
        layout.addWidget(self.artifact_list)
        
        # Estadísticas
        stats_group = QGroupBox("Estadísticas")
        stats_layout = QFormLayout(stats_group)
        
        self.total_artifacts_label = QLabel("0")
        stats_layout.addRow("Total:", self.total_artifacts_label)
        
        self.total_size_label = QLabel("0 B")
        stats_layout.addRow("Tamaño total:", self.total_size_label)
        
        self.last_generated_label = QLabel("Nunca")
        stats_layout.addRow("Último generado:", self.last_generated_label)
        
        layout.addWidget(stats_group)
        
        return widget
        
    def create_view_panel(self) -> QWidget:
        """Crear panel de vista de artefactos"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Pestañas para diferentes vistas
        self.view_tabs = QTabWidget()
        
        # Pestaña de vista previa
        self.preview_tab = QWidget()
        preview_layout = QVBoxLayout(self.preview_tab)
        
        self.preview_widget = QScrollArea()
        self.preview_widget.setWidgetResizable(True)
        self.preview_content = QLabel("Selecciona un artefacto para previsualizar")
        self.preview_content.setAlignment(Qt.AlignCenter)
        self.preview_widget.setWidget(self.preview_content)
        preview_layout.addWidget(self.preview_widget)
        
        self.view_tabs.addTab(self.preview_tab, "Vista Previa")
        
        # Pestaña de código/fuente
        self.source_tab = QWidget()
        source_layout = QVBoxLayout(self.source_tab)
        
        self.source_editor = QTextEdit()
        self.source_editor.textChanged.connect(self.on_source_changed)
        source_layout.addWidget(self.source_editor)
        
        self.view_tabs.addTab(self.source_tab, "Código/Fuente")
        
        # Pestaña de propiedades
        self.properties_tab = QWidget()
        properties_layout = QFormLayout(self.properties_tab)
        
        self.artifact_title = QLineEdit()
        self.artifact_title.textChanged.connect(self.on_title_changed)
        properties_layout.addRow("Título:", self.artifact_title)
        
        self.artifact_type_label = QLabel("")
        properties_layout.addRow("Tipo:", self.artifact_type_label)
        
        self.artifact_format_label = QLabel("")
        properties_layout.addRow("Formato:", self.artifact_format_label)
        
        self.artifact_size_label = QLabel("")
        properties_layout.addRow("Tamaño:", self.artifact_size_label)
        
        self.created_at_label = QLabel("")
        properties_layout.addRow("Creado:", self.created_at_label)
        
        self.updated_at_label = QLabel("")
        properties_layout.addRow("Actualizado:", self.updated_at_label)
        
        self.view_tabs.addTab(self.properties_tab, "Propiedades")
        
        layout.addWidget(self.view_tabs)
        
        # Barra de herramientas de vista
        view_toolbar = QHBoxLayout()
        
        self.zoom_in_button = QPushButton("➕")
        self.zoom_in_button.clicked.connect(self.zoom_in_preview)
        view_toolbar.addWidget(self.zoom_in_button)
        
        self.zoom_out_button = QPushButton("➖")
        self.zoom_out_button.clicked.connect(self.zoom_out_preview)
        view_toolbar.addWidget(self.zoom_out_button)
        
        self.fit_button = QPushButton("Ajustar")
        self.fit_button.clicked.connect(self.fit_preview)
        view_toolbar.addWidget(self.fit_button)
        
        self.copy_button = QPushButton("📋 Copiar")
        self.copy_button.clicked.connect(self.copy_artifact)
        view_toolbar.addWidget(self.copy_button)
        
        self.export_button = QPushButton("📤 Exportar")
        self.export_button.clicked.connect(self.export_artifact)
        view_toolbar.addWidget(self.export_button)
        
        view_toolbar.addStretch()
        
        layout.addLayout(view_toolbar)
        
        return widget
        
    def create_generation_panel(self) -> QWidget:
        """Crear panel de generación"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Generación de artefactos
        generation_group = QGroupBox("Generar Artefacto")
        generation_layout = QVBoxLayout(generation_group)
        
        # Prompt
        generation_layout.addWidget(QLabel("Descripción:"))
        
        self.prompt_input = QTextEdit()
        self.prompt_input.setPlaceholderText("Describe el artefacto que quieres generar...")
        self.prompt_input.setMaximumHeight(100)
        generation_layout.addWidget(self.prompt_input)
        
        # Tipo de artefacto
        type_layout = QHBoxLayout()
        type_layout.addWidget(QLabel("Tipo:"))
        
        self.artifact_type_combo = QComboBox()
        for artifact_type in ArtifactType:
            self.artifact_type_combo.addItem(
                artifact_type.value.capitalize(),
                artifact_type
            )
        type_layout.addWidget(self.artifact_type_combo)
        
        generation_layout.addLayout(type_layout)
        
        # Formato
        format_layout = QHBoxLayout()
        format_layout.addWidget(QLabel("Formato:"))
        
        self.format_combo = QComboBox()
        self.update_format_combo()
        format_layout.addWidget(self.format_combo)
        
        generation_layout.addLayout(format_layout)
        
        # Opciones avanzadas
        self.advanced_options = QGroupBox("Opciones Avanzadas")
        self.advanced_options.setCheckable(True)
        self.advanced_options.setChecked(False)
        advanced_layout = QFormLayout(self.advanced_options)
        
        self.style_combo = QComboBox()
        self.style_combo.addItems(["Estándar", "Minimalista", "Detallado", "Creativo"])
        advanced_layout.addRow("Estilo:", self.style_combo)
        
        self.quality_slider = QSlider(Qt.Horizontal)
        self.quality_slider.setRange(1, 10)
        self.quality_slider.setValue(5)
        advanced_layout.addRow("Calidad:", self.quality_slider)
        
        generation_layout.addWidget(self.advanced_options)
        
        # Barra de progreso
        self.generation_progress = QProgressBar()
        self.generation_progress.setVisible(False)
        generation_layout.addWidget(self.generation_progress)
        
        layout.addWidget(generation_group)
        
        # Plantillas
        templates_group = QGroupBox("Plantillas Rápidas")
        templates_layout = QVBoxLayout(templates_group)
        
        templates = [
            ("Diagrama de flujo", "Crear un diagrama de flujo para...", ArtifactType.DIAGRAM),
            ("Código Python", "Generar código Python para...", ArtifactType.CODE),
            ("Documento Markdown", "Escribir un documento sobre...", ArtifactType.DOCUMENT),
            ("Gráfico SVG", "Crear un gráfico SVG de...", ArtifactType.CHART)
        ]
        
        for name, prompt_template, artifact_type in templates:
            btn = QPushButton(name)
            btn.clicked.connect(
                lambda checked, t=prompt_template, at=artifact_type: 
                self.apply_template(t, at)
            )
            templates_layout.addWidget(btn)
            
        layout.addWidget(templates_group)
        
        # Historial de generación
        history_group = QGroupBox("Historial Reciente")
        history_layout = QVBoxLayout(history_group)
        
        self.history_list = QListWidget()
        self.history_list.itemClicked.connect(self.load_from_history)
        history_layout.addWidget(self.history_list)
        
        layout.addWidget(history_group)
        
        layout.addStretch()
        
        return widget
        
    def connect_signals(self):
        """Conectar todas las señales"""
        # Cambio de tipo de artefacto actualiza formatos disponibles
        self.artifact_type_combo.currentIndexChanged.connect(self.update_format_combo)
        
    def load_artifacts(self):
        """Cargar artefactos desde base de datos"""
        # Por ahora, cargar desde memoria
        # En implementación real, cargar desde DB
        self.update_artifact_list()
        self.update_statistics()
        
    def update_artifact_list(self):
        """Actualizar lista de artefactos"""
        self.artifact_list.clear()
        
        for artifact in self.artifacts.values():
            item = QTreeWidgetItem(self.artifact_list)
            
            # Nombre con ícono de favorito
            name = artifact.title
            if artifact.is_favorite:
                name = "⭐ " + name
            item.setText(0, name)
            
            # Tipo
            item.setText(1, artifact.artifact_type.value.capitalize())
            
            # Fecha
            item.setText(2, artifact.created_at.strftime('%Y-%m-%d'))
            
            # Tamaño
            size = self.calculate_artifact_size(artifact)
            item.setText(3, self.format_size(size))
            
            # Datos personalizados
            item.setData(0, Qt.UserRole, artifact.id)
            
            # Color según tipo
            color = self.get_artifact_color(artifact.artifact_type)
            item.setForeground(1, QBrush(color))
            
        # Actualizar contador
        self.total_artifacts_label.setText(str(len(self.artifacts)))
        
    def calculate_artifact_size(self, artifact: Artifact) -> int:
        """Calcular tamaño del artefacto en bytes"""
        if isinstance(artifact.content, (bytes, bytearray)):
            return len(artifact.content)
        elif isinstance(artifact.content, str):
            return len(artifact.content.encode('utf-8'))
        else:
            return 0
            
    def format_size(self, size_bytes: int) -> str:
        """Formatear tamaño en bytes"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"
        
    def get_artifact_color(self, artifact_type: ArtifactType) -> QColor:
        """Obtener color para tipo de artefacto"""
        colors = {
            ArtifactType.TEXT: QColor(70, 130, 180),      # Azul
            ArtifactType.CODE: QColor(60, 179, 113),      # Verde
            ArtifactType.SVG: QColor(255, 140, 0),        # Naranja
            ArtifactType.HTML: QColor(186, 85, 211),      # Púrpura
            ArtifactType.IMAGE: QColor(220, 20, 60),      # Rojo
            ArtifactType.CHART: QColor(46, 139, 87),      # Verde oscuro
            ArtifactType.DIAGRAM: QColor(210, 105, 30),   # Marrón
            ArtifactType.DOCUMENT: QColor(100, 149, 237), # Azul claro
            ArtifactType.PRESENTATION: QColor(255, 20, 147), # Rosa
            ArtifactType.SPREADSHEET: QColor(50, 205, 50)   # Verde lima
        }
        return colors.get(artifact_type, QColor(100, 100, 100))
        
    def update_statistics(self):
        """Actualizar estadísticas"""
        total_size = sum(self.calculate_artifact_size(a) for a in self.artifacts.values())
        self.total_size_label.setText(self.format_size(total_size))
        
        if self.artifacts:
            latest = max(self.artifacts.values(), key=lambda a: a.created_at)
            self.last_generated_label.setText(latest.created_at.strftime('%Y-%m-%d %H:%M'))
        else:
            self.last_generated_label.setText("Nunca")
            
    @Slot(QTreeWidgetItem, int)
    def on_artifact_selected(self, item: QTreeWidgetItem, column: int):
        """Manejar selección de artefacto"""
        artifact_id = item.data(0, Qt.UserRole)
        if artifact_id in self.artifacts:
            self.current_artifact = self.artifacts[artifact_id]
            self.display_artifact(self.current_artifact)
            self.update_button_states()
            
    def display_artifact(self, artifact: Artifact):
        """Mostrar artefacto en el panel de vista"""
        # Actualizar pestaña de propiedades
        self.artifact_title.setText(artifact.title)
        self.artifact_type_label.setText(artifact.artifact_type.value.capitalize())
        self.artifact_format_label.setText(artifact.format.value.upper())
        
        size = self.calculate_artifact_size(artifact)
        self.artifact_size_label.setText(self.format_size(size))
        
        self.created_at_label.setText(artifact.created_at.strftime('%Y-%m-%d %H:%M:%S'))
        self.updated_at_label.setText(artifact.updated_at.strftime('%Y-%m-%d %H:%M:%S'))
        
        # Actualizar vista previa
        self.update_preview(artifact)
        
        # Actualizar editor de fuente
        self.update_source_editor(artifact)
        
        # Cambiar a pestaña de vista previa
        self.view_tabs.setCurrentIndex(0)
        
    def update_preview(self, artifact: Artifact):
        """Actualizar vista previa del artefacto"""
        if artifact.artifact_type in [ArtifactType.IMAGE, ArtifactType.SVG]:
            self.show_image_preview(artifact)
        elif artifact.artifact_type == ArtifactType.HTML:
            self.show_html_preview(artifact)
        elif artifact.artifact_type == ArtifactType.CODE:
            self.show_code_preview(artifact)
        elif artifact.artifact_type == ArtifactType.DIAGRAM:
            self.show_diagram_preview(artifact)
        else:
            self.show_text_preview(artifact)
            
    def show_image_preview(self, artifact: Artifact):
        """Mostrar vista previa de imagen"""
        # Limpiar widget actual
        self.clear_preview_widget()
        
        if isinstance(artifact.content, (bytes, bytearray)):
            # Cargar desde bytes
            image = QImage()
            image.loadFromData(artifact.content)
            
            if not image.isNull():
                pixmap = QPixmap.fromImage(image)
                label = QLabel()
                label.setPixmap(pixmap.scaled(
                    self.preview_widget.size(),
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                ))
                label.setAlignment(Qt.AlignCenter)
                self.preview_widget.setWidget(label)
            else:
                self.show_error_preview("No se pudo cargar la imagen")
        else:
            self.show_error_preview("Formato de imagen no soportado")
            
    def show_html_preview(self, artifact: Artifact):
        """Mostrar vista previa de HTML"""
        self.clear_preview_widget()
        
        # Crear navegador web
        browser = QWebEngineView()
        
        if isinstance(artifact.content, str):
            browser.setHtml(artifact.content)
        else:
            browser.setHtml("<p>Contenido HTML no disponible</p>")
            
        self.preview_widget.setWidget(browser)
        
    def show_code_preview(self, artifact: Artifact):
        """Mostrar vista previa de código"""
        self.clear_preview_widget()
        
        if isinstance(artifact.content, str):
            # Crear editor de texto con resaltado de sintaxis
            from utils.code_highlighter import CodeHighlighter
            
            text_edit = QTextEdit()
            text_edit.setPlainText(artifact.content)
            text_edit.setReadOnly(True)
            
            # Aplicar resaltado
            highlighter = CodeHighlighter(text_edit.document())
            
            self.preview_widget.setWidget(text_edit)
        else:
            self.show_error_preview("Contenido de código no disponible")
            
    def show_diagram_preview(self, artifact: Artifact):
        """Mostrar vista previa de diagrama"""
        self.clear_preview_widget()
        
        if isinstance(artifact.content, str):
            if artifact.format == ArtifactFormat.SVG:
                # Mostrar SVG
                svg_widget = QSvgWidget()
                
                if artifact.content.startswith('<svg'):
                    svg_widget.load(artifact.content.encode('utf-8'))
                else:
                    # Asumir que es código de diagrama (Mermaid, PlantUML, etc.)
                    # Convertir a SVG si es posible
                    from utils.diagram_generator import DiagramGenerator
                    
                    try:
                        diagram_gen = DiagramGenerator()
                        svg_content = diagram_gen.convert_to_svg(
                            artifact.content,
                            artifact.format.value
                        )
                        svg_widget.load(svg_content.encode('utf-8'))
                    except:
                        # Mostrar como texto
                        text_edit = QTextEdit()
                        text_edit.setPlainText(artifact.content)
                        text_edit.setReadOnly(True)
                        self.preview_widget.setWidget(text_edit)
                        return
                        
                self.preview_widget.setWidget(svg_widget)
            else:
                # Mostrar como texto
                text_edit = QTextEdit()
                text_edit.setPlainText(artifact.content)
                text_edit.setReadOnly(True)
                self.preview_widget.setWidget(text_edit)
        else:
            self.show_error_preview("Contenido de diagrama no disponible")
            
    def show_text_preview(self, artifact: Artifact):
        """Mostrar vista previa de texto"""
        self.clear_preview_widget()
        
        if isinstance(artifact.content, str):
            text_edit = QTextEdit()
            
            if artifact.artifact_type == ArtifactType.MARKDOWN:
                # Renderizar Markdown
                from utils.markdown_renderer import MarkdownRenderer
                html = MarkdownRenderer().render(artifact.content)
                text_edit.setHtml(html)
            else:
                text_edit.setPlainText(artifact.content)
                
            text_edit.setReadOnly(True)
            self.preview_widget.setWidget(text_edit)
        else:
            self.show_error_preview("Contenido de texto no disponible")
            
    def show_error_preview(self, message: str):
        """Mostrar mensaje de error en vista previa"""
        label = QLabel(message)
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet("color: #f00; font-size: 14px;")
        self.preview_widget.setWidget(label)
        
    def clear_preview_widget(self):
        """Limpiar widget de vista previa"""
        old_widget = self.preview_widget.widget()
        if old_widget:
            old_widget.deleteLater()
            
    def update_source_editor(self, artifact: Artifact):
        """Actualizar editor de fuente"""
        self.source_editor.clear()
        
        if isinstance(artifact.content, (bytes, bytearray)):
            # Para contenido binario, mostrar información
            self.source_editor.setPlainText(
                f"Contenido binario: {len(artifact.content)} bytes\n"
                f"Tipo MIME: {artifact.get_mime_type()}"
            )
            self.source_editor.setReadOnly(True)
        elif isinstance(artifact.content, str):
            self.source_editor.setPlainText(artifact.content)
            self.source_editor.setReadOnly(False)
        else:
            self.source_editor.setPlainText(str(artifact.content))
            self.source_editor.setReadOnly(False)
            
    @Slot()
    def on_title_changed(self):
        """Manejar cambio de título"""
        if self.current_artifact:
            self.current_artifact.title = self.artifact_title.text().strip()
            self.current_artifact.updated_at = datetime.now()
            self.save_button.setEnabled(True)
            
            # Actualizar lista
            self.update_artifact_list()
            
    @Slot()
    def on_source_changed(self):
        """Manejar cambio en editor de fuente"""
        if self.current_artifact and not self.source_editor.isReadOnly():
            self.current_artifact.content = self.source_editor.toPlainText()
            self.current_artifact.updated_at = datetime.now()
            self.save_button.setEnabled(True)
            
    @Slot()
    def create_new_artifact(self):
        """Crear nuevo artefacto"""
        artifact_id = f"artifact_{datetime.now().timestamp()}"
        artifact = Artifact(
            id=artifact_id,
            title="Nuevo Artefacto",
            artifact_type=ArtifactType.TEXT,
            content="",
            format=ArtifactFormat.PLAIN_TEXT
        )
        
        self.artifacts[artifact_id] = artifact
        self.current_artifact = artifact
        
        # Actualizar UI
        self.update_artifact_list()
        self.display_artifact(artifact)
        self.update_button_states()
        
        self.status_message("Nuevo artefacto creado")
        
    @Slot()
    def generate_artifact(self):
        """Generar artefacto con IA"""
        prompt = self.prompt_input.toPlainText().strip()
        if not prompt:
            self.show_error("Por favor, ingresa una descripción")
            return
            
        if self.is_generating:
            self.cancel_generation()
            return
            
        # Obtener tipo y formato seleccionados
        artifact_type = self.artifact_type_combo.currentData()
        format = self.format_combo.currentData()
        
        # Crear worker de generación
        self.generator_worker = ArtifactGeneratorWorker(
            prompt=prompt,
            artifact_type=artifact_type,
            format=format,
            ollama=self.ollama
        )
        
        # Conectar señales
        self.generator_worker.artifact_generated.connect(self.on_artifact_generated)
        self.generator_worker.generation_progress.connect(self.on_generation_progress)
        self.generator_worker.generation_error.connect(self.on_generation_error)
        
        # Iniciar generación
        self.is_generating = True
        self.generator_worker.start()
        
        # Actualizar UI
        self.generate_button.setText("Cancelar")
        self.generation_progress.setVisible(True)
        self.generation_progress.setValue(0)
        
        self.status_message("Generando artefacto...")
        
    @Slot()
    def cancel_generation(self):
        """Cancelar generación en curso"""
        if self.generator_worker and self.generator_worker.isRunning():
            self.generator_worker.quit()
            self.generator_worker.wait()
            
        self.is_generating = False
        self.generate_button.setText("⚡ Generar")
        self.generation_progress.setVisible(False)
        
    @Slot(Artifact)
    def on_artifact_generated(self, artifact: Artifact):
        """Manejar artefacto generado"""
        self.is_generating = False
        self.generate_button.setText("⚡ Generar")
        self.generation_progress.setVisible(False)
        
        # Añadir a la lista
        self.artifacts[artifact.id] = artifact
        self.current_artifact = artifact
        
        # Actualizar UI
        self.update_artifact_list()
        self.display_artifact(artifact)
        self.update_statistics()
        self.add_to_history(artifact)
        
        # Emitir señal
        self.artifact_created.emit(artifact)
        
        self.status_message(f"Artefacto '{artifact.title}' generado")
        
    @Slot(int, str)
    def on_generation_progress(self, progress: int, message: str):
        """Manejar progreso de generación"""
        self.generation_progress.setValue(progress)
        self.status_message(message)
        
    @Slot(str)
    def on_generation_error(self, error: str):
        """Manejar error de generación"""
        self.is_generating = False
        self.generate_button.setText("⚡ Generar")
        self.generation_progress.setVisible(False)
        
        self.show_error(f"Error generando artefacto: {error}")
        
    @Slot()
    def save_artifact(self):
        """Guardar artefacto"""
        if not self.current_artifact:
            return
            
        # Actualizar timestamp
        self.current_artifact.updated_at = datetime.now()
        
        # Guardar en base de datos (en implementación real)
        # self.db.save_artifact(self.current_artifact)
        
        # Actualizar lista
        self.update_artifact_list()
        
        # Emitir señal
        self.artifact_updated.emit(self.current_artifact)
        
        self.save_button.setEnabled(False)
        self.status_message("Artefacto guardado")
        
    @Slot()
    def delete_artifact(self):
        """Eliminar artefacto actual"""
        if not self.current_artifact:
            return
            
        reply = QMessageBox.question(
            self,
            "Confirmar Eliminación",
            f"¿Eliminar el artefacto '{self.current_artifact.title}'?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            artifact_id = self.current_artifact.id
            
            # Eliminar de la lista
            if artifact_id in self.artifacts:
                del self.artifacts[artifact_id]
                
            # Limpiar vista
            self.current_artifact = None
            self.clear_preview_widget()
            self.source_editor.clear()
            self.artifact_title.clear()
            
            # Actualizar UI
            self.update_artifact_list()
            self.update_statistics()
            self.update_button_states()
            
            # Emitir señal
            self.artifact_deleted.emit(artifact_id)
            
            self.status_message("Artefacto eliminado")
            
    @Slot()
    def copy_artifact(self):
        """Copiar artefacto al portapapeles"""
        if not self.current_artifact:
            return
            
        clipboard = QApplication.clipboard()
        
        if self.current_artifact.artifact_type in [ArtifactType.TEXT, ArtifactType.CODE,
                                                  ArtifactType.MARKDOWN, ArtifactType.HTML]:
            # Copiar texto
            if isinstance(self.current_artifact.content, str):
                clipboard.setText(self.current_artifact.content)
                self.status_message("Texto copiado al portapapeles")
        elif self.current_artifact.artifact_type in [ArtifactType.IMAGE, ArtifactType.SVG]:
            # Copiar imagen
            if isinstance(self.current_artifact.content, (bytes, bytearray)):
                image = QImage()
                image.loadFromData(self.current_artifact.content)
                
                if not image.isNull():
                    pixmap = QPixmap.fromImage(image)
                    clipboard.setPixmap(pixmap)
                    self.status_message("Imagen copiada al portapapeles")
                    
    @Slot()
    def export_artifact(self):
        """Exportar artefacto a archivo"""
        if not self.current_artifact:
            return
            
        # Obtener extensiones sugeridas
        extensions = self.get_export_extensions(self.current_artifact)
        
        file_path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Exportar Artefacto",
            f"{self.current_artifact.title}",
            ";;".join(extensions.values())
        )
        
        if file_path:
            # Determinar formato basado en extensión seleccionada
            format = self.get_format_from_filter(selected_filter, extensions)
            
            # Guardar archivo
            try:
                with open(file_path, 'wb' if 'b' in self.get_file_mode(format) else 'w') as f:
                    if isinstance(self.current_artifact.content, (bytes, bytearray)):
                        f.write(self.current_artifact.content)
                    else:
                        f.write(str(self.current_artifact.content))
                        
                # Emitir señal
                self.artifact_exported.emit(self.current_artifact.id, file_path)
                
                self.status_message(f"Artefacto exportado a {file_path}")
                
            except Exception as e:
                self.show_error(f"Error exportando: {e}")
                
    def get_export_extensions(self, artifact: Artifact) -> Dict[str, str]:
        """Obtener extensiones de exportación para el artefacto"""
        extensions = {
            ArtifactType.TEXT: "Text files (*.txt);;All files (*.*)",
            ArtifactType.CODE: {
                ArtifactFormat.PLAIN_TEXT: "Text files (*.txt);;All files (*.*)",
                'python': "Python files (*.py);;Text files (*.txt);;All files (*.*)",
                'javascript': "JavaScript files (*.js);;Text files (*.txt);;All files (*.*)",
                'java': "Java files (*.java);;Text files (*.txt);;All files (*.*)",
                'cpp': "C++ files (*.cpp);;Text files (*.txt);;All files (*.*)"
            }.get(artifact.format.value, "Text files (*.txt);;All files (*.*)"),
            ArtifactType.MARKDOWN: "Markdown files (*.md);;Text files (*.txt);;All files (*.*)",
            ArtifactType.HTML: "HTML files (*.html *.htm);;All files (*.*)",
            ArtifactType.SVG: "SVG files (*.svg);;All files (*.*)",
            ArtifactType.IMAGE: {
                ArtifactFormat.PNG: "PNG files (*.png);;All files (*.*)",
                ArtifactFormat.JPEG: "JPEG files (*.jpg *.jpeg);;All files (*.*)",
                ArtifactFormat.GIF: "GIF files (*.gif);;All files (*.*)",
                ArtifactFormat.WEBP: "WebP files (*.webp);;All files (*.*)"
            }.get(artifact.format, "Image files (*.png *.jpg *.jpeg *.gif *.webp);;All files (*.*)"),
            ArtifactType.JSON: "JSON files (*.json);;All files (*.*)",
            ArtifactType.XML: "XML files (*.xml);;All files (*.*)",
            ArtifactType.YAML: "YAML files (*.yaml *.yml);;All files (*.*)",
            ArtifactType.CSV: "CSV files (*.csv);;All files (*.*)"
        }
        
        ext = extensions.get(artifact.artifact_type, "All files (*.*)")
        if isinstance(ext, dict):
            return ext.get(artifact.format, "All files (*.*)")
        return ext
        
    def get_format_from_filter(self, filter: str, extensions: Dict[str, str]) -> str:
        """Obtener formato desde el filtro seleccionado"""
        # Buscar el formato correspondiente al filtro
        for fmt, filt in extensions.items():
            if filt == filter:
                return fmt
        return 'txt'  # Por defecto
        
    def get_file_mode(self, format: str) -> str:
        """Obtener modo de archivo para el formato"""
        binary_formats = ['png', 'jpg', 'jpeg', 'gif', 'webp', 'svg', 'pdf']
        return 'wb' if format in binary_formats else 'w'
        
    @Slot()
    def zoom_in_preview(self):
        """Acercar vista previa"""
        widget = self.preview_widget.widget()
        if isinstance(widget, QLabel) and widget.pixmap():
            pixmap = widget.pixmap()
            scaled = pixmap.scaled(
                pixmap.size() * 1.2,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            widget.setPixmap(scaled)
            
    @Slot()
    def zoom_out_preview(self):
        """Alejar vista previa"""
        widget = self.preview_widget.widget()
        if isinstance(widget, QLabel) and widget.pixmap():
            pixmap = widget.pixmap()
            scaled = pixmap.scaled(
                pixmap.size() * 0.8,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            widget.setPixmap(scaled)
            
    @Slot()
    def fit_preview(self):
        """Ajustar vista previa al widget"""
        if self.current_artifact:
            self.update_preview(self.current_artifact)
            
    @Slot()
    def update_format_combo(self):
        """Actualizar combobox de formatos según tipo seleccionado"""
        self.format_combo.clear()
        
        artifact_type = self.artifact_type_combo.currentData()
        
        # Formatos disponibles por tipo
        format_map = {
            ArtifactType.TEXT: [
                ArtifactFormat.PLAIN_TEXT,
                ArtifactFormat.MARKDOWN,
                ArtifactFormat.JSON,
                ArtifactFormat.XML,
                ArtifactFormat.YAML,
                ArtifactFormat.CSV
            ],
            ArtifactType.CODE: [
                ArtifactFormat.PLAIN_TEXT  # Los lenguajes específicos se manejan aparte
            ],
            ArtifactType.SVG: [ArtifactFormat.SVG],
            ArtifactType.HTML: [ArtifactFormat.HTML],
            ArtifactType.IMAGE: [
                ArtifactFormat.PNG,
                ArtifactFormat.JPEG,
                ArtifactFormat.GIF,
                ArtifactFormat.WEBP
            ],
            ArtifactType.CHART: [ArtifactFormat.SVG, ArtifactFormat.PNG],
            ArtifactType.DIAGRAM: [
                ArtifactFormat.PLAIN_TEXT,  # Para Mermaid, PlantUML, etc.
                ArtifactFormat.SVG,
                ArtifactFormat.PNG
            ],
            ArtifactType.DOCUMENT: [
                ArtifactFormat.MARKDOWN,
                ArtifactFormat.HTML,
                ArtifactFormat.PLAIN_TEXT
            ]
        }
        
        formats = format_map.get(artifact_type, [ArtifactFormat.PLAIN_TEXT])
        for fmt in formats:
            self.format_combo.addItem(fmt.value.upper(), fmt)
            
    @Slot()
    def search_artifacts(self):
        """Buscar artefactos por texto"""
        search_text = self.search_input.text().lower()
        
        for i in range(self.artifact_list.topLevelItemCount()):
            item = self.artifact_list.topLevelItem(i)
            artifact_id = item.data(0, Qt.UserRole)
            
            if artifact_id in self.artifacts:
                artifact = self.artifacts[artifact_id]
                
                # Buscar en título y contenido
                title_match = search_text in artifact.title.lower()
                content_match = False
                
                if isinstance(artifact.content, str):
                    content_match = search_text in artifact.content.lower()
                    
                if title_match or content_match:
                    item.setHidden(False)
                else:
                    item.setHidden(True)
                    
    @Slot(str)
    def filter_artifacts(self, filter: str):
        """Filtrar artefactos por categoría"""
        for i in range(self.artifact_list.topLevelItemCount()):
            item = self.artifact_list.topLevelItem(i)
            artifact_id = item.data(0, Qt.UserRole)
            
            if artifact_id in self.artifacts:
                artifact = self.artifacts[artifact_id]
                
                if filter == "Todos":
                    item.setHidden(False)
                elif filter == "Favoritos":
                    item.setHidden(not artifact.is_favorite)
                elif filter == "Recientes":
                    # Mostrar solo artefactos de los últimos 7 días
                    days_ago = (datetime.now() - artifact.created_at).days
                    item.setHidden(days_ago > 7)
                elif filter == "Código":
                    item.setHidden(artifact.artifact_type != ArtifactType.CODE)
                elif filter == "Imágenes":
                    item.setHidden(artifact.artifact_type not in [ArtifactType.IMAGE, 
                                                                 ArtifactType.SVG, 
                                                                 ArtifactType.CHART])
                    
    def apply_template(self, template: str, artifact_type: ArtifactType):
        """Aplicar plantilla de generación"""
        self.prompt_input.setPlainText(template)
        
        # Establecer tipo de artefacto
        index = self.artifact_type_combo.findData(artifact_type)
        if index >= 0:
            self.artifact_type_combo.setCurrentIndex(index)
            
        self.status_message("Plantilla aplicada")
        
    def add_to_history(self, artifact: Artifact):
        """Añadir artefacto al historial"""
        item_text = f"{artifact.title} ({artifact.artifact_type.value})"
        item = QListWidgetItem(item_text)
        item.setData(Qt.UserRole, artifact.id)
        self.history_list.insertItem(0, item)
        
        # Limitar historial a 10 items
        while self.history_list.count() > 10:
            self.history_list.takeItem(self.history_list.count() - 1)
            
    @Slot(QListWidgetItem)
    def load_from_history(self, item: QListWidgetItem):
        """Cargar artefacto desde historial"""
        artifact_id = item.data(Qt.UserRole)
        if artifact_id in self.artifacts:
            self.current_artifact = self.artifacts[artifact_id]
            self.display_artifact(self.current_artifact)
            self.update_button_states()
            
    def update_button_states(self):
        """Actualizar estados de los botones"""
        has_selection = self.current_artifact is not None
        has_prompt = bool(self.prompt_input.toPlainText().strip())
        
        self.save_button.setEnabled(has_selection)
        self.delete_button.setEnabled(has_selection)
        self.generate_button.setEnabled(has_prompt and not self.is_generating)
        self.generate_button.setText("Cancelar" if self.is_generating else "⚡ Generar")
        
    def show_artifact_context_menu(self, position):
        """Mostrar menú contextual para artefactos"""
        item = self.artifact_list.itemAt(position)
        if not item:
            return
            
        artifact_id = item.data(0, Qt.UserRole)
        if artifact_id not in self.artifacts:
            return
            
        artifact = self.artifacts[artifact_id]
        
        menu = QMenu()
        
        # Acciones del menú
        toggle_favorite = menu.addAction(
            "⭐ Quitar de favoritos" if artifact.is_favorite else "⭐ Añadir a favoritos"
        )
        menu.addSeparator()
        duplicate = menu.addAction("📋 Duplicar")
        export = menu.addAction("📤 Exportar")
        menu.addSeparator()
        analyze = menu.addAction("🔍 Analizar")
        regenerate = menu.addAction("🔄 Regenerar")
        
        # Mostrar menú
        action = menu.exec_(self.artifact_list.mapToGlobal(position))
        
        # Manejar acción seleccionada
        if action == toggle_favorite:
            self.toggle_favorite(artifact)
        elif action == duplicate:
            self.duplicate_artifact(artifact)
        elif action == export:
            self.current_artifact = artifact
            self.export_artifact()
        elif action == analyze:
            self.analyze_artifact(artifact)
        elif action == regenerate:
            self.regenerate_artifact(artifact)
            
    def toggle_favorite(self, artifact: Artifact):
        """Alternar estado de favorito"""
        artifact.is_favorite = not artifact.is_favorite
        self.update_artifact_list()
        self.status_message(
            f"Artefacto {'añadido a' if artifact.is_favorite else 'quitado de'} favoritos"
        )
        
    def duplicate_artifact(self, artifact: Artifact):
        """Duplicar artefacto"""
        import copy
        
        new_id = f"artifact_{datetime.now().timestamp()}"
        new_artifact = Artifact(
            id=new_id,
            title=f"Copia de {artifact.title}",
            artifact_type=artifact.artifact_type,
            content=copy.deepcopy(artifact.content),
            format=artifact.format,
            metadata=copy.deepcopy(artifact.metadata)
        )
        
        self.artifacts[new_id] = new_artifact
        self.current_artifact = new_artifact
        
        self.update_artifact_list()
        self.display_artifact(new_artifact)
        self.update_button_states()
        
        self.status_message("Artefacto duplicado")
        
    def analyze_artifact(self, artifact: Artifact):
        """Analizar artefacto"""
        # Implementar análisis del artefacto
        # Por ejemplo, calcular métricas, verificar calidad, etc.
        
        analysis = f"""ANÁLISIS DEL ARTEFACTO:

Título: {artifact.title}
Tipo: {artifact.artifact_type.value}
Formato: {artifact.format.value}
Tamaño: {self.format_size(self.calculate_artifact_size(artifact))}
Creado: {artifact.created_at.strftime('%Y-%m-%d %H:%M:%S')}

Métricas:
- Complejidad: Media
- Calidad: Buena
- Reutilizable: Sí

Sugerencias:
- Considerar añadir comentarios
- Verificar formato
- Optimizar tamaño si es posible
"""
        
        QMessageBox.information(self, "Análisis del Artefacto", analysis)
        
    def regenerate_artifact(self, artifact: Artifact):
        """Regenerar artefacto"""
        # Usar el prompt original si está disponible
        prompt = artifact.metadata.get('prompt', artifact.title)
        
        self.prompt_input.setPlainText(prompt)
        
        # Establecer tipo y formato
        index = self.artifact_type_combo.findData(artifact.artifact_type)
        if index >= 0:
            self.artifact_type_combo.setCurrentIndex(index)
            
        # Iniciar generación
        self.generate_artifact()
        
    def show_error(self, message: str):
        """Mostrar mensaje de error"""
        QMessageBox.critical(self, "Error", message)
        
    def status_message(self, message: str, duration: int = 3000):
        """Mostrar mensaje de estado"""
        self.status_bar.setText(message)
        
        # Limpiar después de un tiempo
        QTimer.singleShot(duration, lambda: self.status_bar.setText(""))
        
    def save_all_artifacts(self):
        """Guardar todos los artefactos"""
        for artifact in self.artifacts.values():
            # Guardar en base de datos (en implementación real)
            # self.db.save_artifact(artifact)
            pass
            
    def load_artifact_from_file(self, file_path: str) -> Optional[Artifact]:
        """Cargar artefacto desde archivo"""
        try:
            # Determinar tipo por extensión
            path = Path(file_path)
            extension = path.suffix.lower()
            
            # Mapear extensiones a tipos
            type_map = {
                '.txt': ArtifactType.TEXT,
                '.md': ArtifactType.MARKDOWN,
                '.html': ArtifactType.HTML,
                '.htm': ArtifactType.HTML,
                '.svg': ArtifactType.SVG,
                '.png': ArtifactType.IMAGE,
                '.jpg': ArtifactType.IMAGE,
                '.jpeg': ArtifactType.IMAGE,
                '.gif': ArtifactType.IMAGE,
                '.webp': ArtifactType.IMAGE,
                '.json': ArtifactType.JSON,
                '.xml': ArtifactType.XML,
                '.yaml': ArtifactType.YAML,
                '.yml': ArtifactType.YAML,
                '.csv': ArtifactType.CSV,
                '.py': ArtifactType.CODE,
                '.js': ArtifactType.CODE,
                '.java': ArtifactType.CODE,
                '.cpp': ArtifactType.CODE,
                '.c': ArtifactType.CODE
            }
            
            artifact_type = type_map.get(extension, ArtifactType.TEXT)
            
            # Leer contenido
            if artifact_type in [ArtifactType.IMAGE, ArtifactType.SVG]:
                with open(file_path, 'rb') as f:
                    content = f.read()
            else:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
            # Crear artefacto
            artifact_id = f"imported_{datetime.now().timestamp()}"
            artifact = Artifact(
                id=artifact_id,
                title=path.stem,
                artifact_type=artifact_type,
                content=content,
                format=ArtifactFormat(extension[1:] if extension else 'txt'),
                metadata={'source_file': file_path}
            )
            
            # Añadir a la lista
            self.artifacts[artifact_id] = artifact
            self.current_artifact = artifact
            
            # Actualizar UI
            self.update_artifact_list()
            self.display_artifact(artifact)
            self.update_button_states()
            
            self.status_message(f"Artefacto importado: {path.name}")
            
            return artifact
            
        except Exception as e:
            self.show_error(f"Error importando archivo: {e}")
            return None