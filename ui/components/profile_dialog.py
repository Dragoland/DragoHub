from pathlib import Path
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QComboBox, QTextEdit, QCheckBox,
    QPushButton, QLabel, QListWidget, QListWidgetItem,
    QMessageBox, QFileDialog, QGroupBox, QTabWidget,
    QWidget, QSpinBox, QDoubleSpinBox, QSlider, QInputDialog
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon, QFont

class ProfileDialog(QDialog):
    """Diálogo para gestión de perfiles"""
    
    profile_selected = Signal(str)  # Señal cuando se selecciona un perfil
    
    def __init__(self, profile_manager, parent=None):
        super().__init__(parent)
        self.profile_manager = profile_manager
        self.current_profile = profile_manager.get_current_profile()
        
        self.setWindowTitle("Gestor de Perfiles")
        self.setMinimumSize(600, 500)
        
        self.setup_ui()
        self.load_profiles()
        
    def setup_ui(self):
        """Configurar la interfaz del diálogo"""
        layout = QVBoxLayout(self)
        
        # Pestañas
        self.tabs = QTabWidget()
        
        # Pestaña de selección
        self.selection_tab = QWidget()
        self.setup_selection_tab()
        self.tabs.addTab(self.selection_tab, "Seleccionar")
        
        # Pestaña de creación
        self.creation_tab = QWidget()
        self.setup_creation_tab()
        self.tabs.addTab(self.creation_tab, "Crear")
        
        # Pestaña de administración
        self.management_tab = QWidget()
        self.setup_management_tab()
        self.tabs.addTab(self.management_tab, "Administrar")
        
        layout.addWidget(self.tabs)
        
        # Botones
        button_layout = QHBoxLayout()
        
        self.close_button = QPushButton("Cerrar")
        self.close_button.clicked.connect(self.close)
        
        button_layout.addStretch()
        button_layout.addWidget(self.close_button)
        
        layout.addLayout(button_layout)
        
    def setup_selection_tab(self):
        """Configurar pestaña de selección"""
        layout = QVBoxLayout(self.selection_tab)
        
        # Lista de perfiles
        self.profile_list = QListWidget()
        self.profile_list.itemDoubleClicked.connect(self.select_profile)
        self.profile_list.itemSelectionChanged.connect(self.on_profile_selected)
        
        layout.addWidget(QLabel("Perfiles disponibles:"))
        layout.addWidget(self.profile_list)
        
        # Información del perfil seleccionado
        self.info_group = QGroupBox("Información del Perfil")
        info_layout = QVBoxLayout()
        
        self.info_label = QLabel("Selecciona un perfil para ver su información")
        self.info_label.setWordWrap(True)
        info_layout.addWidget(self.info_label)
        
        self.info_group.setLayout(info_layout)
        layout.addWidget(self.info_group)
        
        # Botón para cargar perfil
        self.load_button = QPushButton("Cargar Perfil")
        self.load_button.clicked.connect(self.load_selected_profile)
        self.load_button.setEnabled(False)
        
        layout.addWidget(self.load_button)
        
    def setup_creation_tab(self):
        """Configurar pestaña de creación"""
        layout = QVBoxLayout(self.creation_tab)
        
        # Formulario de creación
        form_layout = QFormLayout()
        
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Nombre del perfil")
        form_layout.addRow("Nombre:", self.name_input)
        
        self.template_combo = QComboBox()
        self.template_combo.addItem("Perfil vacío", None)
        
        for profile in self.profile_manager.get_profile_list():
            self.template_combo.addItem(profile, profile)
        
        form_layout.addRow("Plantilla:", self.template_combo)
        
        self.description_input = QTextEdit()
        self.description_input.setMaximumHeight(80)
        self.description_input.setPlaceholderText("Descripción del perfil (opcional)")
        form_layout.addRow("Descripción:", self.description_input)
        
        layout.addLayout(form_layout)
        
        # Configuración rápida
        settings_group = QGroupBox("Configuración Inicial")
        settings_layout = QVBoxLayout()
        
        self.web_search_check = QCheckBox("Habilitar búsqueda web")
        self.web_search_check.setChecked(True)
        settings_layout.addWidget(self.web_search_check)
        
        self.voice_check = QCheckBox("Habilitar entrada por voz")
        settings_layout.addWidget(self.voice_check)
        
        self.auto_save_check = QCheckBox("Guardado automático")
        self.auto_save_check.setChecked(True)
        settings_layout.addWidget(self.auto_save_check)
        
        settings_group.setLayout(settings_layout)
        layout.addWidget(settings_group)
        
        layout.addStretch()
        
        # Botón de creación
        self.create_button = QPushButton("Crear Perfil")
        self.create_button.clicked.connect(self.create_profile)
        layout.addWidget(self.create_button)
        
    def setup_management_tab(self):
        """Configurar pestaña de administración"""
        layout = QVBoxLayout(self.management_tab)
        
        # Lista de perfiles con acciones
        self.manage_list = QListWidget()
        layout.addWidget(QLabel("Perfiles:"))
        layout.addWidget(self.manage_list)
        
        # Botones de acción
        action_layout = QHBoxLayout()
        
        self.duplicate_button = QPushButton("Duplicar")
        self.duplicate_button.clicked.connect(self.duplicate_profile)
        self.duplicate_button.setEnabled(False)
        
        self.export_button = QPushButton("Exportar")
        self.export_button.clicked.connect(self.export_profile)
        self.export_button.setEnabled(False)
        
        self.delete_button = QPushButton("Eliminar")
        self.delete_button.clicked.connect(self.delete_profile)
        self.delete_button.setEnabled(False)
        
        action_layout.addWidget(self.duplicate_button)
        action_layout.addWidget(self.export_button)
        action_layout.addWidget(self.delete_button)
        
        layout.addLayout(action_layout)
        
        # Importar perfil
        import_layout = QHBoxLayout()
        
        self.import_button = QPushButton("Importar Perfil...")
        self.import_button.clicked.connect(self.import_profile)
        
        import_layout.addWidget(self.import_button)
        import_layout.addStretch()
        
        layout.addLayout(import_layout)
        
    def load_profiles(self):
        """Cargar lista de perfiles"""
        # Limpiar listas
        self.profile_list.clear()
        self.manage_list.clear()
        
        # Obtener perfiles
        profiles = self.profile_manager.get_profile_list()
        
        for profile in profiles:
            # Lista de selección
            item = QListWidgetItem(profile)
            if profile == self.current_profile:
                item.setIcon(QIcon.fromTheme("emblem-default"))
                item.setForeground(Qt.blue)
                item.setToolTip("Perfil actual")
            self.profile_list.addItem(item)
            
            # Lista de administración
            manage_item = QListWidgetItem(profile)
            if profile == self.current_profile:
                manage_item.setForeground(Qt.blue)
            self.manage_list.addItem(manage_item)
        
        # Actualizar combo de plantillas
        self.template_combo.clear()
        self.template_combo.addItem("Perfil vacío", None)
        for profile in profiles:
            self.template_combo.addItem(profile, profile)
    
    def on_profile_selected(self):
        """Cuando se selecciona un perfil en la lista"""
        selected_items = self.profile_list.selectedItems()
        self.load_button.setEnabled(len(selected_items) > 0)
        
        if selected_items:
            profile_name = selected_items[0].text()
            self.show_profile_info(profile_name)
    
    def show_profile_info(self, profile_name: str):
        """Mostrar información de un perfil"""
        config = self.profile_manager.load_profile_config(profile_name)
        
        if not config:
            self.info_label.setText(f"No se pudo cargar la información de {profile_name}")
            return
        
        info_text = f"""
        <b>Nombre:</b> {config.get('name', profile_name)}<br>
        <b>Creado:</b> {config.get('created', 'Desconocido')}<br>
        <b>Modificado:</b> {config.get('modified', 'Desconocido')}<br>
        """
        
        # Añadir descripción si existe
        if 'description' in config:
            info_text += f"<b>Descripción:</b> {config['description']}<br>"
        
        settings = config.get('settings', {})
        if settings:
            info_text += "<br><b>Configuración:</b><br>"
            
            # AI settings
            ai_settings = settings.get('ai', {})
            if ai_settings:
                info_text += f"  • Modelo: {ai_settings.get('default_model', 'No especificado')}<br>"
            
            # Features
            features = settings.get('features', {})
            if features:
                enabled_features = [f for f, enabled in features.items() if enabled]
                if enabled_features:
                    info_text += f"  • Características: {', '.join(enabled_features)}<br>"
        
        self.info_label.setText(info_text)
    
    def load_selected_profile(self):
        """Cargar el perfil seleccionado"""
        selected_items = self.profile_list.selectedItems()
        if not selected_items:
            return
        
        profile_name = selected_items[0].text()
        
        # Cargar perfil
        if self.profile_manager.load_profile(profile_name):
            self.current_profile = profile_name
            self.profile_selected.emit(profile_name)
            self.accept()  # Cerrar diálogo
        else:
            QMessageBox.warning(self, "Error", 
                               f"No se pudo cargar el perfil {profile_name}")
    
    def select_profile(self, item):
        """Seleccionar perfil al hacer doble click"""
        profile_name = item.text()
        
        if self.profile_manager.load_profile(profile_name):
            self.current_profile = profile_name
            self.profile_selected.emit(profile_name)
            self.accept()
    
    def create_profile(self):
        """Crear nuevo perfil"""
        profile_name = self.name_input.text().strip()
        
        if not profile_name:
            QMessageBox.warning(self, "Error", 
                               "El nombre del perfil no puede estar vacío")
            return
        
        if self.profile_manager.profile_exists(profile_name):
            QMessageBox.warning(self, "Error", 
                               f"El perfil '{profile_name}' ya existe")
            return
        
        # Obtener plantilla
        template = self.template_combo.currentData()
        
        # Configuración inicial
        initial_settings = {
            'features': {
                'web_search': self.web_search_check.isChecked(),
                'voice_input': self.voice_check.isChecked(),
                'auto_save': self.auto_save_check.isChecked()
            }
        }
        
        # Crear perfil
        if self.profile_manager.create_profile(profile_name, template):
            # Añadir descripción si se proporcionó
            description = self.description_input.toPlainText().strip()
            if description:
                config = self.profile_manager.load_profile_config(profile_name)
                if config:
                    config['description'] = description
                    self.profile_manager.save_profile_config(profile_name, config)
            
            # Aplicar configuración inicial
            self.profile_manager.update_profile_settings(profile_name, initial_settings)
            
            QMessageBox.information(self, "Éxito", 
                                   f"Perfil '{profile_name}' creado correctamente")
            
            # Limpiar formulario y actualizar listas
            self.name_input.clear()
            self.description_input.clear()
            self.load_profiles()
            
            # Cambiar a pestaña de selección
            self.tabs.setCurrentIndex(0)
        else:
            QMessageBox.warning(self, "Error", 
                               f"No se pudo crear el perfil '{profile_name}'")
    
    def duplicate_profile(self):
        """Duplicar perfil seleccionado"""
        selected_items = self.manage_list.selectedItems()
        if not selected_items:
            return
        
        source_profile = selected_items[0].text()
        
        # Pedir nombre para el nuevo perfil
        new_name, ok = QInputDialog.getText(
            self, "Duplicar Perfil",
            f"Nuevo nombre para la copia de '{source_profile}':"
        )
        
        if ok and new_name:
            if self.profile_manager.duplicate_profile(source_profile, new_name):
                QMessageBox.information(self, "Éxito", 
                                       f"Perfil duplicado como '{new_name}'")
                self.load_profiles()
            else:
                QMessageBox.warning(self, "Error", 
                                   f"No se pudo duplicar el perfil")
    
    def export_profile(self):
        """Exportar perfil seleccionado"""
        selected_items = self.manage_list.selectedItems()
        if not selected_items:
            return
        
        profile_name = selected_items[0].text()
        
        # Seleccionar archivo de destino
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Exportar Perfil",
            f"{profile_name}.zip",
            "Archivos ZIP (*.zip)"
        )
        
        if file_path:
            if self.profile_manager.export_profile(profile_name, file_path):
                QMessageBox.information(self, "Éxito", 
                                       f"Perfil '{profile_name}' exportado correctamente")
            else:
                QMessageBox.warning(self, "Error", 
                                   f"No se pudo exportar el perfil")
    
    def import_profile(self):
        """Importar perfil desde archivo"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Importar Perfil",
            "", "Archivos ZIP (*.zip)"
        )
        
        if file_path:
            # Pedir nombre para el perfil
            profile_name, ok = QInputDialog.getText(
                self, "Importar Perfil",
                "Nombre para el perfil importado:",
                text=Path(file_path).stem
            )
            
            if ok and profile_name:
                if self.profile_manager.import_profile(file_path, profile_name):
                    QMessageBox.information(self, "Éxito", 
                                           f"Perfil '{profile_name}' importado correctamente")
                    self.load_profiles()
                else:
                    QMessageBox.warning(self, "Error", 
                                       f"No se pudo importar el perfil")
    
    def delete_profile(self):
        """Eliminar perfil seleccionado"""
        selected_items = self.manage_list.selectedItems()
        if not selected_items:
            return
        
        profile_name = selected_items[0].text()
        
        # Confirmar eliminación
        reply = QMessageBox.question(
            self, "Eliminar Perfil",
            f"¿Estás seguro de eliminar el perfil '{profile_name}'?\n\n"
            "Esta acción no se puede deshacer y eliminará todos los datos del perfil.",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            if self.profile_manager.delete_profile(profile_name):
                QMessageBox.information(self, "Éxito", 
                                       f"Perfil '{profile_name}' eliminado")
                self.load_profiles()
            else:
                QMessageBox.warning(self, "Error", 
                                   f"No se pudo eliminar el perfil")