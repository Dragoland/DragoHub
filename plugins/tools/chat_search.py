import re
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLineEdit,
    QPushButton, QLabel, QListWidget, QListWidgetItem,
    QTextEdit, QCheckBox
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QTextCursor, QTextCharFormat, QColor

class ChatSearchDialog(QDialog):
    """Diálogo para buscar en el chat"""
    
    search_result_clicked = Signal(int)  # message_index
    
    def __init__(self, chat_area, parent=None):
        super().__init__(parent)
        self.chat_area = chat_area
        self.search_results = []
        self.current_index = -1
        
        self.setWindowTitle("🔍 Buscar en Chat")
        self.setMinimumWidth(400)
        self.setup_ui()
    
    def setup_ui(self):
        layout = QVBoxLayout(self)
        
        # Barra de búsqueda
        search_layout = QHBoxLayout()
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar texto...")
        self.search_input.returnPressed.connect(self.do_search)
        
        self.btn_search = QPushButton("Buscar")
        self.btn_search.clicked.connect(self.do_search)
        
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(self.btn_search)
        
        layout.addLayout(search_layout)
        
        # Opciones
        options_layout = QHBoxLayout()
        
        self.case_sensitive = QCheckBox("Mayúsculas/minúsculas")
        self.whole_word = QCheckBox("Palabra completa")
        
        options_layout.addWidget(self.case_sensitive)
        options_layout.addWidget(self.whole_word)
        options_layout.addStretch()
        
        layout.addLayout(options_layout)
        
        # Resultados
        self.results_label = QLabel("0 resultados encontrados")
        layout.addWidget(self.results_label)
        
        self.results_list = QListWidget()
        self.results_list.itemClicked.connect(self.on_result_clicked)
        layout.addWidget(self.results_list)
        
        # Navegación
        nav_layout = QHBoxLayout()
        
        self.btn_prev = QPushButton("◀ Anterior")
        self.btn_prev.clicked.connect(self.go_to_previous)
        
        self.btn_next = QPushButton("Siguiente ▶")
        self.btn_next.clicked.connect(self.go_to_next)
        
        self.btn_close = QPushButton("Cerrar")
        self.btn_close.clicked.connect(self.close)
        
        nav_layout.addWidget(self.btn_prev)
        nav_layout.addWidget(self.btn_next)
        nav_layout.addStretch()
        nav_layout.addWidget(self.btn_close)
        
        layout.addLayout(nav_layout)
        
        # Conectar señal para resaltar
        self.search_result_clicked.connect(self.highlight_message)
    
    def do_search(self):
        """Realizar búsqueda"""
        query = self.search_input.text().strip()
        if not query:
            return
        
        self.search_results = []
        self.results_list.clear()
        
        # Obtener todos los mensajes
        messages = self.chat_area.messages
        
        # Configurar opciones de búsqueda
        case_sensitive = self.case_sensitive.isChecked()
        whole_word = self.whole_word.isChecked()
        
        # Patrón de búsqueda
        if whole_word:
            pattern = rf'\b{re.escape(query)}\b'
        else:
            pattern = re.escape(query)
        
        flags = 0 if case_sensitive else re.IGNORECASE
        
        # Buscar en cada mensaje
        for idx, msg in enumerate(messages):
            content = msg.get('content', '')
            if not content:
                continue
            
            # Buscar coincidencias
            matches = list(re.finditer(pattern, content, flags))
            if matches:
                # Añadir a resultados
                for match in matches:
                    start_pos = max(0, match.start() - 50)
                    end_pos = min(len(content), match.end() + 50)
                    
                    preview = content[start_pos:end_pos]
                    if start_pos > 0:
                        preview = "..." + preview
                    if end_pos < len(content):
                        preview = preview + "..."
                    
                    # Resaltar término en preview
                    preview = preview.replace(
                        match.group(),
                        f"<b style='background-color: yellow'>{match.group()}</b>"
                    )
                    
                    result_item = QListWidgetItem()
                    result_item.setText(f"Mensaje {idx + 1}: {preview}")
                    result_item.setData(Qt.UserRole, {
                        'message_index': idx,
                        'match_start': match.start(),
                        'match_end': match.end()
                    })
                    
                    self.results_list.addItem(result_item)
                    self.search_results.append({
                        'message_index': idx,
                        'match_start': match.start(),
                        'match_end': match.end()
                    })
        
        # Actualizar contador
        count = len(self.search_results)
        self.results_label.setText(f"{count} resultado{'s' if count != 1 else ''} encontrado{'s' if count != 1 else ''}")
        
        # Habilitar navegación si hay resultados
        self.btn_prev.setEnabled(count > 0)
        self.btn_next.setEnabled(count > 0)
        
        # Ir al primer resultado
        if count > 0:
            self.current_index = 0
            self.go_to_result(0)
    
    def on_result_clicked(self, item):
        """Cuando se clickea un resultado"""
        data = item.data(Qt.UserRole)
        if data:
            self.current_index = next(
                (i for i, r in enumerate(self.search_results) 
                 if r['message_index'] == data['message_index'] 
                 and r['match_start'] == data['match_start']),
                -1
            )
            self.go_to_result(self.current_index)
    
    def go_to_previous(self):
        """Ir al resultado anterior"""
        if not self.search_results:
            return
        
        self.current_index = (self.current_index - 1) % len(self.search_results)
        self.go_to_result(self.current_index)
    
    def go_to_next(self):
        """Ir al siguiente resultado"""
        if not self.search_results:
            return
        
        self.current_index = (self.current_index + 1) % len(self.search_results)
        self.go_to_result(self.current_index)
    
    def go_to_result(self, result_index):
        """Ir a un resultado específico"""
        if not (0 <= result_index < len(self.search_results)):
            return
        
        result = self.search_results[result_index]
        
        # Emitir señal para resaltar mensaje
        self.search_result_clicked.emit(result['message_index'])
        
        # Seleccionar en lista
        self.results_list.setCurrentRow(result_index)
    
    def highlight_message(self, message_index):
        """Resaltar mensaje en el chat"""
        # Esta función debe ser implementada en el ChatArea
        # para resaltar el mensaje específico
        pass