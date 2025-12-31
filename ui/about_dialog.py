#!/usr/bin/env python3
"""
AboutDialog - Diálogo "Acerca de" para Drago-Hub
"""

import sys
import platform
from typing import Dict
import webbrowser
from pathlib import Path
from datetime import datetime

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit,
    QPushButton, QTabWidget, QWidget, QScrollArea, QFrame,
    QGroupBox, QGridLayout, QApplication, QListWidget, QListWidgetItem,
    QTreeWidget, QTreeWidgetItem, QProgressBar, QSplitter,
    QStyledItemDelegate, QStyleOptionViewItem, QStyle
)
from PySide6.QtCore import (
    Qt, QUrl, QTimer, QSize, QRect, QPropertyAnimation,
    QEasingCurve, QParallelAnimationGroup, QSequentialAnimationGroup
)
from PySide6.QtGui import (
    QPixmap, QIcon, QFont, QColor, QPalette, QLinearGradient,
    QPainter, QBrush, QPen, QDesktopServices, QAction
)

class AboutDialog(QDialog):
    """Diálogo 'Acerca de' que muestra información detallada del programa"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.setWindowTitle("🐉 Acerca de Drago-Hub")
        self.setMinimumSize(900, 700)
        self.setMaximumSize(1200, 900)
        
        # Aplicar estilo
        self.setStyleSheet("""
            QDialog {
                background-color: #1a1a2e;
            }
            QTabWidget::pane {
                border: 1px solid #2d3748;
                background-color: #2d3748;
                border-radius: 8px;
            }
            QTabBar::tab {
                background-color: #4a5568;
                color: #e2e8f0;
                padding: 8px 16px;
                margin-right: 2px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QTabBar::tab:selected {
                background-color: #4299e1;
                color: white;
            }
            QTabBar::tab:hover {
                background-color: #5a6578;
            }
            QGroupBox {
                border: 2px solid #4a5568;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                color: #e2e8f0;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            QLabel {
                color: #e2e8f0;
            }
            QTextEdit {
                background-color: #2d3748;
                color: #e2e8f0;
                border: 1px solid #4a5568;
                border-radius: 4px;
                padding: 8px;
            }
            QPushButton {
                background-color: #4299e1;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3182ce;
            }
            QPushButton:pressed {
                background-color: #2c5282;
            }
            QListWidget {
                background-color: #2d3748;
                color: #e2e8f0;
                border: 1px solid #4a5568;
                border-radius: 4px;
                padding: 4px;
            }
            QTreeWidget {
                background-color: #2d3748;
                color: #e2e8f0;
                border: 1px solid #4a5568;
                border-radius: 4px;
                padding: 4px;
            }
            QProgressBar {
                border: 1px solid #4a5568;
                border-radius: 4px;
                text-align: center;
                color: white;
            }
            QProgressBar::chunk {
                background-color: #4299e1;
                border-radius: 3px;
            }
        """)
        
        # Inicializar UI
        self.init_ui()
        
        # Cargar datos
        self.load_data()
        
        # Animación de entrada
        self.animate_entrance()
        
    def init_ui(self):
        """Inicializar interfaz de usuario"""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)
        
        # Cabecera con logo y título
        header = self.create_header()
        main_layout.addWidget(header)
        
        # Línea separadora
        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setFrameShadow(QFrame.Sunken)
        separator.setStyleSheet("color: #4a5568;")
        main_layout.addWidget(separator)
        
        # Widget de pestañas
        self.tab_widget = QTabWidget()
        
        # Crear pestañas
        self.info_tab = self.create_info_tab()
        self.tech_tab = self.create_tech_tab()
        self.features_tab = self.create_features_tab()
        self.license_tab = self.create_license_tab()
        self.contributors_tab = self.create_contributors_tab()
        self.system_tab = self.create_system_tab()
        
        # Añadir pestañas
        self.tab_widget.addTab(self.info_tab, "📋 Información")
        self.tab_widget.addTab(self.features_tab, "✨ Características")
        self.tab_widget.addTab(self.tech_tab, "🔧 Tecnologías")
        self.tab_widget.addTab(self.license_tab, "📜 Licencia")
        self.tab_widget.addTab(self.contributors_tab, "👥 Colaboradores")
        self.tab_widget.addTab(self.system_tab, "💻 Sistema")
        
        main_layout.addWidget(self.tab_widget, 1)
        
        # Barra de botones
        buttons = self.create_button_bar()
        main_layout.addWidget(buttons)
        
    def create_header(self) -> QWidget:
        """Crear cabecera con logo animado y título"""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Logo animado
        self.logo_label = QLabel()
        self.logo_label.setFixedSize(100, 100)
        
        # Intentar cargar logo
        logo_paths = [
            "assets/icons/logo.png",
            "assets/icons/dragon.png",
            ":/icons/logo.png"
        ]
        
        logo_loaded = False
        for path in logo_paths:
            if Path(path).exists():
                pixmap = QPixmap(path)
                if not pixmap.isNull():
                    self.logo_label.setPixmap(
                        pixmap.scaled(100, 100, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                    )
                    logo_loaded = True
                    break
        
        if not logo_loaded:
            # Crear logo SVG programático
            self.logo_label.setText("🐉")
            self.logo_label.setAlignment(Qt.AlignCenter)
            self.logo_label.setStyleSheet("""
                QLabel {
                    font-size: 60px;
                    color: #4299e1;
                }
            """)
        
        layout.addWidget(self.logo_label)
        
        # Título y subtítulo
        title_widget = QWidget()
        title_layout = QVBoxLayout(title_widget)
        title_layout.setContentsMargins(20, 0, 0, 0)
        
        # Título principal
        title_label = QLabel("Drago-Hub")
        title_font = QFont()
        title_font.setPointSize(32)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setStyleSheet("color: #4299e1;")
        
        # Subtítulo
        subtitle_label = QLabel("Asistente de IA Local Multimodal")
        subtitle_font = QFont()
        subtitle_font.setPointSize(14)
        subtitle_font.setItalic(True)
        subtitle_label.setFont(subtitle_font)
        subtitle_label.setStyleSheet("color: #a0aec0;")
        
        # Versión
        version_label = QLabel("v1.0.0 Alpha")
        version_label.setStyleSheet("""
            QLabel {
                color: #68d391;
                font-weight: bold;
                background-color: #2d3748;
                padding: 4px 12px;
                border-radius: 12px;
            }
        """)
        
        title_layout.addWidget(title_label)
        title_layout.addWidget(subtitle_label)
        title_layout.addWidget(version_label)
        title_layout.addStretch()
        
        layout.addWidget(title_widget, 1)
        
        return widget
        
    def create_info_tab(self) -> QWidget:
        """Crear pestaña de información general"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Descripción del proyecto
        desc_group = QGroupBox("Descripción del Proyecto")
        desc_layout = QVBoxLayout(desc_group)
        
        desc_text = QTextEdit()
        desc_text.setReadOnly(True)
        desc_text.setHtml("""
            <h2>🤖 ¿Qué es Drago-Hub?</h2>
            <p>Drago-Hub es un asistente de IA local completo que funciona directamente en tu computadora 
            sin necesidad de internet (opcional para búsquedas web). Es como tener tu propio J.A.R.V.I.S. 
            personal pero enfocado en productividad, privacidad y control total.</p>
            
            <h3>🎯 Objetivo Principal</h3>
            <p>Este proyecto fue desarrollado como futura tesis universitaria para la 
            <strong>Universidad de Ciencias Informáticas (UCI)</strong> en Cuba. El objetivo es crear 
            una herramienta de código abierto, estable, potente, segura y privada que ayude a resolver 
            tareas que requieran ser automatizadas y sirva como asistente para cualquier necesidad.</p>
            
            <h3>🏗️ Filosofía del Proyecto</h3>
            <ul>
                <li><strong>Privacidad:</strong> Todo se ejecuta localmente, tus datos nunca salen de tu computadora</li>
                <li><strong>Accesibilidad:</strong> Software libre y gratuito para todos</li>
                <li><strong>Potencia:</strong> Optimizado para hardware moderno pero funciona en equipos modestos</li>
                <li><strong>Extensibilidad:</strong> Sistema de plugins para adaptarse a cualquier necesidad</li>
                <li><strong>Usabilidad:</strong> Interfaz intuitiva que facilita el uso de IA avanzada</li>
            </ul>
        """)
        desc_layout.addWidget(desc_text)
        
        # Información del desarrollador
        dev_group = QGroupBox("Información del Desarrollador")
        dev_layout = QVBoxLayout(dev_group)
        
        dev_text = QTextEdit()
        dev_text.setReadOnly(True)
        dev_text.setHtml("""
            <h3>👨‍💻 Desarrollador Principal</h3>
            <p><strong>Nombre:</strong> Dragoland</p>
            <p><strong>GitHub:</strong> <a href="https://github.com/Dragoland" style="color: #4299e1;">github.com/Dragoland</a></p>
            <p><strong>Universidad:</strong> Universidad de Ciencias Informáticas (UCI), Cuba (CU)</p>
            <p><strong>Facultad:</strong> Ingeniería de Software</p>
            <p><strong>Proyecto:</strong> Tesis de grado - Asistente de IA Local Multifuncional</p>
            
            <h3>🤝 Colaboración</h3>
            <p>Drago-Hub es un proyecto de código abierto y acepta contribuciones de la comunidad. 
            Si deseas colaborar, reportar bugs o sugerir características, visita nuestro repositorio en GitHub.</p>
        """)
        dev_text.anchorClicked.connect(self.open_url)
        dev_layout.addWidget(dev_text)
        
        layout.addWidget(desc_group, 3)
        layout.addWidget(dev_group, 2)
        
        return widget
        
    def create_tech_tab(self) -> QWidget:
        """Crear pestaña de tecnologías"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Tecnologías principales
        main_tech_group = QGroupBox("Tecnologías Principales")
        main_tech_layout = QGridLayout(main_tech_group)
        
        technologies = [
            ("Python 3.9+", "Lenguaje principal", "🐍", "#3776AB"),
            ("PySide6", "Interfaz gráfica Qt", "🎨", "#41CD52"),
            ("SQLite", "Base de datos local", "💾", "#003B57"),
            ("Ollama", "Modelos de IA local", "🤖", "#FF6B35"),
            ("aiohttp", "Cliente HTTP async", "⚡", "#2C5F2D"),
            ("Pillow", "Procesamiento de imágenes", "🖼️", "#FFD700"),
        ]
        
        row, col = 0, 0
        for name, desc, icon, color in technologies:
            tech_widget = self.create_tech_card(name, desc, icon, color)
            main_tech_layout.addWidget(tech_widget, row, col)
            col += 1
            if col > 2:
                col = 0
                row += 1
        
        # Bibliotecas adicionales
        libs_group = QGroupBox("Bibliotecas Adicionales")
        libs_layout = QVBoxLayout(libs_group)
        
        libs_list = QListWidget()
        libraries = [
            "SpeechRecognition - Reconocimiento de voz",
            "pyttsx3 - Síntesis de voz",
            "markdown - Procesamiento Markdown",
            "pymupdf - Procesamiento PDF",
            "opencv-python - Visión por computadora",
            "numpy - Cálculos numéricos",
            "pandas - Análisis de datos",
            "scikit-learn - Machine Learning",
            "transformers - Procesamiento de lenguaje",
            "sentence-transformers - Embeddings"
        ]
        
        for lib in libraries:
            item = QListWidgetItem(f"📚 {lib}")
            libs_list.addItem(item)
        
        libs_layout.addWidget(libs_list)
        
        # Arquitectura
        arch_group = QGroupBox("Arquitectura del Sistema")
        arch_layout = QVBoxLayout(arch_group)
        
        arch_text = QTextEdit()
        arch_text.setReadOnly(True)
        arch_text.setHtml("""
            <h3>🏗️ Diseño Arquitectónico</h3>
            <ul>
                <li><strong>Patrón MVC:</strong> Separación clara entre modelo, vista y controlador</li>
                <li><strong>Multihilo:</strong> Operaciones bloqueantes en threads separados</li>
                <li><strong>Async/Await:</strong> Operaciones I/O no bloqueantes</li>
                <li><strong>Modular:</strong> Componentes independientes y reemplazables</li>
                <li><strong>Plugins:</strong> Sistema de extensiones mediante MCP</li>
                <li><strong>Caché:</strong> Sistema de caché multinivel para optimización</li>
            </ul>
            
            <h3>🔄 Flujo de Datos</h3>
            <p>1. Interfaz → Controlador → Modelo → IA</p>
            <p>2. IA → Modelo → Controlador → Interfaz</p>
            <p>3. Base de datos ↔ Modelo (persistencia)</p>
            <p>4. Plugins ↔ Núcleo (extensibilidad)</p>
        """)
        arch_layout.addWidget(arch_text)
        
        layout.addWidget(main_tech_group)
        layout.addWidget(libs_group)
        layout.addWidget(arch_group)
        
        return widget
        
    def create_features_tab(self) -> QWidget:
        """Crear pestaña de características"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Características principales
        features_group = QGroupBox("✨ Características Principales")
        features_layout = QVBoxLayout(features_group)
        
        features_text = QTextEdit()
        features_text.setReadOnly(True)
        features_text.setHtml("""
            <h2>🌟 Funcionalidades Avanzadas</h2>
            
            <h3>🧠 IA Local Completa</h3>
            <ul>
                <li><strong>Modelos Locales:</strong> Soporte para Llama, Mistral, Phi, LLaVA, etc.</li>
                <li><strong>100% Privado:</strong> Todo se ejecuta en tu computadora</li>
                <li><strong>Multimodal:</strong> Texto, voz, visión y archivos</li>
                <li><strong>Streaming:</strong> Respuestas en tiempo real</li>
                <li><strong>Contexto Extendido:</strong> Hasta 128K tokens</li>
            </ul>
            
            <h3>🎨 Interfaz Moderna</h3>
            <ul>
                <li><strong>Tema Oscuro/Claro:</strong> Personalización completa</li>
                <li><strong>Touch Optimizado:</strong> Para laptops 2-en-1</li>
                <li><strong>Animaciones Fluidas:</strong> Experiencia premium</li>
                <li><strong>Multilenguaje:</strong> Soporte para Español e Inglés</li>
                <li><strong>Accesibilidad:</strong> Teclado y voz</li>
            </ul>
            
            <h3>🔧 Herramientas Integradas</h3>
            <ul>
                <li><strong>Editor de Código:</strong> Con resaltado de sintaxis</li>
                <li><strong>Gestor de Archivos:</strong> Navegación y análisis</li>
                <li><strong>Terminal Integrada:</strong> Ejecución de comandos</li>
                <li><strong>Navegador Web:</strong> Búsqueda y extracción</li>
                <li><strong>Visor de Documentos:</strong> PDF, Word, Excel, etc.</li>
            </ul>
            
            <h3>⚙️ Funciones Únicas</h3>
            <ul>
                <li><strong>Cadenas de Pensamiento:</strong> Ver el razonamiento de la IA</li>
                <li><strong>Conversaciones Ramificadas:</strong> Explorar diferentes caminos</li>
                <li><strong>Artefactos:</strong> Generar código, diagramas, documentos</li>
                <li><strong>Memoria a Largo Plazo:</strong> Recuerda conversaciones anteriores</li>
                <li><strong>Plugins MCP:</strong> Extender funcionalidades</li>
            </ul>
        """)
        features_layout.addWidget(features_text)
        
        # Demostración interactiva
        demo_group = QGroupBox("🎬 Demostración Rápida")
        demo_layout = QVBoxLayout(demo_group)
        
        demo_text = QTextEdit()
        demo_text.setReadOnly(True)
        demo_text.setHtml("""
            <h3>🚀 Comienza en 60 segundos:</h3>
            <ol>
                <li><strong>Escribe</strong> tu pregunta en el chat principal</li>
                <li><strong>Presiona</strong> Ctrl+Enter para enviar</li>
                <li><strong>Observa</strong> la respuesta en tiempo real</li>
                <li><strong>Usa</strong> Ctrl+Shift+V para activar voz</li>
                <li><strong>Arrastra</strong> archivos para analizarlos</li>
            </ol>
            
            <h3>🎯 Casos de Uso Comunes:</h3>
            <ul>
                <li><strong>Programación:</strong> Generar código, debuggear, documentar</li>
                <li><strong>Estudio:</strong> Explicaciones, resúmenes, traducciones</li>
                <li><strong>Trabajo:</strong> Informes, análisis de datos, presentaciones</li>
                <li><strong>Creatividad:</strong> Historias, ideas, diseño, música</li>
                <li><strong>Automatización:</strong> Scripts, flujos de trabajo, tareas</li>
            </ul>
        """)
        demo_layout.addWidget(demo_text)
        
        layout.addWidget(features_group, 2)
        layout.addWidget(demo_group, 1)
        
        return widget
        
    def create_license_tab(self) -> QWidget:
        """Crear pestaña de licencia"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Licencia MIT
        license_group = QGroupBox("📜 Licencia MIT")
        license_layout = QVBoxLayout(license_group)
        
        license_text = QTextEdit()
        license_text.setReadOnly(True)
        license_text.setHtml("""
            <h2>MIT License</h2>
            
            <p><strong>Copyright (c) 2025 Dragoland</strong></p>
            
            <p>Permission is hereby granted, free of charge, to any person obtaining a copy
            of this software and associated documentation files (the "Software"), to deal
            in the Software without restriction, including without limitation the rights
            to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
            copies of the Software, and to permit persons to whom the Software is
            furnished to do so, subject to the following conditions:</p>
            
            <p>The above copyright notice and this permission notice shall be included in all
            copies or substantial portions of the Software.</p>
            
            <p>THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
            IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
            FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
            AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
            LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
            OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
            SOFTWARE.</p>
            
            <h3>📋 Condiciones de Uso</h3>
            <ul>
                <li>Puedes usar, modificar y distribuir Drago-Hub libremente</li>
                <li>Debes incluir el aviso de copyright original</li>
                <li>No hay garantía de ningún tipo</li>
                <li>Los autores no son responsables de daños</li>
                <li>Atribución apreciada pero no requerida</li>
            </ul>
            
            <h3>🔗 Software de Terceros</h3>
            <p>Drago-Hub utiliza las siguientes bibliotecas bajo sus respectivas licencias:</p>
            <ul>
                <li><strong>PySide6:</strong> LGPL v3</li>
                <li><strong>Ollama:</strong> MIT License</li>
                <li><strong>SQLite:</strong> Public Domain</li>
                <li><strong>Python:</strong> PSF License</li>
            </ul>
        """)
        license_layout.addWidget(license_text)
        
        # Acuerdo de usuario
        agreement_group = QGroupBox("👤 Acuerdo de Usuario")
        agreement_layout = QVBoxLayout(agreement_group)
        
        agreement_text = QTextEdit()
        agreement_text.setReadOnly(True)
        agreement_text.setHtml("""
            <h3>⚠️ Descargo de Responsabilidad</h3>
            <p>Drago-Hub es un proyecto de investigación académica. Al usar este software, aceptas que:</p>
            
            <ul>
                <li>Eres responsable de tu uso del software</li>
                <li>No uses el software para actividades ilegales</li>
                <li>Verifica la información generada por la IA</li>
                <li>Respeta los derechos de autor y propiedad intelectual</li>
                <li>Reporta bugs y problemas en GitHub</li>
            </ul>
            
            <h3>🔒 Privacidad y Seguridad</h3>
            <p>Drago-Hub está diseñado para ser privado y seguro:</p>
            <ul>
                <li>Todos los datos se almacenan localmente</li>
                <li>Las conexiones externas son opcionales</li>
                <li>No hay telemetría o recolección de datos</li>
                <li>Código abierto para auditoría</li>
                <li>Puedes revisar el código fuente completo</li>
            </ul>
            
            <p><em>Última actualización: """ + datetime.now().strftime("%Y-%m-%d") + """</em></p>
        """)
        agreement_layout.addWidget(agreement_text)
        
        layout.addWidget(license_group, 2)
        layout.addWidget(agreement_group, 1)
        
        return widget
        
    def create_contributors_tab(self) -> QWidget:
        """Crear pestaña de colaboradores"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Colaboradores principales
        contrib_group = QGroupBox("👥 Equipo y Colaboradores")
        contrib_layout = QVBoxLayout(contrib_group)
        
        contrib_text = QTextEdit()
        contrib_text.setReadOnly(True)
        contrib_text.setHtml("""
            <h2>🏆 Equipo Principal</h2>
            
            <div style="background: #2d3748; padding: 15px; border-radius: 8px; margin: 10px 0;">
                <h3>🐉 Dragoland</h3>
                <p><strong>Rol:</strong> Desarrollador Principal</p>
                <p><strong>Contribuciones:</strong> Arquitectura, IA, Interfaz, Plugins</p>
                <p><strong>GitHub:</strong> <a href="https://github.com/Dragoland" style="color: #4299e1;">@Dragoland</a></p>
            </div>
            
            <h2>🤝 Colaboradores de la Comunidad</h2>
            <p>Drago-Hub es posible gracias a las siguientes personas y proyectos:</p>
            
            <ul>
                <li><strong>Equipo de Ollama:</strong> Por su increíble trabajo en modelos locales</li>
                <li><strong>Comunidad de Python:</strong> Por todas las bibliotecas utilizadas</li>
                <li><strong>Qt/PySide:</strong> Por el framework de interfaz gráfica</li>
                <li><strong>Beta Testers:</strong> Por probar y reportar bugs</li>
                <li><strong>Documentadores:</strong> Por mejorar la documentación</li>
            </ul>
            
            <h2>🎓 Agradecimientos Académicos</h2>
            <ul>
                <li><strong>Universidad de Ciencias Informáticas (UCI):</strong> Por el apoyo institucional</li>
                <li><strong>Profesores y Tutores:</strong> Por la guía y mentoría</li>
                <li><strong>Compañeros de Clase:</strong> Por el feedback y sugerencias</li>
                <li><strong>Investigadores Previos:</strong> Por sentar las bases del conocimiento</li>
            </ul>
            
            <h2>🌟 ¿Quieres Contribuir?</h2>
            <p>Drago-Hub es un proyecto de código abierto. Puedes contribuir de varias formas:</p>
            
            <ol>
                <li><strong>Reportar Bugs:</strong> Ayuda a mejorar la estabilidad</li>
                <li><strong>Sugerir Características:</strong> Comparte tus ideas</li>
                <li><strong>Desarrollar Plugins:</strong> Extiende la funcionalidad</li>
                <li><strong>Mejorar Documentación:</strong> Ayuda a otros usuarios</li>
                <li><strong>Traducir:</strong> Añade soporte para tu idioma</li>
            </ol>
            
            <p>Visita nuestro <a href="https://github.com/Dragoland/drago-hub" style="color: #4299e1;">repositorio en GitHub</a> 
            para más información sobre cómo contribuir.</p>
        """)
        contrib_text.anchorClicked.connect(self.open_url)
        contrib_layout.addWidget(contrib_text)
        
        # Progreso del proyecto
        progress_group = QGroupBox("📊 Progreso del Proyecto")
        progress_layout = QVBoxLayout(progress_group)
        
        # Barras de progreso
        features = [
            ("Núcleo de IA", 95),
            ("Interfaz de Usuario", 90),
            ("Sistema de Plugins", 85),
            ("Documentación", 70),
            ("Pruebas y Calidad", 80),
            ("Optimización", 75)
        ]
        
        for feature_name, progress in features:
            feature_widget = QWidget()
            feature_layout = QHBoxLayout(feature_widget)
            feature_layout.setContentsMargins(0, 5, 0, 5)
            
            name_label = QLabel(feature_name)
            name_label.setFixedWidth(150)
            
            progress_bar = QProgressBar()
            progress_bar.setValue(progress)
            progress_bar.setFormat(f"{progress}%")
            progress_bar.setFixedHeight(20)
            
            feature_layout.addWidget(name_label)
            feature_layout.addWidget(progress_bar, 1)
            
            progress_layout.addWidget(feature_widget)
        
        layout.addWidget(contrib_group, 2)
        layout.addWidget(progress_group, 1)
        
        return widget
        
    def create_system_tab(self) -> QWidget:
        """Crear pestaña de información del sistema"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Información del sistema
        sys_group = QGroupBox("💻 Información del Sistema")
        sys_layout = QGridLayout(sys_group)
        
        system_info = self.get_system_info()
        
        row = 0
        for key, value in system_info.items():
            key_label = QLabel(f"<b>{key}:</b>")
            value_label = QLabel(str(value))
            
            sys_layout.addWidget(key_label, row, 0)
            sys_layout.addWidget(value_label, row, 1)
            row += 1
        
        # Recursos del sistema
        resources_group = QGroupBox("📈 Recursos del Sistema")
        resources_layout = QVBoxLayout(resources_group)
        
        resources_text = QTextEdit()
        resources_text.setReadOnly(True)
        resources_text.setHtml("""
            <h3>📋 Requisitos del Sistema</h3>
            
            <h4>Mínimos:</h4>
            <ul>
                <li><strong>CPU:</strong> 4 núcleos (Intel i5 / AMD Ryzen 5 o superior)</li>
                <li><strong>RAM:</strong> 8 GB DDR4</li>
                <li><strong>Almacenamiento:</strong> 10 GB SSD</li>
                <li><strong>GPU:</strong> Integrada (2 GB VRAM)</li>
                <li><strong>Sistema:</strong> Windows 10 / Ubuntu 20.04 / macOS 11+</li>
            </ul>
            
            <h4>Recomendados:</h4>
            <ul>
                <li><strong>CPU:</strong> 8 núcleos (Intel i7 / AMD Ryzen 7 o superior)</li>
                <li><strong>RAM:</strong> 16 GB DDR4</li>
                <li><strong>Almacenamiento:</strong> 20 GB SSD NVMe</li>
                <li><strong>GPU:</strong> Dedicada (NVIDIA RTX 3060 / AMD RX 6700 XT)</li>
                <li><strong>Sistema:</strong> Windows 11 / Ubuntu 22.04 / macOS 13+</li>
            </ul>
            
            <h3>⚡ Optimización</h3>
            <p>Para mejor rendimiento:</p>
            <ol>
                <li>Usa modelos cuantizados (GGUF Q4_K_M)</li>
                <li>Asegura tener drivers de GPU actualizados</li>
                <li>Usa almacenamiento SSD para modelos</li>
                <li>Configura paginación de memoria adecuada</li>
                <li>Cierra aplicaciones innecesarias</li>
            </ol>
            
            <h3>🔧 Solución de Problemas</h3>
            <p>Si experimentas problemas:</p>
            <ul>
                <li>Verifica que Ollama esté instalado y funcionando</li>
                <li>Revisa los logs en <code>logs/drago-hub.log</code></li>
                <li>Actualiza tus drivers de gráficos</li>
                <li>Reinicia el servicio de Ollama</li>
                <li>Reporta el problema en GitHub Issues</li>
            </ul>
        """)
        resources_layout.addWidget(resources_text)
        
        layout.addWidget(sys_group)
        layout.addWidget(resources_group)
        
        return widget
        
    def create_tech_card(self, name: str, description: str, icon: str, color: str) -> QWidget:
        """Crear tarjeta de tecnología"""
        widget = QWidget()
        widget.setFixedSize(180, 100)
        
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Icono y nombre
        header = QHBoxLayout()
        
        icon_label = QLabel(icon)
        icon_label.setStyleSheet(f"font-size: 24px; color: {color};")
        
        name_label = QLabel(name)
        name_label.setStyleSheet(f"font-weight: bold; color: {color};")
        
        header.addWidget(icon_label)
        header.addWidget(name_label, 1)
        
        # Descripción
        desc_label = QLabel(description)
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet("color: #a0aec0; font-size: 11px;")
        
        layout.addLayout(header)
        layout.addWidget(desc_label)
        
        # Estilo
        widget.setStyleSheet(f"""
            QWidget {{
                background-color: #2d3748;
                border: 2px solid {color};
                border-radius: 8px;
            }}
            QWidget:hover {{
                background-color: #4a5568;
                border-width: 3px;
            }}
        """)
        
        return widget
        
    def create_button_bar(self) -> QWidget:
        """Crear barra de botones"""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 10, 0, 0)
        
        # Botón de GitHub
        github_btn = QPushButton("🐙 GitHub")
        github_btn.setIcon(QIcon.fromTheme("web-browser"))
        github_btn.clicked.connect(lambda: self.open_url(QUrl("https://github.com/Dragoland")))
        github_btn.setToolTip("Visita nuestro repositorio en GitHub")
        
        # Botón de documentación
        docs_btn = QPushButton("📚 Documentación")
        docs_btn.clicked.connect(lambda: self.open_url(QUrl("https://github.com/Dragoland/drago-hub/wiki")))
        docs_btn.setToolTip("Abre la documentación completa")
        
        # Botón de reportar problema
        issue_btn = QPushButton("🐛 Reportar Problema")
        issue_btn.clicked.connect(lambda: self.open_url(QUrl("https://github.com/Dragoland/drago-hub/issues")))
        issue_btn.setToolTip("Reportar un bug o sugerir una característica")
        
        layout.addWidget(github_btn)
        layout.addWidget(docs_btn)
        layout.addWidget(issue_btn)
        layout.addStretch()
        
        # Botón de cerrar
        close_btn = QPushButton("✕ Cerrar")
        close_btn.clicked.connect(self.accept)
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #e53e3e;
                color: white;
            }
            QPushButton:hover {
                background-color: #c53030;
            }
        """)
        
        layout.addWidget(close_btn)
        
        return widget
        
    def get_system_info(self) -> Dict:
        """Obtener información del sistema"""
        import psutil
        
        info = {
            "Sistema Operativo": platform.system() + " " + platform.release(),
            "Versión Python": platform.python_version(),
            "Arquitectura": platform.machine(),
            "Procesador": platform.processor(),
            "Núcleos CPU": psutil.cpu_count(logical=False),
            "Hilos CPU": psutil.cpu_count(logical=True),
            "RAM Total": f"{psutil.virtual_memory().total / (1024**3):.1f} GB",
            "RAM Disponible": f"{psutil.virtual_memory().available / (1024**3):.1f} GB",
            "Disco Total": f"{psutil.disk_usage('/').total / (1024**3):.1f} GB",
            "Disco Libre": f"{psutil.disk_usage('/').free / (1024**3):.1f} GB",
            "Plataforma": platform.platform(),
            "Hostname": platform.node(),
            "Versión Drago-Hub": "1.0.0 Alpha",
            "Directorio de Datos": str(Path.home() / ".drago-hub"),
            "Modo de Ejecución": "GUI" if QApplication.instance() else "CLI"
        }
        
        return info
        
    def load_data(self):
        """Cargar datos adicionales"""
        # Podría cargarse información de GitHub, estadísticas, etc.
        pass
        
    def animate_entrance(self):
        """Animación de entrada"""
        # Animación de opacidad
        self.setWindowOpacity(0)
        
        fade_in = QPropertyAnimation(self, b"windowOpacity")
        fade_in.setDuration(300)
        fade_in.setStartValue(0)
        fade_in.setEndValue(1)
        fade_in.setEasingCurve(QEasingCurve.OutCubic)
        
        # Animación de escala del logo
        scale_anim = QPropertyAnimation(self.logo_label, b"geometry")
        scale_anim.setDuration(500)
        scale_anim.setStartValue(QRect(0, 0, 50, 50))
        scale_anim.setEndValue(self.logo_label.geometry())
        scale_anim.setEasingCurve(QEasingCurve.OutBack)
        
        # Grupo de animaciones
        group = QParallelAnimationGroup()
        group.addAnimation(fade_in)
        group.addAnimation(scale_anim)
        
        group.start()
        
    def open_url(self, url: QUrl):
        """Abrir URL en navegador"""
        QDesktopServices.openUrl(url)
        
    def paintEvent(self, event):
        """Dibujar fondo gradiente"""
        painter = QPainter(self)
        rect = self.rect()
        
        # Gradiente de fondo
        gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
        gradient.setColorAt(0, QColor(26, 26, 46))  # #1a1a2e
        gradient.setColorAt(1, QColor(13, 13, 23))  # #0d0d17
        
        painter.fillRect(rect, gradient)
        
        # Patrón sutil
        painter.setPen(QPen(QColor(66, 153, 225, 20), 1))
        for i in range(0, rect.width(), 20):
            painter.drawLine(i, 0, i, rect.height())
        for i in range(0, rect.height(), 20):
            painter.drawLine(0, i, rect.width(), i)
        
        super().paintEvent(event)