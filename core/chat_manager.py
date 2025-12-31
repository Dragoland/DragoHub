"""
Gestor de chat principal de Drago-Hub.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Generator, Any
from dataclasses import dataclass, field
from enum import Enum

from .ollama_client import OllamaClient
from ..database.db_manager import Database, Conversation, Message
from .memory_manager import MemoryManager

logger = logging.getLogger(__name__)

class ChatState(Enum):
    """Estados del chat."""
    IDLE = "idle"
    GENERATING = "generating"
    PROCESSING = "processing"
    ERROR = "error"

@dataclass
class ChatContext:
    """Contexto de chat."""
    conversation_id: int
    messages: List[Dict[str, str]] = field(default_factory=list)
    system_prompt: str = ""
    max_tokens: int = 4096
    temperature: float = 0.7
    top_p: float = 0.9
    top_k: int = 40
    repeat_penalty: float = 1.1

class ChatManager:
    """Gestor principal de chat."""
    
    def __init__(
        self,
        ollama_client: OllamaClient,
        database: Database,
        config: Optional[Dict] = None
    ):
        self.ollama = ollama_client
        self.db = database
        self.config = config or {}
        self.memory = MemoryManager(database)
        
        self.current_conversation = None
        self.state = ChatState.IDLE
        self.thinking_process = []
        
        # Configuración por defecto
        self.default_model = self.config.get("default_model", "llama3.2:3b")
        self.max_history = self.config.get("max_history", 50)
        self.enable_memory = self.config.get("enable_memory", True)
    
    def create_conversation(self, title: str = None, model: str = None) -> int:
        """Crear nueva conversación."""
        try:
            if title is None:
                title = f"Conversación {datetime.now().strftime('%Y-%m-%d %H:%M')}"
            
            if model is None:
                model = self.default_model
            
            conversation = Conversation(
                title=title,
                model=model
            )
            
            conversation_id = self.db.create_conversation(conversation)
            self.current_conversation = conversation_id
            
            logger.info(f"Nueva conversación creada: {conversation_id}")
            return conversation_id
            
        except Exception as e:
            logger.error(f"Error al crear conversación: {e}")
            raise
    
    def send_message(
        self,
        content: str,
        conversation_id: Optional[int] = None,
        model: Optional[str] = None,
        stream: bool = True,
        attachments: List[str] = None
    ) -> Generator[str, None, None]:
        """Enviar mensaje y obtener respuesta."""
        if conversation_id is None:
            conversation_id = self.current_conversation
            if conversation_id is None:
                conversation_id = self.create_conversation()
        
        if model is None:
            # Obtener modelo de la conversación
            conversation = self.db.get_conversation(conversation_id)
            model = conversation.get("model", self.default_model)
        
        # Guardar mensaje del usuario
        user_message = Message(
            conversation_id=conversation_id,
            role="user",
            content=content,
            metadata={
                "attachments": attachments or [],
                "timestamp": datetime.now().isoformat()
            }
        )
        self.db.add_message(user_message)
        
        # Obtener historial de mensajes
        messages = self._prepare_messages(conversation_id, content, attachments)
        
        # Opciones del modelo
        options = {
            "temperature": 0.7,
            "top_p": 0.9,
            "num_predict": 2048,
        }
        
        self.state = ChatState.GENERATING
        
        try:
            # Generar respuesta
            response_generator = self.ollama.chat(
                model=model,
                messages=messages,
                options=options,
                stream=stream
            )
            
            full_response = ""
            for chunk in response_generator:
                yield chunk
                full_response += chunk
            
            # Guardar respuesta del asistente
            assistant_message = Message(
                conversation_id=conversation_id,
                role="assistant",
                content=full_response,
                metadata={
                    "model": model,
                    "timestamp": datetime.now().isoformat()
                }
            )
            self.db.add_message(assistant_message)
            
            # Actualizar memoria si está habilitado
            if self.enable_memory:
                self.memory.update_memory(conversation_id, content, full_response)
            
            # Actualizar título de conversación si es el primer mensaje
            if len(messages) <= 2:  # Solo system + user
                self._update_conversation_title(conversation_id, content)
            
            self.state = ChatState.IDLE
            
        except Exception as e:
            self.state = ChatState.ERROR
            logger.error(f"Error al enviar mensaje: {e}")
            yield f"Error: {str(e)}"
    
    def _prepare_messages(
        self,
        conversation_id: int,
        current_message: str,
        attachments: List[str] = None
    ) -> List[Dict[str, Any]]:
        """Preparar mensajes para enviar al modelo."""
        messages = []
        
        # Añadir prompt del sistema
        system_prompt = self._get_system_prompt()
        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })
        
        # Añadir contexto de memoria
        if self.enable_memory:
            memory_context = self.memory.get_context(conversation_id)
            if memory_context:
                messages.append({
                    "role": "system",
                    "content": f"Contexto relevante de conversaciones anteriores:\n{memory_context}"
                })
        
        # Obtener historial reciente
        recent_messages = self.db.get_messages(
            conversation_id,
            limit=self.max_history
        )
        
        # Procesar adjuntos si los hay
        if attachments:
            for attachment in attachments:
                if attachment.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp')):
                    # Para imágenes, usar análisis de visión
                    image_analysis = self._analyze_image(attachment)
                    current_message += f"\n[Imagen adjunta: {attachment}]\n{image_analysis}"
                else:
                    # Para documentos, extraer texto
                    doc_text = self._extract_document_text(attachment)
                    current_message += f"\n[Documento adjunto: {attachment}]\n{doc_text}"
        
        # Añadir historial y mensaje actual
        for msg in recent_messages:
            messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })
        
        messages.append({
            "role": "user",
            "content": current_message
        })
        
        return messages
    
    def _get_system_prompt(self) -> str:
        """Obtener prompt del sistema."""
        base_prompt = """Eres Drago-Hub, un asistente de IA local inteligente y servicial.
        
Características:
1. Eres 100% local y privado
2. Puedes procesar documentos, imágenes y texto
3. Tienes memoria de conversaciones anteriores
4. Puedes ejecutar comandos y buscar información

Instrucciones:
- Sé conciso pero completo en tus respuestas
- Usa markdown para formatear cuando sea apropiado
- Para código, usa bloques de código con sintaxis resaltada
- Para matemáticas, usa LaTeX entre $$
- Sé honesto si no sabes algo
"""
        
        # Añadir configuraciones específicas
        if self.config.get("personality"):
            base_prompt += f"\nPersonalidad: {self.config['personality']}"
        
        return base_prompt
    
    def _analyze_image(self, image_path: str) -> str:
        """Analizar imagen usando modelo de visión."""
        try:
            # Usar modelo de visión si está disponible
            vision_model = self.config.get("vision_model", "llava:latest")
            
            analysis_generator = self.ollama.analyze_image(
                model=vision_model,
                image_path=image_path,
                prompt="Describe esta imagen en detalle"
            )
            
            analysis = "".join(list(analysis_generator))
            return analysis[:500]  # Limitar longitud
            
        except Exception as e:
            logger.warning(f"No se pudo analizar imagen: {e}")
            return f"[Imagen: {image_path}]"
    
    def _extract_document_text(self, doc_path: str) -> str:
        """Extraer texto de documento."""
        try:
            from .document_processor import DocumentProcessor
            processor = DocumentProcessor()
            text = processor.extract_text(doc_path)
            return text[:1000]  # Limitar longitud
        except Exception as e:
            logger.warning(f"No se pudo extraer texto: {e}")
            return f"[Documento: {doc_path}]"
    
    def _update_conversation_title(self, conversation_id: int, first_message: str):
        """Actualizar título de la conversación basado en el primer mensaje."""
        try:
            # Generar título con IA
            title_prompt = f"""Genera un título breve (máx 5 palabras) para una conversación que comienza con:
"{first_message[:100]}..."

Título: """
            
            title_generator = self.ollama.generate(
                model=self.default_model,
                prompt=title_prompt,
                stream=False
            )
            
            title = list(title_generator)[0].strip()
            title = title.replace('"', '').replace("'", "")
            
            if len(title) > 50:
                title = title[:47] + "..."
            
            self.db.update_conversation(conversation_id, title=title)
            
        except Exception as e:
            logger.warning(f"No se pudo generar título: {e}")
            # Usar título por defecto
            default_title = first_message[:30] + "..."
            self.db.update_conversation(conversation_id, title=default_title)
    
    def get_conversation_history(self, conversation_id: int) -> List[Dict]:
        """Obtener historial de conversación."""
        return self.db.get_messages(conversation_id)
    
    def delete_conversation(self, conversation_id: int):
        """Eliminar conversación."""
        self.db.delete_conversation(conversation_id)
        if self.current_conversation == conversation_id:
            self.current_conversation = None
    
    def export_conversation(self, conversation_id: int, format: str = "json") -> str:
        """Exportar conversación."""
        messages = self.db.get_messages(conversation_id)
        conversation = self.db.get_conversation(conversation_id)
        
        if format == "json":
            data = {
                "conversation": conversation,
                "messages": messages
            }
            return json.dumps(data, indent=2, ensure_ascii=False)
        
        elif format == "markdown":
            md = f"# {conversation.get('title', 'Conversación')}\n\n"
            md += f"**Modelo**: {conversation.get('model', 'N/A')}\n"
            md += f"**Fecha**: {conversation.get('created_at', 'N/A')}\n\n"
            md += "---\n\n"
            
            for msg in messages:
                role = "🧑‍💻 Usuario" if msg["role"] == "user" else "🤖 Asistente"
                md += f"### {role}\n\n"
                md += f"{msg['content']}\n\n"
                md += "---\n\n"
            
            return md
        
        elif format == "txt":
            txt = f"Conversación: {conversation.get('title', 'N/A')}\n"
            txt += f"Modelo: {conversation.get('model', 'N/A')}\n"
            txt += f"Fecha: {conversation.get('created_at', 'N/A')}\n"
            txt += "=" * 50 + "\n\n"
            
            for msg in messages:
                role = "Usuario" if msg["role"] == "user" else "Asistente"
                txt += f"{role}:\n"
                txt += f"{msg['content']}\n"
                txt += "-" * 30 + "\n"
            
            return txt
    
    def search_conversations(self, query: str) -> List[Dict]:
        """Buscar en conversaciones."""
        # Esta función requeriría búsqueda de texto completo
        # Por ahora, buscar en títulos
        conversations = self.db.get_conversations(limit=1000)
        results = []
        
        for conv in conversations:
            if query.lower() in conv["title"].lower():
                results.append(conv)
            else:
                # Buscar en mensajes de la conversación
                messages = self.db.get_messages(conv["id"], limit=20)
                for msg in messages:
                    if query.lower() in msg["content"].lower():
                        results.append(conv)
                        break
        
        return results
    
    def get_available_models(self) -> List[str]:
        """Obtener modelos disponibles."""
        models = self.ollama.list_models()
        return [model.name for model in models]
    
    def set_model(self, conversation_id: int, model: str):
        """Establecer modelo para conversación."""
        self.db.update_conversation(conversation_id, model=model)
    
    def clear_conversation(self, conversation_id: int):
        """Limpiar mensajes de conversación manteniendo la conversación."""
        # Esto requeriría una función específica en Database
        # Por ahora, podemos eliminar y recrear
        conversation = self.db.get_conversation(conversation_id)
        if conversation:
            self.db.delete_conversation(conversation_id)
            new_id = self.create_conversation(
                title=conversation["title"],
                model=conversation["model"]
            )
            return new_id
        return conversation_id