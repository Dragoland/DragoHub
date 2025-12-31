import speech_recognition as sr
import pyttsx3
import queue
import threading
import time
import os
from typing import Optional, Callable, Dict, Any
from PySide6.QtCore import QObject, Signal, Slot, QThread, QTimer
import whisper
import numpy as np

class VoiceManager(QObject):
    """Gestor de voz para STT y TTS"""
    
    # Señales
    speech_detected = Signal()                    # Se detectó voz
    speech_processing = Signal()                  # Procesando voz
    speech_transcribed = Signal(str)              # Texto transcrito
    speech_error = Signal(str)                    # Error en transcripción
    tts_started = Signal()                        # TTS comenzó
    tts_finished = Signal()                       # TTS terminó
    tts_error = Signal(str)                       # Error en TTS
    
    def __init__(self):
        super().__init__()
        
        # Configuración por defecto
        self.language = "es-ES"
        self.energy_threshold = 1000  # Umbral de energía para detección de voz
        self.pause_threshold = 0.8    # Segundos de silencio para considerar fin de frase
        self.phrase_time_limit = 10   # Límite máximo de grabación
        
        # Inicializar reconocedor
        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = self.energy_threshold
        self.recognizer.pause_threshold = self.pause_threshold
        self.recognizer.dynamic_energy_threshold = True
        
        # Inicializar síntesis de voz
        self.tts_engine = None
        self.init_tts()
        
        # Estado
        self.is_listening = False
        self.is_speaking = False
        self.audio_queue = queue.Queue()
        
        # Whisper para transcripción local (opcional)
        self.whisper_model = None
        self.use_whisper = False
        
        # Hilo de escucha
        self.listening_thread = None
        self.stop_listening_flag = False
    
    def init_tts(self):
        """Inicializar motor de texto a voz"""
        try:
            self.tts_engine = pyttsx3.init()
            
            # Configurar propiedades
            voices = self.tts_engine.getProperty('voices')
            
            # Buscar voces en español
            spanish_voices = []
            for voice in voices:
                if 'spanish' in voice.name.lower() or 'español' in voice.name.lower() or 'es-' in voice.id.lower():
                    spanish_voices.append(voice)
            
            if spanish_voices:
                self.tts_engine.setProperty('voice', spanish_voices[0].id)
            
            # Configurar velocidad (valores típicos: 100-200)
            self.tts_engine.setProperty('rate', 150)
            
            # Configurar volumen (0.0 a 1.0)
            self.tts_engine.setProperty('volume', 0.9)
            
            # Conectar eventos
            self.tts_engine.connect('started-utterance', self.on_tts_started)
            self.tts_engine.connect('finished-utterance', self.on_tts_finished)
            
        except Exception as e:
            print(f"Error inicializando TTS: {e}")
            self.tts_engine = None
    
    def set_language(self, language: str):
        """Establecer idioma para reconocimiento de voz"""
        self.language = language
        
        # Actualizar TTS si es posible
        if self.tts_engine:
            try:
                voices = self.tts_engine.getProperty('voices')
                for voice in voices:
                    if language.lower() in voice.id.lower():
                        self.tts_engine.setProperty('voice', voice.id)
                        break
            except:
                pass
    
    # ============================================================
    # RECONOCIMIENTO DE VOZ (STT)
    # ============================================================
    
    def start_listening(self):
        """Comenzar a escuchar en segundo plano"""
        if self.is_listening:
            return
        
        self.is_listening = True
        self.stop_listening_flag = False
        
        # Iniciar hilo de escucha
        self.listening_thread = threading.Thread(target=self._listening_loop, daemon=True)
        self.listening_thread.start()
    
    def stop_listening(self):
        """Dejar de escuchar"""
        self.stop_listening_flag = True
        self.is_listening = False
        
        if self.listening_thread:
            self.listening_thread.join(timeout=2)
            self.listening_thread = None
    
    def _listening_loop(self):
        """Bucle principal de escucha"""
        with sr.Microphone() as source:
            # Ajustar para ruido ambiente
            self.recognizer.adjust_for_ambient_noise(source, duration=1)
            
            while not self.stop_listening_flag:
                try:
                    # Escuchar audio
                    audio = self.recognizer.listen(
                        source, 
                        phrase_time_limit=self.phrase_time_limit,
                        timeout=1
                    )
                    
                    # Procesar audio
                    self.speech_processing.emit()
                    text = self._transcribe_audio(audio)
                    
                    if text:
                        self.speech_transcribed.emit(text)
                    
                except sr.WaitTimeoutError:
                    # Timeout, continuar escuchando
                    continue
                except sr.UnknownValueError:
                    self.speech_error.emit("No se pudo entender el audio")
                except sr.RequestError as e:
                    self.speech_error.emit(f"Error en el servicio de reconocimiento: {e}")
                except Exception as e:
                    self.speech_error.emit(f"Error inesperado: {e}")
                
                time.sleep(0.1)  # Pequeña pausa
    
    def _transcribe_audio(self, audio) -> Optional[str]:
        """Transcribir audio a texto"""
        text = None
        
        try:
            if self.use_whisper and self.whisper_model:
                # Usar Whisper local
                audio_data = np.frombuffer(audio.get_raw_data(), dtype=np.int16)
                audio_data = audio_data.astype(np.float32) / 32768.0
                
                result = self.whisper_model.transcribe(audio_data, language=self.language[:2])
                text = result.get('text', '').strip()
            else:
                # Usar Google Web Speech API
                text = self.recognizer.recognize_google(audio, language=self.language)
            
        except Exception as e:
            print(f"Error en transcripción: {e}")
        
        return text
    
    def listen_once(self, timeout: int = 5) -> Optional[str]:
        """Escuchar una vez y transcribir"""
        try:
            with sr.Microphone() as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                
                self.speech_detected.emit()
                audio = self.recognizer.listen(source, timeout=timeout)
                
                self.speech_processing.emit()
                text = self._transcribe_audio(audio)
                
                return text
                
        except sr.WaitTimeoutError:
            self.speech_error.emit("Tiempo de espera agotado")
        except Exception as e:
            self.speech_error.emit(f"Error: {str(e)}")
        
        return None
    
    def load_whisper_model(self, model_size: str = "base"):
        """Cargar modelo Whisper para transcripción local"""
        try:
            self.whisper_model = whisper.load_model(model_size)
            self.use_whisper = True
            return True
        except Exception as e:
            print(f"Error cargando modelo Whisper: {e}")
            return False
    
    # ============================================================
    # SÍNTESIS DE VOZ (TTS)
    # ============================================================
    
    def speak(self, text: str):
        """Convertir texto a voz"""
        if not self.tts_engine:
            self.tts_error.emit("Motor TTS no disponible")
            return
        
        try:
            self.is_speaking = True
            
            # Ejecutar en un hilo separado para no bloquear
            def speak_thread():
                try:
                    self.tts_engine.say(text)
                    self.tts_engine.runAndWait()
                except Exception as e:
                    self.tts_error.emit(f"Error en TTS: {str(e)}")
                finally:
                    self.is_speaking = False
            
            thread = threading.Thread(target=speak_thread, daemon=True)
            thread.start()
            
        except Exception as e:
            self.tts_error.emit(f"Error iniciando TTS: {str(e)}")
            self.is_speaking = False
    
    def speak_async(self, text: str, callback: Optional[Callable] = None):
        """Hablar de forma asíncrona"""
        if not self.tts_engine:
            if callback:
                callback(False, "Motor TTS no disponible")
            return
        
        def async_speak():
            try:
                self.tts_started.emit()
                self.tts_engine.say(text)
                self.tts_engine.runAndWait()
                self.tts_finished.emit()
                if callback:
                    callback(True, None)
            except Exception as e:
                self.tts_error.emit(f"Error en TTS: {str(e)}")
                if callback:
                    callback(False, str(e))
        
        thread = threading.Thread(target=async_speak, daemon=True)
        thread.start()
    
    def stop_speaking(self):
        """Detener síntesis de voz"""
        if self.tts_engine and self.is_speaking:
            try:
                self.tts_engine.stop()
                self.is_speaking = False
            except:
                pass
    
    def set_voice_rate(self, rate: int):
        """Establecer velocidad de habla"""
        if self.tts_engine:
            self.tts_engine.setProperty('rate', rate)
    
    def set_voice_volume(self, volume: float):
        """Establecer volumen (0.0 a 1.0)"""
        if self.tts_engine:
            self.tts_engine.setProperty('volume', max(0.0, min(1.0, volume)))
    
    def get_available_voices(self) -> list:
        """Obtener lista de voces disponibles"""
        if not self.tts_engine:
            return []
        
        voices = []
        for voice in self.tts_engine.getProperty('voices'):
            voices.append({
                'id': voice.id,
                'name': voice.name,
                'languages': voice.languages
            })
        
        return voices
    
    def set_voice(self, voice_id: str):
        """Establecer voz específica"""
        if self.tts_engine:
            try:
                self.tts_engine.setProperty('voice', voice_id)
                return True
            except:
                return False
        return False
    
    # ============================================================
    # EVENTOS
    # ============================================================
    
    def on_tts_started(self):
        """Evento cuando comienza TTS"""
        self.tts_started.emit()
    
    def on_tts_finished(self):
        """Evento cuando termina TTS"""
        self.tts_finished.emit()
    
    # ============================================================
    # UTILIDADES
    # ============================================================
    
    def is_available(self) -> bool:
        """Verificar si el sistema de voz está disponible"""
        try:
            # Verificar micrófono
            with sr.Microphone() as source:
                pass
            
            # Verificar TTS
            if not self.tts_engine:
                return False
            
            return True
            
        except:
            return False
    
    def get_status(self) -> Dict[str, Any]:
        """Obtener estado del sistema de voz"""
        return {
            "stt_available": True,  # Asumiendo que siempre hay micrófono
            "tts_available": self.tts_engine is not None,
            "is_listening": self.is_listening,
            "is_speaking": self.is_speaking,
            "language": self.language,
            "use_whisper": self.use_whisper
        }