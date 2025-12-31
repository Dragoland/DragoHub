# utils/voice_command_processor.py
"""
VoiceCommandProcessor - Procesa comandos de voz y los convierte en acciones.
"""

import threading
import queue
import time
from typing import Dict, Callable, Optional
import speech_recognition as sr
from PySide6.QtCore import QObject, Signal, QThread

class VoiceCommandWorker(QThread):
    """Worker para procesamiento de comandos de voz en segundo plano."""
    
    command_received = Signal(str)
    error_occurred = Signal(str)
    status_changed = Signal(str)
    
    def __init__(self, language: str = "es-ES"):
        super().__init__()
        self.language = language
        self.running = False
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        self.command_queue = queue.Queue()
        
        # Ajustar para ruido ambiente
        with self.microphone as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=1)
    
    def run(self):
        """Ejecuta el loop principal de reconocimiento de voz."""
        self.running = True
        self.status_changed.emit("Escuchando...")
        
        while self.running:
            try:
                with self.microphone as source:
                    audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=5)
                
                # Reconocer usando Google Speech Recognition
                text = self.recognizer.recognize_google(audio, language=self.language)
                if text:
                    self.command_received.emit(text)
                    
            except sr.WaitTimeoutError:
                continue
            except sr.UnknownValueError:
                self.error_occurred.emit("No se pudo entender el audio")
            except sr.RequestError as e:
                self.error_occurred.emit(f"Error en el servicio de reconocimiento: {e}")
            except Exception as e:
                self.error_occurred.emit(f"Error inesperado: {e}")
    
    def stop(self):
        """Detiene el worker."""
        self.running = False
        self.status_changed.emit("Detenido")

class VoiceCommandProcessor(QObject):
    """Procesa comandos de voz y ejecuta acciones asociadas."""
    
    command_processed = Signal(str, str)  # comando, acción
    
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.language = config.get("voice_language", "es-ES")
        self.commands: Dict[str, Callable] = {}
        self.worker: Optional[VoiceCommandWorker] = None
        
        # Comandos por defecto
        self.register_default_commands()
    
    def register_default_commands(self):
        """Registra comandos por defecto."""
        default_commands = {
            "nueva conversación": "new_conversation",
            "abrir configuración": "open_settings",
            "detener voz": "stop_voice",
            "capturar pantalla": "capture_screen",
            "buscar en internet": "web_search",
            "activar visión": "enable_vision",
            "desactivar visión": "disable_vision",
        }
        
        for command, action in default_commands.items():
            self.register_command(command, action)
    
    def register_command(self, command: str, action: str):
        """Registra un nuevo comando de voz."""
        self.commands[command.lower()] = action
    
    def start_listening(self):
        """Inicia el reconocimiento de voz en segundo plano."""
        if self.worker is None or not self.worker.isRunning():
            self.worker = VoiceCommandWorker(self.language)
            self.worker.command_received.connect(self.process_command)
            self.worker.error_occurred.connect(self.on_error)
            self.worker.status_changed.connect(self.on_status_changed)
            self.worker.start()
    
    def stop_listening(self):
        """Detiene el reconocimiento de voz."""
        if self.worker:
            self.worker.stop()
            self.worker.wait()
    
    def process_command(self, text: str):
        """Procesa el texto reconocido y ejecuta la acción correspondiente."""
        text_lower = text.lower()
        
        # Buscar coincidencias exactas o parciales
        for command, action in self.commands.items():
            if command in text_lower:
                self.command_processed.emit(text, action)
                break
    
    def on_error(self, error_msg: str):
        """Maneja errores del reconocimiento de voz."""
        print(f"Error en reconocimiento de voz: {error_msg}")
    
    def on_status_changed(self, status: str):
        """Maneja cambios de estado."""
        print(f"Estado de voz: {status}")