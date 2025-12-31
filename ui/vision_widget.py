#!/usr/bin/env python3
"""
Drago-Hub - Widget de Visión por Computadora
"""

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QSlider, QComboBox, QCheckBox,
    QGroupBox, QFormLayout, QTextEdit, QFrame,
    QScrollArea, QFileDialog, QMessageBox,
    QSplitter, QSizePolicy, QProgressBar,
    QListWidget, QListWidgetItem, QTabWidget,
    QToolButton, QMenu, QInputDialog
)
from PySide6.QtCore import (
    Qt, Signal, Slot, QTimer, QThread, pyqtSignal,
    QSize, QPoint, QRect, QUrl, QMimeData,
    QPropertyAnimation, QEasingCurve
)
from PySide6.QtGui import (
    QImage, QPixmap, QPainter, QPen, QBrush,
    QColor, QFont, QIcon, QDesktopServices,
    QTextCursor, QDragEnterEvent, QDropEvent,
    QAction, QShortcut, QLinearGradient, QKeySequence
)

from core.vision_processor import VisionProcessor, DetectionResult

from config import ConfigManager
from core.ollama_client import OllamaClient

class ImageCanvas(QFrame):
    """Canvas para mostrar y manipular imágenes"""
    
    image_loaded = Signal(str)
    selection_changed = Signal(QRect)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setMinimumSize(400, 300)
        
        self.original_image = None
        self.display_image = None
        self.scale_factor = 1.0
        self.selection_rect = None
        self.is_selecting = False
        self.selection_start = QPoint()
        
        self.setStyleSheet("""
            QFrame {
                background: #1e1e1e;
                border: 2px dashed #444;
                border-radius: 5px;
            }
        """)
        
        # Atajos
        QShortcut(QKeySequence("Ctrl++"), self, self.zoom_in)
        QShortcut(QKeySequence("Ctrl+-"), self, self.zoom_out)
        QShortcut(QKeySequence("Ctrl+0"), self, self.reset_zoom)
    
    def load_image(self, image_path: str):
        """Cargar imagen desde archivo"""
        try:
            # Cargar con OpenCV para compatibilidad
            cv_image = cv2.imread(image_path)
            if cv_image is None:
                raise ValueError("No se pudo cargar la imagen")
            
            # Convertir de BGR a RGB
            cv_image = cv2.cvtColor(cv_image, cv2.COLOR_BGR2RGB)
            
            # Convertir a QImage
            height, width, channels = cv_image.shape
            bytes_per_line = channels * width
            
            self.original_image = QImage(
                cv_image.data,
                width,
                height,
                bytes_per_line,
                QImage.Format_RGB888
            ).copy()
            
            self.display_image = self.original_image.copy()
            self.scale_factor = 1.0
            self.selection_rect = None
            
            self.image_loaded.emit(image_path)
            self.update()
            
            return True
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo cargar la imagen: {e}")
            return False
    
    def set_image(self, qimage: QImage):
        """Establecer imagen desde QImage"""
        self.original_image = qimage.copy()
        self.display_image = self.original_image.copy()
        self.scale_factor = 1.0
        self.selection_rect = None
        self.update()
    
    def get_image(self) -> Optional[QImage]:
        """Obtener imagen actual"""
        return self.display_image
    
    def get_selected_region(self) -> Optional[QImage]:
        """Obtener región seleccionada"""
        if not self.original_image or not self.selection_rect:
            return None
        
        # Ajustar selección al factor de escala
        scaled_rect = QRect(
            int(self.selection_rect.x() / self.scale_factor),
            int(self.selection_rect.y() / self.scale_factor),
            int(self.selection_rect.width() / self.scale_factor),
            int(self.selection_rect.height() / self.scale_factor)
        )
        
        # Asegurar que esté dentro de la imagen
        image_rect = QRect(0, 0, self.original_image.width(), self.original_image.height())
        scaled_rect = scaled_rect.intersected(image_rect)
        
        if scaled_rect.isEmpty():
            return None
        
        return self.original_image.copy(scaled_rect)
    
    def zoom_in(self):
        """Acercar"""
        self.scale_factor *= 1.2
        self.update_display_image()
    
    def zoom_out(self):
        """Alejar"""
        self.scale_factor /= 1.2
        if self.scale_factor < 0.1:
            self.scale_factor = 0.1
        self.update_display_image()
    
    def reset_zoom(self):
        """Restablecer zoom"""
        self.scale_factor = 1.0
        self.update_display_image()
    
    def fit_to_window(self, size: QSize):
        """Ajustar al tamaño de ventana"""
        if not self.original_image:
            return
        
        width_ratio = size.width() / self.original_image.width()
        height_ratio = size.height() / self.original_image.height()
        self.scale_factor = min(width_ratio, height_ratio) * 0.9  # 10% de margen
        
        self.update_display_image()
    
    def update_display_image(self):
        """Actualizar imagen de visualización"""
        if self.original_image:
            scaled_size = self.original_image.size() * self.scale_factor
            self.display_image = self.original_image.scaled(
                scaled_size,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            self.update()
    
    def clear(self):
        """Limpiar canvas"""
        self.original_image = None
        self.display_image = None
        self.scale_factor = 1.0
        self.selection_rect = None
        self.update()
    
    def draw_detections(self, detections: List[DetectionResult]):
        """Dibujar detecciones en la imagen"""
        if not self.original_image or not detections:
            return
        
        # Crear imagen para dibujar
        image = Image.fromqimage(self.original_image)
        draw = ImageDraw.Draw(image)
        
        # Intentar cargar fuente
        try:
            font = ImageFont.truetype("arial.ttf", 14)
        except:
            font = ImageFont.load_default()
        
        # Colores para diferentes clases
        colors = {
            'person': (255, 0, 0),
            'car': (0, 255, 0),
            'dog': (0, 0, 255),
            'cat': (255, 255, 0),
            'default': (255, 165, 0)
        }
        
        for detection in detections:
            # Obtener color
            color = colors.get(detection.label.lower(), colors['default'])
            
            # Dibujar rectángulo
            rect = detection.bbox
            draw.rectangle(
                [(rect.x(), rect.y()), (rect.x() + rect.width(), rect.y() + rect.height())],
                outline=color,
                width=3
            )
            
            # Dibujar etiqueta
            label = f"{detection.label}: {detection.confidence:.2f}"
            text_bbox = draw.textbbox((0, 0), label, font=font)
            text_width = text_bbox[2] - text_bbox[0]
            text_height = text_bbox[3] - text_bbox[1]
            
            # Fondo para el texto
            draw.rectangle(
                [(rect.x(), rect.y() - text_height - 4),
                 (rect.x() + text_width + 8, rect.y())],
                fill=color
            )
            
            # Texto
            draw.text(
                (rect.x() + 4, rect.y() - text_height - 2),
                label,
                fill=(255, 255, 255),
                font=font
            )
        
        # Convertir de vuelta a QImage
        self.display_image = QImage(image)
        self.update()
    
    # ====================
    # EVENTOS
    # ====================
    
    def paintEvent(self, event):
        """Dibujar el canvas"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Fondo
        painter.fillRect(self.rect(), QColor("#1e1e1e"))
        
        if self.display_image:
            # Centrar imagen
            x = (self.width() - self.display_image.width()) // 2
            y = (self.height() - self.display_image.height()) // 2
            
            painter.drawImage(QPoint(x, y), self.display_image)
            
            # Dibujar selección
            if self.selection_rect:
                painter.setPen(QPen(QColor("#007acc"), 2))
                painter.setBrush(QBrush(QColor(0, 122, 204, 30)))
                painter.drawRect(self.selection_rect)
        else:
            # Mostrar instrucciones
            painter.setPen(QColor("#888"))
            painter.drawText(
                self.rect(),
                Qt.AlignCenter,
                "Arrastra y suelta una imagen aquí\n"
                "o haz clic para seleccionar"
            )
    
    def mousePressEvent(self, event):
        """Manejar presión del mouse"""
        if event.button() == Qt.LeftButton and self.display_image:
            self.is_selecting = True
            self.selection_start = event.pos()
            self.selection_rect = QRect(self.selection_start, QSize())
            self.update()
    
    def mouseMoveEvent(self, event):
        """Manejar movimiento del mouse"""
        if self.is_selecting and self.display_image:
            # Calcular posición de la imagen
            image_x = (self.width() - self.display_image.width()) // 2
            image_y = (self.height() - self.display_image.height()) // 2
            
            # Limitar a los bordes de la imagen
            x = max(image_x, min(event.x(), image_x + self.display_image.width()))
            y = max(image_y, min(event.y(), image_y + self.display_image.height()))
            
            self.selection_rect = QRect(
                self.selection_start,
                QPoint(x, y)
            ).normalized()
            
            self.update()
    
    def mouseReleaseEvent(self, event):
        """Manejar liberación del mouse"""
        if event.button() == Qt.LeftButton and self.is_selecting:
            self.is_selecting = False
            
            if self.selection_rect and self.selection_rect.width() > 10 and self.selection_rect.height() > 10:
                self.selection_changed.emit(self.selection_rect)
            else:
                self.selection_rect = None
                self.update()
    
    def wheelEvent(self, event):
        """Manejar rueda del mouse para zoom"""
        if event.angleDelta().y() > 0:
            self.zoom_in()
        else:
            self.zoom_out()
    
    def dragEnterEvent(self, event):
        """Manejar arrastre de archivos"""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.setStyleSheet("""
                QFrame {
                    background: #1e1e1e;
                    border: 2px dashed #007acc;
                    border-radius: 5px;
                }
            """)
    
    def dragLeaveEvent(self, event):
        """Manejar fin de arrastre"""
        self.setStyleSheet("""
            QFrame {
                background: #1e1e1e;
                border: 2px dashed #444;
                border-radius: 5px;
            }
        """)
    
    def dropEvent(self, event):
        """Manejar soltado de archivos"""
        self.setStyleSheet("""
            QFrame {
                background: #1e1e1e;
                border: 2px dashed #444;
                border-radius: 5px;
            }
        """)
        
        for url in event.mimeData().urls():
            file_path = url.toLocalFile()
            if self.load_image(file_path):
                break
        
        event.acceptProposedAction()

class VisionControlPanel(QWidget):
    """Panel de control de visión"""
    
    analyze_requested = Signal()
    describe_requested = Signal()
    ocr_requested = Signal()
    detect_requested = Signal()
    
    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config
        
        self.init_ui()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        
        # Grupo de modelos
        model_group = QGroupBox("Modelos")
        model_layout = QFormLayout()
        
        self.vision_model = QComboBox()
        self.vision_model.addItems(["llava:7b", "bakllava:1", "moondream:1.8b", "custom"])
        model_layout.addRow("Modelo de visión:", self.vision_model)
        
        self.detection_model = QComboBox()
        self.detection_model.addItems(["yolov8n", "yolov5s", "custom"])
        model_layout.addRow("Modelo de detección:", self.detection_model)
        
        model_group.setLayout(model_layout)
        layout.addWidget(model_group)
        
        # Grupo de análisis
        analysis_group = QGroupBox("Análisis")
        analysis_layout = QVBoxLayout()
        
        # Botón analizar
        analyze_btn = QPushButton("🔍 Analizar Imagen")
        analyze_btn.setStyleSheet("""
            QPushButton {
                background: #007acc;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 10px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #005a9e;
            }
        """)
        analyze_btn.clicked.connect(self.analyze_requested.emit)
        analysis_layout.addWidget(analyze_btn)
        
        # Botón describir
        describe_btn = QPushButton("📝 Describir Imagen")
        describe_btn.setStyleSheet("""
            QPushButton {
                background: #4CAF50;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 10px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #388E3C;
            }
        """)
        describe_btn.clicked.connect(self.describe_requested.emit)
        analysis_layout.addWidget(describe_btn)
        
        # Botón OCR
        ocr_btn = QPushButton("🔤 Extraer Texto (OCR)")
        ocr_btn.setStyleSheet("""
            QPushButton {
                background: #FF9800;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 10px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #F57C00;
            }
        """)
        ocr_btn.clicked.connect(self.ocr_requested.emit)
        analysis_layout.addWidget(ocr_btn)
        
        # Botón detectar objetos
        detect_btn = QPushButton("🎯 Detectar Objetos")
        detect_btn.setStyleSheet("""
            QPushButton {
                background: #9C27B0;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 10px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: #7B1FA2;
            }
        """)
        detect_btn.clicked.connect(self.detect_requested.emit)
        analysis_layout.addWidget(detect_btn)
        
        analysis_group.setLayout(analysis_layout)
        layout.addWidget(analysis_group)
        
        # Grupo de ajustes
        settings_group = QGroupBox("Ajustes")
        settings_layout = QFormLayout()
        
        self.detail_level = QComboBox()
        self.detail_level.addItems(["Bajo", "Medio", "Alto", "Muy alto"])
        settings_layout.addRow("Nivel de detalle:", self.detail_level)
        
        self.include_text = QCheckBox("Incluir texto en análisis")
        settings_layout.addRow(self.include_text)
        
        self.detect_faces = QCheckBox("Detectar rostros")
        settings_layout.addRow(self.detect_faces)
        
        self.show_confidence = QCheckBox("Mostrar confianza")
        settings_layout.addRow(self.show_confidence)
        
        settings_group.setLayout(settings_layout)
        layout.addWidget(settings_group)
        
        layout.addStretch()

class VisionResultsPanel(QWidget):
    """Panel de resultados de visión"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.init_ui()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        
        # Pestañas de resultados
        self.results_tabs = QTabWidget()
        
        # Pestaña de descripción
        self.description_tab = QTextEdit()
        self.description_tab.setReadOnly(True)
        self.description_tab.setPlaceholderText("La descripción de la imagen aparecerá aquí...")
        self.results_tabs.addTab(self.description_tab, "Descripción")
        
        # Pestaña de texto extraído
        self.text_tab = QTextEdit()
        self.text_tab.setReadOnly(True)
        self.text_tab.setPlaceholderText("El texto extraído aparecerá aquí...")
        self.results_tabs.addTab(self.text_tab, "Texto")
        
        # Pestaña de objetos detectados
        self.objects_tab = QListWidget()
        self.objects_tab.setStyleSheet("""
            QListWidget {
                background: #2d2d30;
                border: none;
            }
        """)
        self.results_tabs.addTab(self.objects_tab, "Objetos")
        
        # Pestaña de metadatos
        self.metadata_tab = QTextEdit()
        self.metadata_tab.setReadOnly(True)
        self.metadata_tab.setPlaceholderText("Los metadatos de la imagen aparecerán aquí...")
        self.results_tabs.addTab(self.metadata_tab, "Metadatos")
        
        layout.addWidget(self.results_tabs)
        
        # Botones de acción
        action_layout = QHBoxLayout()
        
        copy_btn = QPushButton("Copiar resultado")
        copy_btn.clicked.connect(self.copy_result)
        action_layout.addWidget(copy_btn)
        
        save_btn = QPushButton("Guardar análisis")
        save_btn.clicked.connect(self.save_analysis)
        action_layout.addWidget(save_btn)
        
        clear_btn = QPushButton("Limpiar")
        clear_btn.clicked.connect(self.clear_results)
        action_layout.addWidget(clear_btn)
        
        layout.addLayout(action_layout)
    
    def set_description(self, description: str):
        """Establecer descripción"""
        self.description_tab.setHtml(f"""
        <div style="color: #d4d4d4; font-family: Segoe UI; font-size: 14px;">
            {description.replace('\n', '<br>')}
        </div>
        """)
        self.results_tabs.setCurrentIndex(0)
    
    def set_extracted_text(self, text: str):
        """Establecer texto extraído"""
        self.text_tab.setPlainText(text)
        self.results_tabs.setCurrentIndex(1)
    
    def set_detected_objects(self, objects: List[Dict]):
        """Establecer objetos detectados"""
        self.objects_tab.clear()
        
        for obj in objects:
            item = QListWidgetItem(
                f"{obj.get('label', 'Desconocido')}: {obj.get('confidence', 0):.2f}"
            )
            
            # Color según confianza
            confidence = obj.get('confidence', 0)
            if confidence > 0.8:
                item.setForeground(QColor("#4CAF50"))
            elif confidence > 0.5:
                item.setForeground(QColor("#FF9800"))
            else:
                item.setForeground(QColor("#F44336"))
            
            # Tooltip con detalles
            tooltip = f"""
            Clase: {obj.get('label', 'Desconocido')}
            Confianza: {confidence:.2%}
            Posición: ({obj.get('x', 0)}, {obj.get('y', 0)})
            Tamaño: {obj.get('width', 0)}x{obj.get('height', 0)}
            """
            item.setToolTip(tooltip)
            
            self.objects_tab.addItem(item)
        
        self.results_tabs.setCurrentIndex(2)
    
    def set_metadata(self, metadata: Dict):
        """Establecer metadatos"""
        html = """
        <div style="color: #d4d4d4; font-family: Consolas; font-size: 13px;">
        <table style="border-collapse: collapse; width: 100%;">
        """
        
        for key, value in metadata.items():
            html += f"""
            <tr>
                <td style="padding: 5px; border-bottom: 1px solid #444; color: #888; width: 40%;">{key}</td>
                <td style="padding: 5px; border-bottom: 1px solid #444;">{value}</td>
            </tr>
            """
        
        html += "</table></div>"
        
        self.metadata_tab.setHtml(html)
        self.results_tabs.setCurrentIndex(3)
    
    def clear_results(self):
        """Limpiar resultados"""
        self.description_tab.clear()
        self.text_tab.clear()
        self.objects_tab.clear()
        self.metadata_tab.clear()
    
    def copy_result(self):
        """Copiar resultado actual"""
        current_tab = self.results_tabs.currentIndex()
        
        if current_tab == 0:
            text = self.description_tab.toPlainText()
        elif current_tab == 1:
            text = self.text_tab.toPlainText()
        elif current_tab == 2:
            text = "\n".join(
                self.objects_tab.item(i).text()
                for i in range(self.objects_tab.count())
            )
        elif current_tab == 3:
            text = self.metadata_tab.toPlainText()
        else:
            text = ""
        
        if text:
            from PySide6.QtGui import QClipboard
            clipboard = QClipboard()
            clipboard.setText(text)
    
    def save_analysis(self):
        """Guardar análisis completo"""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar análisis",
            f"analisis_vision_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
            "Archivos de texto (*.txt);;Archivos JSON (*.json)"
        )
        
        if file_path:
            try:
                analysis = {
                    "timestamp": datetime.now().isoformat(),
                    "description": self.description_tab.toPlainText(),
                    "extracted_text": self.text_tab.toPlainText(),
                    "objects": [
                        {
                            "label": self.objects_tab.item(i).text().split(":")[0],
                            "confidence": float(self.objects_tab.item(i).text().split(":")[1])
                        }
                        for i in range(self.objects_tab.count())
                    ]
                }
                
                if file_path.endswith('.json'):
                    import json
                    with open(file_path, 'w', encoding='utf-8') as f:
                        json.dump(analysis, f, indent=2, ensure_ascii=False)
                else:
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(f"Análisis de Visión - DragoHub\n")
                        f.write("=" * 50 + "\n\n")
                        f.write(f"Fecha: {analysis['timestamp']}\n\n")
                        f.write("DESCRIPCIÓN:\n")
                        f.write(analysis['description'] + "\n\n")
                        f.write("TEXTO EXTRAÍDO:\n")
                        f.write(analysis['extracted_text'] + "\n\n")
                        f.write("OBJETOS DETECTADOS:\n")
                        for obj in analysis['objects']:
                            f.write(f"- {obj['label']}: {obj['confidence']:.2%}\n")
                
                QMessageBox.information(
                    self,
                    "Análisis guardado",
                    f"Análisis guardado en {file_path}"
                )
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo guardar: {e}")

class VisionWidget(QWidget):
    """Widget principal de visión por computadora"""
    
    image_analyzed = Signal(str, str)  # image_path, description
    text_extracted = Signal(str, str)  # image_path, text
    objects_detected = Signal(str, list)  # image_path, objects
    
    def __init__(self, config: ConfigManager, vision_processor: VisionProcessor, parent=None):
        super().__init__(parent)
        
        self.config = config
        self.vision_processor = vision_processor
        self.current_image_path = None
        self.current_image = None
        
        self.init_ui()
        self.init_shortcuts()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Barra de herramientas
        self.create_toolbar(layout)
        
        # Área principal dividida
        splitter = QSplitter(Qt.Horizontal)
        
        # Panel izquierdo: Canvas y controles
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        
        # Canvas de imagen
        self.canvas = ImageCanvas()
        self.canvas.image_loaded.connect(self.on_image_loaded)
        self.canvas.selection_changed.connect(self.on_selection_changed)
        left_layout.addWidget(self.canvas, 1)
        
        # Panel de control
        self.control_panel = VisionControlPanel(self.config)
        self.control_panel.analyze_requested.connect(self.analyze_image)
        self.control_panel.describe_requested.connect(self.describe_image)
        self.control_panel.ocr_requested.connect(self.extract_text)
        self.control_panel.detect_requested.connect(self.detect_objects)
        left_layout.addWidget(self.control_panel)
        
        splitter.addWidget(left_widget)
        
        # Panel derecho: Resultados
        self.results_panel = VisionResultsPanel()
        splitter.addWidget(self.results_panel)
        
        splitter.setSizes([500, 300])
        layout.addWidget(splitter, 1)
        
        # Barra de estado
        self.status_bar = QHBoxLayout()
        
        self.status_label = QLabel("Listo")
        self.status_label.setStyleSheet("color: #888; font-size: 12px;")
        self.status_bar.addWidget(self.status_label)
        
        self.status_bar.addStretch()
        
        self.image_info = QLabel("Sin imagen")
        self.image_info.setStyleSheet("color: #888; font-size: 12px;")
        self.status_bar.addWidget(self.image_info)
        
        layout.addLayout(self.status_bar)
    
    def create_toolbar(self, layout: QVBoxLayout):
        """Crear barra de herramientas"""
        toolbar = QHBoxLayout()
        
        # Botón cargar imagen
        load_btn = QPushButton("Cargar Imagen")
        load_btn.setIcon(QIcon("assets/icons/upload.png"))
        load_btn.clicked.connect(self.load_image)
        toolbar.addWidget(load_btn)
        
        # Botón capturar cámara
        camera_btn = QPushButton("Capturar Cámara")
        camera_btn.setIcon(QIcon("assets/icons/camera.png"))
        camera_btn.clicked.connect(self.capture_camera)
        toolbar.addWidget(camera_btn)
        
        # Botón capturar pantalla
        screenshot_btn = QPushButton("Capturar Pantalla")
        screenshot_btn.setIcon(QIcon("assets/icons/screenshot.png"))
        screenshot_btn.clicked.connect(self.capture_screenshot)
        toolbar.addWidget(screenshot_btn)
        
        toolbar.addSeparator()
        
        # Botón ajustar
        fit_btn = QPushButton("Ajustar a Ventana")
        fit_btn.setIcon(QIcon("assets/icons/fit.png"))
        fit_btn.clicked.connect(self.fit_to_window)
        toolbar.addWidget(fit_btn)
        
        # Botón zoom
        zoom_layout = QHBoxLayout()
        zoom_out_btn = QPushButton("-")
        zoom_out_btn.clicked.connect(self.canvas.zoom_out)
        zoom_layout.addWidget(zoom_out_btn)
        
        zoom_reset_btn = QPushButton("100%")
        zoom_reset_btn.clicked.connect(self.canvas.reset_zoom)
        zoom_layout.addWidget(zoom_reset_btn)
        
        zoom_in_btn = QPushButton("+")
        zoom_in_btn.clicked.connect(self.canvas.zoom_in)
        zoom_layout.addWidget(zoom_in_btn)
        
        toolbar.addLayout(zoom_layout)
        
        toolbar.addSeparator()
        
        # Botón limpiar
        clear_btn = QPushButton("Limpiar")
        clear_btn.setIcon(QIcon("assets/icons/clear.png"))
        clear_btn.clicked.connect(self.clear_all)
        toolbar.addWidget(clear_btn)
        
        toolbar.addStretch()
        
        layout.addLayout(toolbar)
    
    def init_shortcuts(self):
        """Inicializar atajos de teclado"""
        shortcuts = {
            "Ctrl+O": self.load_image,
            "Ctrl+C": self.capture_camera,
            "Ctrl+Shift+S": self.capture_screenshot,
            "Ctrl+F": self.fit_to_window,
            "Ctrl+L": self.clear_all,
            "Ctrl+A": self.analyze_image,
            "Ctrl+D": self.describe_image,
            "Ctrl+T": self.extract_text,
            "Ctrl+O": self.detect_objects,
            "Esc": self.clear_selection
        }
        
        for shortcut, slot in shortcuts.items():
            QShortcut(QKeySequence(shortcut), self, slot)
    
    # ====================
    # MÉTODOS DE IMAGEN
    # ====================
    
    def load_image(self):
        """Cargar imagen desde archivo"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar imagen",
            "",
            "Imágenes (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;Todos los archivos (*)"
        )
        
        if file_path:
            self.load_image_file(file_path)
    
    def load_image_file(self, file_path: str):
        """Cargar archivo de imagen"""
        if self.canvas.load_image(file_path):
            self.current_image_path = file_path
            
            # Actualizar información
            image = self.canvas.get_image()
            if image:
                self.image_info.setText(
                    f"{Path(file_path).name} - "
                    f"{image.width()}x{image.height()} - "
                    f"{Path(file_path).stat().st_size / 1024:.1f} KB"
                )
                self.status_label.setText("Imagen cargada")
    
    def capture_camera(self):
        """Capturar desde cámara"""
        # TODO: Implementar captura de cámara
        QMessageBox.information(
            self,
            "Cámara",
            "Función de cámara no implementada aún"
        )
    
    def capture_screenshot(self):
        """Capturar pantalla"""
        # TODO: Implementar captura de pantalla
        QMessageBox.information(
            self,
            "Captura de pantalla",
            "Función de captura de pantalla no implementada aún"
        )
    
    def fit_to_window(self):
        """Ajustar imagen a ventana"""
        if self.canvas.get_image():
            self.canvas.fit_to_window(self.canvas.size())
            self.status_label.setText("Imagen ajustada a ventana")
    
    def clear_all(self):
        """Limpiar todo"""
        self.canvas.clear()
        self.results_panel.clear_results()
        self.current_image_path = None
        self.current_image = None
        self.image_info.setText("Sin imagen")
        self.status_label.setText("Listo")
    
    def clear_selection(self):
        """Limpiar selección"""
        self.canvas.selection_rect = None
        self.canvas.update()
    
    # ====================
    # MÉTODOS DE ANÁLISIS
    # ====================
    
    def analyze_image(self):
        """Analizar imagen completa"""
        if not self.current_image_path:
            QMessageBox.warning(self, "Advertencia", "Primero carga una imagen")
            return
        
        self.status_label.setText("Analizando imagen...")
        
        # Obtener región seleccionada si hay
        region = self.canvas.get_selected_region()
        
        try:
            if region:
                # Analizar región seleccionada
                result = self.vision_processor.analyze_region(region)
            else:
                # Analizar imagen completa
                result = self.vision_processor.analyze_image(self.current_image_path)
            
            # Mostrar resultados
            self.results_panel.set_description(result.get("description", ""))
            self.results_panel.set_metadata(result.get("metadata", {}))
            
            self.status_label.setText("Análisis completado")
            self.image_analyzed.emit(self.current_image_path, result.get("description", ""))
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo analizar la imagen: {e}")
            self.status_label.setText("Error en análisis")
    
    def describe_image(self):
        """Describir imagen"""
        if not self.current_image_path:
            QMessageBox.warning(self, "Advertencia", "Primero carga una imagen")
            return
        
        self.status_label.setText("Generando descripción...")
        
        try:
            description = self.vision_processor.describe_image(self.current_image_path)
            self.results_panel.set_description(description)
            self.status_label.setText("Descripción generada")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo describir la imagen: {e}")
            self.status_label.setText("Error en descripción")
    
    def extract_text(self):
        """Extraer texto de imagen (OCR)"""
        if not self.current_image_path:
            QMessageBox.warning(self, "Advertencia", "Primero carga una imagen")
            return
        
        self.status_label.setText("Extrayendo texto...")
        
        # Obtener región seleccionada si hay
        region = self.canvas.get_selected_region()
        
        try:
            if region:
                # Extraer texto de región
                text = self.vision_processor.extract_text_from_region(region)
            else:
                # Extraer texto de imagen completa
                text = self.vision_processor.extract_text(self.current_image_path)
            
            self.results_panel.set_extracted_text(text)
            self.status_label.setText("Texto extraído")
            self.text_extracted.emit(self.current_image_path, text)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo extraer texto: {e}")
            self.status_label.setText("Error en OCR")
    
    def detect_objects(self):
        """Detectar objetos en imagen"""
        if not self.current_image_path:
            QMessageBox.warning(self, "Advertencia", "Primero carga una imagen")
            return
        
        self.status_label.setText("Detectando objetos...")
        
        try:
            objects = self.vision_processor.detect_objects(self.current_image_path)
            self.results_panel.set_detected_objects(objects)
            
            # Dibujar detecciones en canvas
            detections = [
                DetectionResult(
                    label=obj.get("label", ""),
                    confidence=obj.get("confidence", 0),
                    bbox=QRect(
                        obj.get("x", 0),
                        obj.get("y", 0),
                        obj.get("width", 0),
                        obj.get("height", 0)
                    )
                )
                for obj in objects
            ]
            
            self.canvas.draw_detections(detections)
            self.status_label.setText(f"Objetos detectados: {len(objects)}")
            self.objects_detected.emit(self.current_image_path, objects)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo detectar objetos: {e}")
            self.status_label.setText("Error en detección")
    
    # ====================
    # SLOTS
    # ====================
    
    @Slot(str)
    def on_image_loaded(self, image_path: str):
        """Manejar carga de imagen"""
        self.current_image_path = image_path
        image = self.canvas.get_image()
        
        if image:
            self.image_info.setText(
                f"{Path(image_path).name} - "
                f"{image.width()}x{image.height()}"
            )
            self.status_label.setText("Imagen cargada")
    
    @Slot(QRect)
    def on_selection_changed(self, rect: QRect):
        """Manejar cambio de selección"""
        self.status_label.setText(
            f"Selección: {rect.width()}x{rect.height()} "
            f"({rect.x()}, {rect.y()})"
        )