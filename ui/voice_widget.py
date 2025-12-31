#!/usr/bin/env python3
"""
Drago-Hub - Widget de Voz (STT/TTS)
"""

import asyncio
import wave
import audioop
from datetime import datetime
from typing import Optional, List, Dict
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QSlider, QComboBox, QProgressBar,
    QGroupBox, QFormLayout, QTextEdit, QFrame,
    QScrollArea, QCheckBox, QSpinBox, QListWidget,
    QListWidgetItem, QMessageBox, QInputDialog,
    QSplitter, QSizePolicy, QFileDialog
)
from PySide6.QtCore import (
    Qt, Signal, Slot, QTimer, QThread, pyqtSignal,
    QSize, QUrl, QPoint, QPropertyAnimation,
    QEasingCurve, QByteArray, QBuffer
)
from PySide6.QtGui import (
    QIcon, QFont, QColor, QPainter, QBrush,
    QPen, QLinearGradient, QDesktopServices,
    QTextCursor, QPixmap
)
from PySide6.QtMultimedia import (
    QAudioInput, QAudioOutput, QAudioFormat,
    QMediaDevices, QAudioDevice, QAudioSource
)

from core.voice_processor import VoiceProcessor, STTResult
from config import ConfigManager

class VoiceVisualizer(QFrame):
    """Visualizador de audio en tiempo real"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(80)
        self.setMaximumHeight(120)
        
        self.audio_data = []
        self.max_samples = 100
        self.is_listening = False
        self.is_speaking = False
        
        self.setStyleSheet("""
            QFrame {
                background: #1e1e1e;
                border: 1px solid #3e3e42;
                border-radius: 5px;
            }
        """)
    
    def add_audio_sample(self, sample: float):
        """Añadir muestra de audio"""
        self.audio_data.append(sample)
        if len(self.audio_data) > self.max_samples:
            self.audio_data.pop(0)
        self.update()
    
    def clear(self):
        """Limpiar visualizador"""
        self.audio_data.clear()
        self.update()
    
    def set_listening(self, listening: bool):
        """Establecer estado de escucha"""
        self.is_listening = listening
        self.update()
    
    def set_speaking(self, speaking: bool):
        """Establecer estado de habla"""
        self.is_speaking = speaking
        self.update()
    
    def paintEvent(self, event):
        """Dibujar visualizador"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Fondo
        painter.fillRect(self.rect(), QColor("#1e1e1e"))
        
        if not self.audio_data:
            # Mostrar mensaje cuando no hay audio
            painter.setPen(QColor("#888"))
            painter.drawText(self.rect(), Qt.AlignCenter, "En espera...")
            return
        
        # Configurar colores según estado
        if self.is_listening:
            gradient = QLinearGradient(0, 0, self.width(), 0)
            gradient.setColorAt(0, QColor("#007acc"))
            gradient.setColorAt(1, QColor("#4CAF50"))
            pen = QPen(gradient, 2)
        elif self.is_speaking:
            gradient = QLinearGradient(0, 0, self.width(), 0)
            gradient.setColorAt(0, QColor("#FF9800"))
            gradient.setColorAt(1, QColor("#F44336"))
            pen = QPen(gradient, 2)
        else:
            pen = QPen(QColor("#007acc"), 2)
        
        painter.setPen(pen)
        
        # Dibujar onda de audio
        width = self.width()
        height = self.height()
        
        # Normalizar datos
        if self.audio_data:
            max_val = max(abs(s) for s in self.audio_data)
            if max_val > 0:
                normalized = [s / max_val for s in self.audio_data]
            else:
                normalized = self.audio_data
        else:
            normalized = []
        
        # Dibujar línea central
        painter.setPen(QPen(QColor("#444"), 1))
        painter.drawLine(0, height // 2, width, height // 2)
        
        # Dibujar onda
        if normalized:
            step = width / len(normalized)
            
            # Línea suavizada
            painter.setPen(pen)
            
            for i in range(len(normalized) - 1):
                x1 = i * step
                y1 = height // 2 - normalized[i] * (height // 2 - 10)
                x2 = (i + 1) * step
                y2 = height // 2 - normalized[i + 1] * (height // 2 - 10)
                
                painter.drawLine(int(x1), int(y1), int(x2), int(y2))
            
            # Puntos de muestra
            painter.setBrush(QBrush(QColor("#007acc")))
            for i, val in enumerate(normalized):
                if i % 5 == 0:  # Mostrar cada 5 puntos
                    x = i * step
                    y = height // 2 - val * (height // 2 - 10)
                    painter.drawEllipse(QPoint(int(x), int(y)), 3, 3)
        
        # Indicador de estado
        if self.is_listening:
            painter.setPen(QPen(QColor("#4CAF50"), 2))
            painter.setBrush(QBrush(QColor(76, 175, 80, 50)))
            painter.drawEllipse(10, 10, 10, 10)
            
            painter.setPen(QPen(QColor("#4CAF50")))
            painter.drawText(30, 20, "ESCUCHANDO...")
        
        elif self.is_speaking:
            painter.setPen(QPen(QColor("#FF9800"), 2))
            painter.setBrush(QBrush(QColor(255, 152, 0, 50)))
            painter.drawEllipse(10, 10, 10, 10)
            
            painter.setPen(QPen(QColor("#FF9800")))
            painter.drawText(30, 20, "HABLANDO...")

class VoiceMessageWidget(QFrame):
    """Widget de mensaje de voz"""
    
    def __init__(self, text: str, is_user: bool = True, parent=None):
        super().__init__(parent)
        self.text = text
        self.is_user = is_user
        
        self.setObjectName("voiceMessage")
        self.setStyleSheet("""
            QFrame#voiceMessage {
                background: #2d2d30;
                border: 1px solid #3e3e42;
                border-radius: 10px;
                padding: 10px;
                margin: 5px;
            }
        """)
        
        self.init_ui()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        
        # Cabecera
        header_layout = QHBoxLayout()
        
        icon_label = QLabel("🎤" if self.is_user else "🤖")
        header_layout.addWidget(icon_label)
        
        role_label = QLabel("Tú" if self.is_user else "Drago-Hub")
        role_label.setStyleSheet("font-weight: bold;")
        header_layout.addWidget(role_label)
        
        time_label = QLabel(datetime.now().strftime("%H:%M"))
        time_label.setStyleSheet("color: #888;")
        header_layout.addWidget(time_label)
        
        header_layout.addStretch()
        layout.addLayout(header_layout)
        
        # Texto
        text_label = QLabel(self.text)
        text_label.setWordWrap(True)
        text_label.setStyleSheet("margin-top: 5px;")
        layout.addWidget(text_label)
        
        # Botones de acción
        self.create_action_buttons(layout)
    
    def create_action_buttons(self, layout: QVBoxLayout):
        """Crear botones de acción"""
        button_layout = QHBoxLayout()
        
        # Botón reproducir
        play_btn = QPushButton("▶ Reproducir")
        play_btn.setIcon(QIcon("assets/icons/play.png"))
        play_btn.setStyleSheet("""
            QPushButton {
                background: #007acc;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 3px 8px;
                font-size: 11px;
            }
            QPushButton:hover {
                background: #005a9e;
            }
        """)
        play_btn.clicked.connect(self.play_audio)
        button_layout.addWidget(play_btn)
        
        # Botón copiar
        copy_btn = QPushButton("Copiar")
        copy_btn.setIcon(QIcon("assets/icons/copy.png"))
        copy_btn.setStyleSheet("""
            QPushButton {
                background: #555;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 3px 8px;
                font-size: 11px;
            }
            QPushButton:hover {
                background: #666;
            }
        """)
        copy_btn.clicked.connect(self.copy_text)
        button_layout.addWidget(copy_btn)
        
        button_layout.addStretch()
        layout.addLayout(button_layout)
    
    @Slot()
    def play_audio(self):
        """Reproducir audio del mensaje"""
        # TODO: Implementar reproducción de audio
        pass
    
    @Slot()
    def copy_text(self):
        """Copiar texto del mensaje"""
        from PySide6.QtGui import QClipboard
        clipboard = QClipboard()
        clipboard.setText(self.text)

class VoiceWidget(QWidget):
    """Widget principal de voz"""
    
    voice_input_received = Signal(str)
    voice_output_started = Signal()
    voice_output_finished = Signal()
    listening_state_changed = Signal(bool)
    
    def __init__(self, config: ConfigManager, voice_processor: VoiceProcessor, parent=None):
        super().__init__(parent)
        
        self.config = config
        self.voice_processor = voice_processor
        self.is_listening = False
        self.is_speaking = False
        self.audio_data = []
        
        self.init_ui()
        self.init_audio()
        self.load_settings()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        
        # Visualizador de audio
        self.visualizer = VoiceVisualizer()
        layout.addWidget(self.visualizer)
        
        # Controles principales
        self.create_main_controls(layout)
        
        # Historial de voz
        self.create_voice_history(layout)
        
        # Configuración rápida
        self.create_quick_settings(layout)
        
        # Conectar señales
        self.voice_processor.listening_started.connect(self.on_listening_started)
        self.voice_processor.listening_stopped.connect(self.on_listening_stopped)
        self.voice_processor.text_received.connect(self.on_text_received)
        self.voice_processor.speaking_started.connect(self.on_speaking_started)
        self.voice_processor.speaking_finished.connect(self.on_speaking_finished)
    
    def create_main_controls(self, layout: QVBoxLayout):
        """Crear controles principales"""
        controls_group = QGroupBox("Controles de voz")
        controls_layout = QVBoxLayout()
        
        # Botón principal de voz
        self.voice_button = QPushButton()
        self.voice_button.setIcon(QIcon("assets/icons/microphone.png"))
        self.voice_button.setIconSize(QSize(48, 48))
        self.voice_button.setCheckable(True)
        self.voice_button.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #f44336, stop:1 #d32f2f);
                border: none;
                border-radius: 40px;
                padding: 20px;
                min-width: 80px;
                min-height: 80px;
            }
            QPushButton:checked {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #4CAF50, stop:1 #388E3C);
                border: 3px solid #81C784;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #e53935, stop:1 #c62828);
            }
            QPushButton:checked:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #43A047, stop:1 #2E7D32);
            }
        """)
        self.voice_button.toggled.connect(self.toggle_listening)
        self.voice_button.setToolTip("Pulsa para hablar (Ctrl+Shift+V)")
        
        controls_layout.addWidget(self.voice_button, 0, Qt.AlignCenter)
        
        # Indicador de estado
        self.status_label = QLabel("Listo para escuchar")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("""
            QLabel {
                color: #888;
                font-style: italic;
                margin-top: 10px;
            }
        """)
        controls_layout.addWidget(self.status_label)
        
        # Controles secundarios
        secondary_layout = QHBoxLayout()
        
        # Botón silencio
        self.mute_button = QPushButton("Silenciar")
        self.mute_button.setIcon(QIcon("assets/icons/mute.png"))
        self.mute_button.setCheckable(True)
        self.mute_button.toggled.connect(self.toggle_mute)
        secondary_layout.addWidget(self.mute_button)
        
        # Botón pausa
        self.pause_button = QPushButton("Pausar")
        self.pause_button.setIcon(QIcon("assets/icons/pause.png"))
        self.pause_button.setCheckable(True)
        self.pause_button.toggled.connect(self.toggle_pause)
        secondary_layout.addWidget(self.pause_button)
        
        # Selector de idioma
        self.language_combo = QComboBox()
        self.language_combo.addItems(["Español", "English", "Français"])
        self.language_combo.currentTextChanged.connect(self.change_language)
        secondary_layout.addWidget(self.language_combo)
        
        controls_layout.addLayout(secondary_layout)
        controls_group.setLayout(controls_layout)
        layout.addWidget(controls_group)
    
    def create_voice_history(self, layout: QVBoxLayout):
        """Crear historial de voz"""
        history_group = QGroupBox("Historial de voz")
        history_layout = QVBoxLayout()
        
        # Área de scroll
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        
        self.history_widget = QWidget()
        self.history_layout = QVBoxLayout(self.history_widget)
        self.history_layout.addStretch()
        
        scroll_area.setWidget(self.history_widget)
        history_layout.addWidget(scroll_area)
        
        # Controles de historial
        history_controls = QHBoxLayout()
        
        clear_btn = QPushButton("Limpiar historial")
        clear_btn.clicked.connect(self.clear_history)
        history_controls.addWidget(clear_btn)
        
        save_btn = QPushButton("Guardar conversación")
        save_btn.clicked.connect(self.save_conversation)
        history_controls.addWidget(save_btn)
        
        history_controls.addStretch()
        
        history_layout.addLayout(history_controls)
        history_group.setLayout(history_layout)
        layout.addWidget(history_group)
    
    def create_quick_settings(self, layout: QVBoxLayout):
        """Crear configuración rápida"""
        settings_group = QGroupBox("Configuración rápida")
        settings_layout = QFormLayout()
        
        # Sensibilidad
        self.sensitivity_slider = QSlider(Qt.Horizontal)
        self.sensitivity_slider.setRange(1, 100)
        self.sensitivity_slider.setValue(50)
        self.sensitivity_slider.valueChanged.connect(self.change_sensitivity)
        settings_layout.addRow("Sensibilidad:", self.sensitivity_slider)
        
        # Velocidad de habla
        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setRange(50, 300)
        self.speed_slider.setValue(150)
        self.speed_slider.valueChanged.connect(self.change_speed)
        settings_layout.addRow("Velocidad:", self.speed_slider)
        
        # Volumen
        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(80)
        self.volume_slider.valueChanged.connect(self.change_volume)
        settings_layout.addRow("Volumen:", self.volume_slider)
        
        settings_group.setLayout(settings_layout)
        layout.addWidget(settings_group)
    
    def init_audio(self):
        """Inicializar audio"""
        self.audio_format = QAudioFormat()
        self.audio_format.setSampleRate(16000)
        self.audio_format.setChannelCount(1)
        self.audio_format.setSampleFormat(QAudioFormat.Int16)
        
        # Obtener dispositivos de audio
        input_devices = QMediaDevices.audioInputs()
        output_devices = QMediaDevices.audioOutputs()
        
        if input_devices:
            self.input_device = input_devices[0]
        if output_devices:
            self.output_device = output_devices[0]
    
    def load_settings(self):
        """Cargar configuración"""
        # Cargar configuración del procesador de voz
        pass
    
    # ====================
    # MÉTODOS PRINCIPALES
    # ====================
    
    def toggle_listening(self, enabled: bool):
        """Alternar estado de escucha"""
        if enabled:
            self.start_listening()
        else:
            self.stop_listening()
    
    def start_listening(self):
        """Iniciar escucha"""
        try:
            self.voice_processor.start_listening()
            self.is_listening = True
            self.visualizer.set_listening(True)
            self.status_label.setText("Escuchando... Habla ahora")
            self.status_label.setStyleSheet("color: #4CAF50; font-weight: bold;")
            
            # Animación del botón
            self.animate_button(self.voice_button, True)
            
            self.listening_state_changed.emit(True)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo iniciar la escucha: {e}")
            self.voice_button.setChecked(False)
    
    def stop_listening(self):
        """Detener escucha"""
        try:
            self.voice_processor.stop_listening()
            self.is_listening = False
            self.visualizer.set_listening(False)
            self.status_label.setText("Listo para escuchar")
            self.status_label.setStyleSheet("color: #888;")
            
            # Detener animación
            self.animate_button(self.voice_button, False)
            
            self.listening_state_changed.emit(False)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo detener la escucha: {e}")
    
    def speak_text(self, text: str):
        """Hablar texto"""
        try:
            self.voice_processor.speak(text)
            self.visualizer.set_speaking(True)
            self.status_label.setText("Hablando...")
            self.status_label.setStyleSheet("color: #FF9800; font-weight: bold;")
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo reproducir el audio: {e}")
    
    def add_voice_message(self, text: str, is_user: bool = True):
        """Añadir mensaje de voz al historial"""
        message = VoiceMessageWidget(text, is_user)
        self.history_layout.insertWidget(
            self.history_layout.count() - 1,
            message
        )
        
        # Desplazar al final
        scroll_area = self.history_widget.parent().parent()
        if isinstance(scroll_area, QScrollArea):
            scroll_area.verticalScrollBar().setValue(
                scroll_area.verticalScrollBar().maximum()
            )
    
    # ====================
    # ANIMACIONES
    # ====================
    
    def animate_button(self, button: QPushButton, animate: bool):
        """Animar botón"""
        if animate:
            animation = QPropertyAnimation(button, b"geometry")
            animation.setDuration(500)
            animation.setLoopCount(-1)  # Infinito
            animation.setStartValue(button.geometry())
            animation.setEndValue(button.geometry().adjusted(-2, -2, 2, 2))
            animation.setEasingCurve(QEasingCurve.InOutSine)
            self.button_animation = animation
            animation.start()
        elif hasattr(self, 'button_animation'):
            self.button_animation.stop()
            button.setGeometry(button.geometry())
    
    # ====================
    # CONFIGURACIÓN
    # ====================
    
    def show_settings(self):
        """Mostrar configuración completa"""
        # TODO: Abrir diálogo de configuración de voz
        pass
    
    def change_language(self, language: str):
        """Cambiar idioma"""
        self.voice_processor.set_language(language.lower())
        self.config.set("voice_language", language)
    
    def change_sensitivity(self, value: int):
        """Cambiar sensibilidad"""
        self.voice_processor.set_sensitivity(value / 100.0)
        self.config.set("voice_sensitivity", value)
    
    def change_speed(self, value: int):
        """Cambiar velocidad de habla"""
        self.voice_processor.set_speech_rate(value)
        self.config.set("voice_speed", value)
    
    def change_volume(self, value: int):
        """Cambiar volumen"""
        self.voice_processor.set_volume(value / 100.0)
        self.config.set("voice_volume", value)
    
    def toggle_mute(self, muted: bool):
        """Alternar silencio"""
        self.voice_processor.set_muted(muted)
        if muted:
            self.volume_slider.setEnabled(False)
        else:
            self.volume_slider.setEnabled(True)
    
    def toggle_pause(self, paused: bool):
        """Alternar pausa"""
        self.voice_processor.set_paused(paused)
    
    # ====================
    # HISTORIAL
    # ====================
    
    def clear_history(self):
        """Limpiar historial"""
        reply = QMessageBox.question(
            self,
            "Limpiar historial",
            "¿Eliminar todo el historial de voz?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            while self.history_layout.count() > 1:
                item = self.history_layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
    
    def save_conversation(self):
        """Guardar conversación"""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar conversación de voz",
            f"conversacion_voz_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
            "Archivos de texto (*.txt);;Archivos JSON (*.json)"
        )
        
        if file_path:
            try:
                # TODO: Guardar conversación completa
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write("Conversación de voz - Drago-Hub\n")
                    f.write("=" * 50 + "\n\n")
                
                QMessageBox.information(
                    self,
                    "Conversación guardada",
                    f"Conversación guardada en {file_path}"
                )
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudo guardar: {e}")
    
    # ====================
    # SLOTS
    # ====================
    
    @Slot()
    def on_listening_started(self):
        """Manejar inicio de escucha"""
        self.visualizer.set_listening(True)
        self.status_label.setText("Escuchando...")
    
    @Slot()
    def on_listening_stopped(self):
        """Manejar fin de escucha"""
        self.visualizer.set_listening(False)
        self.status_label.setText("Listo para escuchar")
    
    @Slot(STTResult)
    def on_text_received(self, result: STTResult):
        """Manejar texto reconocido"""
        if result.text:
            self.add_voice_message(result.text, is_user=True)
            self.voice_input_received.emit(result.text)
            
            # Actualizar estado
            self.status_label.setText(f"Reconocido: {result.text[:50]}...")
            self.status_label.setStyleSheet("color: #4CAF50;")
            
            # Feedback de audio
            if result.confidence > 0.7:
                self.voice_processor.play_sound("success")
            else:
                self.voice_processor.play_sound("warning")
    
    @Slot()
    def on_speaking_started(self):
        """Manejar inicio de habla"""
        self.is_speaking = True
        self.visualizer.set_speaking(True)
        self.voice_output_started.emit()
    
    @Slot()
    def on_speaking_finished(self):
        """Manejar fin de habla"""
        self.is_speaking = False
        self.visualizer.set_speaking(False)
        self.voice_output_finished.emit()
    
    @Slot(float)
    def on_audio_sample(self, sample: float):
        """Manejar muestra de audio"""
        self.visualizer.add_audio_sample(sample)