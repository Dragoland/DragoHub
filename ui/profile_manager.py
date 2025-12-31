#!/usr/bin/env python3
"""
Drago-Hub - Gestor de Perfiles de Usuario
"""

import json
import shutil
from datetime import datetime
from typing import List, Dict, Optional
from pathlib import Path
import uuid

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget,
    QListWidgetItem, QPushButton, QLabel, QLineEdit,
    QFormLayout, QGroupBox, QCheckBox, QComboBox,
    QSpinBox, QDoubleSpinBox, QTextEdit, QTabWidget,
    QSplitter, QFrame, QScrollArea, QMessageBox,
    QInputDialog, QFileDialog, QProgressDialog,
    QDialog, QDialogButtonBox, QStackedWidget, QGridLayout
)
from PySide6.QtCore import (
    Qt, Signal, Slot, QSize, QTimer, QThread,
    pyqtSignal, QPropertyAnimation, QEasingCurve
)
from PySide6.QtGui import (
    QIcon, QFont, QColor, QPixmap, QPainter,
    QBrush, QPen, QLinearGradient, QDesktopServices
)

from database.db_manager import DatabaseManager
from config import ConfigManager, AppConfig

class ProfileCard(QFrame):
    """Tarjeta de perfil individual"""
    
    profile_selected = Signal(str)
    profile_deleted = Signal(str)
    
    def __init__(self, profile_data: Dict, is_current: bool = False, parent=None):
        super().__init__(parent)
        self.profile_data = profile_data
        self.is_current = is_current
        
        self.setObjectName("profileCard")
        self.setMinimumHeight(100)
        
        if is_current:
            self.setStyleSheet("""
                QFrame#profileCard {
                    background: qlineargradient(
                        x1:0, y1:0, x2:1, y2:0,
                        stop:0 #007acc,
                        stop:1 #005a9e
                    );
                    border: 2px solid #4CAF50;
                    border-radius: 10px;
                    padding: 15px;
                }
            """)
        else:
            self.setStyleSheet("""
                QFrame#profileCard {
                    background: #2d2d30;
                    border: 1px solid #3e3e42;
                    border-radius: 10px;
                    padding: 15px;
                }
                QFrame#profileCard:hover {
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
        
        # Avatar
        avatar_frame = QFrame()
        avatar_frame.setFixedSize(40, 40)
        avatar_frame.setStyleSheet("""
            QFrame {
                background: #007acc;
                border-radius: 20px;
            }
        """)
        
        avatar_label = QLabel(self.profile_data.get('name', '')[0].upper())
        avatar_label.setAlignment(Qt.AlignCenter)
        avatar_label.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 16px;
                font-weight: bold;
            }
        """)
        
        avatar_layout = QVBoxLayout(avatar_frame)
        avatar_layout.addWidget(avatar_label)
        
        header_layout.addWidget(avatar_frame)
        
        # Información del perfil
        info_layout = QVBoxLayout()
        
        name_label = QLabel(self.profile_data.get('name', 'Sin nombre'))
        name_label.setStyleSheet("""
            QLabel {
                font-weight: bold;
                font-size: 14px;
                color: #e0e0e0;
            }
        """)
        info_layout.addWidget(name_label)
        
        if self.profile_data.get('description'):
            desc_label = QLabel(self.profile_data.get('description'))
            desc_label.setStyleSheet("color: #aaa; font-size: 12px;")
            info_layout.addWidget(desc_label)
        
        header_layout.addLayout(info_layout, 1)
        
        # Indicador actual
        if self.is_current:
            current_label = QLabel("ACTUAL")
            current_label.setStyleSheet("""
                QLabel {
                    color: #4CAF50;
                    font-weight: bold;
                    font-size: 10px;
                    padding: 2px 6px;
                    border: 1px solid #4CAF50;
                    border-radius: 3px;
                }
            """)
            header_layout.addWidget(current_label)
        
        layout.addLayout(header_layout)
        
        # Estadísticas
        self.create_stats_section(layout)
        
        # Botones de acción
        self.create_action_buttons(layout)
    
    def create_stats_section(self, layout: QVBoxLayout):
        """Crear sección de estadísticas"""
        stats_layout = QHBoxLayout()
        
        # Conversaciones
        conv_label = QLabel(f"💬 {self.profile_data.get('conversations', 0)}")
        conv_label.setToolTip("Conversaciones")
        conv_label.setStyleSheet("color: #888; font-size: 12px;")
        stats_layout.addWidget(conv_label)
        
        # Archivos
        files_label = QLabel(f"📁 {self.profile_data.get('files', 0)}")
        files_label.setToolTip("Archivos")
        files_label.setStyleSheet("color: #888; font-size: 12px;")
        stats_layout.addWidget(files_label)
        
        # Plugins
        plugins_label = QLabel(f"🔌 {self.profile_data.get('plugins', 0)}")
        plugins_label.setToolTip("Plugins")
        plugins_label.setStyleSheet("color: #888; font-size: 12px;")
        stats_layout.addWidget(plugins_label)
        
        stats_layout.addStretch()
        
        # Última actividad
        if self.profile_data.get('last_active'):
            last_active = datetime.fromisoformat(self.profile_data['last_active'])
            time_label = QLabel(last_active.strftime("%d/%m/%y"))
            time_label.setToolTip("Última actividad")
            time_label.setStyleSheet("color: #888; font-size: 12px;")
            stats_layout.addWidget(time_label)
        
        layout.addLayout(stats_layout)
    
    def create_action_buttons(self, layout: QVBoxLayout):
        """Crear botones de acción"""
        button_layout = QHBoxLayout()
        
        # Botón seleccionar
        if not self.is_current:
            select_btn = QPushButton("Usar")
            select_btn.setStyleSheet("""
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
            select_btn.clicked.connect(
                lambda: self.profile_selected.emit(self.profile_data['id'])
            )
            button_layout.addWidget(select_btn)
        
        # Botón editar
        edit_btn = QPushButton("Editar")
        edit_btn.setStyleSheet("""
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
        edit_btn.clicked.connect(self.edit_profile)
        button_layout.addWidget(edit_btn)
        
        button_layout.addStretch()
        
        # Botón eliminar
        if not self.is_current:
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
            delete_btn.clicked.connect(self.delete_profile)
            button_layout.addWidget(delete_btn)
        
        layout.addLayout(button_layout)
    
    @Slot()
    def edit_profile(self):
        """Editar perfil"""
        dialog = ProfileEditDialog(self.profile_data, self)
        if dialog.exec():
            updated_data = dialog.get_profile_data()
            self.profile_data.update(updated_data)
            
            # Actualizar UI
            self.update_display()
            
            # Emitir señal de actualización
            if hasattr(self.parent(), 'profile_updated'):
                self.parent().profile_updated.emit(self.profile_data['id'], updated_data)
    
    @Slot()
    def delete_profile(self):
        """Eliminar perfil"""
        reply = QMessageBox.question(
            self,
            "Eliminar perfil",
            f"¿Eliminar el perfil '{self.profile_data['name']}'?\n\n"
            "Esta acción no se puede deshacer.",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.profile_deleted.emit(self.profile_data['id'])
    
    def update_display(self):
        """Actualizar visualización"""
        # TODO: Actualizar widgets con nuevos datos
        pass

class ProfileEditDialog(QDialog):
    """Diálogo de edición de perfil"""
    
    def __init__(self, profile_data: Dict, parent=None):
        super().__init__(parent)
        self.profile_data = profile_data.copy()
        
        self.setWindowTitle(f"Editar perfil: {profile_data.get('name', 'Nuevo')}")
        self.resize(500, 400)
        
        self.init_ui()
        self.load_profile_data()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        
        # Pestañas
        self.tab_widget = QTabWidget()
        
        # Pestaña información básica
        self.basic_tab = self.create_basic_tab()
        self.tab_widget.addTab(self.basic_tab, "Información")
        
        # Pestaña configuración
        self.config_tab = self.create_config_tab()
        self.tab_widget.addTab(self.config_tab, "Configuración")
        
        # Pestaña apariencia
        self.appearance_tab = self.create_appearance_tab()
        self.tab_widget.addTab(self.appearance_tab, "Apariencia")
        
        layout.addWidget(self.tab_widget)
        
        # Botones
        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
    
    def create_basic_tab(self) -> QWidget:
        """Crear pestaña de información básica"""
        widget = QWidget()
        layout = QFormLayout(widget)
        
        # Nombre
        self.name_input = QLineEdit()
        layout.addRow("Nombre:", self.name_input)
        
        # Descripción
        self.desc_input = QTextEdit()
        self.desc_input.setMaximumHeight(80)
        layout.addRow("Descripción:", self.desc_input)
        
        # Avatar
        avatar_layout = QHBoxLayout()
        
        self.avatar_preview = QLabel()
        self.avatar_preview.setFixedSize(64, 64)
        self.avatar_preview.setStyleSheet("""
            QLabel {
                background: #007acc;
                border-radius: 32px;
                color: white;
                font-size: 24px;
                font-weight: bold;
            }
        """)
        avatar_layout.addWidget(self.avatar_preview)
        
        self.avatar_text = QLineEdit()
        self.avatar_text.setPlaceholderText("Texto para avatar")
        self.avatar_text.textChanged.connect(self.update_avatar_preview)
        avatar_layout.addWidget(self.avatar_text)
        
        avatar_btn = QPushButton("Seleccionar imagen...")
        avatar_btn.clicked.connect(self.select_avatar_image)
        avatar_layout.addWidget(avatar_btn)
        
        layout.addRow("Avatar:", avatar_layout)
        
        # Color de perfil
        self.color_input = QLineEdit("#007ACC")
        self.color_input.setPlaceholderText("#RRGGBB")
        layout.addRow("Color:", self.color_input)
        
        layout.addRow(QWidget())  # Spacer
        
        return widget
    
    def create_config_tab(self) -> QWidget:
        """Crear pestaña de configuración"""
        widget = QWidget()
        layout = QFormLayout(widget)
        
        # Modelo por defecto
        self.default_model = QComboBox()
        self.default_model.addItems([
            "llama3.2:3b",
            "mistral:7b",
            "llava:7b",
            "phi3:mini"
        ])
        layout.addRow("Modelo por defecto:", self.default_model)
        
        # Temperatura
        self.temperature = QDoubleSpinBox()
        self.temperature.setRange(0.0, 2.0)
        self.temperature.setSingleStep(0.1)
        self.temperature.setValue(0.7)
        layout.addRow("Temperatura:", self.temperature)
        
        # Longitud de contexto
        self.context_length = QSpinBox()
        self.context_length.setRange(512, 8192)
        self.context_length.setValue(4096)
        layout.addRow("Longitud de contexto:", self.context_length)
        
        # Plugins habilitados
        self.plugins_enabled = QCheckBox("Habilitar plugins")
        self.plugins_enabled.setChecked(True)
        layout.addRow(self.plugins_enabled)
        
        # Voz habilitada
        self.voice_enabled = QCheckBox("Habilitar voz")
        self.voice_enabled.setChecked(False)
        layout.addRow(self.voice_enabled)
        
        # Visión habilitada
        self.vision_enabled = QCheckBox("Habilitar visión")
        self.vision_enabled.setChecked(False)
        layout.addRow(self.vision_enabled)
        
        return widget
    
    def create_appearance_tab(self) -> QWidget:
        """Crear pestaña de apariencia"""
        widget = QWidget()
        layout = QFormLayout(widget)
        
        # Tema
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Oscuro", "Claro", "Dracula", "Solarized"])
        layout.addRow("Tema:", self.theme_combo)
        
        # Tamaño de fuente
        self.font_size = QSpinBox()
        self.font_size.setRange(8, 24)
        self.font_size.setValue(13)
        layout.addRow("Tamaño de fuente:", self.font_size)
        
        # Familia de fuente
        self.font_family = QComboBox()
        self.font_family.addItems([
            "Segoe UI",
            "Roboto",
            "Arial",
            "Helvetica",
            "Consolas"
        ])
        layout.addRow("Familia de fuente:", self.font_family)
        
        # Densidad de UI
        self.ui_density = QComboBox()
        self.ui_density.addItems(["Compacto", "Normal", "Amplio"])
        layout.addRow("Densidad de UI:", self.ui_density)
        
        # Animaciones
        self.animations_enabled = QCheckBox("Habilitar animaciones")
        self.animations_enabled.setChecked(True)
        layout.addRow(self.animations_enabled)
        
        return widget
    
    def load_profile_data(self):
        """Cargar datos del perfil"""
        # Información básica
        self.name_input.setText(self.profile_data.get('name', ''))
        self.desc_input.setText(self.profile_data.get('description', ''))
        self.avatar_text.setText(self.profile_data.get('avatar_text', ''))
        self.color_input.setText(self.profile_data.get('color', '#007ACC'))
        
        # Configuración
        self.default_model.setCurrentText(
            self.profile_data.get('default_model', 'llama3.2:3b')
        )
        self.temperature.setValue(
            self.profile_data.get('temperature', 0.7)
        )
        self.context_length.setValue(
            self.profile_data.get('context_length', 4096)
        )
        self.plugins_enabled.setChecked(
            self.profile_data.get('plugins_enabled', True)
        )
        self.voice_enabled.setChecked(
            self.profile_data.get('voice_enabled', False)
        )
        self.vision_enabled.setChecked(
            self.profile_data.get('vision_enabled', False)
        )
        
        # Apariencia
        self.theme_combo.setCurrentText(
            self.profile_data.get('theme', 'Oscuro')
        )
        self.font_size.setValue(
            self.profile_data.get('font_size', 13)
        )
        self.font_family.setCurrentText(
            self.profile_data.get('font_family', 'Segoe UI')
        )
        self.ui_density.setCurrentText(
            self.profile_data.get('ui_density', 'Normal')
        )
        self.animations_enabled.setChecked(
            self.profile_data.get('animations_enabled', True)
        )
        
        # Actualizar vista previa de avatar
        self.update_avatar_preview()
    
    @Slot()
    def update_avatar_preview(self):
        """Actualizar vista previa de avatar"""
        text = self.avatar_text.text().strip()
        if not text:
            text = self.name_input.text().strip()[:1].upper()
        
        # Crear avatar simple
        pixmap = QPixmap(64, 64)
        pixmap.fill(QColor(self.color_input.text() or "#007ACC"))
        
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QColor("white"))
        painter.setFont(QFont("Arial", 24, QFont.Bold))
        painter.drawText(pixmap.rect(), Qt.AlignCenter, text[:1])
        painter.end()
        
        self.avatar_preview.setPixmap(pixmap)
    
    @Slot()
    def select_avatar_image(self):
        """Seleccionar imagen de avatar"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar imagen de avatar",
            "",
            "Imágenes (*.png *.jpg *.jpeg *.gif)"
        )
        
        if file_path:
            pixmap = QPixmap(file_path)
            if not pixmap.isNull():
                scaled = pixmap.scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self.avatar_preview.setPixmap(scaled)
                self.profile_data['avatar_image'] = file_path
    
    def get_profile_data(self) -> Dict:
        """Obtener datos del perfil"""
        return {
            'name': self.name_input.text().strip(),
            'description': self.desc_input.toPlainText().strip(),
            'avatar_text': self.avatar_text.text().strip(),
            'color': self.color_input.text().strip(),
            
            'default_model': self.default_model.currentText(),
            'temperature': self.temperature.value(),
            'context_length': self.context_length.value(),
            'plugins_enabled': self.plugins_enabled.isChecked(),
            'voice_enabled': self.voice_enabled.isChecked(),
            'vision_enabled': self.vision_enabled.isChecked(),
            
            'theme': self.theme_combo.currentText(),
            'font_size': self.font_size.value(),
            'font_family': self.font_family.currentText(),
            'ui_density': self.ui_density.currentText(),
            'animations_enabled': self.animations_enabled.isChecked(),
            
            'last_modified': datetime.now().isoformat()
        }

class ProfileManagerWidget(QWidget):
    """Widget principal del gestor de perfiles"""
    
    profile_changed = Signal(str)
    profile_created = Signal(str)
    profile_deleted = Signal(str)
    profile_updated = Signal(str, dict)
    
    def __init__(self, config: ConfigManager, db: DatabaseManager, parent=None):
        super().__init__(parent)
        
        self.config = config
        self.db = db
        self.profiles = []
        self.current_profile_id = "default"
        
        self.init_ui()
        self.load_profiles()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Barra de herramientas
        self.create_toolbar(layout)
        
        # Selector de vista
        view_layout = QHBoxLayout()
        
        self.view_combo = QComboBox()
        self.view_combo.addItems(["Tarjetas", "Lista", "Grid"])
        self.view_combo.currentTextChanged.connect(self.change_view)
        view_layout.addWidget(QLabel("Vista:"))
        view_layout.addWidget(self.view_combo)
        
        view_layout.addStretch()
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar perfiles...")
        self.search_input.textChanged.connect(self.filter_profiles)
        view_layout.addWidget(self.search_input)
        
        layout.addLayout(view_layout)
        
        # Área de perfiles
        self.profiles_stack = QStackedWidget()
        
        # Vista de tarjetas
        self.cards_scroll = QScrollArea()
        self.cards_scroll.setWidgetResizable(True)
        
        self.cards_widget = QWidget()
        self.cards_layout = QVBoxLayout(self.cards_widget)
        self.cards_layout.addStretch()
        
        self.cards_scroll.setWidget(self.cards_widget)
        self.profiles_stack.addWidget(self.cards_scroll)
        
        # Vista de lista
        self.list_widget = QListWidget()
        self.list_widget.itemClicked.connect(self.on_list_item_clicked)
        self.profiles_stack.addWidget(self.list_widget)
        
        # Vista de grid
        self.grid_widget = QWidget()
        self.grid_layout = QGridLayout(self.grid_widget)
        self.profiles_stack.addWidget(self.grid_widget)
        
        layout.addWidget(self.profiles_stack, 1)
        
        # Estadísticas
        self.create_stats_bar(layout)
    
    def create_toolbar(self, layout: QVBoxLayout):
        """Crear barra de herramientas"""
        toolbar = QHBoxLayout()
        
        # Botón nuevo perfil
        new_btn = QPushButton("Nuevo Perfil")
        new_btn.setIcon(QIcon("assets/icons/plus.png"))
        new_btn.clicked.connect(self.create_new_profile)
        toolbar.addWidget(new_btn)
        
        # Botón importar
        import_btn = QPushButton("Importar")
        import_btn.setIcon(QIcon("assets/icons/import.png"))
        import_btn.clicked.connect(self.import_profile)
        toolbar.addWidget(import_btn)
        
        # Botón exportar
        export_btn = QPushButton("Exportar")
        export_btn.setIcon(QIcon("assets/icons/export.png"))
        export_btn.clicked.connect(self.export_profile)
        toolbar.addWidget(export_btn)
        
        toolbar.addStretch()
        
        # Botón actualizar
        refresh_btn = QPushButton("Actualizar")
        refresh_btn.setIcon(QIcon("assets/icons/refresh.png"))
        refresh_btn.clicked.connect(self.refresh_profiles)
        toolbar.addWidget(refresh_btn)
        
        layout.addLayout(toolbar)
    
    def create_stats_bar(self, layout: QVBoxLayout):
        """Crear barra de estadísticas"""
        stats_layout = QHBoxLayout()
        
        self.total_label = QLabel("0 perfiles")
        self.total_label.setStyleSheet("color: #888;")
        stats_layout.addWidget(self.total_label)
        
        self.active_label = QLabel("0 activos")
        self.active_label.setStyleSheet("color: #888;")
        stats_layout.addWidget(self.active_label)
        
        stats_layout.addStretch()
        
        self.storage_label = QLabel("0 MB usados")
        self.storage_label.setStyleSheet("color: #888;")
        stats_layout.addWidget(self.storage_label)
        
        layout.addLayout(stats_layout)
    
    def load_profiles(self):
        """Cargar perfiles desde la base de datos"""
        self.profiles = self.db.get_profiles()
        self.display_profiles()
        self.update_stats()
    
    def display_profiles(self):
        """Mostrar perfiles según la vista actual"""
        view = self.view_combo.currentText()
        
        if view == "Tarjetas":
            self.display_cards_view()
        elif view == "Lista":
            self.display_list_view()
        elif view == "Grid":
            self.display_grid_view()
    
    def display_cards_view(self):
        """Mostrar vista de tarjetas"""
        # Limpiar layout
        while self.cards_layout.count() > 1:
            item = self.cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # Añadir perfiles
        for profile in self.profiles:
            is_current = profile['id'] == self.current_profile_id
            card = ProfileCard(profile, is_current)
            card.profile_selected.connect(self.switch_profile)
            card.profile_deleted.connect(self.delete_profile)
            card.profile_updated.connect(self.update_profile)
            self.cards_layout.insertWidget(self.cards_layout.count() - 1, card)
    
    def display_list_view(self):
        """Mostrar vista de lista"""
        self.list_widget.clear()
        
        for profile in self.profiles:
            item = QListWidgetItem(profile['name'])
            item.setData(Qt.UserRole, profile['id'])
            
            if profile['id'] == self.current_profile_id:
                item.setForeground(QColor("#4CAF50"))
                item.setIcon(QIcon("assets/icons/check.png"))
            
            self.list_widget.addItem(item)
    
    def display_grid_view(self):
        """Mostrar vista de grid"""
        # Limpiar grid
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # Añadir perfiles en grid 2x2
        row, col = 0, 0
        for profile in self.profiles:
            is_current = profile['id'] == self.current_profile_id
            card = ProfileCard(profile, is_current)
            card.setFixedSize(200, 150)
            card.profile_selected.connect(self.switch_profile)
            card.profile_deleted.connect(self.delete_profile)
            
            self.grid_layout.addWidget(card, row, col)
            
            col += 1
            if col > 1:
                col = 0
                row += 1
    
    @Slot()
    def change_view(self, view_name: str):
        """Cambiar vista"""
        index = {"Tarjetas": 0, "Lista": 1, "Grid": 2}[view_name]
        self.profiles_stack.setCurrentIndex(index)
        self.display_profiles()
    
    @Slot()
    def filter_profiles(self):
        """Filtrar perfiles por búsqueda"""
        query = self.search_input.text().lower()
        
        if not query:
            self.display_profiles()
            return
        
        filtered = [p for p in self.profiles if query in p['name'].lower()]
        
        # Actualizar vista actual
        view = self.view_combo.currentText()
        if view == "Tarjetas":
            self.display_filtered_cards(filtered)
        elif view == "Lista":
            self.display_filtered_list(filtered)
        elif view == "Grid":
            self.display_filtered_grid(filtered)
    
    def display_filtered_cards(self, profiles: List[Dict]):
        """Mostrar perfiles filtrados en vista de tarjetas"""
        # Similar a display_cards_view pero con lista filtrada
        while self.cards_layout.count() > 1:
            item = self.cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        for profile in profiles:
            is_current = profile['id'] == self.current_profile_id
            card = ProfileCard(profile, is_current)
            card.profile_selected.connect(self.switch_profile)
            card.profile_deleted.connect(self.delete_profile)
            self.cards_layout.insertWidget(self.cards_layout.count() - 1, card)
    
    def display_filtered_list(self, profiles: List[Dict]):
        """Mostrar perfiles filtrados en vista de lista"""
        self.list_widget.clear()
        
        for profile in profiles:
            item = QListWidgetItem(profile['name'])
            item.setData(Qt.UserRole, profile['id'])
            
            if profile['id'] == self.current_profile_id:
                item.setForeground(QColor("#4CAF50"))
                item.setIcon(QIcon("assets/icons/check.png"))
            
            self.list_widget.addItem(item)
    
    def display_filtered_grid(self, profiles: List[Dict]):
        """Mostrar perfiles filtrados en vista de grid"""
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        row, col = 0, 0
        for profile in profiles:
            is_current = profile['id'] == self.current_profile_id
            card = ProfileCard(profile, is_current)
            card.setFixedSize(200, 150)
            card.profile_selected.connect(self.switch_profile)
            card.profile_deleted.connect(self.delete_profile)
            
            self.grid_layout.addWidget(card, row, col)
            
            col += 1
            if col > 1:
                col = 0
                row += 1
    
    @Slot(str)
    def switch_profile(self, profile_id: str):
        """Cambiar a un perfil diferente"""
        reply = QMessageBox.question(
            self,
            "Cambiar perfil",
            "¿Cambiar al perfil seleccionado?\n\n"
            "Se guardará la configuración actual y se cargará la nueva.",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # Guardar configuración actual
            self.save_current_profile()
            
            # Cambiar perfil
            self.current_profile_id = profile_id
            self.load_profile(profile_id)
            
            # Emitir señal
            self.profile_changed.emit(profile_id)
            
            # Actualizar visualización
            self.load_profiles()
    
    def load_profile(self, profile_id: str):
        """Cargar configuración de un perfil"""
        profile = next((p for p in self.profiles if p['id'] == profile_id), None)
        if profile:
            # Cargar configuración desde la base de datos
            config = self.db.get_profile_config(profile_id)
            
            # Aplicar configuración
            for key, value in config.items():
                self.config.set(key, value)
    
    def save_current_profile(self):
        """Guardar configuración del perfil actual"""
        # Guardar configuración actual en la base de datos
        config = self.config.get_all()
        self.db.save_profile_config(self.current_profile_id, config)
        
        # Actualizar última actividad
        self.db.update_profile_activity(self.current_profile_id)
    
    @Slot()
    def create_new_profile(self):
        """Crear nuevo perfil"""
        dialog = ProfileEditDialog({}, self)
        if dialog.exec():
            profile_data = dialog.get_profile_data()
            
            # Generar ID único
            import uuid
            profile_id = str(uuid.uuid4())[:8]
            profile_data['id'] = profile_id
            profile_data['created'] = datetime.now().isoformat()
            profile_data['conversations'] = 0
            profile_data['files'] = 0
            profile_data['plugins'] = 0
            
            # Guardar en base de datos
            self.db.create_profile(profile_id, profile_data['name'], profile_data)
            
            # Emitir señal
            self.profile_created.emit(profile_id)
            
            # Recargar perfiles
            self.load_profiles()
    
    @Slot()
    def import_profile(self):
        """Importar perfil desde archivo"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Importar perfil",
            "",
            "Archivos de perfil (*.json);;Todos los archivos (*)"
        )
        
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    profile_data = json.load(f)
                
                # Verificar estructura
                if 'id' not in profile_data:
                    profile_data['id'] = str(uuid.uuid4())[:8]
                
                if 'name' not in profile_data:
                    profile_data['name'] = Path(file_path).stem
                
                # Guardar en base de datos
                self.db.create_profile(
                    profile_data['id'],
                    profile_data['name'],
                    profile_data
                )
                
                # Recargar perfiles
                self.load_profiles()
                
                QMessageBox.information(
                    self,
                    "Perfil importado",
                    f"Perfil '{profile_data['name']}' importado correctamente"
                )
                
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo importar el perfil: {e}")
    
    @Slot()
    def export_profile(self):
        """Exportar perfil a archivo"""
        # Obtener perfil actual
        profile = next((p for p in self.profiles if p['id'] == self.current_profile_id), None)
        if not profile:
            QMessageBox.warning(self, "Error", "No hay perfil seleccionado")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar perfil",
            f"{profile['name']}.json",
            "Archivos JSON (*.json)"
        )
        
        if file_path:
            try:
                # Obtener configuración completa
                config = self.db.get_profile_config(self.current_profile_id)
                profile_data = {**profile, **config}
                
                # Exportar
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(profile_data, f, indent=2, ensure_ascii=False)
                
                QMessageBox.information(
                    self,
                    "Perfil exportado",
                    f"Perfil exportado a {file_path}"
                )
                
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo exportar el perfil: {e}")
    
    @Slot()
    def refresh_profiles(self):
        """Refrescar lista de perfiles"""
        self.load_profiles()
        QMessageBox.information(self, "Perfiles", "Lista de perfiles actualizada")
    
    @Slot(str)
    def delete_profile(self, profile_id: str):
        """Eliminar perfil"""
        if profile_id == "default":
            QMessageBox.warning(self, "Error", "No se puede eliminar el perfil por defecto")
            return
        
        # Obtener nombre del perfil
        profile = next((p for p in self.profiles if p['id'] == profile_id), None)
        if not profile:
            return
        
        reply = QMessageBox.question(
            self,
            "Eliminar perfil",
            f"¿Eliminar el perfil '{profile['name']}'?\n\n"
            "Se eliminarán todas las conversaciones y archivos asociados.",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                # Eliminar de la base de datos
                self.db.delete_profile(profile_id)
                
                # Si era el perfil actual, cambiar al por defecto
                if profile_id == self.current_profile_id:
                    self.current_profile_id = "default"
                    self.load_profile("default")
                
                # Emitir señal
                self.profile_deleted.emit(profile_id)
                
                # Recargar perfiles
                self.load_profiles()
                
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo eliminar el perfil: {e}")
    
    @Slot(str, dict)
    def update_profile(self, profile_id: str, updated_data: Dict):
        """Actualizar perfil"""
        try:
            self.db.update_profile(profile_id, updated_data)
            self.load_profiles()
            self.profile_updated.emit(profile_id, updated_data)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo actualizar el perfil: {e}")
    
    @Slot(QListWidgetItem)
    def on_list_item_clicked(self, item: QListWidgetItem):
        """Manejar clic en elemento de lista"""
        profile_id = item.data(Qt.UserRole)
        self.switch_profile(profile_id)
    
    def update_stats(self):
        """Actualizar estadísticas"""
        total = len(self.profiles)
        active = sum(1 for p in self.profiles if p.get('last_active'))
        
        # Calcular almacenamiento (simulado)
        storage_mb = total * 0.5  # Simulación
        
        self.total_label.setText(f"{total} perfiles")
        self.active_label.setText(f"{active} activos")
        self.storage_label.setText(f"{storage_mb:.1f} MB usados")