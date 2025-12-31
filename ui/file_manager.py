#!/usr/bin/env python3
"""
Drago-Hub - Gestor de Archivos Integrado
"""

from operator import index
import os
import shutil
import mimetypes
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Tuple

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTreeView,
    QListView, QFileSystemModel, QSplitter, QToolBar,
    QPushButton, QLabel, QLineEdit, QComboBox,
    QMenu, QDialog, QDialogButtonBox, QMessageBox,
    QProgressDialog, QFileDialog, QInputDialog,
    QTabWidget, QTextEdit, QGroupBox, QCheckBox,
    QFormLayout, QSizePolicy, QHeaderView
)
from PySide6.QtCore import (
    Qt, QDir, QFileInfo, QSortFilterProxyModel,
    Signal, Slot, QTimer, QThread, pyqtSignal,
    QItemSelectionModel, QModelIndex, QUrl,
    QMimeData, QPoint, QSize
)
from PySide6.QtGui import (
    QAction, QIcon, QKeySequence, QDesktopServices,
    QStandardItemModel, QStandardItem, QPixmap,
    QDragEnterEvent, QDropEvent, QClipboard,
    QFont, QTextCursor, QSyntaxHighlighter, QShortcut
)

from utils.file_processor import FileProcessor
from core.vision_processor import VisionProcessor
from database.db_manager import DatabaseManager
from config import ConfigManager

class FileSystemTreeView(QTreeView):
    """Vista de árbol del sistema de archivos personalizada"""
    
    file_selected = Signal(str)
    folder_selected = Signal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setSelectionMode(QTreeView.ExtendedSelection)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        
        # Configurar modelo
        self.model = QFileSystemModel()
        self.model.setRootPath("")
        self.setModel(self.model)
        
        # Ocultar columnas no necesarias
        self.hideColumn(1)  # Tamaño
        self.hideColumn(2)  # Tipo
        self.hideColumn(3)  # Fecha modificación
        
        # Conectar señales
        self.doubleClicked.connect(self.on_double_click)
        self.customContextMenuRequested.connect(self.show_context_menu)
    
    def on_double_click(self, index):
        """Manejar doble clic"""
        file_path = self.model.filePath(index)
        if self.model.isDir(index):
            self.folder_selected.emit(file_path)
        else:
            self.file_selected.emit(file_path)
    
    def show_context_menu(self, position: QPoint):
        """Mostrar menú contextual"""
        index = self.indexAt(position)
        if not index.isValid():
            return
        
        file_path = self.model.filePath(index)
        menu = QMenu()
        
        if self.model.isDir(index):
            # Opciones para carpetas
            open_action = QAction("Abrir", self)
            open_action.triggered.connect(lambda: self.folder_selected.emit(file_path))
            menu.addAction(open_action)
            
            new_file_action = QAction("Nuevo archivo...", self)
            new_file_action.triggered.connect(lambda: self.create_new_file(file_path))
            menu.addAction(new_file_action)
            
            new_folder_action = QAction("Nueva carpeta...", self)
            new_folder_action.triggered.connect(lambda: self.create_new_folder(file_path))
            menu.addAction(new_folder_action)
        else:
            # Opciones para archivos
            open_action = QAction("Abrir", self)
            open_action.triggered.connect(lambda: self.open_file(file_path))
            menu.addAction(open_action)
            
            open_with_action = QAction("Abrir con...", self)
            open_with_action.triggered.connect(lambda: self.open_with(file_path))
            menu.addAction(open_with_action)
        
        menu.addSeparator()
        
        # Opciones comunes
        rename_action = QAction("Renombrar", self)
        rename_action.triggered.connect(lambda: self.rename_file(file_path))
        menu.addAction(rename_action)
        
        delete_action = QAction("Eliminar", self)
        delete_action.triggered.connect(lambda: self.delete_file(file_path))
        menu.addAction(delete_action)
        
        menu.addSeparator()
        
        copy_path_action = QAction("Copiar ruta", self)
        copy_path_action.triggered.connect(lambda: self.copy_path(file_path))
        menu.addAction(copy_path_action)
        
        properties_action = QAction("Propiedades", self)
        properties_action.triggered.connect(lambda: self.show_properties(file_path))
        menu.addAction(properties_action)
        
        menu.exec_(self.viewport().mapToGlobal(position))
    
    def create_new_file(self, folder_path: str):
        """Crear nuevo archivo"""
        name, ok = QInputDialog.getText(
            self, "Nuevo archivo", "Nombre del archivo:"
        )
        
        if ok and name:
            file_path = os.path.join(folder_path, name)
            try:
                with open(file_path, 'w') as f:
                    pass
                self.model.refresh()
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo crear el archivo: {e}")
    
    def create_new_folder(self, folder_path: str):
        """Crear nueva carpeta"""
        name, ok = QInputDialog.getText(
            self, "Nueva carpeta", "Nombre de la carpeta:"
        )
        
        if ok and name:
            new_folder = os.path.join(folder_path, name)
            try:
                os.makedirs(new_folder, exist_ok=True)
                self.model.refresh()
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo crear la carpeta: {e}")
    
    def open_file(self, file_path: str):
        """Abrir archivo con aplicación por defecto"""
        QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))
    
    def open_with(self, file_path: str):
        """Abrir archivo con diálogo de selección"""
        # TODO: Implementar selección de aplicación
        self.open_file(file_path)
    
    def rename_file(self, file_path: str):
        """Renombrar archivo/carpeta"""
        old_name = os.path.basename(file_path)
        new_name, ok = QInputDialog.getText(
            self, "Renombrar", "Nuevo nombre:", text=old_name
        )
        
        if ok and new_name and new_name != old_name:
            new_path = os.path.join(os.path.dirname(file_path), new_name)
            try:
                os.rename(file_path, new_path)
                self.model.refresh()
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo renombrar: {e}")
    
    def delete_file(self, file_path: str):
        """Eliminar archivo/carpeta"""
        reply = QMessageBox.question(
            self,
            "Confirmar eliminación",
            f"¿Eliminar {'carpeta' if os.path.isdir(file_path) else 'archivo'}: {os.path.basename(file_path)}?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                if os.path.isdir(file_path):
                    shutil.rmtree(file_path)
                else:
                    os.remove(file_path)
                self.model.refresh()
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo eliminar: {e}")
    
    def copy_path(self, file_path: str):
        """Copiar ruta al portapapeles"""
        clipboard = QClipboard()
        clipboard.setText(file_path)
    
    def show_properties(self, file_path: str):
        """Mostrar propiedades del archivo"""
        info = QFileInfo(file_path)
        dialog = QDialog(self)
        dialog.setWindowTitle("Propiedades")
        dialog.resize(400, 300)
        
        layout = QFormLayout(dialog)
        
        layout.addRow("Nombre:", QLabel(info.fileName()))
        layout.addRow("Ruta:", QLabel(info.absoluteFilePath()))
        layout.addRow("Tamaño:", QLabel(self.format_size(info.size())))
        layout.addRow("Creado:", QLabel(info.birthTime().toString()))
        layout.addRow("Modificado:", QLabel(info.lastModified().toString()))
        
        if info.isFile():
            layout.addRow("Tipo:", QLabel(mimetypes.guess_type(file_path)[0] or "Desconocido"))
        
        buttons = QDialogButtonBox(QDialogButtonBox.Ok)
        buttons.accepted.connect(dialog.accept)
        layout.addRow(buttons)
        
        dialog.exec()
    
    def format_size(self, size: int) -> str:
        """Formatear tamaño de archivo"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024.0:
                return f"{size:.2f} {unit}"
            size /= 1024.0
        return f"{size:.2f} PB"

class FilePreviewWidget(QWidget):
    """Widget de vista previa de archivos"""
    
    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config
        self.current_file = None
        
        self.init_ui()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        
        # Toolbar de vista previa
        toolbar = QToolBar()
        
        self.preview_label = QLabel("Selecciona un archivo para previsualizar")
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setStyleSheet("""
            QLabel {
                color: #888;
                font-style: italic;
                padding: 20px;
            }
        """)
        
        layout.addWidget(toolbar)
        layout.addWidget(self.preview_label, 1)
    
    def preview_file(self, file_path: str):
        """Previsualizar archivo"""
        self.current_file = file_path
        
        if not os.path.exists(file_path):
            self.clear_preview()
            return
        
        # Determinar tipo de archivo
        mime_type, _ = mimetypes.guess_type(file_path)
        
        if not mime_type:
            self.show_text_preview(file_path)
        elif mime_type.startswith('text/'):
            self.show_text_preview(file_path)
        elif mime_type.startswith('image/'):
            self.show_image_preview(file_path)
        elif mime_type == 'application/pdf':
            self.show_pdf_preview(file_path)
        else:
            self.show_file_info(file_path)
    
    def show_text_preview(self, file_path: str):
        """Mostrar vista previa de texto"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read(5000)  # Leer primeros 5000 caracteres
                
            # Crear widget de texto
            text_edit = QTextEdit()
            text_edit.setReadOnly(True)
            text_edit.setText(content)
            text_edit.setStyleSheet("""
                QTextEdit {
                    background: #1e1e1e;
                    color: #d4d4d4;
                    font-family: 'Consolas', monospace;
                    border: none;
                }
            """)
            
            # Reemplazar contenido
            self.replace_content(text_edit)
            
        except Exception as e:
            self.show_error(f"No se pudo leer el archivo: {e}")
    
    def show_image_preview(self, file_path: str):
        """Mostrar vista previa de imagen"""
        try:
            pixmap = QPixmap(file_path)
            if pixmap.isNull():
                self.show_error("Formato de imagen no soportado")
                return
            
            # Escalar manteniendo proporción
            scaled_pixmap = pixmap.scaled(
                self.size() * 0.8,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            
            label = QLabel()
            label.setPixmap(scaled_pixmap)
            label.setAlignment(Qt.AlignCenter)
            
            self.replace_content(label)
            
        except Exception as e:
            self.show_error(f"No se pudo cargar la imagen: {e}")
    
    def show_pdf_preview(self, file_path: str):
        """Mostrar vista previa de PDF"""
        # TODO: Implementar vista previa de PDF
        self.show_file_info(file_path)
    
    def show_file_info(self, file_path: str):
        """Mostrar información del archivo"""
        info = QFileInfo(file_path)
        
        text = f"""
        <b>Archivo:</b> {info.fileName()}<br>
        <b>Tipo:</b> {mimetypes.guess_type(file_path)[0] or 'Desconocido'}<br>
        <b>Tamaño:</b> {self.format_size(info.size())}<br>
        <b>Modificado:</b> {info.lastModified().toString()}<br>
        <b>Creado:</b> {info.birthTime().toString()}<br>
        """
        
        label = QLabel(text)
        label.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        label.setStyleSheet("color: #d4d4d4; padding: 10px;")
        
        self.replace_content(label)
    
    def show_error(self, message: str):
        """Mostrar error"""
        label = QLabel(f"<font color='#ff6b6b'>⚠ {message}</font>")
        label.setAlignment(Qt.AlignCenter)
        self.replace_content(label)
    
    def clear_preview(self):
        """Limpiar vista previa"""
        self.current_file = None
        self.preview_label.setText("Selecciona un archivo para previsualizar")
        self.preview_label.show()
        
        # Eliminar widget actual
        if self.layout().count() > 2:
            widget = self.layout().itemAt(1).widget()
            if widget:
                widget.deleteLater()
    
    def replace_content(self, widget: QWidget):
        """Reemplazar contenido del widget"""
        # Ocultar label por defecto
        self.preview_label.hide()
        
        # Eliminar widget anterior
        if self.layout().count() > 2:
            old_widget = self.layout().itemAt(1).widget()
            if old_widget:
                old_widget.deleteLater()
        
        # Añadir nuevo widget
        self.layout().insertWidget(1, widget, 1)
    
    def format_size(self, size: int) -> str:
        """Formatear tamaño"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size < 1024.0:
                return f"{size:.2f} {unit}"
            size /= 1024.0
        return f"{size:.2f} PB"

class FileManagerWidget(QWidget):
    """Widget principal del gestor de archivos"""
    
    file_selected = Signal(str)
    folder_selected = Signal(str)
    
    def __init__(self, config: ConfigManager, db: DatabaseManager, parent=None):
        super().__init__(parent)
        
        self.config = config
        self.db = db
        self.current_path = str(Path.home())
        self.clipboard = []
        self.selection_mode = False
        
        self.file_processor = FileProcessor(config)
        self.vision_processor = VisionProcessor(config, None)  # Ollama se inyectará después
        
        self.init_ui()
        self.init_shortcuts()
        self.load_recent_files()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Barra de herramientas principal
        self.create_main_toolbar(layout)
        
        # Barra de ruta
        self.create_path_bar(layout)
        
        # Área principal dividida
        splitter = QSplitter(Qt.Horizontal)
        
        # Panel izquierdo - Navegación
        self.create_navigation_panel(splitter)
        
        # Panel central - Archivos
        self.create_files_panel(splitter)
        
        # Panel derecho - Vista previa
        self.create_preview_panel(splitter)
        
        splitter.setSizes([200, 400, 200])
        layout.addWidget(splitter, 1)
        
        # Barra de estado
        self.create_status_bar(layout)
        
        # Cargar ubicación inicial
        self.navigate_to(self.current_path)
    
    def create_main_toolbar(self, layout: QVBoxLayout):
        """Crear barra de herramientas principal"""
        toolbar = QToolBar()
        toolbar.setIconSize(QSize(24, 24))
        
        # Navegación
        back_action = QAction(QIcon("assets/icons/back.png"), "Atrás", self)
        back_action.triggered.connect(self.go_back)
        toolbar.addAction(back_action)
        
        forward_action = QAction(QIcon("assets/icons/forward.png"), "Adelante", self)
        forward_action.triggered.connect(self.go_forward)
        toolbar.addAction(forward_action)
        
        up_action = QAction(QIcon("assets/icons/up.png"), "Subir", self)
        up_action.triggered.connect(self.go_up)
        toolbar.addAction(up_action)
        
        toolbar.addSeparator()
        
        # Acciones de archivo
        new_folder_action = QAction(QIcon("assets/icons/new-folder.png"), "Nueva carpeta", self)
        new_folder_action.triggered.connect(self.create_new_folder)
        toolbar.addAction(new_folder_action)
        
        upload_action = QAction(QIcon("assets/icons/upload.png"), "Subir archivos", self)
        upload_action.triggered.connect(self.upload_files)
        toolbar.addAction(upload_action)
        
        toolbar.addSeparator()
        
        # Acciones de selección
        select_all_action = QAction(QIcon("assets/icons/select-all.png"), "Seleccionar todo", self)
        select_all_action.triggered.connect(self.select_all)
        toolbar.addAction(select_all_action)
        
        toolbar.addSeparator()
        
        # Vistas
        list_view_action = QAction(QIcon("assets/icons/list.png"), "Vista lista", self)
        list_view_action.triggered.connect(lambda: self.set_view_mode("list"))
        toolbar.addAction(list_view_action)
        
        grid_view_action = QAction(QIcon("assets/icons/grid.png"), "Vista cuadrícula", self)
        grid_view_action.triggered.connect(lambda: self.set_view_mode("grid"))
        toolbar.addAction(grid_view_action)
        
        layout.addWidget(toolbar)
    
    def create_path_bar(self, layout: QVBoxLayout):
        """Crear barra de ruta"""
        path_layout = QHBoxLayout()
        path_layout.setContentsMargins(5, 0, 5, 5)
        
        # Botón home
        home_btn = QPushButton()
        home_btn.setIcon(QIcon("assets/icons/home.png"))
        home_btn.setToolTip("Inicio")
        home_btn.clicked.connect(self.go_home)
        path_layout.addWidget(home_btn)
        
        # Barra de ruta editable
        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("Ruta...")
        self.path_edit.returnPressed.connect(self.on_path_entered)
        path_layout.addWidget(self.path_edit, 1)
        
        # Botón refrescar
        refresh_btn = QPushButton()
        refresh_btn.setIcon(QIcon("assets/icons/refresh.png"))
        refresh_btn.setToolTip("Refrescar")
        refresh_btn.clicked.connect(self.refresh)
        path_layout.addWidget(refresh_btn)
        
        layout.addLayout(path_layout)
    
    def create_navigation_panel(self, splitter: QSplitter):
        """Crear panel de navegación"""
        nav_widget = QWidget()
        nav_layout = QVBoxLayout(nav_widget)
        nav_layout.setContentsMargins(0, 0, 0, 0)
        
        # Favoritos
        favorites_group = QGroupBox("Favoritos")
        favorites_layout = QVBoxLayout()
        
        favorites = [
            ("Inicio", str(Path.home())),
            ("Escritorio", str(Path.home() / "Desktop")),
            ("Documentos", str(Path.home() / "Documents")),
            ("Descargas", str(Path.home() / "Downloads")),
            ("Imágenes", str(Path.home() / "Pictures"))
        ]
        
        for name, path in favorites:
            btn = QPushButton(f"📁 {name}")
            btn.setToolTip(path)
            btn.clicked.connect(lambda checked, p=path: self.navigate_to(p))
            btn.setStyleSheet("""
                QPushButton {
                    text-align: left;
                    padding: 8px;
                    border: none;
                }
                QPushButton:hover {
                    background: rgba(255, 255, 255, 0.1);
                }
            """)
            favorites_layout.addWidget(btn)
        
        favorites_group.setLayout(favorites_layout)
        nav_layout.addWidget(favorites_group)
        
        # Unidades/dispositivos
        drives_group = QGroupBox("Dispositivos")
        drives_layout = QVBoxLayout()
        
        # En Windows, obtener unidades
        if os.name == 'nt':
            import win32api
            drives = win32api.GetLogicalDriveStrings().split('\000')[:-1]
            for drive in drives:
                btn = QPushButton(f"💾 {drive}")
                btn.clicked.connect(lambda checked, d=drive: self.navigate_to(d))
                btn.setStyleSheet("""
                    QPushButton {
                        text-align: left;
                        padding: 8px;
                        border: none;
                    }
                    QPushButton:hover {
                        background: rgba(255, 255, 255, 0.1);
                    }
                """)
                drives_layout.addWidget(btn)
        
        drives_group.setLayout(drives_layout)
        nav_layout.addWidget(drives_group)
        
        nav_layout.addStretch()
        splitter.addWidget(nav_widget)
    
    def create_files_panel(self, splitter: QSplitter):
        """Crear panel de archivos"""
        files_widget = QWidget()
        files_layout = QVBoxLayout(files_widget)
        files_layout.setContentsMargins(0, 0, 0, 0)
        
        # Vista de árbol
        self.tree_view = FileSystemTreeView()
        self.tree_view.file_selected.connect(self.on_file_selected)
        self.tree_view.folder_selected.connect(self.on_folder_selected)
        
        files_layout.addWidget(self.tree_view)
        splitter.addWidget(files_widget)
    
    def create_preview_panel(self, splitter: QSplitter):
        """Crear panel de vista previa"""
        self.preview_widget = FilePreviewWidget(self.config)
        splitter.addWidget(self.preview_widget)
    
    def create_status_bar(self, layout: QVBoxLayout):
        """Crear barra de estado"""
        self.status_bar = QHBoxLayout()
        
        self.status_label = QLabel("Listo")
        self.status_label.setStyleSheet("color: #888; font-size: 12px;")
        
        self.selection_label = QLabel("0 seleccionados")
        self.selection_label.setStyleSheet("color: #888; font-size: 12px;")
        
        self.status_bar.addWidget(self.status_label)
        self.status_bar.addStretch()
        self.status_bar.addWidget(self.selection_label)
        
        layout.addLayout(self.status_bar)
    
    def init_shortcuts(self):
        """Inicializar atajos de teclado"""
        shortcuts = {
            "F5": self.refresh,
            "Ctrl+F": lambda: self.path_edit.setFocus(),
            "Ctrl+A": self.select_all,
            "Ctrl+C": self.copy_selected,
            "Ctrl+X": self.cut_selected,
            "Ctrl+V": self.paste_clipboard,
            "Delete": self.delete_selected,
            "F2": self.rename_selected,
        }
        
        for key, slot in shortcuts.items():
            QShortcut(QKeySequence(key), self, slot)
    
    # ====================
    # MÉTODOS DE NAVEGACIÓN
    # ====================
    
    def navigate_to(self, path: str):
        """Navegar a una ruta"""
        if not os.path.exists(path):
            QMessageBox.warning(self, "Error", f"La ruta no existe: {path}")
            return
        
        self.current_path = path
        self.path_edit.setText(path)
        
        # Actualizar vista de árbol
        index = self.tree_view.model.index(path)
        self.tree_view.setRootIndex(index)
        self.tree_view.expand(index)
        
        # Actualizar barra de estado
        self.update_status()
    
    def go_back(self):
        """Ir atrás"""
        parent = os.path.dirname(self.current_path)
        if parent != self.current_path:
            self.navigate_to(parent)
    
    def go_forward(self):
        """Ir adelante"""
        # TODO: Implementar historial de navegación
        pass
    
    def go_up(self):
        """Subir un nivel"""
        self.go_back()
    
    def go_home(self):
        """Ir al directorio home"""
        self.navigate_to(str(Path.home()))
    
    def on_path_entered(self):
        """Manejar entrada de ruta"""
        path = self.path_edit.text().strip()
        if path:
            self.navigate_to(path)
    
    def refresh(self):
        """Refrescar vista actual"""
        self.tree_view.model.refresh()
        self.update_status()
    
    # ====================
    # MÉTODOS DE ARCHIVOS
    # ====================
    
    def create_new_folder(self):
        """Crear nueva carpeta"""
        name, ok = QInputDialog.getText(
            self, "Nueva carpeta", "Nombre de la carpeta:"
        )
        
        if ok and name:
            new_path = os.path.join(self.current_path, name)
            try:
                os.makedirs(new_path, exist_ok=True)
                self.refresh()
                self.status_label.setText(f"Carpeta '{name}' creada")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo crear la carpeta: {e}")
    
    def upload_files(self):
        """Subir archivos"""
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Seleccionar archivos para subir",
            "",
            "Todos los archivos (*)"
        )
        
        if files:
            for file_path in files:
                try:
                    dest = os.path.join(self.current_path, os.path.basename(file_path))
                    shutil.copy2(file_path, dest)
                except Exception as e:
                    QMessageBox.critical(self, "Error", f"No se pudo subir {file_path}: {e}")
            
            self.refresh()
            self.status_label.setText(f"{len(files)} archivos subidos")
    
    def select_all(self):
        """Seleccionar todos los archivos"""
        self.tree_view.selectAll()
        self.update_selection_count()
    
    def copy_selected(self):
        """Copiar archivos seleccionados"""
        self.clipboard = []
        self.selection_mode = "copy"
        
        indexes = self.tree_view.selectedIndexes()
        for index in indexes:
            if index.column() == 0:  # Solo columna de nombre
                path = self.tree_view.model.filePath(index)
                self.clipboard.append(path)
        
        self.update_selection_count()
        self.status_label.setText(f"{len(self.clipboard)} archivos copiados al portapapeles")
    
    def cut_selected(self):
        """Cortar archivos seleccionados"""
        self.clipboard = []
        self.selection_mode = "cut"
        
        indexes = self.tree_view.selectedIndexes()
        for index in indexes:
            if index.column() == 0:
                path = self.tree_view.model.filePath(index)
                self.clipboard.append(path)
        
        self.update_selection_count()
        self.status_label.setText(f"{len(self.clipboard)} archivos cortados")
    
    def paste_clipboard(self):
        """Pegar archivos del portapapeles"""
        if not self.clipboard:
            return
        
        for src in self.clipboard:
            try:
                dest = os.path.join(self.current_path, os.path.basename(src))
                
                if self.selection_mode == "copy":
                    if os.path.isdir(src):
                        shutil.copytree(src, dest, dirs_exist_ok=True)
                    else:
                        shutil.copy2(src, dest)
                elif self.selection_mode == "cut":
                    shutil.move(src, dest)
                    
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo pegar {src}: {e}")
        
        # Limpiar portapapeles si era cortar
        if self.selection_mode == "cut":
            self.clipboard.clear()
        
        self.refresh()
        self.status_label.setText("Archivos pegados")
    
    def delete_selected(self):
        """Eliminar archivos seleccionados"""
        indexes = self.tree_view.selectedIndexes()
        if not indexes:
            return
        
        count = len(set(index.model().filePath(idx) for idx in indexes if idx.column() == 0))
        
        reply = QMessageBox.question(
            self,
            "Confirmar eliminación",
            f"¿Eliminar {count} elemento(s)?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            for index in indexes:
                if index.column() == 0:
                    path = self.tree_view.model.filePath(index)
                    try:
                        if os.path.isdir(path):
                            shutil.rmtree(path)
                        else:
                            os.remove(path)
                    except Exception as e:
                        QMessageBox.critical(self, "Error", f"No se pudo eliminar {path}: {e}")
            
            self.refresh()
            self.status_label.setText(f"{count} elementos eliminados")
    
    def rename_selected(self):
        """Renombrar archivo seleccionado"""
        indexes = self.tree_view.selectedIndexes()
        if len(indexes) == 1 and indexes[0].column() == 0:
            path = self.tree_view.model.filePath(indexes[0])
            self.tree_view.edit(indexes[0])
    
    def set_view_mode(self, mode: str):
        """Establecer modo de vista"""
        # TODO: Implementar diferentes modos de vista
        pass
    
    # ====================
    # MÉTODOS DE UTILIDAD
    # ====================
    
    def update_status(self):
        """Actualizar barra de estado"""
        count = self.count_items(self.current_path)
        self.status_label.setText(f"{count['files']} archivos, {count['folders']} carpetas")
    
    def count_items(self, path: str) -> Dict[str, int]:
        """Contar archivos y carpetas en una ruta"""
        try:
            items = os.listdir(path)
            files = 0
            folders = 0
            
            for item in items:
                item_path = os.path.join(path, item)
                if os.path.isfile(item_path):
                    files += 1
                elif os.path.isdir(item_path):
                    folders += 1
            
            return {"files": files, "folders": folders}
        except:
            return {"files": 0, "folders": 0}
    
    def update_selection_count(self):
        """Actualizar contador de selección"""
        indexes = self.tree_view.selectedIndexes()
        count = len(set(index.model().filePath(idx) for idx in indexes if idx.column() == 0))
        self.selection_label.setText(f"{count} seleccionados")
    
    def load_recent_files(self):
        """Cargar archivos recientes"""
        # TODO: Cargar desde base de datos
        pass
    
    def add_file(self, file_path: str):
        """Añadir archivo al gestor"""
        if os.path.exists(file_path):
            # Guardar en base de datos
            self.db.add_document(
                filename=os.path.basename(file_path),
                filepath=file_path,
                filetype=self.get_file_type(file_path)
            )
            
            # Mostrar notificación
            self.status_label.setText(f"Archivo añadido: {os.path.basename(file_path)}")
    
    def get_file_type(self, file_path: str) -> str:
        """Obtener tipo de archivo"""
        ext = os.path.splitext(file_path)[1].lower()
        if ext in ['.txt', '.md', '.py', '.js', '.html', '.css']:
            return 'text'
        elif ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp']:
            return 'image'
        elif ext == '.pdf':
            return 'pdf'
        elif ext in ['.doc', '.docx']:
            return 'document'
        else:
            return 'other'
    
    # ====================
    # SLOTS
    # ====================
    
    @Slot(str)
    def on_file_selected(self, file_path: str):
        """Manejar selección de archivo"""
        self.preview_widget.preview_file(file_path)
        self.file_selected.emit(file_path)
    
    @Slot(str)
    def on_folder_selected(self, folder_path: str):
        """Manejar selección de carpeta"""
        self.navigate_to(folder_path)
        self.folder_selected.emit(folder_path)