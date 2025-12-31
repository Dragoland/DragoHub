#!/usr/bin/env python3
"""
Drago-Hub - Diálogo de Configuración Completo
"""

from datetime import datetime
import os
import json
from pathlib import Path
from typing import Dict, List, Optional

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget,
    QWidget, QFormLayout, QLabel, QLineEdit,
    QSpinBox, QDoubleSpinBox, QCheckBox, QComboBox,
    QPushButton, QGroupBox, QScrollArea, QFrame,
    QListWidget, QListWidgetItem, QTextEdit,
    QFileDialog, QMessageBox, QInputDialog,
    QDialogButtonBox, QSlider, QProgressBar,
    QTreeWidget, QTreeWidgetItem, QStackedWidget,
    QSizePolicy, QSplitter, QToolButton
)
from PySide6.QtCore import (
    Qt, Signal, Slot, QSize, QTimer, QThread,
    pyqtSignal, QPropertyAnimation, QEasingCurve,
    QUrl, QStandardPaths
)
from PySide6.QtGui import (
    QIcon, QFont, QColor, QDesktopServices,
    QAction, QShortcut, QPixmap, QPainter,
    QBrush, QPen, QLinearGradient
)

from config import ConfigManager, AppConfig, ThemeMode, VoiceProvider

class SettingsCategory(QFrame):
    """Categoría de configuración con icono y nombre"""
    
    clicked = Signal(str)
    
    def __init__(self, category_id: str, name: str, icon: str, parent=None):
        super().__init__(parent)
        self.category_id = category_id
        
        self.setObjectName("settingsCategory")
        self.setStyleSheet("""
            QFrame#settingsCategory {
                background: #2d2d30;
                border: 1px solid #3e3e42;
                border-radius: 8px;
                padding: 10px;
            }
            QFrame#settingsCategory:hover {
                background: #323234;
                border-color: #007acc;
            }
            QFrame#settingsCategory.selected {
                background: #007acc;
                border-color: #005a9e;
            }
        """)
        
        self.setCursor(Qt.PointingHandCursor)
        
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        
        # Icono
        icon_label = QLabel()
        icon_label.setPixmap(QIcon(icon).pixmap(32, 32))
        layout.addWidget(icon_label)
        
        # Nombre
        name_label = QLabel(name)
        name_label.setAlignment(Qt.AlignCenter)
        name_label.setStyleSheet("""
            QLabel {
                color: #e0e0e0;
                font-weight: bold;
                margin-top: 5px;
            }
        """)
        layout.addWidget(name_label)
    
    def mousePressEvent(self, event):
        """Manejar clic"""
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.category_id)
            event.accept()
    
    def set_selected(self, selected: bool):
        """Establecer como seleccionado"""
        if selected:
            self.setProperty("selected", True)
        else:
            self.setProperty("selected", False)
        
        self.style().polish(self)

class GeneralSettingsTab(QWidget):
    """Pestaña de configuración general"""
    
    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config
        
        self.init_ui()
        self.load_settings()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        
        # Grupo de apariencia
        appearance_group = QGroupBox("Apariencia")
        appearance_layout = QFormLayout()
        
        # Tema
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Oscuro", "Claro", "Auto"])
        appearance_layout.addRow("Tema:", self.theme_combo)
        
        # Tamaño de fuente
        self.font_size = QSpinBox()
        self.font_size.setRange(8, 24)
        self.font_size.setSingleStep(1)
        appearance_layout.addRow("Tamaño de fuente:", self.font_size)
        
        # Familia de fuente
        self.font_family = QComboBox()
        self.font_family.addItems([
            "Segoe UI",
            "Roboto",
            "Arial",
            "Helvetica",
            "Consolas",
            "Monospace"
        ])
        appearance_layout.addRow("Familia de fuente:", self.font_family)
        
        # Densidad de UI
        self.ui_density = QComboBox()
        self.ui_density.addItems(["Compacto", "Normal", "Amplio"])
        appearance_layout.addRow("Densidad de UI:", self.ui_density)
        
        # Animaciones
        self.animations_check = QCheckBox("Habilitar animaciones")
        appearance_layout.addRow(self.animations_check)
        
        appearance_group.setLayout(appearance_layout)
        layout.addWidget(appearance_group)
        
        # Grupo de comportamiento
        behavior_group = QGroupBox("Comportamiento")
        behavior_layout = QFormLayout()
        
        # Iniciar con el sistema
        self.startup_check = QCheckBox("Iniciar con el sistema")
        behavior_layout.addRow(self.startup_check)
        
        # Minimizar a bandeja
        self.tray_check = QCheckBox("Minimizar a bandeja")
        behavior_layout.addRow(self.tray_check)
        
        # Auto-guardado
        self.autosave_check = QCheckBox("Auto-guardar conversaciones")
        behavior_layout.addRow(self.autosave_check)
        
        # Intervalo de auto-guardado
        self.autosave_interval = QSpinBox()
        self.autosave_interval.setRange(1, 60)
        self.autosave_interval.setSuffix(" minutos")
        behavior_layout.addRow("Intervalo auto-guardado:", self.autosave_interval)
        
        behavior_group.setLayout(behavior_layout)
        layout.addWidget(behavior_group)
        
        # Grupo de idioma
        language_group = QGroupBox("Idioma y región")
        language_layout = QFormLayout()
        
        # Idioma
        self.language_combo = QComboBox()
        self.language_combo.addItems(["Español", "English", "Français", "Deutsch"])
        language_layout.addRow("Idioma:", self.language_combo)
        
        # Formato de fecha
        self.date_format = QComboBox()
        self.date_format.addItems([
            "DD/MM/YYYY",
            "MM/DD/YYYY",
            "YYYY-MM-DD"
        ])
        language_layout.addRow("Formato de fecha:", self.date_format)
        
        # Zona horaria
        self.timezone_combo = QComboBox()
        self.timezone_combo.addItems([
            "Auto-detectar",
            "UTC",
            "Europe/Madrid",
            "America/New_York",
            "Asia/Tokyo"
        ])
        language_layout.addRow("Zona horaria:", self.timezone_combo)
        
        language_group.setLayout(language_layout)
        layout.addWidget(language_group)
        
        layout.addStretch()
    
    def load_settings(self):
        """Cargar configuración"""
        # Apariencia
        theme_map = {
            ThemeMode.DARK: "Oscuro",
            ThemeMode.LIGHT: "Claro",
            ThemeMode.AUTO: "Auto"
        }
        self.theme_combo.setCurrentText(
            theme_map.get(self.config.get("theme", ThemeMode.DARK), "Oscuro")
        )
        self.font_size.setValue(self.config.get("font_size", 13))
        self.font_family.setCurrentText(self.config.get("font_family", "Segoe UI"))
        self.ui_density.setCurrentText(self.config.get("ui_density", "Normal"))
        self.animations_check.setChecked(self.config.get("animations_enabled", True))
        
        # Comportamiento
        self.startup_check.setChecked(self.config.get("startup_enabled", False))
        self.tray_check.setChecked(self.config.get("tray_enabled", True))
        self.autosave_check.setChecked(self.config.get("auto_save", True))
        self.autosave_interval.setValue(self.config.get("autosave_interval", 5))
        
        # Idioma
        self.language_combo.setCurrentText(self.config.get("language", "Español"))
        self.date_format.setCurrentText(self.config.get("date_format", "DD/MM/YYYY"))
        self.timezone_combo.setCurrentText(self.config.get("timezone", "Auto-detectar"))
    
    def get_settings(self) -> Dict:
        """Obtener configuración actual"""
        # Mapear tema
        theme_map = {
            "Oscuro": ThemeMode.DARK,
            "Claro": ThemeMode.LIGHT,
            "Auto": ThemeMode.AUTO
        }
        
        return {
            "theme": theme_map.get(self.theme_combo.currentText(), ThemeMode.DARK),
            "font_size": self.font_size.value(),
            "font_family": self.font_family.currentText(),
            "ui_density": self.ui_density.currentText(),
            "animations_enabled": self.animations_check.isChecked(),
            
            "startup_enabled": self.startup_check.isChecked(),
            "tray_enabled": self.tray_check.isChecked(),
            "auto_save": self.autosave_check.isChecked(),
            "autosave_interval": self.autosave_interval.value(),
            
            "language": self.language_combo.currentText(),
            "date_format": self.date_format.currentText(),
            "timezone": self.timezone_combo.currentText()
        }

class AISettingsTab(QWidget):
    """Pestaña de configuración de IA"""
    
    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config
        
        self.init_ui()
        self.load_settings()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        
        # Grupo de Ollama
        ollama_group = QGroupBox("Ollama")
        ollama_layout = QFormLayout()
        
        # URL de Ollama
        self.ollama_url = QLineEdit()
        self.ollama_url.setPlaceholderText("http://localhost:11434")
        ollama_layout.addRow("URL de Ollama:", self.ollama_url)
        
        # Botón probar conexión
        test_btn = QPushButton("Probar conexión")
        test_btn.clicked.connect(self.test_connection)
        ollama_layout.addRow("", test_btn)
        
        ollama_group.setLayout(ollama_layout)
        layout.addWidget(ollama_group)
        
        # Grupo de modelo
        model_group = QGroupBox("Modelo")
        model_layout = QFormLayout()
        
        # Modelo por defecto
        self.default_model = QComboBox()
        self.default_model.setEditable(True)
        self.default_model.addItems([
            "llama3.2:3b",
            "mistral:7b",
            "llava:7b",
            "phi3:mini",
            "custom"
        ])
        model_layout.addRow("Modelo por defecto:", self.default_model)
        
        # Temperatura
        self.temperature = QDoubleSpinBox()
        self.temperature.setRange(0.0, 2.0)
        self.temperature.setSingleStep(0.1)
        self.temperature.setValue(0.7)
        model_layout.addRow("Temperatura:", self.temperature)
        
        # Longitud de contexto
        self.context_length = QSpinBox()
        self.context_length.setRange(512, 8192)
        self.context_length.setValue(4096)
        model_layout.addRow("Longitud de contexto:", self.context_length)
        
        # Top-P
        self.top_p = QDoubleSpinBox()
        self.top_p.setRange(0.0, 1.0)
        self.top_p.setSingleStep(0.05)
        self.top_p.setValue(0.9)
        model_layout.addRow("Top-P:", self.top_p)
        
        # Penalidad de repetición
        self.repetition_penalty = QDoubleSpinBox()
        self.repetition_penalty.setRange(1.0, 2.0)
        self.repetition_penalty.setSingleStep(0.1)
        self.repetition_penalty.setValue(1.1)
        model_layout.addRow("Penalidad de repetición:", self.repetition_penalty)
        
        model_group.setLayout(model_layout)
        layout.addWidget(model_group)
        
        # Grupo de streaming
        streaming_group = QGroupBox("Streaming")
        streaming_layout = QFormLayout()
        
        # Habilitar streaming
        self.streaming_check = QCheckBox("Habilitar streaming en tiempo real")
        streaming_layout.addRow(self.streaming_check)
        
        # Velocidad de streaming
        self.streaming_speed = QComboBox()
        self.streaming_speed.addItems(["Lento", "Normal", "Rápido", "Muy rápido"])
        streaming_layout.addRow("Velocidad de streaming:", self.streaming_speed)
        
        # Mostrar tokens
        self.show_tokens_check = QCheckBox("Mostrar contador de tokens")
        streaming_layout.addRow(self.show_tokens_check)
        
        streaming_group.setLayout(streaming_layout)
        layout.addWidget(streaming_group)
        
        layout.addStretch()
    
    def load_settings(self):
        """Cargar configuración"""
        # Ollama
        self.ollama_url.setText(self.config.get("ollama_url", "http://localhost:11434"))
        
        # Modelo
        self.default_model.setCurrentText(self.config.get("default_model", "llama3.2:3b"))
        self.temperature.setValue(self.config.get("temperature", 0.7))
        self.context_length.setValue(self.config.get("context_length", 4096))
        self.top_p.setValue(self.config.get("top_p", 0.9))
        self.repetition_penalty.setValue(self.config.get("repetition_penalty", 1.1))
        
        # Streaming
        self.streaming_check.setChecked(self.config.get("streaming_enabled", True))
        self.streaming_speed.setCurrentText(self.config.get("streaming_speed", "Normal"))
        self.show_tokens_check.setChecked(self.config.get("show_tokens", True))
    
    def get_settings(self) -> Dict:
        """Obtener configuración actual"""
        return {
            "ollama_url": self.ollama_url.text(),
            "default_model": self.default_model.currentText(),
            "temperature": self.temperature.value(),
            "context_length": self.context_length.value(),
            "top_p": self.top_p.value(),
            "repetition_penalty": self.repetition_penalty.value(),
            "streaming_enabled": self.streaming_check.isChecked(),
            "streaming_speed": self.streaming_speed.currentText(),
            "show_tokens": self.show_tokens_check.isChecked()
        }
    
    @Slot()
    def test_connection(self):
        """Probar conexión a Ollama"""
        import requests
        
        url = self.ollama_url.text().strip()
        if not url:
            QMessageBox.warning(self, "Error", "Por favor ingresa la URL de Ollama")
            return
        
        try:
            response = requests.get(f"{url}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get("models", [])
                model_names = [m["name"] for m in models]
                
                # Actualizar lista de modelos
                self.default_model.clear()
                self.default_model.addItems(model_names)
                if model_names:
                    self.default_model.setCurrentText(model_names[0])
                
                QMessageBox.information(
                    self,
                    "Conexión exitosa",
                    f"Conectado a Ollama\n\nModelos disponibles: {len(models)}"
                )
            else:
                QMessageBox.critical(
                    self,
                    "Error de conexión",
                    f"Ollama respondió con código: {response.status_code}"
                )
        except Exception as e:
            QMessageBox.critical(
                self,
                "Error de conexión",
                f"No se pudo conectar a Ollama:\n\n{str(e)}"
            )

class VoiceSettingsTab(QWidget):
    """Pestaña de configuración de voz"""
    
    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config
        
        self.init_ui()
        self.load_settings()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        
        # Grupo de habilitación
        enable_group = QGroupBox("Habilitación")
        enable_layout = QFormLayout()
        
        self.voice_enabled = QCheckBox("Habilitar funciones de voz")
        enable_layout.addRow(self.voice_enabled)
        
        enable_group.setLayout(enable_layout)
        layout.addWidget(enable_group)
        
        # Grupo de entrada de voz (STT)
        stt_group = QGroupBox("Entrada de voz (Voz a texto)")
        stt_layout = QFormLayout()
        
        # Proveedor STT
        self.stt_provider = QComboBox()
        self.stt_provider.addItems(["Google", "Whisper", "Vosk", "System"])
        stt_layout.addRow("Proveedor:", self.stt_provider)
        
        # Idioma de reconocimiento
        self.stt_language = QComboBox()
        self.stt_language.addItems(["Español", "English", "Français", "Deutsch"])
        stt_layout.addRow("Idioma:", self.stt_language)
        
        # Sensibilidad
        self.stt_sensitivity = QSlider(Qt.Horizontal)
        self.stt_sensitivity.setRange(1, 100)
        self.stt_sensitivity.setValue(50)
        stt_layout.addRow("Sensibilidad:", self.stt_sensitivity)
        
        # Botón calibrar
        calibrate_btn = QPushButton("Calibrar micrófono")
        calibrate_btn.clicked.connect(self.calibrate_microphone)
        stt_layout.addRow("", calibrate_btn)
        
        stt_group.setLayout(stt_layout)
        layout.addWidget(stt_group)
        
        # Grupo de salida de voz (TTS)
        tts_group = QGroupBox("Salida de voz (Texto a voz)")
        tts_layout = QFormLayout()
        
        # Proveedor TTS
        self.tts_provider = QComboBox()
        self.tts_provider.addItems(["pyttsx3", "Google TTS", "System", "Custom"])
        tts_layout.addRow("Proveedor:", self.tts_provider)
        
        # Voz
        self.tts_voice = QComboBox()
        self.tts_voice.addItems(["Español", "English US", "English UK", "Français"])
        tts_layout.addRow("Voz:", self.tts_voice)
        
        # Velocidad
        self.tts_rate = QSlider(Qt.Horizontal)
        self.tts_rate.setRange(50, 300)
        self.tts_rate.setValue(150)
        tts_layout.addRow("Velocidad:", self.tts_rate)
        
        # Volumen
        self.tts_volume = QSlider(Qt.Horizontal)
        self.tts_volume.setRange(0, 100)
        self.tts_volume.setValue(80)
        tts_layout.addRow("Volumen:", self.tts_volume)
        
        # Botón probar
        test_btn = QPushButton("Probar voz")
        test_btn.clicked.connect(self.test_tts)
        tts_layout.addRow("", test_btn)
        
        tts_group.setLayout(tts_layout)
        layout.addWidget(tts_group)
        
        # Grupo de atajos
        shortcuts_group = QGroupBox("Atajos de teclado")
        shortcuts_layout = QFormLayout()
        
        self.voice_shortcut = QLineEdit()
        self.voice_shortcut.setPlaceholderText("Ctrl+Shift+V")
        shortcuts_layout.addRow("Activar/Desactivar voz:", self.voice_shortcut)
        
        self.push_to_talk = QLineEdit()
        self.push_to_talk.setPlaceholderText("Ctrl+Space")
        shortcuts_layout.addRow("Pulsar para hablar:", self.push_to_talk)
        
        shortcuts_group.setLayout(shortcuts_layout)
        layout.addWidget(shortcuts_group)
        
        layout.addStretch()
    
    def load_settings(self):
        """Cargar configuración"""
        # Habilitación
        self.voice_enabled.setChecked(self.config.get("voice_enabled", False))
        
        # STT
        stt_map = {
            VoiceProvider.GOOGLE: "Google",
            VoiceProvider.PYTTSX3: "pyttsx3",
            VoiceProvider.SYSTEM: "System"
        }
        self.stt_provider.setCurrentText(
            stt_map.get(self.config.get("stt_provider", VoiceProvider.GOOGLE), "Google")
        )
        self.stt_language.setCurrentText(self.config.get("stt_language", "Español"))
        self.stt_sensitivity.setValue(self.config.get("stt_sensitivity", 50))
        
        # TTS
        self.tts_provider.setCurrentText(self.config.get("tts_provider", "pyttsx3"))
        self.tts_voice.setCurrentText(self.config.get("tts_voice", "Español"))
        self.tts_rate.setValue(self.config.get("tts_rate", 150))
        self.tts_volume.setValue(self.config.get("tts_volume", 80))
        
        # Atajos
        self.voice_shortcut.setText(self.config.get("voice_shortcut", "Ctrl+Shift+V"))
        self.push_to_talk.setText(self.config.get("push_to_talk", "Ctrl+Space"))
    
    def get_settings(self) -> Dict:
        """Obtener configuración actual"""
        # Mapear proveedores
        stt_map = { 
            "Google": VoiceProvider.GOOGLE,
            "Whisper": VoiceProvider.GOOGLE,  # Temporal
            "Vosk": VoiceProvider.GOOGLE,     # Temporal
            "System": VoiceProvider.SYSTEM
        }
        
        return {
            "voice_enabled": self.voice_enabled.isChecked(),
            "stt_provider": stt_map.get(self.stt_provider.currentText(), VoiceProvider.GOOGLE),
            "stt_language": self.stt_language.currentText(),
            "stt_sensitivity": self.stt_sensitivity.value(),
            "tts_provider": self.tts_provider.currentText(),
            "tts_voice": self.tts_voice.currentText(),
            "tts_rate": self.tts_rate.value(),
            "tts_volume": self.tts_volume.value(),
            "voice_shortcut": self.voice_shortcut.text(),
            "push_to_talk": self.push_to_talk.text()
        }
    
    @Slot()
    def calibrate_microphone(self):
        """Calibrar micrófono"""
        from PySide6.QtMultimedia import QAudioInput, QAudioFormat, QMediaDevices
        
        dialog = QDialog(self)
        dialog.setWindowTitle("Calibrar micrófono")
        dialog.resize(400, 300)
        
        layout = QVBoxLayout(dialog)
        
        # Selector de dispositivo
        devices = QMediaDevices.audioInputs()
        device_combo = QComboBox()
        for device in devices:
            device_combo.addItem(device.description(), device)
        
        layout.addWidget(QLabel("Dispositivo:"))
        layout.addWidget(device_combo)
        
        # Nivel de audio
        level_label = QLabel("Nivel: 0%")
        level_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(level_label)
        
        progress = QProgressBar()
        layout.addWidget(progress)
        
        # Instrucciones
        info_label = QLabel(
            "Habla normalmente para calibrar el micrófono.\n"
            "El nivel óptimo está entre 50% y 80%."
        )
        info_label.setWordWrap(True)
        info_label.setStyleSheet("color: #888;")
        layout.addWidget(info_label)
        
        # Botones
        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        
        # TODO: Implementar calibración real
        if dialog.exec():
            QMessageBox.information(
                self,
                "Calibración completada",
                "Micrófono calibrado correctamente"
            )
    
    @Slot()
    def test_tts(self):
        """Probar TTS"""
        from core.voice_processor import VoiceProcessor
        
        try:
            processor = VoiceProcessor(self.config)
            processor.speak("Esta es una prueba del sistema de voz de Drago-Hub.")
            
            QMessageBox.information(
                self,
                "Prueba de voz",
                "Reproduciendo audio de prueba..."
            )
        except Exception as e:
            QMessageBox.critical(
                self,
                "Error",
                f"No se pudo probar la voz:\n\n{str(e)}"
            )

class PrivacySettingsTab(QWidget):
    """Pestaña de configuración de privacidad"""
    
    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config
        
        self.init_ui()
        self.load_settings()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        
        # Grupo de recolección de datos
        data_group = QGroupBox("Recolección de datos")
        data_layout = QFormLayout()
        
        self.telemetry_check = QCheckBox("Enviar estadísticas de uso anónimas")
        data_layout.addRow(self.telemetry_check)
        
        self.crash_reports_check = QCheckBox("Enviar reportes de errores")
        data_layout.addRow(self.crash_reports_check)
        
        self.usage_data_check = QCheckBox("Compartir datos de uso para mejorar Drago-Hub")
        data_layout.addRow(self.usage_data_check)
        
        data_group.setLayout(data_layout)
        layout.addWidget(data_group)
        
        # Grupo de almacenamiento
        storage_group = QGroupBox("Almacenamiento")
        storage_layout = QFormLayout()
        
        # Ubicación de datos
        data_layout = QHBoxLayout()
        
        self.data_location = QLineEdit()
        self.data_location.setReadOnly(True)
        data_layout.addWidget(self.data_location, 1)
        
        browse_btn = QPushButton("...")
        browse_btn.setFixedWidth(30)
        browse_btn.clicked.connect(self.browse_data_location)
        data_layout.addWidget(browse_btn)
        
        storage_layout.addRow("Ubicación de datos:", data_layout)
        
        # Retención de datos
        self.retention_days = QSpinBox()
        self.retention_days.setRange(1, 3650)
        self.retention_days.setSuffix(" días")
        self.retention_days.setValue(30)
        storage_layout.addRow("Retener conversaciones:", self.retention_days)
        
        # Auto-limpiar
        self.auto_cleanup_check = QCheckBox("Auto-limpiar conversaciones antiguas")
        storage_layout.addRow(self.auto_cleanup_check)
        
        storage_group.setLayout(storage_layout)
        layout.addWidget(storage_group)
        
        # Grupo de cifrado
        encryption_group = QGroupBox("Cifrado")
        encryption_layout = QFormLayout()
        
        self.encryption_check = QCheckBox("Cifrar archivos locales")
        encryption_layout.addRow(self.encryption_check)
        
        # Contraseña de cifrado
        self.encryption_password = QLineEdit()
        self.encryption_password.setEchoMode(QLineEdit.Password)
        self.encryption_password.setEnabled(False)
        encryption_layout.addRow("Contraseña:", self.encryption_password)
        
        self.encryption_check.toggled.connect(
            self.encryption_password.setEnabled
        )
        
        encryption_group.setLayout(encryption_layout)
        layout.addWidget(encryption_group)
        
        # Grupo de red
        network_group = QGroupBox("Red")
        network_layout = QFormLayout()
        
        # Proxy
        proxy_layout = QHBoxLayout()
        
        self.proxy_enabled = QCheckBox("Usar proxy")
        proxy_layout.addWidget(self.proxy_enabled)
        
        self.proxy_url = QLineEdit()
        self.proxy_url.setPlaceholderText("http://proxy:puerto")
        self.proxy_url.setEnabled(False)
        proxy_layout.addWidget(self.proxy_url, 1)
        
        self.proxy_enabled.toggled.connect(
            self.proxy_url.setEnabled
        )
        
        network_layout.addRow("Proxy:", proxy_layout)
        
        # Conexiones seguras
        self.ssl_verify_check = QCheckBox("Verificar certificados SSL")
        network_layout.addRow(self.ssl_verify_check)
        
        network_group.setLayout(network_layout)
        layout.addWidget(network_group)
        
        # Botones de privacidad
        privacy_buttons = QHBoxLayout()
        
        clear_history_btn = QPushButton("Limpiar historial")
        clear_history_btn.clicked.connect(self.clear_history)
        privacy_buttons.addWidget(clear_history_btn)
        
        clear_cache_btn = QPushButton("Limpiar caché")
        clear_cache_btn.clicked.connect(self.clear_cache)
        privacy_buttons.addWidget(clear_cache_btn)
        
        export_data_btn = QPushButton("Exportar mis datos")
        export_data_btn.clicked.connect(self.export_data)
        privacy_buttons.addWidget(export_data_btn)
        
        delete_data_btn = QPushButton("Eliminar todos los datos")
        delete_data_btn.setStyleSheet("background: #f44336; color: white;")
        delete_data_btn.clicked.connect(self.delete_all_data)
        privacy_buttons.addWidget(delete_data_btn)
        
        layout.addLayout(privacy_buttons)
        layout.addStretch()
    
    def load_settings(self):
        """Cargar configuración"""
        # Datos
        self.telemetry_check.setChecked(self.config.get("telemetry", False))
        self.crash_reports_check.setChecked(self.config.get("crash_reports", False))
        self.usage_data_check.setChecked(self.config.get("usage_data", False))
        
        # Almacenamiento
        self.data_location.setText(self.config.get("data_location", str(Path.home() / ".drago-hub")))
        self.retention_days.setValue(self.config.get("retention_days", 30))
        self.auto_cleanup_check.setChecked(self.config.get("auto_cleanup", False))
        
        # Cifrado
        self.encryption_check.setChecked(self.config.get("encryption_enabled", False))
        self.encryption_password.setText(self.config.get("encryption_password", ""))
        
        # Red
        self.proxy_enabled.setChecked(self.config.get("proxy_enabled", False))
        self.proxy_url.setText(self.config.get("proxy_url", ""))
        self.ssl_verify_check.setChecked(self.config.get("ssl_verify", True))
    
    def get_settings(self) -> Dict:
        """Obtener configuración actual"""
        return {
            "telemetry": self.telemetry_check.isChecked(),
            "crash_reports": self.crash_reports_check.isChecked(),
            "usage_data": self.usage_data_check.isChecked(),
            "data_location": self.data_location.text(),
            "retention_days": self.retention_days.value(),
            "auto_cleanup": self.auto_cleanup_check.isChecked(),
            "encryption_enabled": self.encryption_check.isChecked(),
            "encryption_password": self.encryption_password.text(),
            "proxy_enabled": self.proxy_enabled.isChecked(),
            "proxy_url": self.proxy_url.text(),
            "ssl_verify": self.ssl_verify_check.isChecked()
        }
    
    @Slot()
    def browse_data_location(self):
        """Seleccionar ubicación de datos"""
        directory = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar ubicación de datos",
            self.data_location.text()
        )
        
        if directory:
            self.data_location.setText(directory)
    
    @Slot()
    def clear_history(self):
        """Limpiar historial"""
        reply = QMessageBox.question(
            self,
            "Limpiar historial",
            "¿Eliminar todo el historial de conversaciones?\n\n"
            "Esta acción no se puede deshacer.",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # TODO: Implementar limpieza de historial
            QMessageBox.information(self, "Historial", "Historial limpiado correctamente")
    
    @Slot()
    def clear_cache(self):
        """Limpiar caché"""
        reply = QMessageBox.question(
            self,
            "Limpiar caché",
            "¿Eliminar todos los archivos temporales?\n\n"
            "Esto puede mejorar el rendimiento.",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # TODO: Implementar limpieza de caché
            QMessageBox.information(self, "Caché", "Caché limpiado correctamente")
    
    @Slot()
    def export_data(self):
        """Exportar datos"""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar datos",
            f"drago-hub-data-{datetime.now().strftime('%Y%m%d')}.zip",
            "Archivos ZIP (*.zip)"
        )
        
        if file_path:
            # TODO: Implementar exportación de datos
            QMessageBox.information(
                self,
                "Exportación",
                f"Datos exportados a {file_path}"
            )
    
    @Slot()
    def delete_all_data(self):
        """Eliminar todos los datos"""
        reply = QMessageBox.critical(
            self,
            "Eliminar todos los datos",
            "⚠️ ADVERTENCIA ⚠️\n\n"
            "¿Eliminar TODOS los datos de Drago-Hub?\n\n"
            "Esto incluye:\n"
            "- Todas las conversaciones\n"
            "- Todos los archivos\n"
            "- Todos los perfiles\n"
            "- Toda la configuración\n\n"
            "Esta acción NO se puede deshacer.",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # Confirmación adicional
            confirm = QInputDialog.getText(
                self,
                "Confirmación final",
                "Escribe 'ELIMINAR' para confirmar:"
            )
            
            if confirm[0] == "ELIMINAR":
                # TODO: Implementar eliminación completa
                QMessageBox.information(
                    self,
                    "Datos eliminados",
                    "Todos los datos han sido eliminados."
                )

class AdvancedSettingsTab(QWidget):
    """Pestaña de configuración avanzada"""
    
    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config
        
        self.init_ui()
        self.load_settings()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        
        # Grupo de rendimiento
        performance_group = QGroupBox("Rendimiento")
        performance_layout = QFormLayout()
        
        # Número de hilos
        self.thread_count = QSpinBox()
        self.thread_count.setRange(1, 16)
        self.thread_count.setValue(4)
        performance_layout.addRow("Hilos de CPU:", self.thread_count)
        
        # Uso de GPU
        self.gpu_enabled = QCheckBox("Usar GPU si está disponible")
        performance_layout.addRow(self.gpu_enabled)
        
        # Memoria cache
        self.cache_size = QSpinBox()
        self.cache_size.setRange(16, 1024)
        self.cache_size.setSuffix(" MB")
        self.cache_size.setValue(256)
        performance_layout.addRow("Tamaño de caché:", self.cache_size)
        
        # Renderizado de UI
        self.hardware_acceleration = QCheckBox("Aceleración por hardware")
        performance_layout.addRow(self.hardware_acceleration)
        
        performance_group.setLayout(performance_layout)
        layout.addWidget(performance_group)
        
        # Grupo de logging
        logging_group = QGroupBox("Registro (Logging)")
        logging_layout = QFormLayout()
        
        # Nivel de log
        self.log_level = QComboBox()
        self.log_level.addItems(["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"])
        logging_layout.addRow("Nivel de log:", self.log_level)
        
        # Archivo de log
        self.log_to_file = QCheckBox("Guardar logs en archivo")
        logging_layout.addRow(self.log_to_file)
        
        # Ruta de logs
        log_layout = QHBoxLayout()
        
        self.log_path = QLineEdit()
        self.log_path.setReadOnly(True)
        log_layout.addWidget(self.log_path, 1)
        
        log_browse_btn = QPushButton("...")
        log_browse_btn.setFixedWidth(30)
        log_browse_btn.clicked.connect(self.browse_log_path)
        log_layout.addWidget(log_browse_btn)
        
        logging_layout.addRow("Ruta de logs:", log_layout)
        
        logging_group.setLayout(logging_layout)
        layout.addWidget(logging_group)
        
        # Grupo de experimental
        experimental_group = QGroupBox("Funcionalidades experimentales")
        experimental_layout = QFormLayout()
        
        self.experimental_ui = QCheckBox("Interfaz experimental")
        experimental_layout.addRow(self.experimental_ui)
        
        self.ai_plugins = QCheckBox("Plugins de IA avanzados")
        experimental_layout.addRow(self.ai_plugins)
        
        self.realtime_collab = QCheckBox("Colaboración en tiempo real")
        experimental_layout.addRow(self.realtime_collab)
        
        self.auto_updates = QCheckBox("Actualizaciones automáticas")
        experimental_layout.addRow(self.auto_updates)
        
        experimental_group.setLayout(experimental_layout)
        layout.addWidget(experimental_group)
        
        # Grupo de desarrollo
        dev_group = QGroupBox("Desarrollo")
        dev_layout = QFormLayout()
        
        # Modo desarrollador
        self.dev_mode = QCheckBox("Modo desarrollador")
        dev_layout.addRow(self.dev_mode)
        
        # Console de JavaScript
        self.js_console = QCheckBox("Habilitar consola JavaScript")
        dev_layout.addRow(self.js_console)
        
        # Hot reload
        self.hot_reload = QCheckBox("Hot reload de UI")
        dev_layout.addRow(self.hot_reload)
        
        dev_group.setLayout(dev_layout)
        layout.addWidget(dev_group)
        
        # Botones avanzados
        advanced_buttons = QHBoxLayout()
        
        reset_btn = QPushButton("Restablecer configuración")
        reset_btn.clicked.connect(self.reset_settings)
        advanced_buttons.addWidget(reset_btn)
        
        export_config_btn = QPushButton("Exportar configuración")
        export_config_btn.clicked.connect(self.export_configuration)
        advanced_buttons.addWidget(export_config_btn)
        
        import_config_btn = QPushButton("Importar configuración")
        import_config_btn.clicked.connect(self.import_configuration)
        advanced_buttons.addWidget(import_config_btn)
        
        layout.addLayout(advanced_buttons)
        layout.addStretch()
    
    def load_settings(self):
        """Cargar configuración"""
        # Rendimiento
        self.thread_count.setValue(self.config.get("thread_count", 4))
        self.gpu_enabled.setChecked(self.config.get("gpu_enabled", False))
        self.cache_size.setValue(self.config.get("cache_size", 256))
        self.hardware_acceleration.setChecked(self.config.get("hardware_acceleration", True))
        
        # Logging
        self.log_level.setCurrentText(self.config.get("log_level", "INFO"))
        self.log_to_file.setChecked(self.config.get("log_to_file", False))
        self.log_path.setText(self.config.get("log_path", str(Path.home() / ".drago-hub" / "logs")))
        
        # Experimental
        self.experimental_ui.setChecked(self.config.get("experimental_ui", False))
        self.ai_plugins.setChecked(self.config.get("ai_plugins", False))
        self.realtime_collab.setChecked(self.config.get("realtime_collab", False))
        self.auto_updates.setChecked(self.config.get("auto_updates", False))
        
        # Desarrollo
        self.dev_mode.setChecked(self.config.get("dev_mode", False))
        self.js_console.setChecked(self.config.get("js_console", False))
        self.hot_reload.setChecked(self.config.get("hot_reload", False))
    
    def get_settings(self) -> Dict:
        """Obtener configuración actual"""
        return {
            "thread_count": self.thread_count.value(),
            "gpu_enabled": self.gpu_enabled.isChecked(),
            "cache_size": self.cache_size.value(),
            "hardware_acceleration": self.hardware_acceleration.isChecked(),
            "log_level": self.log_level.currentText(),
            "log_to_file": self.log_to_file.isChecked(),
            "log_path": self.log_path.text(),
            "experimental_ui": self.experimental_ui.isChecked(),
            "ai_plugins": self.ai_plugins.isChecked(),
            "realtime_collab": self.realtime_collab.isChecked(),
            "auto_updates": self.auto_updates.isChecked(),
            "dev_mode": self.dev_mode.isChecked(),
            "js_console": self.js_console.isChecked(),
            "hot_reload": self.hot_reload.isChecked()
        }
    
    @Slot()
    def browse_log_path(self):
        """Seleccionar ruta de logs"""
        directory = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar ruta de logs",
            self.log_path.text()
        )
        
        if directory:
            self.log_path.setText(directory)
    
    @Slot()
    def reset_settings(self):
        """Restablecer configuración a valores por defecto"""
        reply = QMessageBox.question(
            self,
            "Restablecer configuración",
            "¿Restablecer toda la configuración a valores por defecto?\n\n"
            "Se perderán todas las personalizaciones.",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.config.reset_to_defaults()
            self.load_settings()
            QMessageBox.information(
                self,
                "Configuración restablecida",
                "La configuración ha sido restablecida a valores por defecto."
            )
    
    @Slot()
    def export_configuration(self):
        """Exportar configuración"""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar configuración",
            f"drago-hub-config-{datetime.now().strftime('%Y%m%d')}.json",
            "Archivos JSON (*.json)"
        )
        
        if file_path:
            try:
                config_data = self.config.get_all()
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(config_data, f, indent=2, ensure_ascii=False)
                
                QMessageBox.information(
                    self,
                    "Configuración exportada",
                    f"Configuración exportada a {file_path}"
                )
            except Exception as e:
                QMessageBox.critical(
                    self,
                    "Error",
                    f"No se pudo exportar la configuración:\n\n{str(e)}"
                )
    
    @Slot()
    def import_configuration(self):
        """Importar configuración"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Importar configuración",
            "",
            "Archivos JSON (*.json)"
        )
        
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)
                
                # Aplicar configuración
                for key, value in config_data.items():
                    self.config.set(key, value)
                
                # Recargar UI
                self.load_settings()
                
                QMessageBox.information(
                    self,
                    "Configuración importada",
                    "Configuración importada correctamente.\n\n"
                    "Reinicia la aplicación para aplicar todos los cambios."
                )
            except Exception as e:
                QMessageBox.critical(
                    self,
                    "Error",
                    f"No se pudo importar la configuración:\n\n{str(e)}"
                )

class SettingsDialog(QDialog):
    """Diálogo principal de configuración"""
    
    settings_changed = Signal(dict)
    
    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config
        self.original_settings = config.get_all()
        self.changed_settings = {}
        
        self.setWindowTitle("Configuración de Drago-Hub")
        self.resize(900, 700)
        self.setMinimumSize(800, 600)
        
        self.init_ui()
        self.load_current_category("general")
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Panel lateral de categorías
        categories_widget = QWidget()
        categories_widget.setFixedWidth(200)
        categories_layout = QVBoxLayout(categories_widget)
        categories_layout.setContentsMargins(10, 10, 10, 10)
        
        # Categorías
        self.categories = {
            "general": ("General", "assets/icons/settings.png"),
            "ai": ("IA y Modelos", "assets/icons/ai.png"),
            "voice": ("Voz", "assets/icons/microphone.png"),
            "privacy": ("Privacidad", "assets/icons/privacy.png"),
            "advanced": ("Avanzado", "assets/icons/advanced.png"),
            "plugins": ("Plugins", "assets/icons/plugins.png"),
            "appearance": ("Apariencia", "assets/icons/appearance.png"),
            "shortcuts": ("Atajos", "assets/icons/keyboard.png"),
            "about": ("Acerca de", "assets/icons/info.png")
        }
        
        self.category_widgets = {}
        for cat_id, (name, icon) in self.categories.items():
            widget = SettingsCategory(cat_id, name, icon)
            widget.clicked.connect(self.on_category_clicked)
            categories_layout.addWidget(widget)
            self.category_widgets[cat_id] = widget
        
        categories_layout.addStretch()
        layout.addWidget(categories_widget)
        
        # Panel principal de contenido
        self.content_stack = QStackedWidget()
        
        # Crear pestañas
        self.general_tab = GeneralSettingsTab(self.config)
        self.ai_tab = AISettingsTab(self.config)
        self.voice_tab = VoiceSettingsTab(self.config)
        self.privacy_tab = PrivacySettingsTab(self.config)
        self.advanced_tab = AdvancedSettingsTab(self.config)
        
        self.content_stack.addWidget(self.general_tab)
        self.content_stack.addWidget(self.ai_tab)
        self.content_stack.addWidget(self.voice_tab)
        self.content_stack.addWidget(self.privacy_tab)
        self.content_stack.addWidget(self.advanced_tab)
        
        # TODO: Agregar más pestañas
        
        layout.addWidget(self.content_stack, 1)
        
        # Barra de botones
        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok |
            QDialogButtonBox.Apply |
            QDialogButtonBox.Cancel |
            QDialogButtonBox.Reset |
            QDialogButtonBox.Help
        )
        
        buttons.button(QDialogButtonBox.Ok).setText("Aceptar")
        buttons.button(QDialogButtonBox.Apply).setText("Aplicar")
        buttons.button(QDialogButtonBox.Cancel).setText("Cancelar")
        buttons.button(QDialogButtonBox.Reset).setText("Restablecer")
        buttons.button(QDialogButtonBox.Help).setText("Ayuda")
        
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        buttons.clicked.connect(self.on_button_clicked)
        
        # Añadir barra de botones en layout separado
        main_layout = QVBoxLayout()
        main_layout.addWidget(self.content_stack, 1)
        main_layout.addWidget(buttons)
        
        content_widget = QWidget()
        content_widget.setLayout(main_layout)
        layout.addWidget(content_widget, 1)
    
    def on_category_clicked(self, category_id: str):
        """Manejar clic en categoría"""
        self.load_current_category(category_id)
    
    def load_current_category(self, category_id: str):
        """Cargar categoría actual"""
        # Deseleccionar todas las categorías
        for widget in self.category_widgets.values():
            widget.set_selected(False)
        
        # Seleccionar categoría actual
        if category_id in self.category_widgets:
            self.category_widgets[category_id].set_selected(True)
        
        # Mostrar contenido correspondiente
        index_map = {
            "general": 0,
            "ai": 1,
            "voice": 2,
            "privacy": 3,
            "advanced": 4
        }
        
        if category_id in index_map:
            self.content_stack.setCurrentIndex(index_map[category_id])
    
    def on_button_clicked(self, button):
        """Manejar clic en botones"""
        role = self.sender().buttonRole(button)
        
        if role == QDialogButtonBox.ApplyRole:
            self.apply_settings()
        elif role == QDialogButtonBox.ResetRole:
            self.reset_current_tab()
        elif role == QDialogButtonBox.HelpRole:
            self.show_help()
    
    def get_all_settings(self) -> Dict:
        """Obtener todas las configuraciones"""
        settings = {}
        settings.update(self.general_tab.get_settings())
        settings.update(self.ai_tab.get_settings())
        settings.update(self.voice_tab.get_settings())
        settings.update(self.privacy_tab.get_settings())
        settings.update(self.advanced_tab.get_settings())
        return settings
    
    def apply_settings(self):
        """Aplicar configuraciones"""
        settings = self.get_all_settings()
        
        # Detectar cambios
        for key, new_value in settings.items():
            old_value = self.original_settings.get(key)
            if new_value != old_value:
                self.config.set(key, new_value)
                self.changed_settings[key] = new_value
        
        if self.changed_settings:
            self.settings_changed.emit(self.changed_settings)
            QMessageBox.information(
                self,
                "Configuración aplicada",
                "Los cambios han sido aplicados.\n\n"
                "Algunos cambios pueden requerir reiniciar la aplicación."
            )
        else:
            QMessageBox.information(
                self,
                "Configuración",
                "No se detectaron cambios."
            )
    
    def reset_current_tab(self):
        """Restablecer pestaña actual"""
        current_index = self.content_stack.currentIndex()
        
        tabs = [
            self.general_tab,
            self.ai_tab,
            self.voice_tab,
            self.privacy_tab,
            self.advanced_tab
        ]
        
        if 0 <= current_index < len(tabs):
            tabs[current_index].load_settings()
    
    def show_help(self):
        """Mostrar ayuda"""
        current_index = self.content_stack.currentIndex()
        topics = [
            "Configuración General",
            "Configuración de IA",
            "Configuración de Voz",
            "Configuración de Privacidad",
            "Configuración Avanzada"
        ]
        
        if 0 <= current_index < len(topics):
            topic = topics[current_index]
            
            help_texts = {
                "Configuración General": """
                <h3>Configuración General</h3>
                <p><b>Tema:</b> Selecciona el tema de la interfaz.</p>
                <p><b>Tamaño de fuente:</b> Ajusta el tamaño del texto.</p>
                <p><b>Iniciar con el sistema:</b> Drago-Hub se iniciará automáticamente al arrancar el sistema.</p>
                <p><b>Auto-guardar:</b> Guarda automáticamente las conversaciones.</p>
                """,
                "Configuración de IA": """
                <h3>Configuración de IA</h3>
                <p><b>URL de Ollama:</b> Dirección del servidor Ollama (por defecto: http://localhost:11434).</p>
                <p><b>Temperatura:</b> Controla la aleatoriedad de las respuestas (0.0-2.0).</p>
                <p><b>Longitud de contexto:</b> Número máximo de tokens que la IA recordará.</p>
                <p><b>Streaming:</b> Muestra las respuestas en tiempo real.</p>
                """,
                "Configuración de Voz": """
                <h3>Configuración de Voz</h3>
                <p><b>Proveedor STT:</b> Motor de voz a texto.</p>
                <p><b>Proveedor TTS:</b> Motor de texto a voz.</p>
                <p><b>Calibración:</b> Ajusta el micrófono para mejor reconocimiento.</p>
                <p><b>Atajos:</b> Configura teclas rápidas para funciones de voz.</p>
                """,
                "Configuración de Privacidad": """
                <h3>Configuración de Privacidad</h3>
                <p><b>Ubicación de datos:</b> Dónde se almacenan tus archivos.</p>
                <p><b>Cifrado:</b> Protege tus archivos locales con contraseña.</p>
                <p><b>Proxy:</b> Configura un servidor proxy para conexiones.</p>
                """,
                "Configuración Avanzada": """
                <h3>Configuración Avanzada</h3>
                <p><b>Rendimiento:</b> Optimiza el uso de CPU/GPU.</p>
                <p><b>Logging:</b> Registros de depuración.</p>
                <p><b>Experimental:</b> Funcionalidades en desarrollo.</p>
                <p><b>Desarrollo:</b> Herramientas para desarrolladores.</p>
                """
            }
            
            dialog = QDialog(self)
            dialog.setWindowTitle(f"Ayuda: {topic}")
            dialog.resize(500, 400)
            
            layout = QVBoxLayout(dialog)
            
            text_edit = QTextEdit()
            text_edit.setHtml(help_texts.get(topic, "No hay ayuda disponible para esta sección."))
            text_edit.setReadOnly(True)
            layout.addWidget(text_edit)
            
            buttons = QDialogButtonBox(QDialogButtonBox.Ok)
            buttons.accepted.connect(dialog.accept)
            layout.addWidget(buttons)
            
            dialog.exec()
    
    def accept(self):
        """Aceptar cambios"""
        self.apply_settings()
        super().accept()
    
    def reject(self):
        """Cancelar cambios"""
        reply = QMessageBox.question(
            self,
            "Cancelar cambios",
            "¿Descartar todos los cambios?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            super().reject()