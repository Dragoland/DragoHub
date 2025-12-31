"""
Panel para visualizar la cadena de pensamiento de la IA.
"""

import json
import re
from typing import Dict, List, Any, Optional
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit,
    QTreeWidget, QTreeWidgetItem, QSplitter, QToolBar,
    QPushButton, QScrollArea, QFrame, QTabWidget,
    QProgressBar, QGroupBox, QCheckBox
)
from PySide6.QtCore import (
    Qt, Signal, Slot, QTimer, QSize, QPropertyAnimation,
    QEasingCurve, QParallelAnimationGroup
)
from PySide6.QtGui import (
    QFont, QColor, QPalette, QTextCharFormat, QSyntaxHighlighter,
    QTextCursor, QIcon, QBrush
)

class CoTHighlighter(QSyntaxHighlighter):
    """Resaltador para cadena de pensamiento."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.highlighting_rules = []
        self.setup_rules()
    
    def setup_rules(self):
        """Configurar reglas de resaltado."""
        # Pensamientos
        thought_format = QTextCharFormat()
        thought_format.setForeground(QColor("#60A5FA"))  # Azul
        thought_format.setFontItalic(True)
        self.highlighting_rules.append((r'💭 [^\n]+', thought_format))
        
        # Razonamientos
        reasoning_format = QTextCharFormat()
        reasoning_format.setForeground(QColor("#34D399"))  # Verde
        self.highlighting_rules.append((r'🧠 [^\n]+', reasoning_format))
        
        # Pasos
        step_format = QTextCharFormat()
        step_format.setForeground(QColor("#FBBF24"))  # Amarillo
        self.highlighting_rules.append((r'➡️ [^\n]+', step_format))
        
        # Conclusión
        conclusion_format = QTextCharFormat()
        conclusion_format.setForeground(QColor("#F87171"))  # Rojo
        conclusion_format.setFontWeight(QFont.Bold)
        self.highlighting_rules.append((r'🎯 [^\n]+', conclusion_format))
        
        # Errores
        error_format = QTextCharFormat()
        error_format.setForeground(QColor("#EF4444"))
        error_format.setBackground(QColor("#FEE2E2"))
        self.highlighting_rules.append((r'❌ [^\n]+', error_format))
        
        # Éxitos
        success_format = QTextCharFormat()
        success_format.setForeground(QColor("#10B981"))
        success_format.setFontWeight(QFont.Bold)
        self.highlighting_rules.append((r'✅ [^\n]+', success_format))
    
    def highlightBlock(self, text):
        """Aplicar resaltado a un bloque."""
        for pattern, format in self.highlighting_rules:
            for match in re.finditer(pattern, text):
                start = match.start()
                length = match.end() - start
                self.setFormat(start, length, format)

class ThinkingStepWidget(QWidget):
    """Widget para mostrar un paso del pensamiento."""
    
    def __init__(self, step_data: Dict[str, Any], step_number: int, parent=None):
        super().__init__(parent)
        self.step_data = step_data
        self.step_number = step_number
        self.setup_ui()
    
    def setup_ui(self):
        """Configurar interfaz."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(5)
        
        # Cabecera del paso
        header_layout = QHBoxLayout()
        
        # Número del paso
        step_label = QLabel(f"Paso {self.step_number}")
        step_label.setFont(QFont("Segoe UI", 10, QFont.Bold))
        step_label.setStyleSheet("color: #6B7280;")
        header_layout.addWidget(step_label)
        
        # Tiempo
        if "timestamp" in self.step_data:
            time_label = QLabel(self.step_data["timestamp"])
            time_label.setStyleSheet("color: #9CA3AF; font-size: 11px;")
            header_layout.addWidget(time_label)
        
        header_layout.addStretch()
        
        # Tipo de paso
        if "type" in self.step_data:
            type_label = QLabel(self.step_data["type"].upper())
            type_label.setStyleSheet("""
                background-color: #3B82F6;
                color: white;
                padding: 2px 8px;
                border-radius: 10px;
                font-size: 11px;
            """)
            header_layout.addWidget(type_label)
        
        layout.addLayout(header_layout)
        
        # Contenido del paso
        if "content" in self.step_data:
            content_text = QTextEdit()
            content_text.setReadOnly(True)
            content_text.setPlainText(self.step_data["content"])
            content_text.setMaximumHeight(150)
            content_text.setStyleSheet("""
                QTextEdit {
                    background-color: #374151;
                    border: 1px solid #4B5563;
                    border-radius: 6px;
                    padding: 8px;
                    color: #E5E7EB;
                }
            """)
            
            # Aplicar resaltador
            highlighter = CoTHighlighter(content_text.document())
            
            layout.addWidget(content_text)
        
        # Metadatos
        if "metadata" in self.step_data and self.step_data["metadata"]:
            metadata_group = QGroupBox("Metadatos")
            metadata_layout = QVBoxLayout()
            
            for key, value in self.step_data["metadata"].items():
                if isinstance(value, (str, int, float, bool)):
                    meta_label = QLabel(f"{key}: {value}")
                    meta_label.setStyleSheet("color: #9CA3AF; font-size: 11px;")
                    metadata_layout.addWidget(meta_label)
            
            metadata_group.setLayout(metadata_layout)
            metadata_group.setStyleSheet("""
                QGroupBox {
                    font-size: 11px;
                    color: #9CA3AF;
                    border: 1px solid #4B5563;
                    border-radius: 4px;
                    margin-top: 10px;
                }
                QGroupBox::title {
                    subcontrol-origin: margin;
                    left: 10px;
                    padding: 0 5px 0 5px;
                }
            """)
            layout.addWidget(metadata_group)
        
        # Aplicar estilo según tipo
        self.apply_step_style()
    
    def apply_step_style(self):
        """Aplicar estilo según tipo de paso."""
        step_type = self.step_data.get("type", "thinking")
        
        colors = {
            "thinking": "#60A5FA",
            "reasoning": "#34D399",
            "calculation": "#FBBF24",
            "conclusion": "#F87171",
            "error": "#EF4444",
            "success": "#10B981"
        }
        
        color = colors.get(step_type, "#6B7280")
        self.setStyleSheet(f"""
            QWidget {{
                background-color: #1F2937;
                border-left: 4px solid {color};
                border-radius: 6px;
            }}
        """)

class ThinkingPanel(QWidget):
    """Panel principal de cadena de pensamiento."""
    
    # Señales
    thinking_started = Signal()
    thinking_updated = Signal(dict)
    thinking_finished = Signal(list)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.thinking_steps: List[Dict[str, Any]] = []
        self.current_step = 0
        self.is_thinking = False
        
        self.setup_ui()
        self.setup_animations()
    
    def setup_ui(self):
        """Configurar interfaz."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Barra de herramientas
        toolbar = QToolBar()
        toolbar.setIconSize(QSize(20, 20))
        
        self.clear_button = QPushButton("🧹 Limpiar")
        self.clear_button.clicked.connect(self.clear_thinking)
        toolbar.addWidget(self.clear_button)
        
        self.expand_button = QPushButton("📖 Expandir Todo")
        self.expand_button.clicked.connect(self.expand_all)
        toolbar.addWidget(self.expand_button)
        
        self.collapse_button = QPushButton("📕 Colapsar Todo")
        self.collapse_button.clicked.connect(self.collapse_all)
        toolbar.addWidget(self.collapse_button)
        
        toolbar.addSeparator()
        
        self.export_button = QPushButton("💾 Exportar")
        self.export_button.clicked.connect(self.export_thinking)
        toolbar.addWidget(self.export_button)
        
        layout.addWidget(toolbar)
        
        # Área de scroll para pasos
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        self.steps_container = QWidget()
        self.steps_layout = QVBoxLayout(self.steps_container)
        self.steps_layout.setAlignment(Qt.AlignTop)
        self.steps_layout.setSpacing(10)
        self.steps_layout.setContentsMargins(10, 10, 10, 10)
        
        scroll_area.setWidget(self.steps_container)
        layout.addWidget(scroll_area)
        
        # Barra de progreso
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("Pensando... %p%")
        layout.addWidget(self.progress_bar)
        
        # Contador de pasos
        self.steps_counter = QLabel("Pasos: 0")
        self.steps_counter.setAlignment(Qt.AlignRight)
        self.steps_counter.setStyleSheet("color: #9CA3AF; padding: 5px;")
        layout.addWidget(self.steps_counter)
    
    def setup_animations(self):
        """Configurar animaciones."""
        # Animación para nuevos pasos
        self.step_animation = QPropertyAnimation()
        self.step_animation.setPropertyName(b"geometry")
        self.step_animation.setDuration(300)
        self.step_animation.setEasingCurve(QEasingCurve.OutCubic)
    
    def start_thinking(self, initial_prompt: str = ""):
        """Iniciar proceso de pensamiento."""
        self.clear_thinking()
        self.is_thinking = True
        
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        
        # Añadir paso inicial
        if initial_prompt:
            self.add_step({
                "type": "thinking",
                "content": f"Iniciando análisis: {initial_prompt}",
                "timestamp": datetime.now().strftime("%H:%M:%S")
            })
        
        self.thinking_started.emit()
    
    def add_step(self, step_data: Dict[str, Any]):
        """Añadir un paso de pensamiento."""
        self.current_step += 1
        
        # Asegurar metadatos básicos
        if "timestamp" not in step_data:
            step_data["timestamp"] = datetime.now().strftime("%H:%M:%S")
        
        if "type" not in step_data:
            step_data["type"] = "thinking"
        
        # Añadir a la lista
        self.thinking_steps.append(step_data)
        
        # Crear widget del paso
        step_widget = ThinkingStepWidget(step_data, self.current_step)
        
        # Añadir al layout con animación
        self.steps_layout.insertWidget(0, step_widget)  # Nuevos arriba
        
        # Actualizar UI
        self.steps_counter.setText(f"Pasos: {self.current_step}")
        self.progress_bar.setValue(int((self.current_step % 10) * 10))
        
        # Emitir señal
        self.thinking_updated.emit(step_data)
        
        # Auto-scroll
        QTimer.singleShot(100, self.scroll_to_top)
    
    def finish_thinking(self, conclusion: str = ""):
        """Finalizar proceso de pensamiento."""
        self.is_thinking = False
        
        if conclusion:
            self.add_step({
                "type": "conclusion",
                "content": conclusion,
                "timestamp": datetime.now().strftime("%H:%M:%S")
            })
        
        self.progress_bar.setVisible(False)
        
        # Emitir señal
        self.thinking_finished.emit(self.thinking_steps)
    
    def add_reasoning(self, reasoning: str):
        """Añadir razonamiento."""
        self.add_step({
            "type": "reasoning",
            "content": reasoning,
            "timestamp": datetime.now().strftime("%H:%M:%S")
        })
    
    def add_calculation(self, calculation: str, result: Any = None):
        """Añadir cálculo."""
        metadata = {}
        if result is not None:
            metadata["result"] = str(result)
        
        self.add_step({
            "type": "calculation",
            "content": calculation,
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "metadata": metadata
        })
    
    def add_error(self, error: str, details: str = ""):
        """Añadir error."""
        metadata = {}
        if details:
            metadata["details"] = details
        
        self.add_step({
            "type": "error",
            "content": error,
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "metadata": metadata
        })
    
    def add_success(self, message: str):
        """Añadir éxito."""
        self.add_step({
            "type": "success",
            "content": message,
            "timestamp": datetime.now().strftime("%H:%M:%S")
        })
    
    def clear_thinking(self):
        """Limpiar todos los pasos."""
        # Eliminar widgets
        while self.steps_layout.count():
            item = self.steps_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # Limpiar datos
        self.thinking_steps.clear()
        self.current_step = 0
        self.steps_counter.setText("Pasos: 0")
        self.progress_bar.setVisible(False)
    
    def expand_all(self):
        """Expandir todos los pasos."""
        for i in range(self.steps_layout.count()):
            item = self.steps_layout.itemAt(i)
            if item and item.widget():
                # Implementar expansión si los pasos son colapsables
                pass
    
    def collapse_all(self):
        """Colapsar todos los pasos."""
        for i in range(self.steps_layout.count()):
            item = self.steps_layout.itemAt(i)
            if item and item.widget():
                # Implementar colapsado si los pasos son colapsables
                pass
    
    def export_thinking(self):
        """Exportar cadena de pensamiento."""
        from PySide6.QtWidgets import QFileDialog
        
        if not self.thinking_steps:
            return
        
        file_dialog = QFileDialog()
        file_path, _ = file_dialog.getSaveFileName(
            self, "Exportar Cadena de Pensamiento",
            f"thinking_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            "JSON (*.json);;Markdown (*.md);;Texto (*.txt)"
        )
        
        if file_path:
            try:
                if file_path.endswith('.json'):
                    with open(file_path, 'w', encoding='utf-8') as f:
                        json.dump({
                            "thinking_steps": self.thinking_steps,
                            "total_steps": self.current_step,
                            "exported_at": datetime.now().isoformat()
                        }, f, indent=2, ensure_ascii=False)
                
                elif file_path.endswith('.md'):
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(f"# Cadena de Pensamiento\n\n")
                        f.write(f"**Pasos totales:** {self.current_step}\n")
                        f.write(f"**Exportado:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                        
                        for i, step in enumerate(reversed(self.thinking_steps), 1):
                            f.write(f"## Paso {i}: {step.get('type', 'thinking').title()}\n\n")
                            f.write(f"**Hora:** {step.get('timestamp', 'N/A')}\n\n")
                            f.write(f"{step.get('content', '')}\n\n")
                            
                            if step.get('metadata'):
                                f.write("**Metadatos:**\n")
                                for key, value in step['metadata'].items():
                                    f.write(f"- {key}: {value}\n")
                                f.write("\n")
                            
                            f.write("---\n\n")
                
                elif file_path.endswith('.txt'):
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(f"Cadena de Pensamiento\n")
                        f.write(f"=====================\n\n")
                        f.write(f"Pasos totales: {self.current_step}\n")
                        f.write(f"Exportado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                        
                        for i, step in enumerate(reversed(self.thinking_steps), 1):
                            f.write(f"Paso {i}: {step.get('type', 'thinking').upper()}\n")
                            f.write(f"Hora: {step.get('timestamp', 'N/A')}\n")
                            f.write(f"{'='*40}\n")
                            f.write(f"{step.get('content', '')}\n\n")
                            
                            if step.get('metadata'):
                                f.write("Metadatos:\n")
                                for key, value in step['metadata'].items():
                                    f.write(f"  {key}: {value}\n")
                                f.write("\n")
                
                # Mostrar notificación
                self.show_notification("Cadena de pensamiento exportada", 3000)
                
            except Exception as e:
                self.show_error(f"Error exportando: {str(e)}")
    
    def scroll_to_top(self):
        """Hacer scroll al inicio."""
        scroll_area = self.findChild(QScrollArea)
        if scroll_area:
            scroll_area.verticalScrollBar().setValue(0)
    
    def show_notification(self, message: str, duration: int = 2000):
        """Mostrar notificación."""
        # Implementar notificación flotante
        pass
    
    def show_error(self, message: str):
        """Mostrar error."""
        # Implementar diálogo de error
        pass
    
    def get_thinking_summary(self) -> str:
        """Obtener resumen del pensamiento."""
        if not self.thinking_steps:
            return "No hay pensamientos registrados."
        
        summary_parts = []
        
        # Contar tipos de pasos
        type_counts = {}
        for step in self.thinking_steps:
            step_type = step.get("type", "thinking")
            type_counts[step_type] = type_counts.get(step_type, 0) + 1
        
        # Construir resumen
        summary_parts.append(f"**Resumen de Pensamiento**")
        summary_parts.append(f"Pasos totales: {self.current_step}")
        
        for step_type, count in type_counts.items():
            summary_parts.append(f"- {step_type.title()}: {count}")
        
        # Extraer conclusiones
        conclusions = [
            step["content"] for step in self.thinking_steps 
            if step.get("type") == "conclusion"
        ]
        
        if conclusions:
            summary_parts.append("\n**Conclusiones:**")
            for conclusion in conclusions[-3:]:  # Últimas 3 conclusiones
                summary_parts.append(f"- {conclusion[:100]}...")
        
        return "\n".join(summary_parts)

class CoTVisualizer(QWidget):
    """Visualizador avanzado de cadena de pensamiento."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
    
    def setup_ui(self):
        """Configurar interfaz."""
        layout = QVBoxLayout(self)
        
        # Pestañas para diferentes vistas
        self.tab_widget = QTabWidget()
        
        # Vista de árbol
        self.tree_view = QTreeWidget()
        self.tree_view.setHeaderLabels(["Paso", "Tipo", "Tiempo", "Contenido"])
        self.tree_view.setColumnWidth(0, 60)
        self.tree_view.setColumnWidth(1, 100)
        self.tree_view.setColumnWidth(2, 80)
        self.tab_widget.addTab(self.tree_view, "🌳 Vista Árbol")
        
        # Vista de línea de tiempo
        self.timeline_view = QWidget()
        self.setup_timeline_view()
        self.tab_widget.addTab(self.timeline_view, "⏱️ Línea de Tiempo")
        
        # Vista de grafo
        self.graph_view = QWidget()
        self.setup_graph_view()
        self.tab_widget.addTab(self.graph_view, "🕸️ Vista Grafo")
        
        # Vista estadísticas
        self.stats_view = QWidget()
        self.setup_stats_view()
        self.tab_widget.addTab(self.stats_view, "📊 Estadísticas")
        
        layout.addWidget(self.tab_widget)
    
    def setup_timeline_view(self):
        """Configurar vista de línea de tiempo."""
        layout = QVBoxLayout(self.timeline_view)
        
        # Implementar línea de tiempo visual
        timeline_label = QLabel("Línea de tiempo de pensamiento")
        timeline_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(timeline_label)
        
        # Aquí iría un widget personalizado para mostrar la línea de tiempo
        # con puntos para cada paso y conexiones entre ellos
    
    def setup_graph_view(self):
        """Configurar vista de grafo."""
        layout = QVBoxLayout(self.graph_view)
        
        graph_label = QLabel("Grafo de relaciones entre pasos")
        graph_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(graph_label)
        
        # Aquí iría un widget para mostrar un grafo de los pasos
        # y sus relaciones (usando networkx + matplotlib o similar)
    
    def setup_stats_view(self):
        """Configurar vista de estadísticas."""
        layout = QVBoxLayout(self.stats_view)
        
        stats_label = QLabel("Estadísticas del pensamiento")
        stats_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(stats_label)
        
        # Widgets para estadísticas
        # Tiempo promedio por paso, distribución de tipos, etc.
    
    def update_with_steps(self, steps: List[Dict[str, Any]]):
        """Actualizar visualizador con pasos."""
        # Limpiar vista de árbol
        self.tree_view.clear()
        
        # Añadir pasos al árbol
        for i, step in enumerate(steps, 1):
            item = QTreeWidgetItem()
            item.setText(0, str(i))
            item.setText(1, step.get("type", "thinking").title())
            item.setText(2, step.get("timestamp", ""))
            
            # Contenido truncado
            content = step.get("content", "")
            if len(content) > 100:
                content = content[:97] + "..."
            item.setText(3, content)
            
            # Color según tipo
            self.colorize_item(item, step.get("type"))
            
            self.tree_view.addTopLevelItem(item)
        
        # Expandir todos los items
        self.tree_view.expandAll()
    
    def colorize_item(self, item: QTreeWidgetItem, step_type: str):
        """Colorear item según tipo de paso."""
        colors = {
            "thinking": QColor(96, 165, 250),    # Azul
            "reasoning": QColor(52, 211, 153),   # Verde
            "calculation": QColor(251, 191, 36), # Amarillo
            "conclusion": QColor(248, 113, 113), # Rojo
            "error": QColor(239, 68, 68),        # Rojo oscuro
            "success": QColor(16, 185, 129)      # Verde oscuro
        }
        
        color = colors.get(step_type, QColor(107, 114, 128))  # Gris por defecto
        
        # Aplicar color al texto del tipo
        item.setForeground(1, QBrush(color))