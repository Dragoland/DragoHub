import asyncio
import queue
import threading
import json
from enum import Enum
from typing import Dict, List, Optional, Tuple, Callable, Any
from dataclasses import dataclass
import numpy as np
import sounddevice as sd
import speech_recognition as sr
from gtts import gTTS
import pygame
import tempfile
import os

class VoiceState(Enum):
    IDLE = "idle"
    LISTENING = "listening"
    PROCESSING = "processing"
    SPEAKING = "speaking"
    ERROR = "error"

class STTEngine(Enum):
    GOOGLE = "google"
    WHISPER = "whisper"
    VOSK = "vosk"
    DEEPSPEECH = "deepspeech"

class TTSEngine(Enum):
    GOOGLE = "google"
    PYTTSX3 = "pyttsx3"
    ESPEAK = "espeak"
    FESTIVAL = "festival"

@dataclass
class STTResult:
    """Resultado de reconocimiento de voz."""
    text: str
    confidence: float
    language: str
    duration: float
    timestamp: float
    alternatives: List[str]
    error: Optional[str] = None

@dataclass
class TTSResult:
    """Resultado de síntesis de voz."""
    audio_data: Optional[bytes]
    duration: float
    language: str
    text: str
    error: Optional[str] = None

@dataclass
class VoiceCommand:
    """Comando de voz reconocido."""
    command: str
    confidence: float
    parameters: Dict[str, Any]
    action: str

class VoiceProcessor:
    """Procesador de voz para reconocimiento y síntesis."""
    
    def __init__(self, config_manager):
        self.config = config_manager
        self.state = VoiceState.IDLE
        
        # Configuración
        self.sample_rate = 16000
        self.channels = 1
        self.chunk_size = 1024
        
        # Motores
        self.stt_engine = STTEngine.GOOGLE
        self.tts_engine = TTSEngine.GOOGLE
        
        # Reconocedor de voz
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        
        # Colas para procesamiento asíncrono
        self.audio_queue = queue.Queue()
        self.command_queue = queue.Queue()
        
        # Hilos
        self.listening_thread = None
        self.processing_thread = None
        self.is_running = False
        
        # Callbacks
        self.on_speech_start = None
        self.on_speech_end = None
        self.on_text_recognized = None
        self.on_command_recognized = None
        self.on_tts_start = None
        self.on_tts_end = None
        
        # Comandos personalizados
        self.commands = self._load_default_commands()
        
        # Inicializar pygame para reproducción de audio
        pygame.mixer.init()
        
        # Estadísticas
        self.stats = {
            "total_listening_time": 0,
            "total_speech_time": 0,
            "commands_recognized": 0,
            "errors": 0
        }
    
    def _load_default_commands(self) -> Dict[str, VoiceCommand]:
        """Cargar comandos de voz por defecto."""
        return {
            "nuevo_chat": VoiceCommand(
                command="nuevo chat",
                confidence=0.7,
                parameters={},
                action="new_chat"
            ),
            "buscar": VoiceCommand(
                command="buscar",
                confidence=0.6,
                parameters={"query": ""},
                action="search"
            ),
            "guardar": VoiceCommand(
                command="guardar",
                confidence=0.7,
                parameters={},
                action="save"
            ),
            "silenciar": VoiceCommand(
                command="silenciar",
                confidence=0.8,
                parameters={},
                action="mute"
            ),
            "ayuda": VoiceCommand(
                command="ayuda",
                confidence=0.7,
                parameters={},
                action="help"
            )
        }
    
    def start_listening(self, language: str = "es-ES", continuous: bool = False):
        """
        Iniciar escucha de voz.
        
        Args:
            language: Idioma para reconocimiento
            continuous: Modo continuo (escucha constante)
        """
        if self.state != VoiceState.IDLE:
            self.stop_listening()
        
        self.state = VoiceState.LISTENING
        self.is_running = True
        
        # Configurar reconocedor
        with self.microphone as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=1)
        
        # Iniciar hilo de escucha
        self.listening_thread = threading.Thread(
            target=self._listening_loop,
            args=(language, continuous),
            daemon=True
        )
        self.listening_thread.start()
        
        # Iniciar hilo de procesamiento
        self.processing_thread = threading.Thread(
            target=self._processing_loop,
            daemon=True
        )
        self.processing_thread.start()
        
        if self.on_speech_start:
            self.on_speech_start()
    
    def stop_listening(self):
        """Detener escucha de voz."""
        self.is_running = False
        self.state = VoiceState.IDLE
        
        if self.listening_thread:
            self.listening_thread.join(timeout=1)
        
        if self.processing_thread:
            self.processing_thread.join(timeout=1)
        
        # Limpiar colas
        while not self.audio_queue.empty():
            try:
                self.audio_queue.get_nowait()
            except queue.Empty:
                break
        
        if self.on_speech_end:
            self.on_speech_end()
    
    def _listening_loop(self, language: str, continuous: bool):
        """Bucle principal de escucha."""
        try:
            if continuous:
                self._continuous_listening(language)
            else:
                self._single_utterance_listening(language)
        except Exception as e:
            self.state = VoiceState.ERROR
            print(f"Error en bucle de escucha: {e}")
    
    def _continuous_listening(self, language: str):
        """Escucha continua con detección de actividad de voz."""
        with self.microphone as source:
            while self.is_running and self.state == VoiceState.LISTENING:
                try:
                    # Escuchar audio
                    audio = self.recognizer.listen(
                        source,
                        timeout=1,
                        phrase_time_limit=5
                    )
                    
                    # Añadir a la cola para procesamiento
                    self.audio_queue.put((audio, language))
                    
                except sr.WaitTimeoutError:
                    # Timeout, continuar escuchando
                    continue
                except Exception as e:
                    print(f"Error capturando audio: {e}")
                    break
    
    def _single_utterance_listening(self, language: str):
        """Escuchar una única frase."""
        with self.microphone as source:
            try:
                if self.on_speech_start:
                    self.on_speech_start()
                
                audio = self.recognizer.listen(
                    source,
                    timeout=5,
                    phrase_time_limit=10
                )
                
                self.audio_queue.put((audio, language))
                
            except sr.WaitTimeoutError:
                print("Timeout esperando entrada de voz")
            except Exception as e:
                print(f"Error en reconocimiento único: {e}")
            finally:
                if self.on_speech_end:
                    self.on_speech_end()
    
    def _processing_loop(self):
        """Bucle de procesamiento de audio."""
        while self.is_running:
            try:
                # Obtener audio de la cola
                audio, language = self.audio_queue.get(timeout=0.1)
                
                # Procesar reconocimiento
                self.state = VoiceState.PROCESSING
                result = self._recognize_speech(audio, language)
                
                if result.text:
                    # Notificar texto reconocido
                    if self.on_text_recognized:
                        self.on_text_recognized(result)
                    
                    # Intentar reconocer comandos
                    command = self._recognize_command(result.text)
                    if command:
                        if self.on_command_recognized:
                            self.on_command_recognized(command)
                    
                    # Actualizar estadísticas
                    self.stats["total_listening_time"] += result.duration
                
                self.state = VoiceState.LISTENING
                
            except queue.Empty:
                continue
            except Exception as e:
                self.state = VoiceState.ERROR
                self.stats["errors"] += 1
                print(f"Error procesando audio: {e}")
    
    def _recognize_speech(self, audio: sr.AudioData, language: str) -> STTResult:
        """
        Reconocer voz usando el motor configurado.
        
        Args:
            audio: Datos de audio
            language: Idioma para reconocimiento
            
        Returns:
            Resultado del reconocimiento
        """
        start_time = asyncio.get_event_loop().time()
        
        try:
            if self.stt_engine == STTEngine.GOOGLE:
                text = self.recognizer.recognize_google(
                    audio,
                    language=language,
                    show_all=False
                )
                confidence = 0.8  # Google no devuelve confianza
                alternatives = []
            
            elif self.stt_engine == STTEngine.WHISPER:
                # Requiere whisper instalado
                import whisper
                model = whisper.load_model("base")
                result = model.transcribe(
                    audio.get_wav_data(),
                    language=language[:2]
                )
                text = result["text"]
                confidence = 0.9
                alternatives = []
            
            elif self.stt_engine == STTEngine.VOSK:
                # Requiere vosk instalado
                import vosk
                model_path = self.config.get("vosk_model_path", "models/vosk")
                model = vosk.Model(model_path)
                rec = vosk.KaldiRecognizer(model, self.sample_rate)
                
                if rec.AcceptWaveform(audio.get_wav_data()):
                    result = json.loads(rec.Result())
                    text = result["text"]
                    confidence = 1.0
                    alternatives = result.get("alternatives", [])
                else:
                    text = ""
                    confidence = 0.0
                    alternatives = []
            
            else:
                # Fallback a Google
                text = self.recognizer.recognize_google(
                    audio,
                    language=language
                )
                confidence = 0.7
                alternatives = []
            
            duration = asyncio.get_event_loop().time() - start_time
            
            return STTResult(
                text=text,
                confidence=confidence,
                language=language,
                duration=duration,
                timestamp=start_time,
                alternatives=alternatives
            )
            
        except sr.UnknownValueError:
            return STTResult(
                text="",
                confidence=0.0,
                language=language,
                duration=asyncio.get_event_loop().time() - start_time,
                timestamp=start_time,
                alternatives=[],
                error="No se pudo entender el audio"
            )
        except sr.RequestError as e:
            return STTResult(
                text="",
                confidence=0.0,
                language=language,
                duration=asyncio.get_event_loop().time() - start_time,
                timestamp=start_time,
                alternatives=[],
                error=f"Error en servicio de reconocimiento: {e}"
            )
        except Exception as e:
            return STTResult(
                text="",
                confidence=0.0,
                language=language,
                duration=asyncio.get_event_loop().time() - start_time,
                timestamp=start_time,
                alternatives=[],
                error=str(e)
            )
    
    def _recognize_command(self, text: str) -> Optional[VoiceCommand]:
        """
        Reconocer comandos de voz en el texto.
        
        Args:
            text: Texto reconocido
            
        Returns:
            Comando reconocido o None
        """
        text_lower = text.lower()
        
        for cmd_name, command in self.commands.items():
            if command.command in text_lower:
                # Calcular similitud
                similarity = self._calculate_similarity(text_lower, command.command)
                
                if similarity >= command.confidence:
                    # Extraer parámetros
                    params = self._extract_parameters(text_lower, command.command)
                    
                    return VoiceCommand(
                        command=cmd_name,
                        confidence=similarity,
                        parameters=params,
                        action=command.action
                    )
        
        return None
    
    def _calculate_similarity(self, text: str, command: str) -> float:
        """Calcular similitud entre texto y comando."""
        # Implementación simple de similitud
        words_text = set(text.split())
        words_cmd = set(command.split())
        
        if not words_cmd:
            return 0.0
        
        intersection = words_text.intersection(words_cmd)
        return len(intersection) / len(words_cmd)
    
    def _extract_parameters(self, text: str, command: str) -> Dict[str, Any]:
        """Extraer parámetros del comando de voz."""
        params = {}
        
        # Extraer consulta de búsqueda
        if "buscar" in command:
            # Eliminar la palabra "buscar" y tomar el resto como consulta
            query = text.replace(command, "").strip()
            if query:
                params["query"] = query
        
        return params
    
    def text_to_speech(self, text: str, language: str = "es",
                       speed: float = 1.0, volume: float = 1.0) -> TTSResult:
        """
        Convertir texto a voz.
        
        Args:
            text: Texto a convertir
            language: Idioma para síntesis
            speed: Velocidad de habla (0.5 a 2.0)
            volume: Volumen (0.0 a 1.0)
            
        Returns:
            Resultado de síntesis de voz
        """
        start_time = asyncio.get_event_loop().time()
        
        try:
            if self.on_tts_start:
                self.on_tts_start(text)
            
            self.state = VoiceState.SPEAKING
            
            if self.tts_engine == TTSEngine.GOOGLE:
                audio_data = self._tts_google(text, language, speed)
            elif self.tts_engine == TTSEngine.PYTTSX3:
                audio_data = self._tts_pyttsx3(text, language, speed, volume)
            elif self.tts_engine == TTSEngine.ESPEAK:
                audio_data = self._tts_espeak(text, language, speed, volume)
            elif self.tts_engine == TTSEngine.FESTIVAL:
                audio_data = self._tts_festival(text, language, speed)
            else:
                audio_data = self._tts_google(text, language, speed)
            
            duration = asyncio.get_event_loop().time() - start_time
            
            # Actualizar estadísticas
            self.stats["total_speech_time"] += duration
            
            result = TTSResult(
                audio_data=audio_data,
                duration=duration,
                language=language,
                text=text
            )
            
            if self.on_tts_end:
                self.on_tts_end(result)
            
            self.state = VoiceState.IDLE
            return result
            
        except Exception as e:
            self.state = VoiceState.ERROR
            return TTSResult(
                audio_data=None,
                duration=asyncio.get_event_loop().time() - start_time,
                language=language,
                text=text,
                error=str(e)
            )
    
    def _tts_google(self, text: str, language: str, speed: float) -> bytes:
        """Síntesis de voz usando Google TTS."""
        tts = gTTS(
            text=text,
            lang=language,
            slow=(speed < 1.0)
        )
        
        # Guardar en archivo temporal
        with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as f:
            temp_file = f.name
            tts.save(temp_file)
        
        # Leer archivo
        with open(temp_file, 'rb') as f:
            audio_data = f.read()
        
        # Limpiar
        os.unlink(temp_file)
        
        return audio_data
    
    def _tts_pyttsx3(self, text: str, language: str, speed: float, volume: float) -> bytes:
        """Síntesis de voz usando pyttsx3."""
        import pyttsx3
        
        engine = pyttsx3.init()
        
        # Configurar propiedades
        engine.setProperty('rate', 150 * speed)  # Velocidad
        engine.setProperty('volume', volume)
        
        # Configurar voz según idioma
        voices = engine.getProperty('voices')
        for voice in voices:
            if language in voice.id.lower():
                engine.setProperty('voice', voice.id)
                break
        
        # Guardar en archivo temporal
        with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as f:
            temp_file = f.name
            engine.save_to_file(text, temp_file)
            engine.runAndWait()
        
        # Leer archivo
        with open(temp_file, 'rb') as f:
            audio_data = f.read()
        
        # Limpiar
        os.unlink(temp_file)
        
        return audio_data
    
    def _tts_espeak(self, text: str, language: str, speed: float, volume: float) -> bytes:
        """Síntesis de voz usando eSpeak."""
        import subprocess
        import tempfile
        
        # Crear archivo temporal para salida
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
            temp_file = f.name
        
        # Ejecutar eSpeak
        cmd = [
            'espeak',
            '-v', language,
            '-s', str(int(160 * speed)),
            '-a', str(int(volume * 200)),
            '-w', temp_file,
            text
        ]
        
        try:
            subprocess.run(cmd, check=True, capture_output=True)
        except subprocess.CalledProcessError as e:
            raise Exception(f"Error ejecutando eSpeak: {e}")
        
        # Leer archivo
        with open(temp_file, 'rb') as f:
            audio_data = f.read()
        
        # Limpiar
        os.unlink(temp_file)
        
        return audio_data
    
    def _tts_festival(self, text: str, language: str, speed: float) -> bytes:
        """Síntesis de voz usando Festival."""
        import subprocess
        import tempfile
        
        # Crear archivo temporal para salida
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
            temp_file = f.name
        
        # Script de Festival
        festival_script = f"""
        (set! duración_coda {speed})
        (utt.save.wave (utt.synth (Utterance Text "{text}")) "{temp_file}")
        """
        
        # Ejecutar Festival
        cmd = ['festival', '--batch']
        
        try:
            proc = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            proc.communicate(input=festival_script.encode())
        except Exception as e:
            raise Exception(f"Error ejecutando Festival: {e}")
        
        # Leer archivo
        with open(temp_file, 'rb') as f:
            audio_data = f.read()
        
        # Limpiar
        os.unlink(temp_file)
        
        return audio_data
    
    def play_audio(self, audio_data: bytes):
        """
        Reproducir audio desde datos binarios.
        
        Args:
            audio_data: Datos de audio en formato WAV o MP3
        """
        try:
            # Guardar en archivo temporal
            with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as f:
                temp_file = f.name
                f.write(audio_data)
            
            # Reproducir con pygame
            pygame.mixer.music.load(temp_file)
            pygame.mixer.music.play()
            
            # Esperar a que termine la reproducción
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)
            
            # Limpiar
            pygame.mixer.music.unload()
            os.unlink(temp_file)
            
        except Exception as e:
            print(f"Error reproduciendo audio: {e}")
    
    def add_command(self, command: VoiceCommand):
        """
        Añadir comando de voz personalizado.
        
        Args:
            command: Comando a añadir
        """
        self.commands[command.command] = command
    
    def remove_command(self, command_name: str):
        """
        Eliminar comando de voz.
        
        Args:
            command_name: Nombre del comando a eliminar
        """
        if command_name in self.commands:
            del self.commands[command_name]
    
    def get_available_languages(self) -> List[str]:
        """Obtener lista de idiomas disponibles."""
        return [
            "es-ES", "es-MX", "es-AR",  # Español
            "en-US", "en-GB", "en-AU",  # Inglés
            "fr-FR", "fr-CA",           # Francés
            "de-DE",                    # Alemán
            "it-IT",                    # Italiano
            "pt-BR", "pt-PT",           # Portugués
            "ja-JP",                    # Japonés
            "ko-KR",                    # Coreano
            "zh-CN", "zh-TW",           # Chino
            "ru-RU"                     # Ruso
        ]
    
    def get_available_voices(self) -> List[Dict[str, str]]:
        """Obtener lista de voces disponibles."""
        voices = []
        
        if self.tts_engine == TTSEngine.PYTTSX3:
            import pyttsx3
            engine = pyttsx3.init()
            for voice in engine.getProperty('voices'):
                voices.append({
                    'id': voice.id,
                    'name': voice.name,
                    'languages': voice.languages,
                    'gender': voice.gender
                })
        
        return voices
    
    def set_stt_engine(self, engine: STTEngine):
        """Establecer motor de reconocimiento de voz."""
        self.stt_engine = engine
    
    def set_tts_engine(self, engine: TTSEngine):
        """Establecer motor de síntesis de voz."""
        self.tts_engine = engine
    
    def get_stats(self) -> Dict[str, Any]:
        """Obtener estadísticas de uso."""
        return self.stats.copy()
    
    def reset_stats(self):
        """Reiniciar estadísticas."""
        self.stats = {
            "total_listening_time": 0,
            "total_speech_time": 0,
            "commands_recognized": 0,
            "errors": 0
        }
    
    def set_callbacks(self, **callbacks):
        """Establecer callbacks para eventos de voz."""
        for event, callback in callbacks.items():
            if event == 'on_speech_start':
                self.on_speech_start = callback
            elif event == 'on_speech_end':
                self.on_speech_end = callback
            elif event == 'on_text_recognized':
                self.on_text_recognized = callback
            elif event == 'on_command_recognized':
                self.on_command_recognized = callback
            elif event == 'on_tts_start':
                self.on_tts_start = callback
            elif event == 'on_tts_end':
                self.on_tts_end = callback
    
    def is_available(self) -> bool:
        """Verificar si el procesador de voz está disponible."""
        try:
            # Verificar micrófono
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.1)
            
            # Verificar pygame
            pygame.mixer.init()
            pygame.mixer.quit()
            
            return True
        except:
            return False