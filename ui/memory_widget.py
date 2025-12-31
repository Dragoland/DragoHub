#!/usr/bin/env python3
"""
MemoryWidget - Widget de memoria a largo plazo
"""

import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from collections import defaultdict

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit,
    QListWidget, QListWidgetItem, QLabel, QTextEdit, QTreeWidget,
    QTreeWidgetItem, QSplitter, QProgressBar, QCheckBox, QGroupBox,
    QFormLayout, QSpinBox, QTabWidget, QComboBox, QDateEdit,
    QMenu, QHeaderView, QScrollArea, QMessageBox, QInputDialog,
    QSlider, QDialog, QDialogButtonBox
)
from PySide6.QtCore import (
    Qt, Signal, Slot, QTimer, QDate, QSize, QThread, pyqtSignal,
    QPropertyAnimation, QEasingCurve
)
from PySide6.QtGui import (
    QAction, QIcon, QFont, QTextCursor, QColor, QBrush,
    QTextCharFormat, QPainter, QPen, QLinearGradient,
    QPixmap, QImage
)

from config import ConfigManager
from database.db_manager import DatabaseManager
from core.ollama_client import OllamaClient
from utils.embedding_manager import EmbeddingManager
from utils.semantic_search import SemanticSearch


class MemoryWorker(QThread):
    """Worker para operaciones de memoria en segundo plano"""
    
    memory_processed = Signal(dict)  # processed memory
    search_completed = Signal(list)  # search results
    embedding_updated = Signal()  # embeddings updated
    
    def __init__(self, db: DatabaseManager, operation: str, data=None):
        super().__init__()
        self.db = db
        self.operation = operation
        self.data = data
        self.embedding_manager = EmbeddingManager()
        
    def run(self):
        if self.operation == "generate_embeddings":
            self.generate_embeddings()
        elif self.operation == "semantic_search":
            self.semantic_search(self.data)
        elif self.operation == "extract_keywords":
            self.extract_keywords(self.data)
            
    def generate_embeddings(self):
        """Generar embeddings para conversaciones"""
        conversations = self.db.get_all_conversations()
        
        for i, conv in enumerate(conversations):
            # Generar embedding del título y primeros mensajes
            content = f"{conv['title']}\n"
            messages = self.db.get_conversation_messages(conv['id'], limit=3)
            for msg in messages:
                content += f"{msg['role']}: {msg['content'][:200]}\n"
                
            embedding = self.embedding_manager.get_embedding(content)
            self.db.save_embedding(conv['id'], embedding, "conversation")
            
            # Emitir progreso
            progress = (i + 1) * 100 / len(conversations)
            self.memory_processed.emit({
                'type': 'progress',
                'progress': progress,
                'message': f"Procesando {i+1}/{len(conversations)}"
            })
            
        self.embedding_updated.emit()
        
    def semantic_search(self, query: str):
        """Búsqueda semántica"""
        results = self.db.semantic_search(query, limit=20)
        self.search_completed.emit(results)
        
    def extract_keywords(self, conversation_id: str):
        """Extraer palabras clave de conversación"""
        messages = self.db.get_conversation_messages(conversation_id)
        text = " ".join([msg['content'] for msg in messages])
        
        # Usar embedding manager para extraer keywords
        keywords = self.embedding_manager.extract_keywords(text, top_n=10)
        
        # Guardar keywords
        self.db.save_keywords(conversation_id, keywords)
        
        self.memory_processed.emit({
            'type': 'keywords',
            'conversation_id': conversation_id,
            'keywords': keywords
        })


class MemoryWidget(QWidget):
    """Widget de memoria a largo plazo"""
    
    memory_selected = Signal(dict)  # selected memory
    context_loaded = Signal(str)  # context loaded
    memory_deleted = Signal(str)  # memory deleted
    
    def __init__(self, config: ConfigManager, db: DatabaseManager, parent=None):
        super().__init__(parent)
        
        self.config = config
        self.db = db
        self.embedding_manager = EmbeddingManager()
        self.semantic_search = SemanticSearch()
        
        # Estado
        self.current_memory = None
        self.memories = []
        self.categories = []
        self.is_processing = False
        
        # Workers
        self.memory_worker = None
        
        # Inicializar UI
        self.init_ui()
        self.load_memories()
        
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
        
        # Panel izquierdo: lista de memorias
        self.list_panel = self.create_list_panel()
        self.main_splitter.addWidget(self.list_panel)
        
        # Panel central: vista y edición
        self.view_panel = self.create_view_panel()
        self.main_splitter.addWidget(self.view_panel)
        
        # Panel derecho: análisis y búsqueda
        self.analysis_panel = self.create_analysis_panel()
        self.main_splitter.addWidget(self.analysis_panel)
        
        # Configurar proporciones
        self.main_splitter.setSizes([300, 500, 300])
        
        layout.addWidget(self.main_splitter)
        
        # Barra de estado
        self.status_bar = QLabel("Memoria cargada")
        self.status_bar.setStyleSheet("color: #666; font-size: 12px; padding: 2px;")
        layout.addWidget(self.status_bar)
        
        # Conectar señales
        self.connect_signals()
        
    def create_toolbar(self) -> QWidget:
        """Crear barra de herramientas"""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Búsqueda
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar en memoria...")
        self.search_input.textChanged.connect(self.filter_memories)
        layout.addWidget(self.search_input, 3)
        
        # Filtro de categoría
        self.category_combo = QComboBox()
        self.category_combo.addItem("Todas las categorías")
        self.category_combo.currentTextChanged.connect(self.filter_by_category)
        layout.addWidget(self.category_combo, 2)
        
        # Filtro de fecha
        self.date_filter = QDateEdit()
        self.date_filter.setDate(QDate.currentDate())
        self.date_filter.setCalendarPopup(True)
        self.date_filter.dateChanged.connect(self.filter_by_date)
        layout.addWidget(QLabel("Desde:"))
        layout.addWidget(self.date_filter)
        
        # Botones
        self.refresh_button = QPushButton("↻")
        self.refresh_button.setToolTip("Actualizar")
        self.refresh_button.clicked.connect(self.refresh_memories)
        layout.addWidget(self.refresh_button)
        
        self.new_memory_button = QPushButton("➕ Nueva")
        self.new_memory_button.clicked.connect(self.create_memory)
        layout.addWidget(self.new_memory_button)
        
        self.analyze_button = QPushButton("🔍 Analizar")
        self.analyze_button.clicked.connect(self.analyze_memories)
        layout.addWidget(self.analyze_button)
        
        return widget
        
    def create_list_panel(self) -> QWidget:
        """Crear panel de lista de memorias"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Título
        title = QLabel("Memorias")
        title.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(title)
        
        # Lista de memorias
        self.memory_list = QTreeWidget()
        self.memory_list.setHeaderLabels(["Título", "Fecha", "Tamaño", "Categoría"])
        self.memory_list.setAlternatingRowColors(True)
        self.memory_list.setSortingEnabled(True)
        self.memory_list.itemClicked.connect(self.on_memory_selected)
        self.memory_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.memory_list.customContextMenuRequested.connect(self.show_memory_context_menu)
        
        # Configurar header
        header = self.memory_list.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        
        layout.addWidget(self.memory_list)
        
        # Contador
        self.counter_label = QLabel("0 memorias")
        self.counter_label.setStyleSheet("color: #666; font-size: 12px;")
        layout.addWidget(self.counter_label)
        
        return widget
        
    def create_view_panel(self) -> QWidget:
        """Crear panel de vista de memoria"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Título editable
        title_layout = QHBoxLayout()
        title_layout.addWidget(QLabel("Título:"))
        
        self.memory_title = QLineEdit()
        self.memory_title.textChanged.connect(self.on_title_changed)
        title_layout.addWidget(self.memory_title)
        
        self.save_title_button = QPushButton("💾")
        self.save_title_button.setToolTip("Guardar título")
        self.save_title_button.clicked.connect(self.save_memory_title)
        self.save_title_button.setEnabled(False)
        title_layout.addWidget(self.save_title_button)
        
        layout.addLayout(title_layout)
        
        # Pestañas
        self.tab_widget = QTabWidget()
        
        # Pestaña de contenido
        self.content_tab = QWidget()
        content_layout = QVBoxLayout(self.content_tab)
        
        self.content_editor = QTextEdit()
        self.content_editor.textChanged.connect(self.on_content_changed)
        content_layout.addWidget(self.content_editor)
        
        # Barra de herramientas de edición
        edit_toolbar = QHBoxLayout()
        
        self.bold_button = QPushButton("B")
        self.bold_button.clicked.connect(lambda: self.format_text("bold"))
        edit_toolbar.addWidget(self.bold_button)
        
        self.italic_button = QPushButton("I")
        self.italic_button.clicked.connect(lambda: self.format_text("italic"))
        edit_toolbar.addWidget(self.italic_button)
        
        self.code_button = QPushButton("</>")
        self.code_button.clicked.connect(lambda: self.format_text("code"))
        edit_toolbar.addWidget(self.code_button)
        
        edit_toolbar.addStretch()
        
        self.save_content_button = QPushButton("💾 Guardar Contenido")
        self.save_content_button.clicked.connect(self.save_memory_content)
        self.save_content_button.setEnabled(False)
        edit_toolbar.addWidget(self.save_content_button)
        
        content_layout.addLayout(edit_toolbar)
        
        self.tab_widget.addTab(self.content_tab, "Contenido")
        
        # Pestaña de metadatos
        self.metadata_tab = QWidget()
        metadata_layout = QFormLayout(self.metadata_tab)
        
        self.metadata_table = QTreeWidget()
        self.metadata_table.setHeaderLabels(["Clave", "Valor"])
        self.metadata_table.setColumnCount(2)
        metadata_layout.addWidget(self.metadata_table)
        
        self.tab_widget.addTab(self.metadata_tab, "Metadatos")
        
        # Pestaña de relaciones
        self.relations_tab = QWidget()
        relations_layout = QVBoxLayout(self.relations_tab)
        
        self.relations_list = QListWidget()
        relations_layout.addWidget(self.relations_list)
        
        relate_layout = QHBoxLayout()
        self.relate_combo = QComboBox()
        relate_layout.addWidget(self.relate_combo)
        
        self.relate_button = QPushButton("Relacionar")
        self.relate_button.clicked.connect(self.create_relation)
        relate_layout.addWidget(self.relate_button)
        
        relations_layout.addLayout(relate_layout)
        
        self.tab_widget.addTab(self.relations_tab, "Relaciones")
        
        layout.addWidget(self.tab_widget)
        
        return widget
        
    def create_analysis_panel(self) -> QWidget:
        """Crear panel de análisis"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Análisis semántico
        semantic_group = QGroupBox("Análisis Semántico")
        semantic_layout = QVBoxLayout(semantic_group)
        
        self.keywords_list = QListWidget()
        semantic_layout.addWidget(QLabel("Palabras clave:"))
        semantic_layout.addWidget(self.keywords_list)
        
        self.extract_keywords_button = QPushButton("Extraer Keywords")
        self.extract_keywords_button.clicked.connect(self.extract_keywords)
        semantic_layout.addWidget(self.extract_keywords_button)
        
        layout.addWidget(semantic_group)
        
        # Búsqueda semántica
        search_group = QGroupBox("Búsqueda Semántica")
        search_layout = QVBoxLayout(search_group)
        
        self.semantic_query = QLineEdit()
        self.semantic_query.setPlaceholderText("Buscar conceptos relacionados...")
        search_layout.addWidget(self.semantic_query)
        
        self.semantic_results = QListWidget()
        search_layout.addWidget(self.semantic_results)
        
        self.semantic_search_button = QPushButton("Buscar")
        self.semantic_search_button.clicked.connect(self.perform_semantic_search)
        search_layout.addWidget(self.semantic_search_button)
        
        layout.addWidget(search_group)
        
        # Estadísticas
        stats_group = QGroupBox("Estadísticas")
        stats_layout = QFormLayout(stats_group)
        
        self.total_memories_label = QLabel("0")
        stats_layout.addRow("Memorias totales:", self.total_memories_label)
        
        self.avg_size_label = QLabel("0")
        stats_layout.addRow("Tamaño promedio:", self.avg_size_label)
        
        self.last_updated_label = QLabel("Nunca")
        stats_layout.addRow("Última actualización:", self.last_updated_label)
        
        self.category_distribution = QLabel("")
        stats_layout.addRow("Distribución:", self.category_distribution)
        
        layout.addWidget(stats_group)
        
        layout.addStretch()
        
        return widget
        
    def connect_signals(self):
        """Conectar todas las señales"""
        # Señales internas
        pass
        
    def load_memories(self):
        """Cargar memorias desde base de datos"""
        self.memories = self.db.get_all_memories()
        self.update_memory_list()
        self.update_categories()
        self.update_statistics()
        
    def update_memory_list(self):
        """Actualizar lista de memorias"""
        self.memory_list.clear()
        
        for memory in self.memories:
            item = QTreeWidgetItem(self.memory_list)
            
            # Título
            item.setText(0, memory.get('title', 'Sin título'))
            
            # Fecha
            date_str = memory.get('created_at', '')
            if date_str:
                date = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                item.setText(1, date.strftime('%Y-%m-%d'))
                
            # Tamaño
            content = memory.get('content', '')
            size_kb = len(content.encode('utf-8')) / 1024
            item.setText(2, f"{size_kb:.1f} KB")
            
            # Categoría
            item.setText(3, memory.get('category', 'General'))
            
            # Datos personalizados
            item.setData(0, Qt.UserRole, memory)
            
            # Color por categoría
            category = memory.get('category', 'General')
            color = self.get_category_color(category)
            for i in range(4):
                item.setBackground(i, QBrush(color))
                
        # Actualizar contador
        self.counter_label.setText(f"{len(self.memories)} memorias")
        
    def update_categories(self):
        """Actualizar lista de categorías"""
        self.category_combo.clear()
        self.category_combo.addItem("Todas las categorías")
        
        categories = set()
        for memory in self.memories:
            if 'category' in memory:
                categories.add(memory['category'])
                
        for category in sorted(categories):
            self.category_combo.addItem(category)
            
    def update_statistics(self):
        """Actualizar estadísticas"""
        if not self.memories:
            return
            
        self.total_memories_label.setText(str(len(self.memories)))
        
        # Tamaño promedio
        total_size = 0
        for memory in self.memories:
            content = memory.get('content', '')
            total_size += len(content.encode('utf-8'))
            
        avg_size = total_size / len(self.memories) / 1024
        self.avg_size_label.setText(f"{avg_size:.1f} KB")
        
        # Última actualización
        if self.memories:
            dates = [m.get('updated_at', m.get('created_at', '')) for m in self.memories]
            dates = [d for d in dates if d]
            if dates:
                latest = max(dates)
                date_obj = datetime.fromisoformat(latest.replace('Z', '+00:00'))
                self.last_updated_label.setText(date_obj.strftime('%Y-%m-%d %H:%M'))
                
        # Distribución de categorías
        categories = defaultdict(int)
        for memory in self.memories:
            category = memory.get('category', 'General')
            categories[category] += 1
            
        dist_text = ", ".join([f"{k}: {v}" for k, v in categories.items()][:3])
        if len(categories) > 3:
            dist_text += "..."
        self.category_distribution.setText(dist_text)
        
    @Slot(QTreeWidgetItem, int)
    def on_memory_selected(self, item: QTreeWidgetItem, column: int):
        """Manejar selección de memoria"""
        memory = item.data(0, Qt.UserRole)
        if not memory:
            return
            
        self.current_memory = memory
        self.display_memory(memory)
        self.memory_selected.emit(memory)
        
    def display_memory(self, memory: Dict):
        """Mostrar memoria en el panel de vista"""
        # Título
        self.memory_title.setText(memory.get('title', ''))
        self.save_title_button.setEnabled(False)
        
        # Contenido
        self.content_editor.setPlainText(memory.get('content', ''))
        self.save_content_button.setEnabled(False)
        
        # Metadatos
        self.update_metadata_table(memory)
        
        # Relaciones
        self.update_relations(memory.get('id', ''))
        
        # Keywords
        self.update_keywords(memory.get('id', ''))
        
    def update_metadata_table(self, memory: Dict):
        """Actualizar tabla de metadatos"""
        self.metadata_table.clear()
        
        # Metadatos básicos
        basic_data = [
            ("ID", memory.get('id', '')),
            ("Creado", memory.get('created_at', '')),
            ("Actualizado", memory.get('updated_at', '')),
            ("Categoría", memory.get('category', '')),
            ("Importancia", str(memory.get('importance', 5))),
            ("Tamaño", f"{len(memory.get('content', '').encode('utf-8')) / 1024:.1f} KB")
        ]
        
        for key, value in basic_data:
            item = QTreeWidgetItem(self.metadata_table)
            item.setText(0, key)
            item.setText(1, str(value))
            
        # Metadatos personalizados
        custom_meta = memory.get('metadata', {})
        if custom_meta:
            custom_item = QTreeWidgetItem(self.metadata_table, ["Custom", ""])
            for key, value in custom_meta.items():
                child = QTreeWidgetItem(custom_item)
                child.setText(0, key)
                child.setText(1, str(value))
                
    def update_relations(self, memory_id: str):
        """Actualizar lista de relaciones"""
        self.relations_list.clear()
        self.relate_combo.clear()
        
        # Obtener relaciones
        relations = self.db.get_memory_relations(memory_id)
        for relation in relations:
            related_memory = self.db.get_memory(relation['related_id'])
            if related_memory:
                item_text = f"{related_memory['title']} ({relation['type']})"
                self.relations_list.addItem(item_text)
                
        # Cargar otras memorias para relacionar
        all_memories = self.db.get_all_memories()
        for memory in all_memories:
            if memory['id'] != memory_id:
                self.relate_combo.addItem(memory['title'], memory['id'])
                
    def update_keywords(self, memory_id: str):
        """Actualizar palabras clave"""
        self.keywords_list.clear()
        
        keywords = self.db.get_memory_keywords(memory_id)
        for keyword in keywords:
            self.keywords_list.addItem(f"{keyword['keyword']} ({keyword['relevance']:.2f})")
            
    @Slot()
    def on_title_changed(self):
        """Manejar cambio de título"""
        if self.current_memory:
            self.save_title_button.setEnabled(True)
            
    @Slot()
    def on_content_changed(self):
        """Manejar cambio de contenido"""
        if self.current_memory:
            self.save_content_button.setEnabled(True)
            
    @Slot()
    def save_memory_title(self):
        """Guardar título de memoria"""
        if not self.current_memory:
            return
            
        new_title = self.memory_title.text().strip()
        if new_title:
            self.db.update_memory_title(self.current_memory['id'], new_title)
            self.current_memory['title'] = new_title
            self.save_title_button.setEnabled(False)
            self.refresh_memories()
            self.status_message("Título guardado")
            
    @Slot()
    def save_memory_content(self):
        """Guardar contenido de memoria"""
        if not self.current_memory:
            return
            
        new_content = self.content_editor.toPlainText().strip()
        if new_content:
            self.db.update_memory_content(self.current_memory['id'], new_content)
            self.current_memory['content'] = new_content
            self.save_content_button.setEnabled(False)
            self.status_message("Contenido guardado")
            
    def format_text(self, format_type: str):
        """Aplicar formato al texto"""
        cursor = self.content_editor.textCursor()
        
        if format_type == "bold":
            fmt = QTextCharFormat()
            fmt.setFontWeight(75)  # Bold
            cursor.mergeCharFormat(fmt)
        elif format_type == "italic":
            fmt = QTextCharFormat()
            fmt.setFontItalic(True)
            cursor.mergeCharFormat(fmt)
        elif format_type == "code":
            fmt = QTextCharFormat()
            fmt.setFontFamily("Courier")
            fmt.setBackground(QColor(240, 240, 240))
            cursor.mergeCharFormat(fmt)
            
    @Slot()
    def filter_memories(self):
        """Filtrar memorias por texto"""
        filter_text = self.search_input.text().lower()
        
        for i in range(self.memory_list.topLevelItemCount()):
            item = self.memory_list.topLevelItem(i)
            memory = item.data(0, Qt.UserRole)
            
            # Buscar en título y contenido
            title = memory.get('title', '').lower()
            content = memory.get('content', '').lower()
            
            if filter_text in title or filter_text in content:
                item.setHidden(False)
            else:
                item.setHidden(True)
                
    @Slot(str)
    def filter_by_category(self, category: str):
        """Filtrar memorias por categoría"""
        if category == "Todas las categorías":
            # Mostrar todas
            for i in range(self.memory_list.topLevelItemCount()):
                item = self.memory_list.topLevelItem(i)
                item.setHidden(False)
        else:
            # Filtrar por categoría específica
            for i in range(self.memory_list.topLevelItemCount()):
                item = self.memory_list.topLevelItem(i)
                memory = item.data(0, Qt.UserRole)
                
                if memory.get('category', 'General') == category:
                    item.setHidden(False)
                else:
                    item.setHidden(True)
                    
    @Slot(QDate)
    def filter_by_date(self, date: QDate):
        """Filtrar memorias por fecha"""
        target_date = date.toPython()
        
        for i in range(self.memory_list.topLevelItemCount()):
            item = self.memory_list.topLevelItem(i)
            memory = item.data(0, Qt.UserRole)
            
            created_str = memory.get('created_at', '')
            if created_str:
                created_date = datetime.fromisoformat(created_str.replace('Z', '+00:00')).date()
                if created_date >= target_date:
                    item.setHidden(False)
                else:
                    item.setHidden(True)
                    
    @Slot()
    def refresh_memories(self):
        """Refrescar lista de memorias"""
        self.load_memories()
        self.status_message("Memorias actualizadas")
        
    @Slot()
    def create_memory(self):
        """Crear nueva memoria"""
        title, ok = QInputDialog.getText(
            self,
            "Nueva Memoria",
            "Título de la memoria:"
        )
        
        if ok and title:
            memory_id = self.db.create_memory(
                title=title,
                content="",
                category="General",
                importance=5
            )
            
            self.refresh_memories()
            self.status_message(f"Memoria '{title}' creada")
            
    @Slot()
    def analyze_memories(self):
        """Analizar memorias"""
        if self.memory_worker and self.memory_worker.isRunning():
            self.memory_worker.quit()
            
        self.memory_worker = MemoryWorker(self.db, "generate_embeddings")
        self.memory_worker.memory_processed.connect(self.on_memory_processed)
        self.memory_worker.embedding_updated.connect(self.on_embeddings_updated)
        self.memory_worker.start()
        
        self.is_processing = True
        self.status_message("Generando embeddings...")
        
    @Slot(dict)
    def on_memory_processed(self, data: Dict):
        """Manejar memoria procesada"""
        if data['type'] == 'progress':
            # Actualizar progreso
            self.status_message(data['message'])
            
    @Slot()
    def on_embeddings_updated(self):
        """Manejar actualización de embeddings"""
        self.is_processing = False
        self.status_message("Embeddings actualizados")
        
    @Slot()
    def extract_keywords(self):
        """Extraer palabras clave de la memoria actual"""
        if not self.current_memory:
            return
            
        if self.memory_worker and self.memory_worker.isRunning():
            self.memory_worker.quit()
            
        self.memory_worker = MemoryWorker(
            self.db,
            "extract_keywords",
            self.current_memory['id']
        )
        self.memory_worker.memory_processed.connect(self.on_keywords_extracted)
        self.memory_worker.start()
        
        self.status_message("Extrayendo palabras clave...")
        
    @Slot(dict)
    def on_keywords_extracted(self, data: Dict):
        """Manejar palabras clave extraídas"""
        if data['conversation_id'] == self.current_memory['id']:
            self.update_keywords(data['conversation_id'])
            self.status_message("Palabras clave extraídas")
            
    @Slot()
    def perform_semantic_search(self):
        """Realizar búsqueda semántica"""
        query = self.semantic_query.text().strip()
        if not query:
            return
            
        if self.memory_worker and self.memory_worker.isRunning():
            self.memory_worker.quit()
            
        self.memory_worker = MemoryWorker(self.db, "semantic_search", query)
        self.memory_worker.search_completed.connect(self.on_semantic_search_completed)
        self.memory_worker.start()
        
        self.status_message("Buscando...")
        
    @Slot(list)
    def on_semantic_search_completed(self, results: List[Dict]):
        """Manejar búsqueda semántica completada"""
        self.semantic_results.clear()
        
        for result in results:
            item_text = f"{result['title']} (Score: {result['similarity']:.3f})"
            self.semantic_results.addItem(item_text)
            
    @Slot()
    def create_relation(self):
        """Crear relación entre memorias"""
        if not self.current_memory:
            return
            
        related_id = self.relate_combo.currentData()
        if not related_id:
            return
            
        # Pedir tipo de relación
        relation_types = ["Similar", "Relacionado", "Dependiente", "Referencia", "Contraste"]
        relation_type, ok = QInputDialog.getItem(
            self,
            "Tipo de Relación",
            "Selecciona el tipo de relación:",
            relation_types,
            0,
            False
        )
        
        if ok and relation_type:
            self.db.create_memory_relation(
                self.current_memory['id'],
                related_id,
                relation_type
            )
            
            self.update_relations(self.current_memory['id'])
            self.status_message("Relación creada")
            
    def show_memory_context_menu(self, position):
        """Mostrar menú contextual para memorias"""
        item = self.memory_list.itemAt(position)
        if not item:
            return
            
        memory = item.data(0, Qt.UserRole)
        
        menu = QMenu()
        
        # Acciones del menú
        delete_action = menu.addAction("🗑️ Eliminar")
        export_action = menu.addAction("📤 Exportar")
        duplicate_action = menu.addAction("📋 Duplicar")
        menu.addSeparator()
        change_category = menu.addAction("📂 Cambiar Categoría")
        set_importance = menu.addAction("⭐ Establecer Importancia")
        
        # Mostrar menú
        action = menu.exec_(self.memory_list.mapToGlobal(position))
        
        # Manejar acción seleccionada
        if action == delete_action:
            self.delete_memory(memory['id'])
        elif action == export_action:
            self.export_memory(memory)
        elif action == duplicate_action:
            self.duplicate_memory(memory)
        elif action == change_category:
            self.change_memory_category(memory)
        elif action == set_importance:
            self.set_memory_importance(memory)
            
    def delete_memory(self, memory_id: str):
        """Eliminar memoria"""
        reply = QMessageBox.question(
            self,
            "Confirmar Eliminación",
            "¿Estás seguro de eliminar esta memoria?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.db.delete_memory(memory_id)
            self.refresh_memories()
            self.memory_deleted.emit(memory_id)
            self.status_message("Memoria eliminada")
            
    def export_memory(self, memory: Dict):
        """Exportar memoria"""
        # Implementar exportación a archivo
        pass
        
    def duplicate_memory(self, memory: Dict):
        """Duplicar memoria"""
        new_id = self.db.duplicate_memory(memory['id'])
        self.refresh_memories()
        self.status_message("Memoria duplicada")
        
    def change_memory_category(self, memory: Dict):
        """Cambiar categoría de memoria"""
        categories = ["General", "Personal", "Trabajo", "Estudio", "Ideas", "Proyectos"]
        
        new_category, ok = QInputDialog.getItem(
            self,
            "Cambiar Categoría",
            "Selecciona nueva categoría:",
            categories,
            0,
            True
        )
        
        if ok and new_category:
            self.db.update_memory_category(memory['id'], new_category)
            self.refresh_memories()
            self.status_message(f"Categoría cambiada a {new_category}")
            
    def set_memory_importance(self, memory: Dict):
        """Establecer importancia de memoria"""
        importance, ok = QInputDialog.getInt(
            self,
            "Importancia",
            "Importancia (1-10):",
            memory.get('importance', 5),
            1,
            10,
            1
        )
        
        if ok:
            self.db.update_memory_importance(memory['id'], importance)
            self.refresh_memories()
            self.status_message(f"Importancia establecida a {importance}")
            
    def get_category_color(self, category: str) -> QColor:
        """Obtener color para categoría"""
        color_map = {
            "General": QColor(240, 240, 240),
            "Personal": QColor(219, 237, 255),
            "Trabajo": QColor(255, 237, 219),
            "Estudio": QColor(237, 255, 219),
            "Ideas": QColor(255, 219, 237),
            "Proyectos": QColor(219, 255, 237)
        }
        return color_map.get(category, QColor(240, 240, 240))
        
    def status_message(self, message: str, duration: int = 3000):
        """Mostrar mensaje de estado"""
        self.status_bar.setText(message)
        
        # Limpiar después de un tiempo
        QTimer.singleShot(duration, lambda: self.status_bar.setText(""))
        
    def get_context_for_ai(self, memory_id: str = None) -> str:
        """Obtener contexto de memoria para IA"""
        if not memory_id and self.current_memory:
            memory_id = self.current_memory['id']
            
        if not memory_id:
            return ""
            
        memory = self.db.get_memory(memory_id)
        if not memory:
            return ""
            
        context = f"""MEMORIA: {memory['title']}

Categoría: {memory.get('category', 'General')}
Importancia: {memory.get('importance', 5)}/10
Actualizado: {memory.get('updated_at', memory.get('created_at', ''))}

Contenido:
{memory.get('content', '')}

Palabras clave: {', '.join([k['keyword'] for k in self.db.get_memory_keywords(memory_id)])}
"""
        return context