from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QMessageBox,
    QTextBrowser, QFrame, QPushButton, QMenu, QScrollArea, QApplication, QTextEdit
)
from PySide6.QtCore import Qt, QTimer, Signal, QSize, QPoint
from PySide6.QtGui import (
    QFont, QTextCursor, QTextCharFormat, QColor, 
    QPalette, QAction, QIcon, QPainter, QLinearGradient
)
import html
from datetime import datetime

from utils.markdown_renderer import MarkdownRenderer

class ChatMessage(QFrame):
    """Widget para mostrar un mensaje individual del chat"""
    
    # Señales
    message_copied = Signal(str)      # Contenido copiado
    message_edited = Signal(dict)     # Mensaje editado
    message_deleted = Signal(str)     # ID del mensaje eliminado
    code_copied = Signal(str)         # Código copiado
    
    def __init__(self, message_data, is_user=True, parent=None):
        super().__init__(parent)
        self.message_data = message_data
        self.is_user = is_user
        self.message_id = message_data.get('id', '')
        self.is_editable = message_data.get('editable', True)
        
        self.setup_ui()
        self.render_content()
        self.setup_context_menu()
        
        # Estilo según tipo de mensaje
        self.apply_message_style()
    
    def setup_ui(self):
        """Configurar interfaz del mensaje"""
        self.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
        self.setLineWidth(1)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 10, 15, 10)
        layout.setSpacing(5)
        
        # Cabecera con información
        header_layout = QHBoxLayout()
        
        # Icono según tipo
        icon_label = QLabel("👤" if self.is_user else "🤖")
        icon_label.setStyleSheet("font-size: 14px;")
        header_layout.addWidget(icon_label)
        
        # Nombre del remitente
        sender_name = "Tú" if self.is_user else "DragoHub"
        self.sender_label = QLabel(sender_name)
        self.sender_label.setStyleSheet("""
            font-weight: bold; 
            font-size: 12px;
            padding: 2px 5px;
            border-radius: 3px;
        """)
        header_layout.addWidget(self.sender_label)
        
        # Tiempo
        timestamp = self.message_data.get('timestamp', '')
        if timestamp:
            try:
                dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                time_str = dt.strftime("%H:%M")
                date_str = dt.strftime("%d/%m")
                display_time = f"{time_str} • {date_str}"
            except:
                display_time = timestamp
        
        self.time_label = QLabel(display_time)
        self.time_label.setStyleSheet("color: #888; font-size: 11px;")
        header_layout.addWidget(self.time_label)
        
        # Espaciador
        header_layout.addStretch()
        
        # Botones de acción (hover)
        self.action_layout = QHBoxLayout()
        self.action_layout.setSpacing(2)
        
        if self.is_editable:
            # Botón copiar
            self.copy_btn = QPushButton("📋")
            self.copy_btn.setFixedSize(24, 24)
            self.copy_btn.setToolTip("Copiar mensaje")
            self.copy_btn.clicked.connect(self.copy_message)
            self.copy_btn.hide()  # Mostrar solo al hover
            
            # Botón editar (solo para usuario)
            if self.is_user:
                self.edit_btn = QPushButton("✏️")
                self.edit_btn.setFixedSize(24, 24)
                self.edit_btn.setToolTip("Editar mensaje")
                self.edit_btn.clicked.connect(self.edit_message)
                self.edit_btn.hide()
            
            # Botón eliminar
            self.delete_btn = QPushButton("🗑️")
            self.delete_btn.setFixedSize(24, 24)
            self.delete_btn.setToolTip("Eliminar mensaje")
            self.delete_btn.clicked.connect(self.delete_message)
            self.delete_btn.hide()
            
            self.action_layout.addWidget(self.copy_btn)
            if self.is_user:
                self.action_layout.addWidget(self.edit_btn)
            self.action_layout.addWidget(self.delete_btn)
        
        header_layout.addLayout(self.action_layout)
        layout.addLayout(header_layout)
        
        # Contenido del mensaje
        self.content_browser = QTextBrowser()
        self.content_browser.setOpenExternalLinks(True)
        self.content_browser.setReadOnly(True)
        self.content_browser.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.content_browser.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.content_browser.setMaximumHeight(500)
        
        # Configurar estilos para el contenido
        self.setup_content_styles()
        
        layout.addWidget(self.content_browser)
        
        # Metadatos (opcional)
        metadata = self.message_data.get('metadata', {})
        if metadata:
            self.setup_metadata_display(metadata, layout)
        
        # Indicador de "escribiendo"
        if not self.is_user and self.message_data.get('streaming', False):
            self.setup_typing_indicator(layout)
    
    def setup_content_styles(self):
        """Configurar estilos para el contenido del mensaje"""
        style = """
            QTextBrowser {
                background-color: transparent;
                border: none;
                font-family: 'Segoe UI', 'Noto Sans', 'Inter', sans-serif;
                font-size: 14px;
                padding: 5px 0px;
                line-height: 1.5;
            }
            a {
                color: #4a8bd6;
                text-decoration: none;
            }
            a:hover {
                text-decoration: underline;
            }
            pre {
                background-color: #2d2d2d;
                border: 1px solid #3d3d3d;
                border-radius: 8px;
                padding: 15px;
                margin: 10px 0;
                overflow-x: auto;
                font-family: 'Cascadia Code', 'Monaco', 'Consolas', monospace;
                font-size: 13px;
                line-height: 1.4;
            }
            code {
                background-color: #2d2d2d;
                padding: 3px 6px;
                border-radius: 4px;
                font-family: 'Cascadia Code', 'Monaco', 'Consolas', monospace;
                font-size: 13px;
            }
            blockquote {
                border-left: 4px solid #4a8bd6;
                margin: 15px 0;
                padding-left: 15px;
                color: #aaa;
                font-style: italic;
            }
            table {
                border-collapse: collapse;
                margin: 15px 0;
                width: 100%;
            }
            th {
                background-color: #252525;
                color: #e0e0e0;
                padding: 10px;
                text-align: left;
                border: 1px solid #3d3d3d;
            }
            td {
                padding: 8px 10px;
                border: 1px solid #3d3d3d;
            }
            tr:nth-child(even) {
                background-color: #2a2a2a;
            }
            .math {
                font-family: 'Times New Roman', serif;
                font-style: italic;
                color: #ffcc00;
            }
            .latex {
                background-color: #2a2a2a;
                padding: 10px;
                border-radius: 6px;
                margin: 10px 0;
                text-align: center;
            }
        """
        self.content_browser.setStyleSheet(style)
    
    def apply_message_style(self):
        """Aplicar estilo según tipo de mensaje"""
        if self.is_user:
            # Mensaje del usuario
            self.setStyleSheet("""
                QFrame {
                    background-color: #2a3b5a;
                    border: 1px solid #3a4b6a;
                    border-radius: 12px;
                    margin: 5px 0px;
                }
                QLabel[objectName="sender_label"] {
                    color: #7ba4ff;
                }
            """)
            self.sender_label.setObjectName("sender_label")
        else:
            # Mensaje de la IA
            self.setStyleSheet("""
                QFrame {
                    background-color: #2a2a3a;
                    border: 1px solid #3a3a4a;
                    border-radius: 12px;
                    margin: 5px 0px;
                }
                QLabel[objectName="sender_label"] {
                    color: #ff6b4a;
                }
            """)
            self.sender_label.setObjectName("sender_label")
        
        # Mensajes del sistema
        if self.message_data.get('role') == 'system':
            self.setStyleSheet("""
                QFrame {
                    background-color: #2a5a2a;
                    border: 1px solid #3a6a3a;
                    border-radius: 12px;
                    margin: 5px 0px;
                }
                QLabel[objectName="sender_label"] {
                    color: #7bff7b;
                }
            """)
            self.sender_label.setText("Sistema")
            self.sender_label.setObjectName("sender_label")
    
    def render_content(self):
        """Renderizar contenido del mensaje"""
        content = self.message_data.get('content', '')
        
        if not content:
            return
        
        # Usar renderizador Markdown para mensajes de IA y sistema
        if not self.is_user or self.message_data.get('role') == 'system':
            html_content = MarkdownRenderer.render(content)
            self.content_browser.setHtml(html_content)
        else:
            # Para mensajes del usuario, mostrar texto simple con enlaces resaltados
            self.content_browser.setPlainText(content)
        
        # Ajustar altura según contenido
        self.adjust_height()
    
    def adjust_height(self):
        """Ajustar altura del widget según el contenido"""
        doc_height = self.content_browser.document().size().height()
        
        # Altura mínima y máxima
        min_height = 60
        max_height = 600
        
        new_height = min(int(doc_height) + 40, max_height)
        self.content_browser.setMinimumHeight(int(doc_height) + 10)
        self.setMaximumHeight(new_height)
    
    def setup_context_menu(self):
        """Configurar menú contextual"""
        self.content_browser.setContextMenuPolicy(Qt.CustomContextMenu)
        self.content_browser.customContextMenuRequested.connect(self.show_context_menu)
    
    def show_context_menu(self, position):
        """Mostrar menú contextual personalizado"""
        menu = self.content_browser.createStandardContextMenu()
        
        # Añadir opciones personalizadas
        menu.addSeparator()
        
        # Copiar mensaje completo
        copy_all_action = QAction("📋 Copiar mensaje completo", menu)
        copy_all_action.triggered.connect(self.copy_message)
        menu.addAction(copy_all_action)
        
        # Copiar solo código si hay selección de código
        cursor = self.content_browser.textCursor()
        selected_text = cursor.selectedText()
        
        if selected_text and ('```' in self.content_browser.toPlainText() or '`' in self.content_browser.toPlainText()):
            copy_code_action = QAction("📋 Copiar código", menu)
            copy_code_action.triggered.connect(lambda: self.code_copied.emit(selected_text))
            menu.addAction(copy_code_action)
        
        # Si es mensaje del usuario, añadir opción de editar
        if self.is_user and self.is_editable:
            menu.addSeparator()
            edit_action = QAction("✏️ Editar mensaje", menu)
            edit_action.triggered.connect(self.edit_message)
            menu.addAction(edit_action)
        
        menu.exec(self.content_browser.mapToGlobal(position))
    
    def copy_message(self):
        """Copiar mensaje al portapapeles"""
        content = self.message_data.get('content', '')
        if content:
            clipboard = QApplication.clipboard()
            clipboard.setText(content)
            self.message_copied.emit(content)
            
            # Mostrar notificación breve
            self.show_copy_notification()
    
    def show_copy_notification(self):
        """Mostrar notificación de copiado"""
        notification = QLabel("✓ Copiado", self)
        notification.setStyleSheet("""
            QLabel {
                background-color: #2a5a2a;
                color: white;
                padding: 5px 10px;
                border-radius: 10px;
                font-weight: bold;
            }
        """)
        notification.setAlignment(Qt.AlignCenter)
        notification.setFixedSize(80, 30)
        
        # Posicionar en esquina inferior derecha
        notification.move(self.width() - 90, self.height() - 40)
        notification.show()
        
        # Ocultar después de 1 segundo
        QTimer.singleShot(1000, notification.hide)
    
    def edit_message(self):
        """Editar mensaje"""
        from core.message_editor import MessageEditorDialog
        
        dialog = MessageEditorDialog(self.message_data, self)
        if dialog.exec():
            new_data = dialog.get_edited_message()
            self.message_data.update(new_data)
            self.render_content()
            self.message_edited.emit(self.message_data)
    
    def delete_message(self):
        """Eliminar mensaje"""
        reply = QMessageBox.question(
            self, "Eliminar mensaje",
            "¿Estás seguro de que quieres eliminar este mensaje?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.message_deleted.emit(self.message_id)
            self.hide()
            QTimer.singleShot(300, self.deleteLater)
    
    def setup_metadata_display(self, metadata, layout):
        """Mostrar metadatos del mensaje"""
        metadata_text = []
        
        if 'model_used' in metadata:
            metadata_text.append(f"Modelo: {metadata['model_used']}")
        
        if 'tokens' in metadata:
            metadata_text.append(f"Tokens: {metadata['tokens']}")
        
        if 'processing_time' in metadata:
            metadata_text.append(f"Tiempo: {metadata['processing_time']:.2f}s")
        
        if metadata_text:
            metadata_label = QLabel(" • ".join(metadata_text))
            metadata_label.setStyleSheet("color: #666; font-size: 10px; font-style: italic;")
            layout.addWidget(metadata_label)
    
    def setup_typing_indicator(self, layout):
        """Configurar indicador de 'escribiendo'"""
        self.typing_label = QLabel("DragoHub está escribiendo...")
        self.typing_label.setStyleSheet("color: #888; font-style: italic; font-size: 11px;")
        layout.addWidget(self.typing_label)
    
    def update_streaming_content(self, new_text):
        """Actualizar contenido durante streaming"""
        if hasattr(self, 'typing_label'):
            self.typing_label.hide()
        
        # Actualizar datos del mensaje
        self.message_data['content'] = new_text
        
        # Renderizar nuevo contenido
        html_content = MarkdownRenderer.render(new_text)
        self.content_browser.setHtml(html_content)
        self.adjust_height()
    
    def enterEvent(self, event):
        """Mostrar botones de acción al pasar el mouse"""
        if self.is_editable:
            self.copy_btn.show()
            if self.is_user:
                self.edit_btn.show()
            self.delete_btn.show()
        super().enterEvent(event)
    
    def leaveEvent(self, event):
        """Ocultar botones de acción al salir el mouse"""
        if self.is_editable:
            self.copy_btn.hide()
            if self.is_user:
                self.edit_btn.hide()
            self.delete_btn.hide()
        super().leaveEvent(event)


class ChatArea(QWidget):
    """Área principal que contiene todos los mensajes del chat"""
    
    # Señales
    message_added = Signal(dict)              # Nuevo mensaje añadido
    message_updated = Signal(str, dict)       # Mensaje actualizado (id, datos)
    message_deleted = Signal(str)             # Mensaje eliminado (id)
    scrolled_to_top = Signal()                # Llegó al inicio
    scrolled_to_bottom = Signal()             # Llegó al final
    
    def __init__(self):
        super().__init__()
        self.messages = []  # Lista de datos de mensajes
        self.message_widgets = {}  # id -> widget
        self.current_edit_id = None
        
        self.setup_ui()
        self.setup_scroll_behavior()
    
    def setup_ui(self):
        """Configurar interfaz del área de chat"""
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(20, 20, 20, 20)
        self.layout.setSpacing(10)
        
        # Área de scroll
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        
        # Widget contenedor para mensajes
        self.messages_container = QWidget()
        self.messages_layout = QVBoxLayout(self.messages_container)
        self.messages_layout.setContentsMargins(0, 0, 0, 0)
        self.messages_layout.setSpacing(15)
        self.messages_layout.addStretch()  # Empuja mensajes hacia arriba
        
        self.scroll_area.setWidget(self.messages_container)
        self.layout.addWidget(self.scroll_area)
        
        # Botón para ir al final (flotante)
        self.scroll_to_bottom_btn = QPushButton("▼")
        self.scroll_to_bottom_btn.setFixedSize(40, 40)
        self.scroll_to_bottom_btn.setStyleSheet("""
            QPushButton {
                background-color: #3a6da4;
                color: white;
                border-radius: 20px;
                font-weight: bold;
                font-size: 16px;
                border: none;
            }
            QPushButton:hover {
                background-color: #4a8bd6;
            }
        """)
        self.scroll_to_bottom_btn.setToolTip("Ir al final")
        self.scroll_to_bottom_btn.clicked.connect(self.scroll_to_bottom)
        self.scroll_to_bottom_btn.hide()
        
        # Posicionar botón flotante
        self.scroll_to_bottom_btn.setParent(self)
        self.update_scroll_button_position()
    
    def setup_scroll_behavior(self):
        """Configurar comportamiento del scroll"""
        self.scroll_timer = QTimer()
        self.scroll_timer.setSingleShot(True)
        self.scroll_timer.timeout.connect(self.auto_scroll)
        
        # Detectar posición del scroll
        self.scroll_area.verticalScrollBar().valueChanged.connect(self.on_scroll)
    
    def add_message(self, message_data, is_user=True):
        """Añadir nuevo mensaje al chat"""
        message_widget = ChatMessage(message_data, is_user)
        
        # Conectar señales del widget
        message_widget.message_copied.connect(self.on_message_copied)
        message_widget.message_edited.connect(self.on_message_edited)
        message_widget.message_deleted.connect(self.on_message_deleted)
        message_widget.code_copied.connect(self.on_code_copied)
        
        # Insertar antes del stretch
        insert_position = self.messages_layout.count() - 1
        self.messages_layout.insertWidget(insert_position, message_widget)
        
        # Guardar referencia
        message_id = message_data.get('id')
        if message_id:
            self.message_widgets[message_id] = message_widget
        
        self.messages.append(message_data)
        
        # Emitir señal
        self.message_added.emit(message_data)
        
        # Auto-scroll después de un breve delay
        self.scroll_timer.start(100)
        
        return message_widget
    
    def update_message(self, message_widget, new_data):
        """Actualizar mensaje existente"""
        message_widget.message_data.update(new_data)
        message_widget.render_content()
        
        # Emitir señal de actualización
        message_id = message_widget.message_id
        if message_id:
            self.message_updated.emit(message_id, new_data)
    
    def get_message(self, message_id):
        """Obtener widget de mensaje por ID"""
        return self.message_widgets.get(message_id)
    
    def add_streaming_message(self):
        """Añadir mensaje de streaming (para respuestas de IA en tiempo real)"""
        message_data = {
            'id': f"streaming_{len(self.messages)}",
            'content': '',
            'timestamp': datetime.now().isoformat(),
            'role': 'assistant',
            'streaming': True,
            'editable': False
        }
        
        self.streaming_widget = self.add_message(message_data, is_user=False)
        return self.streaming_widget
    
    def update_streaming_message(self, text):
        """Actualizar mensaje de streaming con nuevo texto"""
        if hasattr(self, 'streaming_widget') and self.streaming_widget:
            self.streaming_widget.update_streaming_content(text)
    
    def complete_streaming_message(self, final_text, metadata=None):
        """Completar mensaje de streaming con texto final"""
        if hasattr(self, 'streaming_widget') and self.streaming_widget:
            # Actualizar datos del mensaje
            self.streaming_widget.message_data['content'] = final_text
            self.streaming_widget.message_data['streaming'] = False
            
            if metadata:
                self.streaming_widget.message_data['metadata'] = metadata
            
            # Renderizar final
            self.streaming_widget.render_content()
            
            # Eliminar referencia
            delattr(self, 'streaming_widget')
    
    def clear(self):
        """Limpiar todos los mensajes"""
        # Eliminar widgets
        while self.messages_layout.count() > 1:  # Mantener el stretch
            item = self.messages_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # Limpiar listas
        self.messages.clear()
        self.message_widgets.clear()
        
        # Ocultar botón flotante
        self.scroll_to_bottom_btn.hide()
    
    def auto_scroll(self):
        """Auto-scroll al añadir mensajes"""
        if self.should_auto_scroll():
            self.scroll_to_bottom()
    
    def should_auto_scroll(self) -> bool:
        """Determinar si debe hacer auto-scroll"""
        scrollbar = self.scroll_area.verticalScrollBar()
        current_pos = scrollbar.value()
        max_pos = scrollbar.maximum()
        
        # Auto-scroll si está cerca del final
        return max_pos - current_pos <= 100
    
    def scroll_to_bottom(self):
        """Desplazar al final del chat"""
        scrollbar = self.scroll_area.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
        
        # Ocultar botón flotante
        self.scroll_to_bottom_btn.hide()
        
        self.scrolled_to_bottom.emit()
    
    def scroll_to_top(self):
        """Desplazar al inicio del chat"""
        scrollbar = self.scroll_area.verticalScrollBar()
        scrollbar.setValue(scrollbar.minimum())
        self.scrolled_to_top.emit()
    
    def on_scroll(self, value):
        """Manejar cambio en scroll"""
        scrollbar = self.scroll_area.verticalScrollBar()
        
        # Mostrar/ocultar botón para ir al final
        if value < scrollbar.maximum() - 100:
            self.scroll_to_bottom_btn.show()
        else:
            self.scroll_to_bottom_btn.hide()
        
        # Actualizar posición del botón
        self.update_scroll_button_position()
    
    def update_scroll_button_position(self):
        """Actualizar posición del botón flotante"""
        btn_size = self.scroll_to_bottom_btn.size()
        area_size = self.scroll_area.size()
        
        x = area_size.width() - btn_size.width() - 20
        y = area_size.height() - btn_size.height() - 20
        
        self.scroll_to_bottom_btn.move(x, y)
    
    def resizeEvent(self, event):
        """Manejar cambio de tamaño"""
        super().resizeEvent(event)
        self.update_scroll_button_position()
    
    def on_message_copied(self, content):
        """Manejar copiado de mensaje"""
        print(f"Mensaje copiado: {content[:50]}...")
    
    def on_message_edited(self, new_data):
        """Manejar edición de mensaje"""
        message_id = new_data.get('id')
        if message_id in self.message_widgets:
            self.message_updated.emit(message_id, new_data)
    
    def on_message_deleted(self, message_id):
        """Manejar eliminación de mensaje"""
        if message_id in self.message_widgets:
            widget = self.message_widgets.pop(message_id)
            self.messages = [m for m in self.messages if m.get('id') != message_id]
            self.message_deleted.emit(message_id)
    
    def on_code_copied(self, code):
        """Manejar copiado de código"""
        print(f"Código copiado: {code[:50]}...")

class EditableChatMessage(ChatMessage):
    """Versión editable de mensaje de chat"""
    
    edit_requested = Signal(str, dict)  # message_id, new_content
    edit_cancelled = Signal(str)
    
    def __init__(self, message_data, is_user=True, editable=False):
        super().__init__(message_data, is_user)
        self.editable = editable
        self.is_editing = False
        self.original_content = message_data.get('content', '')
        
        if editable:
            self.setup_editable_ui()
    
    def setup_editable_ui(self):
        """Configurar UI para edición"""
        # Añadir botón de edición
        self.edit_button = QPushButton("✏️")
        self.edit_button.setMaximumSize(24, 24)
        self.edit_button.clicked.connect(self.start_editing)
        
        # Añadir al layout de cabecera
        header_layout = self.layout().itemAt(0).layout()
        if header_layout:
            header_layout.insertWidget(1, self.edit_button)
    
    def start_editing(self):
        """Comenzar edición del mensaje"""
        if self.is_editing:
            return
        
        self.is_editing = True
        self.original_content = self.message_data['content']
        
        # Crear área de edición
        self.edit_area = QTextEdit()
        self.edit_area.setPlainText(self.original_content)
        self.edit_area.setMinimumHeight(100)
        self.edit_area.setMaximumHeight(300)
        
        # Botones de acción
        button_layout = QHBoxLayout()
        
        save_btn = QPushButton("💾 Guardar")
        save_btn.clicked.connect(self.save_edit)
        
        cancel_btn = QPushButton("❌ Cancelar")
        cancel_btn.clicked.connect(self.cancel_edit)
        
        button_layout.addWidget(save_btn)
        button_layout.addWidget(cancel_btn)
        
        # Reemplazar contenido
        old_content = self.content_browser
        self.layout().replaceWidget(old_content, self.edit_area)
        old_content.hide()
        
        # Añadir botones
        self.layout().addLayout(button_layout)
        
        # Enfocar área de edición
        self.edit_area.setFocus()
    
    def save_edit(self):
        """Guardar cambios"""
        if not self.is_editing:
            return
        
        new_content = self.edit_area.toPlainText()
        if new_content != self.original_content:
            # Emitir señal para actualizar en DB
            self.edit_requested.emit(self.message_data.get('id'), {
                'content': new_content,
                'edited_at': datetime.now().isoformat()
            })
            
            # Actualizar UI
            self.message_data['content'] = new_content
            self.render_content()
        
        self.finish_editing()
    
    def cancel_edit(self):
        """Cancelar edición"""
        self.edit_cancelled.emit(self.message_data.get('id'))
        self.finish_editing()
    
    def finish_editing(self):
        """Terminar modo edición"""
        if not self.is_editing:
            return
        
        # Restaurar UI original
        self.layout().removeWidget(self.edit_area)
        self.edit_area.deleteLater()
        
        # Remover botones
        button_layout = self.layout().takeAt(self.layout().count() - 1)
        if button_layout:
            while button_layout.count():
                item = button_layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
        
        # Mostrar contenido original
        self.content_browser.show()
        
        self.is_editing = False