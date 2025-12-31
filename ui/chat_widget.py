#!/usr/bin/env python3
"""
Drago-Hub - Widget de Chat Completo
"""

import asyncio
import re
import html
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from pathlib import Path

from PySide6.QtWidgets import *
from PySide6.QtCore import *
from PySide6.QtGui import *
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineSettings

from utils.markdown_renderer import MarkdownRenderer
from utils.latex_renderer import LaTeXRenderer
from utils.code_highlighter import CodeHighlighter
from utils.animation_manager import AnimationManager
from database.db_manager import DatabaseManager
from config import ConfigManager
from core.ollama_client import OllamaClient

class MessageBubble(QFrame):
    """Burbuja de mensaje individual"""
    
    def __init__(self, message: Dict, is_user: bool, parent=None):
        super().__init__(parent)
        self.message = message
        self.is_user = is_user
        self.is_selected = False
        
        self.init_ui()
        self.apply_style()
        
        # Efecto de sombra
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(10)
        shadow.setColor(QColor(0, 0, 0, 30))
        shadow.setOffset(2, 2)
        self.setGraphicsEffect(shadow)
    
    def init_ui(self):
        """Inicializar UI de la burbuja"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(6)
        
        # Cabecera con avatar y nombre
        header_layout = QHBoxLayout()
        
        # Avatar
        avatar_label = QLabel()
        avatar_pixmap = QPixmap(32, 32)
        avatar_pixmap.fill(QColor("#007ACC" if self.is_user else "#4CAF50"))
        
        # Dibujar avatar circular
        painter = QPainter(avatar_pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(QBrush(QColor("#007ACC" if self.is_user else "#4CAF50")))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(0, 0, 32, 32)
        
        # Añadir inicial
        painter.setPen(QColor("white"))
        painter.setFont(QFont("Arial", 14, QFont.Bold))
        initial = "T" if self.is_user else "D"
        painter.drawText(avatar_pixmap.rect(), Qt.AlignCenter, initial)
        painter.end()
        
        avatar_label.setPixmap(avatar_pixmap)
        header_layout.addWidget(avatar_label)
        
        # Nombre y tiempo
        name_label = QLabel("Tú" if self.is_user else "Drago-Hub")
        name_label.setStyleSheet("""
            QLabel {
                font-weight: bold;
                font-size: 14px;
                color: #e0e0e0;
            }
        """)
        
        time_str = datetime.fromisoformat(
            self.message['timestamp']
        ).strftime("%H:%M")
        time_label = QLabel(time_str)
        time_label.setStyleSheet("""
            QLabel {
                font-size: 12px;
                color: #888;
            }
        """)
        
        header_layout.addWidget(name_label)
        header_layout.addStretch()
        header_layout.addWidget(time_label)
        
        layout.addLayout(header_layout)
        
        # Contenido del mensaje
        self.content_widget = self.create_content_widget()
        layout.addWidget(self.content_widget)
        
        # Botones de acción
        if not self.is_user:  # Solo para mensajes de la IA
            self.add_action_buttons(layout)
    
    def create_content_widget(self) -> QWidget:
        """Crear widget de contenido según el tipo de mensaje"""
        content = self.message['content']
        
        # Verificar si contiene código LaTeX
        if self.contains_latex(content):
            return self.create_latex_widget(content)
        
        # Verificar si contiene código
        elif self.contains_code(content):
            return self.create_code_widget(content)
        
        # Verificar si es markdown complejo
        elif self.is_complex_markdown(content):
            return self.create_markdown_widget(content)
        
        # Texto simple
        else:
            return self.create_text_widget(content)
    
    def create_text_widget(self, content: str) -> QTextEdit:
        """Crear widget para texto simple"""
        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        text_edit.setHtml(self.format_simple_text(content))
        text_edit.setStyleSheet("""
            QTextEdit {
                background: transparent;
                border: none;
                color: #e0e0e0;
                font-size: 14px;
                line-height: 1.5;
            }
        """)
        text_edit.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        text_edit.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        # Ajustar altura al contenido
        doc = text_edit.document()
        doc.setTextWidth(text_edit.viewport().width())
        height = doc.size().height()
        text_edit.setMinimumHeight(int(height) + 10)
        
        return text_edit
    
    def create_markdown_widget(self, content: str) -> QWebEngineView:
        """Crear widget para markdown con WebEngine"""
        web_view = QWebEngineView()
        web_view.setFixedHeight(400)
        
        # Renderizar markdown a HTML
        renderer = MarkdownRenderer()
        html_content = renderer.render(content)
        
        # Añadir estilos
        full_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <style>
                body {{
                    background: transparent;
                    color: #e0e0e0;
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                    line-height: 1.6;
                    margin: 0;
                    padding: 10px;
                }}
                pre, code {{
                    background: #2d2d30;
                    border-radius: 4px;
                    padding: 2px 4px;
                }}
                pre {{
                    padding: 10px;
                    overflow-x: auto;
                }}
                blockquote {{
                    border-left: 3px solid #007acc;
                    margin: 10px 0;
                    padding-left: 15px;
                    color: #888;
                }}
                table {{
                    border-collapse: collapse;
                    margin: 10px 0;
                }}
                th, td {{
                    border: 1px solid #444;
                    padding: 8px;
                }}
                th {{
                    background: #2d2d30;
                }}
                a {{
                    color: #4ec9b0;
                    text-decoration: none;
                }}
                a:hover {{
                    text-decoration: underline;
                }}
            </style>
        </head>
        <body>
            {html_content}
        </body>
        </html>
        """
        
        web_view.setHtml(full_html)
        return web_view
    
    def create_code_widget(self, content: str) -> QTextEdit:
        """Crear widget para código con resaltado de sintaxis"""
        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        
        # Extraer y resaltar código
        code_blocks = self.extract_code_blocks(content)
        highlighted = self.highlight_code_blocks(code_blocks)
        
        text_edit.setHtml(highlighted)
        text_edit.setStyleSheet("""
            QTextEdit {
                background: #1e1e1e;
                border: 1px solid #444;
                border-radius: 4px;
                color: #d4d4d4;
                font-family: 'Consolas', 'Monaco', monospace;
                font-size: 13px;
                padding: 10px;
            }
        """)
        
        return text_edit
    
    def create_latex_widget(self, content: str) -> QWidget:
        """Crear widget para contenido LaTeX"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Separar texto normal de LaTeX
        parts = self.split_latex_content(content)
        
        for part in parts:
            if part['type'] == 'latex':
                # Usar WebEngine para renderizar LaTeX con MathJax
                web_view = QWebEngineView()
                web_view.setFixedHeight(60)
                
                latex_html = f"""
                <!DOCTYPE html>
                <html>
                <head>
                    <script type="text/javascript" async
                        src="https://cdnjs.cloudflare.com/ajax/libs/mathjax/2.7.7/MathJax.js?config=TeX-MML-AM_CHTML">
                    </script>
                </head>
                <body>
                    <div style="color: white; font-size: 16px;">
                        \\({part['content']}\\)
                    </div>
                </body>
                </html>
                """
                
                web_view.setHtml(latex_html)
                layout.addWidget(web_view)
            else:
                # Texto normal
                label = QLabel(part['content'])
                label.setStyleSheet("color: #e0e0e0; font-size: 14px;")
                label.setWordWrap(True)
                layout.addWidget(label)
        
        return widget
    
    def add_action_buttons(self, layout: QVBoxLayout):
        """Añadir botones de acción al mensaje"""
        button_layout = QHBoxLayout()
        
        # Botón copiar
        copy_btn = QToolButton()
        copy_btn.setIcon(QIcon("assets/icons/copy.png"))
        copy_btn.setToolTip("Copiar mensaje")
        copy_btn.clicked.connect(self.copy_message)
        button_layout.addWidget(copy_btn)
        
        # Botón editar
        edit_btn = QToolButton()
        edit_btn.setIcon(QIcon("assets/icons/edit.png"))
        edit_btn.setToolTip("Editar mensaje")
        edit_btn.clicked.connect(self.edit_message)
        button_layout.addWidget(edit_btn)
        
        # Botón regenerar
        regenerate_btn = QToolButton()
        regenerate_btn.setIcon(QIcon("assets/icons/refresh.png"))
        regenerate_btn.setToolTip("Regenerar respuesta")
        regenerate_btn.clicked.connect(self.regenerate_message)
        button_layout.addWidget(regenerate_btn)
        
        # Botón citar
        quote_btn = QToolButton()
        quote_btn.setIcon(QIcon("assets/icons/quote.png"))
        quote_btn.setToolTip("Citar mensaje")
        quote_btn.clicked.connect(self.quote_message)
        button_layout.addWidget(quote_btn)
        
        button_layout.addStretch()
        layout.addLayout(button_layout)
    
    def apply_style(self):
        """Aplicar estilo a la burbuja"""
        if self.is_user:
            self.setStyleSheet("""
                QFrame {
                    background: qlineargradient(
                        x1: 0, y1: 0, x2: 1, y2: 0,
                        stop: 0 #007ACC,
                        stop: 1 #005A9E
                    );
                    border-radius: 12px;
                    border-top-right-radius: 4px;
                }
            """)
        else:
            self.setStyleSheet("""
                QFrame {
                    background: #2d2d30;
                    border-radius: 12px;
                    border-top-left-radius: 4px;
                    border-left: 3px solid #007acc;
                }
            """)
        
        # Estilo cuando está seleccionado
        if self.is_selected:
            self.setStyleSheet(self.styleSheet() + """
                QFrame {
                    border: 2px solid #4CAF50;
                }
            """)
    
    # ====================
    # MÉTODOS DE UTILIDAD
    # ====================
    
    def contains_latex(self, text: str) -> bool:
        """Verificar si el texto contiene LaTeX"""
        latex_patterns = [
            r'\$\$.*?\$\$',  # Bloques LaTeX
            r'\\\(.*?\\\)',  # Inline LaTeX
            r'\\\[.*?\\\]',  # Display LaTeX
            r'\\begin\{.*?\}.*?\\end\{.*?\}'  # Entornos LaTeX
        ]
        
        for pattern in latex_patterns:
            if re.search(pattern, text, re.DOTALL):
                return True
        return False
    
    def contains_code(self, text: str) -> bool:
        """Verificar si el texto contiene código"""
        return '```' in text or '`' in text
    
    def is_complex_markdown(self, text: str) -> bool:
        """Verificar si es markdown complejo"""
        complex_patterns = [
            r'^#{1,6}\s',  # Encabezados
            r'^\s*[-*+]\s',  # Listas
            r'^\s*\d+\.\s',  # Listas numeradas
            r'^\s*>\s',  # Citas
            r'\|.*\|',  # Tablas
            r'!\[.*\]\(.*\)',  # Imágenes
            r'\[.*\]\(.*\)',  # Enlaces
        ]
        
        lines = text.split('\n')
        for line in lines[:5]:  # Revisar solo primeras líneas
            for pattern in complex_patterns:
                if re.match(pattern, line):
                    return True
        return False
    
    def split_latex_content(self, text: str) -> List[Dict]:
        """Separar contenido LaTeX de texto normal"""
        parts = []
        current_pos = 0
        
        # Patrones LaTeX
        patterns = [
            (r'\$\$(.*?)\$\$', 'latex'),  # $$...$$
            (r'\\\((.*?)\\\)', 'latex'),  # \(...\)
            (r'\\\[(.*?)\\\]', 'latex'),  # \[...\]
        ]
        
        while current_pos < len(text):
            # Buscar el próximo patrón LaTeX
            earliest_match = None
            earliest_pos = len(text)
            
            for pattern, type_ in patterns:
                match = re.search(pattern, text[current_pos:], re.DOTALL)
                if match and match.start() < earliest_pos:
                    earliest_match = (match, type_)
                    earliest_pos = match.start()
            
            if earliest_match:
                match, type_ = earliest_match
                
                # Añadir texto antes del LaTeX
                if match.start() > 0:
                    normal_text = text[current_pos:current_pos + match.start()]
                    parts.append({'type': 'text', 'content': normal_text})
                
                # Añadir LaTeX
                latex_content = match.group(1)
                parts.append({'type': type_, 'content': latex_content})
                
                current_pos += match.end()
            else:
                # No hay más LaTeX, añadir texto restante
                remaining_text = text[current_pos:]
                if remaining_text:
                    parts.append({'type': 'text', 'content': remaining_text})
                break
        
        return parts
    
    def extract_code_blocks(self, text: str) -> List[Dict]:
        """Extraer bloques de código del texto"""
        code_blocks = []
        
        # Buscar bloques de código con ```
        pattern = r'```(\w*)\n(.*?)\n```'
        matches = re.finditer(pattern, text, re.DOTALL)
        
        for match in matches:
            language = match.group(1) or 'text'
            code = match.group(2)
            code_blocks.append({
                'language': language,
                'code': code,
                'start': match.start(),
                'end': match.end()
            })
        
        # Buscar código inline con `
        inline_pattern = r'`([^`]+)`'
        inline_matches = re.finditer(inline_pattern, text)
        
        for match in inline_matches:
            code_blocks.append({
                'language': 'text',
                'code': match.group(1),
                'start': match.start(),
                'end': match.end(),
                'inline': True
            })
        
        # Ordenar por posición
        code_blocks.sort(key=lambda x: x['start'])
        
        return code_blocks
    
    def highlight_code_blocks(self, code_blocks: List[Dict]) -> str:
        """Resaltar bloques de código"""
        from pygments import highlight
        from pygments.lexers import get_lexer_by_name, guess_lexer
        from pygments.formatters import HtmlFormatter
        
        highlighted_blocks = []
        
        for block in code_blocks:
            try:
                if block.get('inline'):
                    # Código inline
                    html = f'<code class="inline-code">{html.escape(block["code"])}</code>'
                else:
                    # Bloque de código
                    try:
                        lexer = get_lexer_by_name(block['language'], stripall=True)
                    except:
                        try:
                            lexer = guess_lexer(block['code'])
                        except:
                            lexer = get_lexer_by_name('text')
                    
                    formatter = HtmlFormatter(
                        style='monokai',
                        noclasses=True,
                        cssclass='code-block'
                    )
                    
                    html = highlight(block['code'], lexer, formatter)
                    html = f'<div class="code-container">{html}</div>'
                
                highlighted_blocks.append(html)
            except Exception as e:
                print(f"Error resaltando código: {e}")
                highlighted_blocks.append(f'<pre>{html.escape(block["code"])}</pre>')
        
        return '<br>'.join(highlighted_blocks)
    
    def format_simple_text(self, text: str) -> str:
        """Formatear texto simple a HTML"""
        # Reemplazar saltos de línea
        html = html.escape(text)
        html = html.replace('\n', '<br>')
        
        # Reemplazar URLs por enlaces
        url_pattern = r'(https?://[^\s]+)'
        html = re.sub(url_pattern, r'<a href="\1" style="color: #4ec9b0;">\1</a>', html)
        
        return html
    
    # ====================
    # SLOTS
    # ====================
    
    @Slot()
    def copy_message(self):
        """Copiar mensaje al portapapeles"""
        clipboard = QApplication.clipboard()
        clipboard.setText(self.message['content'])
        
        # Mostrar confirmación
        self.show_copy_confirmation()
    
    @Slot()
    def edit_message(self):
        """Editar mensaje"""
        # TODO: Implementar edición de mensajes
        pass
    
    @Slot()
    def regenerate_message(self):
        """Regenerar respuesta"""
        # TODO: Implementar regeneración
        pass
    
    @Slot()
    def quote_message(self):
        """Citar mensaje"""
        # TODO: Implementar cita
        pass
    
    def show_copy_confirmation(self):
        """Mostrar confirmación de copiado"""
        # Animación de confirmación
        confirm_label = QLabel("✓ Copiado", self)
        confirm_label.setAlignment(Qt.AlignCenter)
        confirm_label.setStyleSheet("""
            QLabel {
                background: rgba(76, 175, 80, 0.9);
                color: white;
                padding: 5px 10px;
                border-radius: 10px;
                font-weight: bold;
            }
        """)
        
        # Posicionar
        confirm_label.move(self.width() - 120, 10)
        confirm_label.show()
        
        # Animación de fade out
        animation = QPropertyAnimation(confirm_label, b"windowOpacity")
        animation.setDuration(1500)
        animation.setStartValue(1)
        animation.setEndValue(0)
        animation.finished.connect(confirm_label.deleteLater)
        animation.start()

class ChatInputWidget(QWidget):
    """Widget de entrada de chat"""
    
    message_sent = Signal(str)
    file_attached = Signal(str)
    voice_activated = Signal()
    vision_activated = Signal()
    
    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config
        self.attached_files = []
        
        self.init_ui()
        self.init_shortcuts()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 5, 10, 10)
        
        # Área de entrada principal
        input_frame = QFrame()
        input_frame.setObjectName("inputFrame")
        input_layout = QVBoxLayout(input_frame)
        input_layout.setContentsMargins(0, 0, 0, 0)
        
        # Toolbar de botones
        self.create_button_toolbar(input_layout)
        
        # Editor de texto
        self.text_edit = ChatTextEdit(self.config)
        self.text_edit.setPlaceholderText("Escribe tu mensaje aquí... (Ctrl+Enter para enviar)")
        self.text_edit.textChanged.connect(self.on_text_changed)
        input_layout.addWidget(self.text_edit)
        
        # Contador de tokens
        self.token_label = QLabel("Tokens: 0")
        self.token_label.setStyleSheet("color: #888; font-size: 12px;")
        input_layout.addWidget(self.token_label)
        
        layout.addWidget(input_frame)
        
        # Panel de archivos adjuntos
        self.attachments_panel = self.create_attachments_panel()
        layout.addWidget(self.attachments_panel)
        
        # Botón de enviar
        self.send_button = QPushButton("Enviar")
        self.send_button.setIcon(QIcon("assets/icons/send.png"))
        self.send_button.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #007ACC, stop:1 #005A9E);
                color: white;
                border: none;
                border-radius: 15px;
                padding: 10px 20px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #005A9E, stop:1 #004A8E);
            }
            QPushButton:disabled {
                background: #555;
                color: #888;
            }
        """)
        self.send_button.clicked.connect(self.send_message)
        self.send_button.setEnabled(False)
        layout.addWidget(self.send_button)
    
    def create_button_toolbar(self, layout: QVBoxLayout):
        """Crear toolbar de botones"""
        button_layout = QHBoxLayout()
        
        # Botón archivo
        file_button = QToolButton()
        file_button.setIcon(QIcon("assets/icons/attach.png"))
        file_button.setToolTip("Adjuntar archivo (Ctrl+F)")
        file_button.clicked.connect(self.attach_file)
        button_layout.addWidget(file_button)
        
        # Botón imagen
        image_button = QToolButton()
        image_button.setIcon(QIcon("assets/icons/image.png"))
        image_button.setToolTip("Adjuntar imagen (Ctrl+I)")
        image_button.clicked.connect(self.attach_image)
        button_layout.addWidget(image_button)
        
        # Botón voz
        self.voice_button = QToolButton()
        self.voice_button.setIcon(QIcon("assets/icons/microphone.png"))
        self.voice_button.setToolTip("Voz (Ctrl+Shift+V)")
        self.voice_button.setCheckable(True)
        self.voice_button.toggled.connect(self.voice_activated)
        button_layout.addWidget(self.voice_button)
        
        # Botón visión
        self.vision_button = QToolButton()
        self.vision_button.setIcon(QIcon("assets/icons/vision.png"))
        self.vision_button.setToolTip("Visión (Ctrl+Shift+C)")
        self.vision_button.setCheckable(True)
        self.vision_button.toggled.connect(self.vision_activated)
        button_layout.addWidget(self.vision_button)
        
        button_layout.addStretch()
        
        # Botón formato
        format_menu = QMenu(self)
        
        bold_action = QAction("Negrita", self)
        bold_action.setShortcut("Ctrl+B")
        bold_action.triggered.connect(lambda: self.insert_formatting("**", "**"))
        format_menu.addAction(bold_action)
        
        italic_action = QAction("Cursiva", self)
        italic_action.setShortcut("Ctrl+I")
        italic_action.triggered.connect(lambda: self.insert_formatting("*", "*"))
        format_menu.addAction(italic_action)
        
        code_action = QAction("Código", self)
        code_action.setShortcut("Ctrl+`")
        code_action.triggered.connect(lambda: self.insert_formatting("`", "`"))
        format_menu.addAction(code_action)
        
        format_menu.addSeparator()
        
        latex_action = QAction("Fórmula LaTeX", self)
        latex_action.triggered.connect(lambda: self.insert_formatting("$$", "$$"))
        format_menu.addAction(latex_action)
        
        format_button = QToolButton()
        format_button.setIcon(QIcon("assets/icons/format.png"))
        format_button.setToolTip("Formato")
        format_button.setMenu(format_menu)
        format_button.setPopupMode(QToolButton.InstantPopup)
        button_layout.addWidget(format_button)
        
        layout.addLayout(button_layout)
    
    def create_attachments_panel(self) -> QWidget:
        """Crear panel de archivos adjuntos"""
        panel = QWidget()
        panel.setVisible(False)
        
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(5, 5, 5, 5)
        
        header_label = QLabel("Archivos adjuntos:")
        header_label.setStyleSheet("font-weight: bold; color: #aaa;")
        layout.addWidget(header_label)
        
        self.attachments_list = QListWidget()
        self.attachments_list.setMaximumHeight(100)
        self.attachments_list.setStyleSheet("""
            QListWidget {
                background: #2d2d30;
                border: 1px solid #444;
                border-radius: 4px;
            }
        """)
        layout.addWidget(self.attachments_list)
        
        return panel
    
    def init_shortcuts(self):
        """Inicializar atajos de teclado"""
        shortcuts = {
            "send": "Ctrl+Return",
            "attach_file": "Ctrl+F",
            "attach_image": "Ctrl+I",
            "clear": "Esc",
            "bold": "Ctrl+B",
            "italic": "Ctrl+I",
            "code": "Ctrl+`"
        }
        
        for name, shortcut in shortcuts.items():
            QShortcut(QKeySequence(shortcut), self, getattr(self, f"on_{name}"))
    
    @Slot()
    def on_text_changed(self):
        """Manejar cambio de texto"""
        text = self.text_edit.toPlainText()
        has_text = bool(text.strip())
        self.send_button.setEnabled(has_text or self.attached_files)
        
        # Actualizar contador de tokens
        tokens = self.estimate_tokens(text)
        self.token_label.setText(f"Tokens: {tokens}")
    
    def estimate_tokens(self, text: str) -> int:
        """Estimar número de tokens"""
        # Estimación simple: ~4 caracteres por token
        return len(text) // 4
    
    @Slot()
    def send_message(self):
        """Enviar mensaje"""
        text = self.text_edit.toPlainText().strip()
        
        if text or self.attached_files:
            # Añadir información de archivos adjuntos
            if self.attached_files:
                text += f"\n\n[Archivos adjuntos: {len(self.attached_files)}]"
                for file in self.attached_files:
                    text += f"\n- {Path(file).name}"
            
            self.message_sent.emit(text)
            self.clear_input()
    
    @Slot()
    def attach_file(self):
        """Adjuntar archivo"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar archivo",
            "",
            "Todos los archivos (*);;"
            "Documentos (*.pdf *.docx *.txt *.md *.rtf);;"
            "Código (*.py *.js *.html *.css *.json *.xml);;"
            "Datos (*.csv *.xlsx *.json)"
        )
        
        if file_path:
            self.add_attachment(file_path)
    
    @Slot()
    def attach_image(self):
        """Adjuntar imagen"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar imagen",
            "",
            "Imágenes (*.png *.jpg *.jpeg *.gif *.bmp *.webp);;"
            "Todos los archivos (*)"
        )
        
        if file_path:
            self.add_attachment(file_path)
    
    def add_attachment(self, file_path: str):
        """Añadir archivo adjunto"""
        self.attached_files.append(file_path)
        
        # Añadir a la lista
        item = QListWidgetItem(Path(file_path).name)
        item.setData(Qt.UserRole, file_path)
        self.attachments_list.addItem(item)
        
        # Mostrar panel
        self.attachments_panel.setVisible(True)
        
        # Emitir señal
        self.file_attached.emit(file_path)
    
    def clear_input(self):
        """Limpiar entrada"""
        self.text_edit.clear()
        self.attached_files.clear()
        self.attachments_list.clear()
        self.attachments_panel.setVisible(False)
        self.token_label.setText("Tokens: 0")
    
    def insert_formatting(self, start: str, end: str):
        """Insertar formato en el texto"""
        cursor = self.text_edit.textCursor()
        
        if cursor.hasSelection():
            selected_text = cursor.selectedText()
            cursor.insertText(f"{start}{selected_text}{end}")
        else:
            cursor.insertText(f"{start}texto{end}")
            # Seleccionar "texto" para reemplazar fácilmente
            cursor.movePosition(QTextCursor.Left, QTextCursor.MoveAnchor, len(end))
            cursor.movePosition(QTextCursor.Left, QTextCursor.KeepAnchor, 4)  # "texto"
            self.text_edit.setTextCursor(cursor)
    
    @Slot()
    def on_send(self):
        """Atajo para enviar"""
        self.send_message()
    
    @Slot()
    def on_attach_file(self):
        """Atajo para adjuntar archivo"""
        self.attach_file()
    
    @Slot()
    def on_attach_image(self):
        """Atajo para adjuntar imagen"""
        self.attach_image()
    
    @Slot()
    def on_clear(self):
        """Atajo para limpiar"""
        self.clear_input()
    
    @Slot()
    def on_bold(self):
        """Atajo para negrita"""
        self.insert_formatting("**", "**")
    
    @Slot()
    def on_italic(self):
        """Atajo para cursiva"""
        self.insert_formatting("*", "*")
    
    @Slot()
    def on_code(self):
        """Atajo para código"""
        self.insert_formatting("`", "`")

class ChatTextEdit(QTextEdit):
    """Editor de texto personalizado para chat"""
    
    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config
        
        self.setAcceptRichText(False)
        self.setTabChangesFocus(True)
        
        # Configurar fuente
        font = QFont("Segoe UI", self.config.get("font_size", 13))
        self.setFont(font)
        
        # Configurar resaltador de sintaxis
        self.highlighter = CodeHighlighter(self.document())
        
        # Permitir arrastrar y soltar archivos
        self.setAcceptDrops(True)
    
    def keyPressEvent(self, event: QKeyEvent):
        """Manejar teclas especiales"""
        if event.key() == Qt.Key_Return and event.modifiers() == Qt.ControlModifier:
            # Ctrl+Enter envía el mensaje
            self.parent().send_message()
            return
        
        if event.key() == Qt.Key_Tab:
            # Tab inserta 4 espacios
            cursor = self.textCursor()
            cursor.insertText("    ")
            return
        
        super().keyPressEvent(event)
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        """Manejar arrastre de archivos"""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
    
    def dropEvent(self, event: QDropEvent):
        """Manejar soltado de archivos"""
        for url in event.mimeData().urls():
            file_path = url.toLocalFile()
            self.parent().add_attachment(file_path)
        
        event.acceptProposedAction()

class ChatWidget(QWidget):
    """Widget principal de chat"""
    
    # Señales
    message_sent = Signal(str)
    file_attached = Signal(str)
    voice_activated = Signal()
    vision_activated = Signal()
    streaming_started = Signal()
    streaming_finished = Signal()
    
    def __init__(self, config: ConfigManager, db: DatabaseManager, 
                 ollama: OllamaClient, parent=None):
        super().__init__(parent)
        
        self.config = config
        self.db = db
        self.ollama = ollama
        
        self.messages = []
        self.current_stream = None
        self.is_streaming = False
        
        self.init_ui()
        self.init_workers()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Toolbar superior
        self.create_chat_toolbar(layout)
        
        # Área de mensajes
        self.create_messages_area(layout)
        
        # Widget de entrada
        self.input_widget = ChatInputWidget(self.config)
        self.input_widget.message_sent.connect(self.on_message_sent)
        self.input_widget.file_attached.connect(self.file_attached)
        self.input_widget.voice_activated.connect(self.voice_activated)
        self.input_widget.vision_activated.connect(self.vision_activated)
        layout.addWidget(self.input_widget)
        
        # Configurar scroll automático
        self.scroll_timer = QTimer()
        self.scroll_timer.timeout.connect(self.auto_scroll)
        self.scroll_timer.start(100)
    
    def create_chat_toolbar(self, layout: QVBoxLayout):
        """Crear toolbar del chat"""
        toolbar = QFrame()
        toolbar.setObjectName("chatToolbar")
        toolbar.setMaximumHeight(40)
        
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(10, 5, 10, 5)
        
        # Título de la conversación
        self.title_label = QLabel("Nueva conversación")
        self.title_label.setStyleSheet("""
            QLabel {
                font-weight: bold;
                font-size: 14px;
                color: #e0e0e0;
            }
        """)
        toolbar_layout.addWidget(self.title_label)
        
        toolbar_layout.addStretch()
        
        # Botones de acción
        clear_btn = QToolButton()
        clear_btn.setIcon(QIcon("assets/icons/clear.png"))
        clear_btn.setToolTip("Limpiar chat")
        clear_btn.clicked.connect(self.clear_chat)
        toolbar_layout.addWidget(clear_btn)
        
        export_btn = QToolButton()
        export_btn.setIcon(QIcon("assets/icons/export.png"))
        export_btn.setToolTip("Exportar chat")
        export_btn.clicked.connect(self.export_chat)
        toolbar_layout.addWidget(export_btn)
        
        branch_btn = QToolButton()
        branch_btn.setIcon(QIcon("assets/icons/branch.png"))
        branch_btn.setToolTip("Crear rama")
        branch_btn.clicked.connect(self.create_branch)
        toolbar_layout.addWidget(branch_btn)
        
        layout.addWidget(toolbar)
    
    def create_messages_area(self, layout: QVBoxLayout):
        """Crear área de mensajes"""
        # Scroll area
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        
        # Widget contenedor
        self.messages_container = QWidget()
        self.messages_layout = QVBoxLayout(self.messages_container)
        self.messages_layout.setAlignment(Qt.AlignTop)
        self.messages_layout.setSpacing(10)
        self.messages_layout.setContentsMargins(15, 15, 15, 15)
        
        # Añadir spacer para mantener mensajes arriba
        self.messages_layout.addStretch()
        
        self.scroll_area.setWidget(self.messages_container)
        layout.addWidget(self.scroll_area)
    
    def init_workers(self):
        """Inicializar workers para tareas asíncronas"""
        self.thread_pool = QThreadPool()
        self.thread_pool.setMaxThreadCount(3)
    
    # ====================
    # MÉTODOS PRINCIPALES
    # ====================
    
    def add_message(self, role: str, content: str, attachments: List[str] = None):
        """Añadir mensaje al chat"""
        message_data = {
            'role': role,
            'content': content,
            'timestamp': datetime.now().isoformat(),
            'attachments': attachments or []
        }
        
        self.messages.append(message_data)
        
        # Crear widget de mensaje
        message_widget = MessageBubble(message_data, role == 'user')
        
        # Insertar antes del spacer
        self.messages_layout.insertWidget(
            self.messages_layout.count() - 1,
            message_widget
        )
        
        # Animación de entrada
        self.animate_message_entry(message_widget)
        
        return message_widget
    
    def add_welcome_message(self, content: str):
        """Añadir mensaje de bienvenida"""
        welcome_data = {
            'role': 'system',
            'content': content,
            'timestamp': datetime.now().isoformat(),
            'attachments': []
        }
        
        welcome_widget = MessageBubble(welcome_data, False)
        
        # Estilo especial para mensaje de bienvenida
        welcome_widget.setStyleSheet("""
            QFrame {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 #4CAF50,
                    stop: 1 #45a049
                );
                border-radius: 12px;
                border: 2px solid #388E3C;
            }
        """)
        
        self.messages_layout.insertWidget(
            self.messages_layout.count() - 1,
            welcome_widget
        )
        
        self.animate_message_entry(welcome_widget)
    
    def add_streaming_message(self, role: str = 'assistant'):
        """Añadir mensaje de streaming"""
        message_data = {
            'role': role,
            'content': '',
            'timestamp': datetime.now().isoformat(),
            'attachments': []
        }
        
        self.streaming_widget = MessageBubble(message_data, False)
        self.streaming_widget.setProperty("streaming", True)
        
        # Añadir indicador de escritura
        typing_indicator = QLabel("Drago-Hub está escribiendo...")
        typing_indicator.setStyleSheet("""
            QLabel {
                color: #888;
                font-style: italic;
                font-size: 12px;
            }
        """)
        
        self.messages_layout.insertWidget(
            self.messages_layout.count() - 1,
            self.streaming_widget
        )
        self.messages_layout.insertWidget(
            self.messages_layout.count() - 1,
            typing_indicator
        )
        
        self.is_streaming = True
        self.streaming_started.emit()
        
        return self.streaming_widget
    
    def update_streaming_message(self, content: str):
        """Actualizar mensaje de streaming"""
        if hasattr(self, 'streaming_widget'):
            self.streaming_widget.message['content'] = content
            
            # TODO: Actualizar contenido del widget
            # Esto requeriría un método en MessageBubble para actualizar contenido
    
    def finish_streaming(self, final_content: str):
        """Finalizar streaming"""
        if hasattr(self, 'streaming_widget'):
            self.streaming_widget.message['content'] = final_content
            self.streaming_widget.update_content()
            
            # Eliminar indicador de escritura
            if self.messages_layout.count() > 1:
                item = self.messages_layout.itemAt(self.messages_layout.count() - 2)
                if item and item.widget():
                    item.widget().deleteLater()
            
            self.is_streaming = False
            self.streaming_finished.emit()
            
            # Animación de finalización
            self.animate_message_completion(self.streaming_widget)
    
    def clear_chat(self):
        """Limpiar chat"""
        reply = QMessageBox.question(
            self,
            "Limpiar chat",
            "¿Estás seguro de que quieres limpiar el chat?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # Eliminar todos los widgets excepto el spacer
            while self.messages_layout.count() > 1:
                item = self.messages_layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            
            self.messages.clear()
            
            # Añadir mensaje de confirmación
            self.add_system_message("Chat limpiado. Comienza una nueva conversación.")
    
    def load_messages(self, messages: List[Dict]):
        """Cargar mensajes desde la base de datos"""
        self.clear_chat()
        
        for msg in messages:
            self.add_message(msg['role'], msg['content'], msg.get('attachments'))
        
        # Desplazar al final
        self.scroll_to_bottom()
    
    def export_chat(self):
        """Exportar chat actual"""
        # Esta función emitiría una señal para que MainWindow maneje la exportación
        pass
    
    def create_branch(self):
        """Crear rama de conversación"""
        # TODO: Implementar creación de ramas
        pass
    
    # ====================
    # ANIMACIONES
    # ====================
    
    def animate_message_entry(self, widget: QWidget):
        """Animar entrada de mensaje"""
        animation = QPropertyAnimation(widget, b"windowOpacity")
        animation.setDuration(300)
        animation.setStartValue(0)
        animation.setEndValue(1)
        animation.setEasingCurve(QEasingCurve.OutCubic)
        animation.start()
        
        # También animar posición
        pos_animation = QPropertyAnimation(widget, b"pos")
        pos_animation.setDuration(300)
        pos_animation.setStartValue(QPoint(widget.x() - 50, widget.y()))
        pos_animation.setEndValue(QPoint(widget.x(), widget.y()))
        pos_animation.setEasingCurve(QEasingCurve.OutBack)
        pos_animation.start()
    
    def animate_message_completion(self, widget: QWidget):
        """Animar completado de mensaje"""
        # Efecto de pulso
        animation = QPropertyAnimation(widget, b"geometry")
        animation.setDuration(200)
        animation.setStartValue(widget.geometry())
        animation.setEndValue(widget.geometry().adjusted(-2, -2, 2, 2))
        animation.setEasingCurve(QEasingCurve.InOutSine)
        
        # Animación inversa
        reverse_animation = QPropertyAnimation(widget, b"geometry")
        reverse_animation.setDuration(200)
        reverse_animation.setStartValue(widget.geometry().adjusted(-2, -2, 2, 2))
        reverse_animation.setEndValue(widget.geometry())
        reverse_animation.setEasingCurve(QEasingCurve.InOutSine)
        
        # Secuencia
        from PySide6.QtCore import QSequentialAnimationGroup
        sequence = QSequentialAnimationGroup()
        sequence.addAnimation(animation)
        sequence.addAnimation(reverse_animation)
        sequence.start()
    
    # ====================
    # UTILIDADES
    # ====================
    
    def auto_scroll(self):
        """Desplazar automáticamente al final si está cerca"""
        scrollbar = self.scroll_area.verticalScrollBar()
        if scrollbar.value() > scrollbar.maximum() - 100:
            self.scroll_to_bottom()
    
    def scroll_to_bottom(self):
        """Desplazar al final del chat"""
        scrollbar = self.scroll_area.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def add_system_message(self, content: str):
        """Añadir mensaje del sistema"""
        system_data = {
            'role': 'system',
            'content': content,
            'timestamp': datetime.now().isoformat(),
            'attachments': []
        }
        
        system_widget = MessageBubble(system_data, False)
        system_widget.setStyleSheet("""
            QFrame {
                background: #333;
                border-radius: 8px;
                border: 1px solid #555;
            }
        """)
        
        self.messages_layout.insertWidget(
            self.messages_layout.count() - 1,
            system_widget
        )
        
        self.animate_message_entry(system_widget)
    
    def set_input_text(self, text: str):
        """Establecer texto en la entrada"""
        self.input_widget.text_edit.setText(text)
    
    def has_unsaved_changes(self) -> bool:
        """Verificar si hay cambios sin guardar"""
        return bool(self.messages)
    
    # ====================
    # SLOTS
    # ====================
    
    @Slot(str)
    def on_message_sent(self, text: str):
        """Manejar mensaje enviado"""
        # Añadir mensaje de usuario
        self.add_message('user', text)
        
        # Enviar señal
        self.message_sent.emit(text)
        
        # Generar respuesta (simulado)
        self.generate_response(text)
    
    def generate_response(self, prompt: str):
        """Generar respuesta de la IA"""
        # Añadir mensaje de streaming
        self.add_streaming_message()
        
        # Usar worker para generar respuesta
        worker = ResponseWorker(self.ollama, prompt, self.config)
        worker.response_chunk.connect(self.on_response_chunk)
        worker.response_finished.connect(self.on_response_finished)
        self.thread_pool.start(worker)
    
    @Slot(str)
    def on_response_chunk(self, chunk: str):
        """Manejar chunk de respuesta"""
        self.update_streaming_message(chunk)
    
    @Slot(str)
    def on_response_finished(self, final_response: str):
        """Manejar respuesta final"""
        self.finish_streaming(final_response)

class ResponseWorker(QRunnable):
    """Worker para generar respuestas asíncronas"""
    
    response_chunk = Signal(str)
    response_finished = Signal(str)
    
    def __init__(self, ollama: OllamaClient, prompt: str, config: ConfigManager):
        super().__init__()
        self.ollama = ollama
        self.prompt = prompt
        self.config = config
    
    def run(self):
        """Ejecutar generación de respuesta"""
        model = self.config.get("default_model", "llama3.2:3b")
        
        try:
            # Esto es un ejemplo - en realidad necesitarías usar asyncio
            # Para simplicidad, generamos una respuesta simulada
            response = "Esta es una respuesta simulada de la IA.\n\n"
            response += "Puedo ayudarte con:\n"
            response += "- Preguntas generales\n"
            response += "- Análisis de texto\n"
            response += "- Generación de código\n"
            response += "- Y mucho más!\n\n"
            response += f"Tu pregunta fue: '{self.prompt[:50]}...'"
            
            # Simular streaming
            words = response.split()
            current = ""
            for word in words:
                current += word + " "
                self.response_chunk.emit(current)
                QThread.msleep(50)  # Simular delay
            
            self.response_finished.emit(response)
            
        except Exception as e:
            self.response_finished.emit(f"Error: {str(e)}")