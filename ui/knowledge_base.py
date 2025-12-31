# ui/knowledge_base.py
"""
KnowledgeBaseWidget - Widget para gestionar bases de conocimiento.
"""

import os
from pathlib import Path
from typing import List, Dict, Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QTextEdit, QFileDialog,
    QMessageBox, QProgressBar, QSplitter, QGroupBox, QInputDialog
)
from PySide6.QtCore import Qt, Signal, QThread, pyqtSlot
from PySide6.QtGui import QIcon, QFont

from core.knowledge_base_manager import KnowledgeBaseManager

class KnowledgeBaseWidget(QWidget):
    """Widget para gestionar bases de conocimiento."""
    
    document_added = Signal(str)  # document_path
    document_removed = Signal(str)  # document_id
    query_executed = Signal(str, str)  # query, results
    
    def __init__(self, config, knowledge_base_manager: KnowledgeBaseManager):
        super().__init__()
        self.config = config
        self.kb_manager = knowledge_base_manager
        self.current_kb_id: Optional[str] = None
        
        self.init_ui()
        self.load_knowledge_bases()
    
    def init_ui(self):
        """Inicializa la interfaz de usuario."""
        main_layout = QVBoxLayout(self)
        
        # Barra de herramientas
        toolbar = QHBoxLayout()
        
        self.new_kb_btn = QPushButton("Nueva Base")
        self.new_kb_btn.setIcon(QIcon("assets/icons/new.png"))
        self.new_kb_btn.clicked.connect(self.create_knowledge_base)
        
        self.load_kb_btn = QPushButton("Cargar Base")
        self.load_kb_btn.setIcon(QIcon("assets/icons/load.png"))
        self.load_kb_btn.clicked.connect(self.load_knowledge_base)
        
        self.add_doc_btn = QPushButton("Añadir Documento")
        self.add_doc_btn.setIcon(QIcon("assets/icons/add-file.png"))
        self.add_doc_btn.clicked.connect(self.add_document)
        
        self.query_btn = QPushButton("Consultar")
        self.query_btn.setIcon(QIcon("assets/icons/search.png"))
        self.query_btn.clicked.connect(self.execute_query)
        
        toolbar.addWidget(self.new_kb_btn)
        toolbar.addWidget(self.load_kb_btn)
        toolbar.addWidget(self.add_doc_btn)
        toolbar.addWidget(self.query_btn)
        toolbar.addStretch()
        
        main_layout.addLayout(toolbar)
        
        # Splitter principal
        splitter = QSplitter(Qt.Horizontal)
        
        # Panel izquierdo: Documentos
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        docs_label = QLabel("Documentos")
        docs_label.setFont(QFont("Arial", 12, QFont.Bold))
        left_layout.addWidget(docs_label)
        
        self.documents_list = QListWidget()
        self.documents_list.itemDoubleClicked.connect(self.view_document)
        left_layout.addWidget(self.documents_list)
        
        # Botones de documentos
        doc_buttons = QHBoxLayout()
        self.remove_doc_btn = QPushButton("Eliminar")
        self.remove_doc_btn.setIcon(QIcon("assets/icons/delete.png"))
        self.remove_doc_btn.clicked.connect(self.remove_document)
        
        doc_buttons.addWidget(self.remove_doc_btn)
        doc_buttons.addStretch()
        left_layout.addLayout(doc_buttons)
        
        # Panel derecho: Consulta y resultados
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        # Consulta
        query_group = QGroupBox("Consulta")
        query_layout = QVBoxLayout(query_group)
        
        self.query_input = QTextEdit()
        self.query_input.setPlaceholderText("Escribe tu consulta aquí...")
        self.query_input.setMaximumHeight(100)
        query_layout.addWidget(self.query_input)
        
        right_layout.addWidget(query_group)
        
        # Resultados
        results_group = QGroupBox("Resultados")
        results_layout = QVBoxLayout(results_group)
        
        self.results_output = QTextEdit()
        self.results_output.setReadOnly(True)
        results_layout.addWidget(self.results_output)
        
        right_layout.addWidget(results_group)
        
        # Barra de progreso
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        right_layout.addWidget(self.progress_bar)
        
        # Añadir paneles al splitter
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([300, 500])
        
        main_layout.addWidget(splitter)
        
        # Estado
        self.status_label = QLabel("No hay base de conocimiento cargada")
        main_layout.addWidget(self.status_label)
    
    def load_knowledge_bases(self):
        """Carga las bases de conocimiento disponibles."""
        # Implementar según el gestor de bases de conocimiento
        pass
    
    def create_knowledge_base(self):
        """Crea una nueva base de conocimiento."""
        name, ok = QInputDialog.getText(self, "Nueva Base", "Nombre de la base:")
        if ok and name:
            self.current_kb_id = self.kb_manager.create_knowledge_base(name)
            self.status_label.setText(f"Base activa: {name}")
    
    def load_knowledge_base(self):
        """Carga una base de conocimiento existente."""
        # Diálogo para seleccionar base
        bases = self.kb_manager.list_knowledge_bases()
        if bases:
            name, ok = QInputDialog.getItem(self, "Cargar Base", "Selecciona base:", bases, 0, False)
            if ok:
                self.current_kb_id = self.kb_manager.load_knowledge_base(name)
                self.load_documents()
                self.status_label.setText(f"Base activa: {name}")
    
    def add_document(self):
        """Añade un documento a la base actual."""
        if not self.current_kb_id:
            QMessageBox.warning(self, "Error", "Primero carga una base de conocimiento")
            return
        
        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Seleccionar Documentos",
            str(Path.home()),
            "Documentos (*.pdf *.docx *.txt *.md);;Todos los archivos (*.*)"
        )
        
        for file_path in file_paths:
            try:
                doc_id = self.kb_manager.add_document(self.current_kb_id, file_path)
                self.documents_list.addItem(QListWidgetItem(Path(file_path).name))
                self.document_added.emit(file_path)
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo añadir documento: {e}")
    
    def remove_document(self):
        """Elimina el documento seleccionado."""
        current_item = self.documents_list.currentItem()
        if current_item and self.current_kb_id:
            reply = QMessageBox.question(
                self,
                "Eliminar Documento",
                "¿Estás seguro de eliminar este documento?",
                QMessageBox.Yes | QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                doc_name = current_item.text()
                self.kb_manager.remove_document(self.current_kb_id, doc_name)
                self.documents_list.takeItem(self.documents_list.row(current_item))
                self.document_removed.emit(doc_name)
    
    def execute_query(self):
        """Ejecuta una consulta en la base de conocimiento."""
        if not self.current_kb_id:
            QMessageBox.warning(self, "Error", "Primero carga una base de conocimiento")
            return
        
        query = self.query_input.toPlainText().strip()
        if not query:
            QMessageBox.warning(self, "Error", "Escribe una consulta")
            return
        
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Indeterminado
        
        # Ejecutar en segundo plano
        self.query_thread = QueryThread(self.kb_manager, self.current_kb_id, query)
        self.query_thread.results_ready.connect(self.display_results)
        self.query_thread.error_occurred.connect(self.handle_query_error)
        self.query_thread.finished.connect(self.query_finished)
        self.query_thread.start()
    
    @pyqtSlot(str)
    def display_results(self, results: str):
        """Muestra los resultados de la consulta."""
        self.results_output.setHtml(results)
        self.query_executed.emit(self.query_input.toPlainText(), results)
    
    @pyqtSlot(str)
    def handle_query_error(self, error: str):
        """Maneja errores en la consulta."""
        QMessageBox.critical(self, "Error en consulta", error)
    
    def query_finished(self):
        """Limpia después de terminar la consulta."""
        self.progress_bar.setVisible(False)
    
    def load_documents(self):
        """Carga los documentos de la base actual."""
        if self.current_kb_id:
            documents = self.kb_manager.get_documents(self.current_kb_id)
            self.documents_list.clear()
            for doc in documents:
                self.documents_list.addItem(QListWidgetItem(doc['name']))
    
    def view_document(self, item: QListWidgetItem):
        """Visualiza el documento seleccionado."""
        # Implementar visor de documentos
        pass

class QueryThread(QThread):
    """Hilo para ejecutar consultas en segundo plano."""
    
    results_ready = Signal(str)
    error_occurred = Signal(str)
    
    def __init__(self, kb_manager: KnowledgeBaseManager, kb_id: str, query: str):
        super().__init__()
        self.kb_manager = kb_manager
        self.kb_id = kb_id
        self.query = query
    
    def run(self):
        try:
            results = self.kb_manager.query(self.kb_id, self.query)
            self.results_ready.emit(results)
        except Exception as e:
            self.error_occurred.emit(str(e))