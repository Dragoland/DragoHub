from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTextEdit,
    QPushButton, QLabel, QDateTimeEdit, QCheckBox,
    QMessageBox, QGroupBox, QFormLayout
)
from PySide6.QtCore import Qt, Signal, QDateTime
from PySide6.QtGui import QFont, QTextCharFormat, QTextCursor

class MessageEditorDialog(QDialog):
    """Diálogo para editar mensajes"""
    
    message_edited = Signal(dict)  # Datos del mensaje editado
    
    def __init__(self, message_data, parent=None):
        super().__init__(parent)
        self.message_data = message_data.copy()
        
        self.setWindowTitle("Editar mensaje")
        self.setMinimumSize(600, 400)
        
        self.setup_ui()
        self.load_message_data()
    
    def setup_ui(self):
        """Configurar interfaz del diálogo"""
        layout = QVBoxLayout(self)
        
        # Información del mensaje
        info_group = QGroupBox("Información del mensaje")
        info_form = QFormLayout()
        
        self.timestamp_edit = QDateTimeEdit()
        self.timestamp_edit.setCalendarPopup(True)
        self.timestamp_edit.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        info_form.addRow("Fecha y hora:", self.timestamp_edit)
        
        self.role_label = QLabel()
        info_form.addRow("Rol:", self.role_label)
        
        info_group.setLayout(info_form)
        layout.addWidget(info_group)
        
        # Contenido del mensaje
        content_group = QGroupBox("Contenido")
        content_layout = QVBoxLayout()
        
        self.content_edit = QTextEdit()
        self.content_edit.setAcceptRichText(False)
        self.content_edit.setMinimumHeight(200)
        
        # Barra de herramientas de formato
        toolbar_layout = QHBoxLayout()
        
        format_buttons = [
            ("B", self.format_bold, "Negrita"),
            ("I", self.format_italic, "Itálica"),
            ("U", self.format_underline, "Subrayado"),
            ("`", self.format_code, "Código"),
            ("#", self.format_header, "Encabezado"),
            (">", self.format_quote, "Cita")
        ]
        
        for text, slot, tooltip in format_buttons:
            btn = QPushButton(text)
            btn.setToolTip(tooltip)
            btn.clicked.connect(slot)
            btn.setFixedSize(30, 30)
            toolbar_layout.addWidget(btn)
        
        toolbar_layout.addStretch()
        
        content_layout.addLayout(toolbar_layout)
        content_layout.addWidget(self.content_edit)
        content_group.setLayout(content_layout)
        layout.addWidget(content_group)
        
        # Botones
        button_layout = QHBoxLayout()
        
        self.save_btn = QPushButton("💾 Guardar")
        self.save_btn.clicked.connect(self.save_message)
        
        self.cancel_btn = QPushButton("❌ Cancelar")
        self.cancel_btn.clicked.connect(self.reject)
        
        self.reset_btn = QPushButton("🔄 Restablecer")
        self.reset_btn.clicked.connect(self.reset_message)
        
        button_layout.addWidget(self.reset_btn)
        button_layout.addStretch()
        button_layout.addWidget(self.save_btn)
        button_layout.addWidget(self.cancel_btn)
        
        layout.addLayout(button_layout)
    
    def load_message_data(self):
        """Cargar datos del mensaje"""
        # Contenido
        self.content_edit.setPlainText(self.message_data.get('content', ''))
        
        # Timestamp
        timestamp = self.message_data.get('timestamp', '')
        if timestamp:
            try:
                dt = QDateTime.fromString(timestamp, Qt.ISODate)
                if dt.isValid():
                    self.timestamp_edit.setDateTime(dt)
            except:
                pass
        
        # Rol
        role = self.message_data.get('role', 'user')
        role_text = {
            'user': 'Usuario',
            'assistant': 'Asistente',
            'system': 'Sistema'
        }.get(role, role)
        
        self.role_label.setText(role_text)
    
    def format_bold(self):
        """Aplicar formato negrita"""
        cursor = self.content_edit.textCursor()
        if cursor.hasSelection():
            text = cursor.selectedText()
            cursor.insertText(f"**{text}**")
    
    def format_italic(self):
        """Aplicar formato itálica"""
        cursor = self.content_edit.textCursor()
        if cursor.hasSelection():
            text = cursor.selectedText()
            cursor.insertText(f"*{text}*")
    
    def format_underline(self):
        """Aplicar formato subrayado"""
        cursor = self.content_edit.textCursor()
        if cursor.hasSelection():
            text = cursor.selectedText()
            cursor.insertText(f"<u>{text}</u>")
    
    def format_code(self):
        """Aplicar formato código"""
        cursor = self.content_edit.textCursor()
        if cursor.hasSelection():
            text = cursor.selectedText()
            cursor.insertText(f"`{text}`")
    
    def format_header(self):
        """Aplicar formato encabezado"""
        cursor = self.content_edit.textCursor()
        cursor.insertText("# ")
        self.content_edit.setTextCursor(cursor)
    
    def format_quote(self):
        """Aplicar formato cita"""
        cursor = self.content_edit.textCursor()
        if cursor.hasSelection():
            text = cursor.selectedText()
            cursor.insertText(f"> {text}")
    
    def save_message(self):
        """Guardar mensaje editado"""
        content = self.content_edit.toPlainText().strip()
        
        if not content:
            QMessageBox.warning(self, "Contenido vacío", 
                              "El mensaje no puede estar vacío.")
            return
        
        # Actualizar datos del mensaje
        self.message_data['content'] = content
        self.message_data['timestamp'] = self.timestamp_edit.dateTime().toString(Qt.ISODate)
        self.message_data['edited'] = True
        self.message_data['edit_timestamp'] = QDateTime.currentDateTime().toString(Qt.ISODate)
        
        # Emitir señal
        self.message_edited.emit(self.message_data)
        
        self.accept()
    
    def reset_message(self):
        """Restablecer mensaje original"""
        reply = QMessageBox.question(
            self, "Restablecer mensaje",
            "¿Estás seguro de que quieres restablecer el mensaje original?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.load_message_data()
    
    def get_edited_message(self):
        """Obtener mensaje editado"""
        return self.message_data