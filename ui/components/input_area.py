from PySide6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, 
                               QTextEdit, QPushButton, QMenu, QFileDialog,
                               QComboBox, QLabel)
from PySide6.QtCore import Signal, Qt, QSize
from PySide6.QtGui import QIcon, QAction, QTextCursor, QKeyEvent
import os

class InputArea(QWidget):
    message_sent = Signal(str)  # Señal cuando se envía un mensaje
    voice_toggled = Signal(bool)  # Señal para activar/desactivar voz
    file_attached = Signal(str)  # Señal cuando se adjunta un archivo
    
    def __init__(self):
        super().__init__()
        self.setup_ui()
        self.setup_shortcuts()
        self.setup_context_menu()
    
    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        
        # Primera fila: Botones de acción
        top_row = QHBoxLayout()
        
        # Botón de menú de modelos
        self.model_combo = QComboBox()
        self.model_combo.addItems(["llama3.2:3b", "llava:latest", "mistral:7b", "codellama:7b"])
        self.model_combo.setMaximumWidth(200)
        top_row.addWidget(self.model_combo)
        
        # Botón de adjuntar archivo
        self.btn_attach = QPushButton("📎 Adjuntar")
        self.btn_attach.setToolTip("Adjuntar archivo o imagen")
        self.btn_attach.clicked.connect(self.attach_file)
        top_row.addWidget(self.btn_attach)
        
        # Botón de voz
        self.btn_voice = QPushButton("🎤 Voz")
        self.btn_voice.setCheckable(True)
        self.btn_voice.setToolTip("Activar entrada por voz")
        self.btn_voice.clicked.connect(self.toggle_voice)
        top_row.addWidget(self.btn_voice)
        
        # Botón de web search
        self.btn_web = QPushButton("🌐 Buscar")
        self.btn_web.setToolTip("Habilitar búsqueda web")
        self.btn_web.setCheckable(True)
        top_row.addWidget(self.btn_web)
        
        top_row.addStretch()
        
        # Botón de configuración
        self.btn_settings = QPushButton("⚙️")
        self.btn_settings.setMaximumWidth(40)
        top_row.addWidget(self.btn_settings)
        
        main_layout.addLayout(top_row)
        
        # Área de texto principal
        self.text_input = QTextEdit()
        self.text_input.setPlaceholderText(
            "Escribe tu mensaje aquí...\n"
            "• Usa Markdown para formato\n"
            "• Prefija con #https:// para leer sitios web\n"
            "• Presiona Ctrl+Enter para enviar\n"
            "• Presiona Tab para autocompletar"
        )
        self.text_input.setMinimumHeight(80)
        self.text_input.setMaximumHeight(200)
        self.text_input.setAcceptRichText(False)  # Solo texto plano
        
        # Estilos específicos para el área de entrada
        self.text_input.setStyleSheet("""
            QTextEdit {
                background-color: #252525;
                color: #e0e0e0;
                border: 1px solid #3d3d3d;
                border-radius: 8px;
                padding: 12px;
                font-family: 'Segoe UI', 'Noto Sans', sans-serif;
                font-size: 14px;
                selection-background-color: #3a6da4;
            }
            QTextEdit:focus {
                border: 1px solid #4a8bd6;
            }
            QScrollBar:vertical {
                background-color: #252525;
                width: 10px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background-color: #4d4d4d;
                border-radius: 5px;
                min-height: 20px;
            }
        """)
        
        main_layout.addWidget(self.text_input)
        
        # Fila inferior: Botones de envío y acciones
        bottom_row = QHBoxLayout()
        
        # Contador de tokens
        self.token_label = QLabel("Tokens: 0/4096")
        self.token_label.setStyleSheet("color: #888; font-size: 11px;")
        bottom_row.addWidget(self.token_label)
        
        bottom_row.addStretch()
        
        # Botón de borrar
        self.btn_clear = QPushButton("🗑️ Limpiar")
        self.btn_clear.clicked.connect(self.clear_input)
        bottom_row.addWidget(self.btn_clear)
        
        # Botón de enviar
        self.btn_send = QPushButton("🚀 Enviar")
        self.btn_send.setMinimumWidth(100)
        self.btn_send.setStyleSheet("""
            QPushButton {
                background-color: #3a6da4;
                color: white;
                font-weight: bold;
                padding: 10px 20px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #4a8bd6;
            }
            QPushButton:pressed {
                background-color: #2a5d8a;
            }
        """)
        self.btn_send.clicked.connect(self.send_message)
        bottom_row.addWidget(self.btn_send)
        
        main_layout.addLayout(bottom_row)
        
        # Conectar señal de cambio de texto para contar tokens
        self.text_input.textChanged.connect(self.update_token_count)
    
    def setup_shortcuts(self):
        """Configurar atajos de teclado específicos del área de entrada"""
        # Ctrl+Enter para enviar
        self.text_input.keyPressEvent = self.custom_key_press
    
    def custom_key_press(self, event: QKeyEvent):
        """Manejar atajos de teclado personalizados"""
        if event.key() == Qt.Key_Return and event.modifiers() == Qt.ControlModifier:
            self.send_message()
            return
        elif event.key() == Qt.Key_Tab:
            self.auto_complete()
            return
        # Pasar el evento al manejador original
        super(QTextEdit, self.text_input).keyPressEvent(event)
    
    def auto_complete(self):
        """Autocompletado básico de código"""
        cursor = self.text_input.textCursor()
        text = cursor.block().text()[:cursor.positionInBlock()]
        
        # Completar con tabulación (4 espacios)
        cursor.insertText("    ")
    
    def setup_context_menu(self):
        """Menú contextual con opciones avanzadas"""
        self.text_input.setContextMenuPolicy(Qt.CustomContextMenu)
        self.text_input.customContextMenuRequested.connect(self.show_context_menu)
    
    def show_context_menu(self, position):
        menu = self.text_input.createStandardContextMenu()
        
        # Añadir opciones personalizadas
        menu.addSeparator()
        
        format_menu = QMenu("Formato", menu)
        
        code_action = QAction("Insertar código", menu)
        code_action.triggered.connect(self.insert_code_block)
        format_menu.addAction(code_action)
        
        latex_action = QAction("Insertar fórmula LaTeX", menu)
        latex_action.triggered.connect(self.insert_latex)
        format_menu.addAction(latex_action)
        
        table_action = QAction("Insertar tabla", menu)
        table_action.triggered.connect(self.insert_table)
        format_menu.addAction(table_action)
        
        menu.addMenu(format_menu)
        
        menu.exec(self.text_input.mapToGlobal(position))
    
    def insert_code_block(self):
        """Insertar bloque de código con resaltado de sintaxis"""
        cursor = self.text_input.textCursor()
        cursor.insertText("```python\n# Tu código aquí\n```")
    
    def insert_latex(self):
        """Insertar fórmula LaTeX"""
        cursor = self.text_input.textCursor()
        cursor.insertText("\\(E = mc^2\\)")
    
    def insert_table(self):
        """Insertar tabla Markdown"""
        table = "| Columna 1 | Columna 2 | Columna 3 |\n|---|---|---|\n| Dato 1 | Dato 2 | Dato 3 |\n"
        cursor = self.text_input.textCursor()
        cursor.insertText(table)
    
    def attach_file(self):
        """Adjuntar archivo"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar archivo",
            "",
            "Todos los archivos (*.*);;"
            "Documentos (*.pdf *.txt *.docx *.md);;"
            "Imágenes (*.png *.jpg *.jpeg *.bmp);;"
            "Código (*.py *.js *.html *.css *.cpp)"
        )
        
        if file_path:
            self.file_attached.emit(file_path)
            # Insertar referencia en el texto
            file_name = os.path.basename(file_path)
            cursor = self.text_input.textCursor()
            cursor.insertText(f"[Archivo: {file_name}] ")
    
    def toggle_voice(self, checked):
        """Activar/desactivar entrada por voz"""
        self.voice_toggled.emit(checked)
        if checked:
            self.btn_voice.setText("🔴 Grabando...")
            self.btn_voice.setStyleSheet("background-color: #ff4444; color: white;")
        else:
            self.btn_voice.setText("🎤 Voz")
            self.btn_voice.setStyleSheet("")
    
    def send_message(self):
        """Enviar mensaje actual"""
        text = self.text_input.toPlainText().strip()
        
        if text:
            self.message_sent.emit(text)
            self.clear_input()
    
    def clear_input(self):
        """Limpiar el área de entrada"""
        self.text_input.clear()
        self.update_token_count()
    
    def update_token_count(self):
        """Actualizar contador de tokens (estimación básica)"""
        text = self.text_input.toPlainText()
        # Estimación simple: ~1 token por 4 caracteres en inglés
        token_count = len(text.split()) + len(text) // 4
        self.token_label.setText(f"Tokens: {token_count}/4096")
    
    def focus_input(self):
        """Enfocar el área de entrada"""
        self.text_input.setFocus()