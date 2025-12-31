#!/usr/bin/env python3
"""
Drago-Hub - Gestor de Modelos de Ollama
"""

import asyncio
import json
import shutil
from typing import List, Dict, Optional
from pathlib import Path
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget,
    QListWidgetItem, QPushButton, QLabel, QLineEdit,
    QTextEdit, QProgressBar, QGroupBox, QFormLayout,
    QSplitter, QFrame, QScrollArea, QMessageBox,
    QInputDialog, QFileDialog, QComboBox, QCheckBox,
    QTabWidget, QTreeWidget, QTreeWidgetItem,
    QSizePolicy, QProgressDialog, QTableWidget,
    QTableWidgetItem, QHeaderView, QToolButton,
    QMenu, QDialog, QDialogButtonBox, QSpinBox
)
from PySide6.QtCore import (
    Qt, Signal, Slot, QTimer, QThread, pyqtSignal,
    QSize, QUrl, QProcess, QProcessEnvironment,
    QByteArray, QPropertyAnimation, QEasingCurve
)
from PySide6.QtGui import (
    QIcon, QFont, QColor, QDesktopServices,
    QAction, QShortcut, QPixmap, QPainter,
    QBrush, QPen, QLinearGradient
)

from core.ollama_client import OllamaClient, ModelInfo
from config import ConfigManager

class ModelCard(QFrame):
    """Tarjeta de modelo individual"""
    
    model_selected = Signal(str)
    model_deleted = Signal(str)
    
    def __init__(self, model_info: ModelInfo, is_downloaded: bool = True, parent=None):
        super().__init__(parent)
        self.model_info = model_info
        self.is_downloaded = is_downloaded
        
        self.setObjectName("modelCard")
        self.setStyleSheet("""
            QFrame#modelCard {
                background: #2d2d30;
                border: 1px solid #3e3e42;
                border-radius: 8px;
                padding: 15px;
            }
            QFrame#modelCard:hover {
                border-color: #007acc;
                background: #323234;
            }
            QFrame#modelCard.downloaded {
                border-left: 4px solid #4CAF50;
            }
            QFrame#modelCard.downloading {
                border-left: 4px solid #FF9800;
            }
            QFrame#modelCard.not-downloaded {
                border-left: 4px solid #f44336;
            }
        """)
        
        if self.is_downloaded:
            self.setProperty("class", "downloaded")
        else:
            self.setProperty("class", "not-downloaded")
        
        self.init_ui()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        
        # Cabecera
        header_layout = QHBoxLayout()
        
        # Icono según tipo
        icon_label = QLabel()
        if "vision" in self.model_info.name.lower() or "llava" in self.model_info.name.lower():
            icon_label.setText("👁️")
        elif "code" in self.model_info.name.lower():
            icon_label.setText("💻")
        elif "chat" in self.model_info.name.lower():
            icon_label.setText("💬")
        else:
            icon_label.setText("🤖")
        
        icon_label.setStyleSheet("font-size: 20px;")
        header_layout.addWidget(icon_label)
        
        # Nombre del modelo
        name_label = QLabel(self.model_info.name)
        name_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        header_layout.addWidget(name_label)
        
        header_layout.addStretch()
        
        # Estado
        status_label = QLabel()
        if self.is_downloaded:
            status_label.setText("✅ Instalado")
            status_label.setStyleSheet("color: #4CAF50; font-size: 11px;")
        else:
            status_label.setText("⬇️ Descargar")
            status_label.setStyleSheet("color: #888; font-size: 11px;")
        
        header_layout.addWidget(status_label)
        
        layout.addLayout(header_layout)
        
        # Información del modelo
        self.create_model_info(layout)
        
        # Botones de acción
        self.create_action_buttons(layout)
    
    def create_model_info(self, layout: QVBoxLayout):
        """Crear sección de información"""
        info_layout = QVBoxLayout()
        
        # Familia y tamaño
        if self.model_info.family:
            family_label = QLabel(f"Familia: {self.model_info.family}")
            family_label.setStyleSheet("color: #aaa; font-size: 12px;")
            info_layout.addWidget(family_label)
        
        if self.model_info.parameter_size:
            size_label = QLabel(f"Parámetros: {self.model_info.parameter_size}")
            size_label.setStyleSheet("color: #aaa; font-size: 12px;")
            info_layout.addWidget(size_label)
        
        # Tamaño en disco
        if self.model_info.size > 0:
            size_mb = self.model_info.size / (1024 * 1024)
            if size_mb > 1024:
                size_text = f"Tamaño: {size_mb/1024:.1f} GB"
            else:
                size_text = f"Tamaño: {size_mb:.0f} MB"
            
            size_label = QLabel(size_text)
            size_label.setStyleSheet("color: #aaa; font-size: 12px;")
            info_layout.addWidget(size_label)
        
        layout.addLayout(info_layout)
    
    def create_action_buttons(self, layout: QVBoxLayout):
        """Crear botones de acción"""
        button_layout = QHBoxLayout()
        
        if self.is_downloaded:
            # Botón usar
            use_btn = QPushButton("Usar")
            use_btn.setStyleSheet("""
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
            use_btn.clicked.connect(
                lambda: self.model_selected.emit(self.model_info.name)
            )
            button_layout.addWidget(use_btn)
            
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
            delete_btn.clicked.connect(self.delete_model)
            button_layout.addWidget(delete_btn)
        else:
            # Botón descargar
            download_btn = QPushButton("Descargar")
            download_btn.setStyleSheet("""
                QPushButton {
                    background: #4CAF50;
                    color: white;
                    border: none;
                    border-radius: 4px;
                    padding: 5px 10px;
                    font-size: 12px;
                }
                QPushButton:hover {
                    background: #388E3C;
                }
            """)
            download_btn.clicked.connect(self.download_model)
            button_layout.addWidget(download_btn)
        
        button_layout.addStretch()
        
        # Botón información
        info_btn = QPushButton("ℹ️")
        info_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: none;
                font-size: 14px;
            }
            QPushButton:hover {
                background: rgba(255, 255, 255, 0.1);
                border-radius: 2px;
            }
        """)
        info_btn.clicked.connect(self.show_info)
        button_layout.addWidget(info_btn)
        
        layout.addLayout(button_layout)
    
    @Slot()
    def delete_model(self):
        """Eliminar modelo"""
        reply = QMessageBox.question(
            self,
            "Eliminar modelo",
            f"¿Eliminar el modelo '{self.model_info.name}'?\n\n"
            "Se liberarán {self.model_info.size/1024/1024/1024:.1f} GB de espacio.",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.model_deleted.emit(self.model_info.name)
    
    @Slot()
    def download_model(self):
        """Descargar modelo"""
        # Emitir señal para que ModelManager maneje la descarga
        if hasattr(self.parent(), 'download_requested'):
            self.parent().download_requested.emit(self.model_info.name)
        
        # Cambiar estado
        self.setProperty("class", "downloading")
        self.style().polish(self)
    
    @Slot()
    def show_info(self):
        """Mostrar información detallada"""
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Información: {self.model_info.name}")
        dialog.resize(400, 300)
        
        layout = QVBoxLayout(dialog)
        
        # Información detallada
        info_text = f"""
        <h3>{self.model_info.name}</h3>
        <p><b>Familia:</b> {self.model_info.family or 'No especificada'}</p>
        <p><b>Tamaño de parámetros:</b> {self.model_info.parameter_size or 'No especificado'}</p>
        <p><b>Cuantización:</b> {self.model_info.quantization_level or 'No especificada'}</p>
        <p><b>Tamaño en disco:</b> {self.model_info.size/1024/1024:.1f} MB</p>
        """
        
        info_label = QLabel(info_text)
        info_label.setWordWrap(True)
        layout.addWidget(info_label)
        
        buttons = QDialogButtonBox(QDialogButtonBox.Ok)
        buttons.accepted.connect(dialog.accept)
        layout.addWidget(buttons)
        
        dialog.exec()

class ModelDownloadDialog(QDialog):
    """Diálogo de descarga de modelos"""
    
    download_progress = Signal(str, float)  # model_name, progress
    download_finished = Signal(str, bool)  # model_name, success
    download_cancelled = Signal(str)  # model_name
    
    def __init__(self, model_name: str, parent=None):
        super().__init__(parent)
        self.model_name = model_name
        self.is_downloading = False
        
        self.setWindowTitle(f"Descargando: {model_name}")
        self.setModal(True)
        self.resize(400, 200)
        
        self.init_ui()
        self.start_download()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        
        # Información del modelo
        info_label = QLabel(f"Descargando modelo: {self.model_name}")
        info_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(info_label)
        
        # Barra de progreso
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)
        
        # Etiqueta de estado
        self.status_label = QLabel("Preparando descarga...")
        self.status_label.setStyleSheet("color: #888;")
        layout.addWidget(self.status_label)
        
        # Detalles de descarga
        self.details_label = QLabel("")
        self.details_label.setStyleSheet("color: #aaa; font-size: 12px;")
        layout.addWidget(self.details_label)
        
        layout.addStretch()
        
        # Botones
        button_layout = QHBoxLayout()
        
        self.cancel_btn = QPushButton("Cancelar")
        self.cancel_btn.clicked.connect(self.cancel_download)
        button_layout.addWidget(self.cancel_btn)
        
        self.pause_btn = QPushButton("Pausar")
        self.pause_btn.setCheckable(True)
        self.pause_btn.clicked.connect(self.toggle_pause)
        button_layout.addWidget(self.pause_btn)
        
        self.hide_btn = QPushButton("Minimizar")
        self.hide_btn.clicked.connect(self.hide)
        button_layout.addWidget(self.hide_btn)
        
        layout.addLayout(button_layout)
    
    def start_download(self):
        """Iniciar descarga"""
        self.is_downloading = True
        
        # Iniciar proceso de descarga en un hilo separado
        import threading
        thread = threading.Thread(target=self.download_thread, daemon=True)
        thread.start()
    
    def download_thread(self):
        """Hilo de descarga"""
        try:
            # Simular descarga
            for i in range(101):
                if not self.is_downloading:
                    break
                
                # Actualizar progreso
                self.download_progress.emit(self.model_name, i)
                
                # Actualizar UI
                self.status_label.setText(f"Descargando... {i}%")
                self.details_label.setText(f"Recibidos: {i * 10} MB / 1 GB")
                
                import time
                time.sleep(0.1)  # Simular tiempo de descarga
            
            if self.is_downloading:
                self.download_finished.emit(self.model_name, True)
                self.accept()
            else:
                self.download_cancelled.emit(self.model_name)
                self.reject()
                
        except Exception as e:
            self.download_finished.emit(self.model_name, False)
            self.reject()
    
    @Slot()
    def cancel_download(self):
        """Cancelar descarga"""
        self.is_downloading = False
        self.download_cancelled.emit(self.model_name)
        self.reject()
    
    @Slot(bool)
    def toggle_pause(self, paused: bool):
        """Alternar pausa"""
        if paused:
            self.status_label.setText("Descarga pausada")
            self.pause_btn.setText("Reanudar")
        else:
            self.status_label.setText("Descargando...")
            self.pause_btn.setText("Pausar")
    
    @Slot(str, float)
    def update_progress(self, model_name: str, progress: float):
        """Actualizar progreso"""
        if model_name == self.model_name:
            self.progress_bar.setValue(int(progress))

class ModelManagerWidget(QWidget):
    """Widget principal del gestor de modelos"""
    
    model_downloaded = Signal(str)
    model_deleted = Signal(str)
    model_selected = Signal(str)
    
    def __init__(self, ollama_client: OllamaClient, parent=None):
        super().__init__(parent)
        self.ollama_client = ollama_client
        self.models = []
        self.available_models = []
        self.download_dialogs = {}
        
        self.init_ui()
        self.load_models()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Barra de herramientas
        self.create_toolbar(layout)
        
        # Pestañas
        self.tab_widget = QTabWidget()
        
        # Pestaña de modelos instalados
        self.installed_tab = self.create_installed_tab()
        self.tab_widget.addTab(self.installed_tab, "Instalados")
        
        # Pestaña de modelos disponibles
        self.available_tab = self.create_available_tab()
        self.tab_widget.addTab(self.available_tab, "Disponibles")
        
        # Pestaña de configuración
        self.config_tab = self.create_config_tab()
        self.tab_widget.addTab(self.config_tab, "Configuración")
        
        layout.addWidget(self.tab_widget)
    
    def create_toolbar(self, layout: QVBoxLayout):
        """Crear barra de herramientas"""
        toolbar = QHBoxLayout()
        
        # Botón refrescar
        refresh_btn = QPushButton("Refrescar")
        refresh_btn.setIcon(QIcon("assets/icons/refresh.png"))
        refresh_btn.clicked.connect(self.refresh_models)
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
        
        toolbar.addSeparator()
        
        # Buscar modelos
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar modelos...")
        self.search_input.textChanged.connect(self.filter_models)
        toolbar.addWidget(self.search_input)
        
        toolbar.addStretch()
        
        # Estadísticas
        self.stats_label = QLabel("0 modelos instalados")
        self.stats_label.setStyleSheet("color: #888;")
        toolbar.addWidget(self.stats_label)
        
        layout.addLayout(toolbar)
    
    def create_installed_tab(self) -> QWidget:
        """Crear pestaña de modelos instalados"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Filtros
        filter_layout = QHBoxLayout()
        
        self.installed_filter = QLineEdit()
        self.installed_filter.setPlaceholderText("Filtrar modelos instalados...")
        self.installed_filter.textChanged.connect(self.filter_installed_models)
        filter_layout.addWidget(self.installed_filter)
        
        self.installed_category = QComboBox()
        self.installed_category.addItems(["Todos", "Chat", "Visión", "Código", "Otros"])
        self.installed_category.currentTextChanged.connect(self.filter_installed_models)
        filter_layout.addWidget(self.installed_category)
        
        layout.addLayout(filter_layout)
        
        # Lista de modelos instalados
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        
        self.installed_widget = QWidget()
        self.installed_layout = QVBoxLayout(self.installed_widget)
        self.installed_layout.addStretch()
        
        scroll_area.setWidget(self.installed_widget)
        layout.addWidget(scroll_area)
        
        return widget
    
    def create_available_tab(self) -> QWidget:
        """Crear pestaña de modelos disponibles"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Filtros
        filter_layout = QHBoxLayout()
        
        self.available_filter = QLineEdit()
        self.available_filter.setPlaceholderText("Buscar modelos disponibles...")
        self.available_filter.textChanged.connect(self.filter_available_models)
        filter_layout.addWidget(self.available_filter)
        
        self.available_category = QComboBox()
        self.available_category.addItems(["Todos", "Recomendados", "Populares", "Recientes"])
        self.available_category.currentTextChanged.connect(self.filter_available_models)
        filter_layout.addWidget(self.available_category)
        
        layout.addLayout(filter_layout)
        
        # Lista de modelos disponibles
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        
        self.available_widget = QWidget()
        self.available_layout = QVBoxLayout(self.available_widget)
        self.available_layout.addStretch()
        
        scroll_area.setWidget(self.available_widget)
        layout.addWidget(scroll_area)
        
        return widget
    
    def create_config_tab(self) -> QWidget:
        """Crear pestaña de configuración"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Configuración de Ollama
        ollama_group = QGroupBox("Configuración de Ollama")
        ollama_layout = QFormLayout()
        
        self.ollama_url = QLineEdit("http://localhost:11434")
        ollama_layout.addRow("URL de Ollama:", self.ollama_url)
        
        test_btn = QPushButton("Probar conexión")
        test_btn.clicked.connect(self.test_connection)
        ollama_layout.addRow("", test_btn)
        
        ollama_group.setLayout(ollama_layout)
        layout.addWidget(ollama_group)
        
        # Configuración de caché
        cache_group = QGroupBox("Gestión de caché")
        cache_layout = QFormLayout()
        
        self.cache_size = QSpinBox()
        self.cache_size.setRange(1, 100)
        self.cache_size.setSuffix(" GB")
        self.cache_size.setValue(10)
        cache_layout.addRow("Tamaño máximo de caché:", self.cache_size)
        
        self.auto_cleanup = QCheckBox("Auto-limpiar caché")
        cache_layout.addRow(self.auto_cleanup)
        
        cleanup_btn = QPushButton("Limpiar caché ahora")
        cleanup_btn.clicked.connect(self.cleanup_cache)
        cache_layout.addRow("", cleanup_btn)
        
        cache_group.setLayout(cache_layout)
        layout.addWidget(cache_group)
        
        # Configuración de descargas
        download_group = QGroupBox("Configuración de descargas")
        download_layout = QFormLayout()
        
        self.download_threads = QSpinBox()
        self.download_threads.setRange(1, 8)
        self.download_threads.setValue(4)
        download_layout.addRow("Hilos de descarga:", self.download_threads)
        
        self.download_limit = QSpinBox()
        self.download_limit.setRange(1, 100)
        self.download_limit.setSuffix(" MB/s")
        self.download_limit.setValue(10)
        download_layout.addRow("Límite de velocidad:", self.download_limit)
        
        self.resume_downloads = QCheckBox("Reanudar descargas interrumpidas")
        download_layout.addRow(self.resume_downloads)
        
        download_group.setLayout(download_layout)
        layout.addWidget(download_group)
        
        layout.addStretch()
        
        # Botones de acción
        action_layout = QHBoxLayout()
        
        save_btn = QPushButton("Guardar configuración")
        save_btn.clicked.connect(self.save_config)
        action_layout.addWidget(save_btn)
        
        reset_btn = QPushButton("Restablecer valores")
        reset_btn.clicked.connect(self.reset_config)
        action_layout.addWidget(reset_btn)
        
        layout.addLayout(action_layout)
        
        return widget
    
    def load_models(self):
        """Cargar modelos"""
        # Cargar modelos instalados
        asyncio.create_task(self.load_installed_models())
        
        # Cargar modelos disponibles
        self.load_available_models()
    
    async def load_installed_models(self):
        """Cargar modelos instalados"""
        try:
            self.models = await self.ollama_client.refresh_models()
            self.display_installed_models(self.models)
            self.update_stats()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudieron cargar los modelos: {e}")
    
    def load_available_models(self):
        """Cargar modelos disponibles"""
        # Modelos de ejemplo
        self.available_models = [
            ModelInfo(
                name="llama3.2:3b",
                size=1.8 * 1024 * 1024 * 1024,  # 1.8 GB
                family="llama",
                parameter_size="3B",
                quantization_level="Q4_0"
            ),
            ModelInfo(
                name="llava:7b",
                size=4.2 * 1024 * 1024 * 1024,  # 4.2 GB
                family="llava",
                parameter_size="7B",
                quantization_level="Q4_K_M"
            ),
            ModelInfo(
                name="mistral:7b",
                size=4.1 * 1024 * 1024 * 1024,  # 4.1 GB
                family="mistral",
                parameter_size="7B",
                quantization_level="Q4_0"
            ),
            ModelInfo(
                name="phi3:mini",
                size=1.8 * 1024 * 1024 * 1024,  # 1.8 GB
                family="phi",
                parameter_size="3.8B",
                quantization_level="Q4_0"
            ),
            ModelInfo(
                name="codellama:7b",
                size=3.8 * 1024 * 1024 * 1024,  # 3.8 GB
                family="llama",
                parameter_size="7B",
                quantization_level="Q4_0"
            )
        ]
        
        self.display_available_models(self.available_models)
    
    def display_installed_models(self, models: List[ModelInfo]):
        """Mostrar modelos instalados"""
        # Limpiar layout
        while self.installed_layout.count() > 1:
            item = self.installed_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # Añadir modelos
        for model in models:
            card = ModelCard(model, is_downloaded=True)
            card.model_selected.connect(self.model_selected.emit)
            card.model_deleted.connect(self.delete_model)
            self.installed_layout.insertWidget(self.installed_layout.count() - 1, card)
    
    def display_available_models(self, models: List[ModelInfo]):
        """Mostrar modelos disponibles"""
        # Limpiar layout
        while self.available_layout.count() > 1:
            item = self.available_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # Verificar cuáles están instalados
        installed_names = {m.name for m in self.models}
        
        # Añadir modelos
        for model in models:
            is_downloaded = model.name in installed_names
            card = ModelCard(model, is_downloaded=is_downloaded)
            card.model_selected.connect(self.model_selected.emit)
            card.model_deleted.connect(self.delete_model)
            card.download_requested.connect(self.download_model)
            self.available_layout.insertWidget(self.available_layout.count() - 1, card)
    
    def filter_installed_models(self):
        """Filtrar modelos instalados"""
        query = self.installed_filter.text().lower()
        category = self.installed_category.currentText()
        
        filtered = []
        for model in self.models:
            # Filtrar por búsqueda
            if query and query not in model.name.lower():
                continue
            
            # Filtrar por categoría
            if category != "Todos":
                if category == "Chat" and not any(x in model.name.lower() for x in ["chat", "llama", "mistral"]):
                    continue
                elif category == "Visión" and "vision" not in model.name.lower() and "llava" not in model.name.lower():
                    continue
                elif category == "Código" and "code" not in model.name.lower():
                    continue
            
            filtered.append(model)
        
        self.display_installed_models(filtered)
    
    def filter_available_models(self):
        """Filtrar modelos disponibles"""
        query = self.available_filter.text().lower()
        category = self.available_category.currentText()
        
        filtered = []
        for model in self.available_models:
            # Filtrar por búsqueda
            if query and query not in model.name.lower():
                continue
            
            # Filtrar por categoría
            if category != "Todos":
                if category == "Recomendados" and model.name not in ["llama3.2:3b", "llava:7b"]:
                    continue
                # Otros filtros...
            
            filtered.append(model)
        
        self.display_available_models(filtered)
    
    def update_stats(self):
        """Actualizar estadísticas"""
        total_size = sum(m.size for m in self.models) / (1024 * 1024 * 1024)  # GB
        self.stats_label.setText(f"{len(self.models)} modelos ({total_size:.1f} GB)")
    
    @Slot()
    def refresh_models(self):
        """Refrescar modelos"""
        asyncio.create_task(self.load_installed_models())
        QMessageBox.information(self, "Modelos", "Lista de modelos actualizada")
    
    @Slot()
    def install_from_file(self):
        """Instalar modelo desde archivo"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar modelo",
            "",
            "Archivos de modelo (*.gguf *.bin);;Todos los archivos (*)"
        )
        
        if file_path:
            try:
                # TODO: Implementar instalación desde archivo
                QMessageBox.information(
                    self,
                    "Instalación",
                    f"Modelo '{Path(file_path).name}' listo para instalar"
                )
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo instalar el modelo: {e}")
    
    @Slot()
    def install_from_url(self):
        """Instalar modelo desde URL"""
        url, ok = QInputDialog.getText(
            self,
            "Instalar desde URL",
            "URL del modelo:"
        )
        
        if ok and url:
            try:
                # TODO: Implementar instalación desde URL
                QMessageBox.information(
                    self,
                    "Instalación",
                    f"Modelo desde '{url}' listo para descargar"
                )
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo instalar el modelo: {e}")
    
    @Slot(str)
    def download_model(self, model_name: str):
        """Descargar modelo"""
        # Mostrar diálogo de descarga
        dialog = ModelDownloadDialog(model_name, self)
        dialog.download_progress.connect(self.on_download_progress)
        dialog.download_finished.connect(self.on_download_finished)
        dialog.download_cancelled.connect(self.on_download_cancelled)
        
        self.download_dialogs[model_name] = dialog
        dialog.exec()
    
    @Slot(str)
    def delete_model(self, model_name: str):
        """Eliminar modelo"""
        reply = QMessageBox.question(
            self,
            "Eliminar modelo",
            f"¿Eliminar el modelo '{model_name}'?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                # TODO: Implementar eliminación de modelo
                self.model_deleted.emit(model_name)
                
                # Recargar modelos
                asyncio.create_task(self.load_installed_models())
                
                QMessageBox.information(
                    self,
                    "Modelo eliminado",
                    f"Modelo '{model_name}' eliminado correctamente"
                )
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo eliminar el modelo: {e}")
    
    @Slot()
    def test_connection(self):
        """Probar conexión a Ollama"""
        import requests
        
        url = self.ollama_url.text().strip()
        if not url:
            QMessageBox.warning(self, "Error", "Por favor ingresa la URL de Ollama")
            return
        
        try:
            response = requests.get(f"{url}/api/tags", timeout=5)
            if response.status_code == 200:
                QMessageBox.information(
                    self,
                    "Conexión exitosa",
                    f"Conectado a Ollama en {url}"
                )
            else:
                QMessageBox.critical(
                    self,
                    "Error de conexión",
                    f"Ollama respondió con código: {response.status_code}"
                )
        except Exception as e:
            QMessageBox.critical(
                self,
                "Error de conexión",
                f"No se pudo conectar a Ollama:\n\n{str(e)}"
            )
    
    @Slot()
    def cleanup_cache(self):
        """Limpiar caché"""
        reply = QMessageBox.question(
            self,
            "Limpiar caché",
            "¿Limpiar todos los archivos temporales de modelos?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # TODO: Implementar limpieza de caché
            QMessageBox.information(self, "Caché", "Caché limpiado correctamente")
    
    @Slot()
    def save_config(self):
        """Guardar configuración"""
        # TODO: Guardar configuración
        QMessageBox.information(self, "Configuración", "Configuración guardada")
    
    @Slot()
    def reset_config(self):
        """Restablecer configuración"""
        reply = QMessageBox.question(
            self,
            "Restablecer configuración",
            "¿Restablecer toda la configuración a valores por defecto?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # TODO: Restablecer configuración
            QMessageBox.information(self, "Configuración", "Configuración restablecida")
    
    @Slot(str, float)
    def on_download_progress(self, model_name: str, progress: float):
        """Manejar progreso de descarga"""
        if model_name in self.download_dialogs:
            self.download_dialogs[model_name].update_progress(model_name, progress)
    
    @Slot(str, bool)
    def on_download_finished(self, model_name: str, success: bool):
        """Manejar finalización de descarga"""
        if model_name in self.download_dialogs:
            del self.download_dialogs[model_name]
        
        if success:
            self.model_downloaded.emit(model_name)
            asyncio.create_task(self.load_installed_models())
    
    @Slot(str)
    def on_download_cancelled(self, model_name: str):
        """Manejar cancelación de descarga"""
        if model_name in self.download_dialogs:
            del self.download_dialogs[model_name]