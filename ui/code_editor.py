# ui/code_editor.py
"""
CodeEditorWidget - Widget de editor de código con resaltado de sintaxis.
"""

import os
from pathlib import Path
from typing import Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPlainTextEdit,
    QComboBox, QPushButton, QFileDialog, QMessageBox, QLabel
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import (
    QFont, QSyntaxHighlighter, QTextCharFormat, QColor, QIcon,
    QTextCursor, QKeySequence, QShortcut
)

class CodeHighlighter(QSyntaxHighlighter):
    """Resaltador de sintaxis para múltiples lenguajes."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.highlighting_rules = []
        
        # Palabras clave
        keyword_format = QTextCharFormat()
        keyword_format.setForeground(QColor("#FF6B6B"))
        keyword_format.setFontWeight(QFont.Bold)
        
        keywords = [
            "if", "else", "elif", "while", "for", "in", "def", "class",
            "return", "import", "from", "as", "try", "except", "finally",
            "with", "async", "await", "True", "False", "None"
        ]
        
        for keyword in keywords:
            pattern = rf"\b{keyword}\b"
            self.highlighting_rules.append((pattern, keyword_format))
        
        # Cadenas
        string_format = QTextCharFormat()
        string_format.setForeground(QColor("#51B6C2"))
        self.highlighting_rules.append((r'"[^"\\]*(\\.[^"\\]*)*"', string_format))
        self.highlighting_rules.append((r"'[^'\\]*(\\.[^'\\]*)*'", string_format))
        
        # Números
        number_format = QTextCharFormat()
        number_format.setForeground(QColor("#C5A5C5"))
        self.highlighting_rules.append((r'\b\d+\b', number_format))
        
        # Comentarios
        comment_format = QTextCharFormat()
        comment_format.setForeground(QColor("#7D7D7D"))
        self.highlighting_rules.append((r'#[^\n]*', comment_format))
    
    def highlightBlock(self, text: str):
        """Aplica resaltado a un bloque de texto."""
        for pattern, format in self.highlighting_rules:
            import re
            for match in re.finditer(pattern, text):
                self.setFormat(match.start(), match.end() - match.start(), format)

class CodeEditorWidget(QWidget):
    """Widget de editor de código."""
    
    code_executed = Signal(str, str)  # language, code
    file_saved = Signal(str)  # file_path
    
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.current_file: Optional[str] = None
        self.is_modified = False
        
        self.init_ui()
        self.init_shortcuts()
    
    def init_ui(self):
        """Inicializa la interfaz de usuario."""
        layout = QVBoxLayout(self)
        
        # Barra de herramientas
        toolbar = QHBoxLayout()
        
        # Selector de lenguaje
        self.language_combo = QComboBox()
        self.language_combo.addItems([
            "Python", "JavaScript", "HTML", "CSS", "Markdown",
            "JSON", "SQL", "Bash", "Plain Text"
        ])
        self.language_combo.currentTextChanged.connect(self.change_language)
        toolbar.addWidget(self.language_combo)
        
        # Botones
        self.new_btn = QPushButton("Nuevo")
        self.new_btn.setIcon(QIcon("assets/icons/new.png"))
        self.new_btn.clicked.connect(self.new_file)
        
        self.open_btn = QPushButton("Abrir")
        self.open_btn.setIcon(QIcon("assets/icons/open.png"))
        self.open_btn.clicked.connect(self.open_file)
        
        self.save_btn = QPushButton("Guardar")
        self.save_btn.setIcon(QIcon("assets/icons/save.png"))
        self.save_btn.clicked.connect(self.save_file)
        
        self.save_as_btn = QPushButton("Guardar Como")
        self.save_as_btn.setIcon(QIcon("assets/icons/save-as.png"))
        self.save_as_btn.clicked.connect(self.save_file_as)
        
        self.run_btn = QPushButton("Ejecutar")
        self.run_btn.setIcon(QIcon("assets/icons/run.png"))
        self.run_btn.clicked.connect(self.execute_code)
        
        toolbar.addWidget(self.new_btn)
        toolbar.addWidget(self.open_btn)
        toolbar.addWidget(self.save_btn)
        toolbar.addWidget(self.save_as_btn)
        toolbar.addWidget(self.run_btn)
        toolbar.addStretch()
        
        layout.addLayout(toolbar)
        
        # Editor
        self.editor = QPlainTextEdit()
        self.editor.setFont(QFont("Courier New", 10))
        self.editor.textChanged.connect(self.on_text_changed)
        
        # Resaltador
        self.highlighter = CodeHighlighter(self.editor.document())
        
        layout.addWidget(self.editor)
        
        # Barra de estado
        self.status_label = QLabel("Listo")
        layout.addWidget(self.status_label)
    
    def init_shortcuts(self):
        """Inicializa atajos de teclado."""
        # Guardar
        save_shortcut = QShortcut(QKeySequence("Ctrl+S"), self)
        save_shortcut.activated.connect(self.save_file)
        
        # Ejecutar
        run_shortcut = QShortcut(QKeySequence("F5"), self)
        run_shortcut.activated.connect(self.execute_code)
    
    def change_language(self, language: str):
        """Cambia el lenguaje de programación."""
        # Actualizar resaltador según lenguaje
        self.status_label.setText(f"Lenguaje: {language}")
    
    def new_file(self):
        """Crea un nuevo archivo."""
        if self.check_unsaved_changes():
            self.editor.clear()
            self.current_file = None
            self.is_modified = False
            self.update_title()
    
    def open_file(self):
        """Abre un archivo existente."""
        if self.check_unsaved_changes():
            file_path, _ = QFileDialog.getOpenFileName(
                self,
                "Abrir Archivo",
                str(Path.home()),
                "Archivos de código (*.py *.js *.html *.css *.md *.json *.sql);;Todos los archivos (*.*)"
            )
            
            if file_path:
                self.load_file(file_path)
    
    def load_file(self, file_path: str):
        """Carga un archivo en el editor."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            self.editor.setPlainText(content)
            self.current_file = file_path
            self.is_modified = False
            self.update_title()
            
            # Detectar lenguaje por extensión
            ext = Path(file_path).suffix.lower()
            lang_map = {
                '.py': 'Python',
                '.js': 'JavaScript',
                '.html': 'HTML',
                '.css': 'CSS',
                '.md': 'Markdown',
                '.json': 'JSON',
                '.sql': 'SQL',
                '.sh': 'Bash'
            }
            
            if ext in lang_map:
                self.language_combo.setCurrentText(lang_map[ext])
            
            self.status_label.setText(f"Archivo cargado: {Path(file_path).name}")
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo abrir el archivo: {e}")
    
    def save_file(self):
        """Guarda el archivo actual."""
        if self.current_file:
            self.save_to_file(self.current_file)
        else:
            self.save_file_as()
    
    def save_file_as(self):
        """Guarda el archivo con un nuevo nombre."""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar Archivo",
            str(Path.home()),
            "Archivos de código (*.py *.js *.html *.css *.md *.json *.sql);;Todos los archivos (*.*)"
        )
        
        if file_path:
            self.save_to_file(file_path)
    
    def save_to_file(self, file_path: str):
        """Guarda el contenido en un archivo."""
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(self.editor.toPlainText())
            
            self.current_file = file_path
            self.is_modified = False
            self.update_title()
            self.file_saved.emit(file_path)
            
            self.status_label.setText(f"Archivo guardado: {Path(file_path).name}")
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo guardar el archivo: {e}")
    
    def execute_code(self):
        """Ejecuta el código actual."""
        code = self.editor.toPlainText()
        language = self.language_combo.currentText()
        
        if code.strip():
            self.code_executed.emit(language, code)
    
    def on_text_changed(self):
        """Maneja cambios en el texto."""
        self.is_modified = True
        self.update_title()
    
    def update_title(self):
        """Actualiza el título del editor."""
        filename = Path(self.current_file).name if self.current_file else "Sin título"
        modified = "*" if self.is_modified else ""
        self.setWindowTitle(f"{filename}{modified} - Editor de Código")
    
    def check_unsaved_changes(self) -> bool:
        """Verifica si hay cambios sin guardar."""
        if self.is_modified:
            reply = QMessageBox.question(
                self,
                "Cambios sin guardar",
                "¿Deseas guardar los cambios antes de continuar?",
                QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel
            )
            
            if reply == QMessageBox.Save:
                self.save_file()
                return True
            elif reply == QMessageBox.Discard:
                return True
            else:
                return False
        
        return True