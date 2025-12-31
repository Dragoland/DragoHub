#!/usr/bin/env python3
"""
OllamaClient - Cliente avanzado para servidor Ollama con soporte para múltiples modelos y características
"""

import asyncio
import aiohttp
import json
import logging
from typing import Dict, List, Optional, Any, AsyncGenerator
from dataclasses import dataclass, field
from enum import Enum
import time
from datetime import datetime
import hashlib

logger = logging.getLogger(__name__)

class ModelCapability(Enum):
    """Capacidades de los modelos"""
    TEXT_GENERATION = "text_generation"
    CHAT = "chat"
    EMBEDDINGS = "embeddings"
    VISION = "vision"
    TOOLS = "tools"
    MULTIMODAL = "multimodal"

@dataclass
class ModelInfo:
    """Información del modelo"""
    name: str
    modified_at: str
    size: int
    digest: str
    details: Dict[str, Any]
    capabilities: List[ModelCapability]
    supported_modes: List[str]
    context_length: int
    parameters: int
    quantization: str
    family: str
    format: str
    license: str

@dataclass
class GenerationConfig:
    """Configuración para generación"""
    temperature: float = 0.7
    top_p: float = 0.9
    top_k: int = 40
    repeat_penalty: float = 1.1
    presence_penalty: float = 0.0
    frequency_penalty: float = 0.0
    seed: Optional[int] = None
    max_tokens: Optional[int] = None
    stop_sequences: List[str] = field(default_factory=list)
    grammar: Optional[str] = None
    num_predict: Optional[int] = None

@dataclass
class ChatMessage:
    """Mensaje de chat"""
    role: str  # "user", "assistant", "system"
    content: str
    images: Optional[List[str]] = None
    timestamp: datetime = field(default_factory=datetime.now)

@dataclass
class ChatContext:
    """Contexto de chat"""
    messages: List[ChatMessage]
    model: str
    system_prompt: Optional[str] = None
    temperature: float = 0.7
    max_context_length: int = 4096

@dataclass
class GenerationResponse:
    """Respuesta de generación"""
    model: str
    created_at: str
    response: str
    done: bool
    context: Optional[List[int]] = None
    total_duration: int = 0
    load_duration: int = 0
    prompt_eval_duration: int = 0
    eval_duration: int = 0
    prompt_eval_count: int = 0
    eval_count: int = 0
    tokens_per_second: float = 0.0

class OllamaClient:
    """Cliente avanzado para servidor Ollama"""
    
    def __init__(self, base_url: str = "http://localhost:11434", timeout: int = 300):
        self.base_url = base_url
        self.timeout = timeout
        self.session: Optional[aiohttp.ClientSession] = None
        self.connected = False
        self.models: Dict[str, ModelInfo] = {}
        self.model_cache: Dict[str, Dict] = {}
        self.connection_retries = 3
        self.connection_timeout = 5
        
        # Estadísticas
        self.stats = {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "total_tokens": 0,
            "total_duration": 0,
            "avg_response_time": 0,
            "last_request": None
        }
        
    async def ensure_session(self):
        """Asegurar que la sesión HTTP esté activa"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=self.timeout)
            )
    
    async def connect(self) -> bool:
        """Conectar al servidor Ollama"""
        for attempt in range(self.connection_retries):
            try:
                await self.ensure_session()
                
                # Intentar obtener modelos para verificar conexión
                async with self.session.get(f"{self.base_url}/api/tags") as response:
                    if response.status == 200:
                        self.connected = True
                        await self.load_models()
                        logger.info("Conectado a servidor Ollama")
                        return True
                    else:
                        logger.warning(f"Intento {attempt + 1}: Servidor respondió con código {response.status}")
            except aiohttp.ClientError as e:
                logger.warning(f"Intento {attempt + 1}: Error de conexión: {e}")
            except Exception as e:
                logger.error(f"Intento {attempt + 1}: Error inesperado: {e}")
            
            if attempt < self.connection_retries - 1:
                await asyncio.sleep(self.connection_timeout)
        
        self.connected = False
        logger.error("No se pudo conectar al servidor Ollama")
        return False
    
    async def load_models(self):
        """Cargar información de todos los modelos disponibles"""
        try:
            async with self.session.get(f"{self.base_url}/api/tags") as response:
                if response.status == 200:
                    data = await response.json()
                    self.models.clear()
                    
                    for model_data in data.get("models", []):
                        model_name = model_data["name"]
                        model_info = await self.get_model_info(model_name)
                        if model_info:
                            self.models[model_name] = model_info
                    
                    logger.info(f"Cargados {len(self.models)} modelos")
        except Exception as e:
            logger.error(f"Error cargando modelos: {e}")
    
    async def get_model_info(self, model_name: str) -> Optional[ModelInfo]:
        """Obtener información detallada de un modelo"""
        try:
            # Verificar cache
            cache_key = f"model_info_{model_name}"
            if cache_key in self.model_cache:
                return ModelInfo(**self.model_cache[cache_key])
            
            async with self.session.post(
                f"{self.base_url}/api/show",
                json={"model": model_name}
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Determinar capacidades
                    capabilities = self.detect_capabilities(data)
                    
                    model_info = ModelInfo(
                        name=model_name,
                        modified_at=data.get("modified_at", ""),
                        size=data.get("size", 0),
                        digest=data.get("digest", ""),
                        details=data.get("details", {}),
                        capabilities=capabilities,
                        supported_modes=self.get_supported_modes(capabilities),
                        context_length=data.get("parameters", {}).get("context_length", 2048),
                        parameters=data.get("parameters", {}).get("total", 0),
                        quantization=data.get("details", {}).get("quantization", "unknown"),
                        family=data.get("details", {}).get("family", "unknown"),
                        format=data.get("details", {}).get("format", "gguf"),
                        license=data.get("details", {}).get("license", "unknown")
                    )
                    
                    # Guardar en cache
                    self.model_cache[cache_key] = model_info.__dict__
                    
                    return model_info
        except Exception as e:
            logger.error(f"Error obteniendo info del modelo {model_name}: {e}")
        
        return None
    
    def detect_capabilities(self, model_data: Dict) -> List[ModelCapability]:
        """Detectar capacidades del modelo"""
        capabilities = [ModelCapability.TEXT_GENERATION]
        
        details = model_data.get("details", {})
        family = details.get("family", "").lower()
        
        # Detectar capacidades basadas en el nombre y familia
        model_name = model_data.get("name", "").lower()
        
        if "llava" in model_name or "vision" in model_name or "multimodal" in model_name:
            capabilities.append(ModelCapability.VISION)
            capabilities.append(ModelCapability.MULTIMODAL)
        
        if "chat" in model_name or family in ["llama", "mistral", "mixtral", "phi"]:
            capabilities.append(ModelCapability.CHAT)
        
        if "embed" in model_name or "nomic" in model_name:
            capabilities.append(ModelCapability.EMBEDDINGS)
        
        # Verificar parámetros de modelo
        if details.get("vision", False):
            capabilities.append(ModelCapability.VISION)
        
        return capabilities
    
    def get_supported_modes(self, capabilities: List[ModelCapability]) -> List[str]:
        """Obtener modos soportados basados en capacidades"""
        modes = ["generate"]
        
        if ModelCapability.CHAT in capabilities:
            modes.append("chat")
        
        if ModelCapability.VISION in capabilities:
            modes.append("vision")
        
        if ModelCapability.EMBEDDINGS in capabilities:
            modes.append("embeddings")
        
        return modes
    
    async def generate(
        self,
        prompt: str,
        model: str = "llama3.2:3b",
        system: Optional[str] = None,
        config: Optional[GenerationConfig] = None,
        stream: bool = False,
        context: Optional[List[int]] = None
    ) -> AsyncGenerator[Dict, None] | Dict:
        """
        Generar texto a partir de un prompt
        
        Args:
            prompt: Texto de entrada
            model: Modelo a utilizar
            system: Prompt del sistema
            config: Configuración de generación
            stream: Si se desea streaming
            context: Contexto de la conversación
        
        Returns:
            Respuesta generada o generador para streaming
        """
        start_time = time.time()
        self.stats["total_requests"] += 1
        
        try:
            await self.ensure_session()
            
            payload = {
                "model": model,
                "prompt": prompt,
                "stream": stream
            }
            
            if system:
                payload["system"] = system
            
            if config:
                payload["options"] = {
                    "temperature": config.temperature,
                    "top_p": config.top_p,
                    "top_k": config.top_k,
                    "repeat_penalty": config.repeat_penalty,
                    "presence_penalty": config.presence_penalty,
                    "frequency_penalty": config.frequency_penalty,
                    "seed": config.seed,
                    "num_predict": config.max_tokens or config.num_predict,
                    "stop": config.stop_sequences,
                    "grammar": config.grammar
                }
            
            if context:
                payload["context"] = context
            
            async with self.session.post(
                f"{self.base_url}/api/generate",
                json=payload
            ) as response:
                if response.status == 200:
                    if stream:
                        async for line in response.content:
                            if line:
                                data = json.loads(line)
                                yield data
                    else:
                        data = await response.json()
                        
                        # Actualizar estadísticas
                        duration = time.time() - start_time
                        self._update_stats(duration, data.get("eval_count", 0))
                        
                        self.stats["successful_requests"] += 1
                        return data
                else:
                    error_text = await response.text()
                    logger.error(f"Error en generate: {error_text}")
                    self.stats["failed_requests"] += 1
                    return {"error": error_text}
        
        except Exception as e:
            logger.error(f"Error en generate: {e}")
            self.stats["failed_requests"] += 1
            return {"error": str(e)}
    
    async def chat(
        self,
        messages: List[Dict],
        model: str = "llama3.2:3b",
        stream: bool = False,
        config: Optional[GenerationConfig] = None
    ) -> AsyncGenerator[Dict, None] | Dict:
        """
        Chat con el modelo
        
        Args:
            messages: Lista de mensajes
            model: Modelo a utilizar
            stream: Si se desea streaming
            config: Configuración de generación
        
        Returns:
            Respuesta del chat o generador para streaming
        """
        start_time = time.time()
        self.stats["total_requests"] += 1
        
        try:
            await self.ensure_session()
            
            payload = {
                "model": model,
                "messages": messages,
                "stream": stream
            }
            
            if config:
                payload["options"] = {
                    "temperature": config.temperature,
                    "top_p": config.top_p,
                    "top_k": config.top_k,
                    "repeat_penalty": config.repeat_penalty,
                    "presence_penalty": config.presence_penalty,
                    "frequency_penalty": config.frequency_penalty,
                    "seed": config.seed,
                    "num_predict": config.max_tokens or config.num_predict,
                    "stop": config.stop_sequences,
                    "grammar": config.grammar
                }
            
            async with self.session.post(
                f"{self.base_url}/api/chat",
                json=payload
            ) as response:
                if response.status == 200:
                    if stream:
                        async for line in response.content:
                            if line:
                                data = json.loads(line)
                                yield data
                    else:
                        data = await response.json()
                        
                        # Actualizar estadísticas
                        duration = time.time() - start_time
                        message = data.get("message", {})
                        if message and "content" in message:
                            # Estimación de tokens (aproximada)
                            token_count = len(message["content"].split()) * 1.3
                            self._update_stats(duration, token_count)
                        
                        self.stats["successful_requests"] += 1
                        return data
                else:
                    error_text = await response.text()
                    logger.error(f"Error en chat: {error_text}")
                    self.stats["failed_requests"] += 1
                    return {"error": error_text}
        
        except Exception as e:
            logger.error(f"Error en chat: {e}")
            self.stats["failed_requests"] += 1
            return {"error": str(e)}
    
    async def create_embedding(
        self,
        prompt: str,
        model: str = "llama3.2:3b",
        config: Optional[GenerationConfig] = None
    ) -> Dict:
        """
        Crear embedding para un texto
        
        Args:
            prompt: Texto a convertir en embedding
            model: Modelo a utilizar
            config: Configuración
        
        Returns:
            Embedding generado
        """
        start_time = time.time()
        self.stats["total_requests"] += 1
        
        try:
            await self.ensure_session()
            
            payload = {
                "model": model,
                "prompt": prompt
            }
            
            if config:
                payload["options"] = {
                    "temperature": config.temperature,
                    "top_p": config.top_p,
                    "top_k": config.top_k
                }
            
            async with self.session.post(
                f"{self.base_url}/api/embeddings",
                json=payload
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Actualizar estadísticas
                    duration = time.time() - start_time
                    self._update_stats(duration, len(data.get("embedding", [])))
                    
                    self.stats["successful_requests"] += 1
                    return data
                else:
                    error_text = await response.text()
                    logger.error(f"Error creando embedding: {error_text}")
                    self.stats["failed_requests"] += 1
                    return {"error": error_text}
        
        except Exception as e:
            logger.error(f"Error creando embedding: {e}")
            self.stats["failed_requests"] += 1
            return {"error": str(e)}
    
    async def pull_model(self, model: str, stream: bool = False) -> AsyncGenerator[Dict, None]:
        """
        Descargar un modelo
        
        Args:
            model: Nombre del modelo a descargar
            stream: Si se desea streaming de progreso
        
        Returns:
            Generador de eventos de descarga
        """
        try:
            await self.ensure_session()
            
            payload = {
                "model": model,
                "stream": stream
            }
            
            async with self.session.post(
                f"{self.base_url}/api/pull",
                json=payload
            ) as response:
                if response.status == 200:
                    if stream:
                        async for line in response.content:
                            if line:
                                data = json.loads(line)
                                yield data
                    else:
                        data = await response.json()
                        yield data
                else:
                    error_text = await response.text()
                    yield {"error": error_text}
        
        except Exception as e:
            logger.error(f"Error descargando modelo: {e}")
            yield {"error": str(e)}
    
    async def delete_model(self, model: str) -> bool:
        """
        Eliminar un modelo
        
        Args:
            model: Nombre del modelo a eliminar
        
        Returns:
            True si se eliminó correctamente
        """
        try:
            await self.ensure_session()
            
            async with self.session.delete(
                f"{self.base_url}/api/delete",
                json={"model": model}
            ) as response:
                if response.status == 200:
                    # Remover de cache
                    cache_key = f"model_info_{model}"
                    if cache_key in self.model_cache:
                        del self.model_cache[cache_key]
                    
                    if model in self.models:
                        del self.models[model]
                    
                    logger.info(f"Modelo {model} eliminado")
                    return True
                else:
                    error_text = await response.text()
                    logger.error(f"Error eliminando modelo: {error_text}")
                    return False
        
        except Exception as e:
            logger.error(f"Error eliminando modelo: {e}")
            return False
    
    async def copy_model(self, source: str, destination: str) -> bool:
        """
        Copiar un modelo
        
        Args:
            source: Nombre del modelo fuente
            destination: Nombre del modelo destino
        
        Returns:
            True si se copió correctamente
        """
        try:
            await self.ensure_session()
            
            async with self.session.post(
                f"{self.base_url}/api/copy",
                json={"source": source, "destination": destination}
            ) as response:
                if response.status == 200:
                    # Actualizar modelos
                    await self.load_models()
                    logger.info(f"Modelo {source} copiado a {destination}")
                    return True
                else:
                    error_text = await response.text()
                    logger.error(f"Error copiando modelo: {error_text}")
                    return False
        
        except Exception as e:
            logger.error(f"Error copiando modelo: {e}")
            return False
    
    async def list_models(self) -> List[ModelInfo]:
        """Listar todos los modelos disponibles"""
        if not self.models:
            await self.load_models()
        
        return list(self.models.values())
    
    def get_model(self, model_name: str) -> Optional[ModelInfo]:
        """Obtener información de un modelo específico"""
        return self.models.get(model_name)
    
    def search_models(self, query: str) -> List[ModelInfo]:
        """Buscar modelos por nombre o características"""
        query = query.lower()
        results = []
        
        for model in self.models.values():
            if (query in model.name.lower() or
                query in model.family.lower() or
                any(query in cap.value for cap in model.capabilities)):
                results.append(model)
        
        return results
    
    def get_recommended_models(self, use_case: str) -> List[ModelInfo]:
        """Obtener modelos recomendados para un caso de uso"""
        recommendations = {
            "chat": ["llama3.2:3b", "mistral", "mixtral"],
            "coding": ["codellama", "deepseek-coder"],
            "vision": ["llava", "bakllava"],
            "embeddings": ["nomic-embed-text", "all-minilm"],
            "general": ["llama3.2:3b", "mistral", "phi"],
            "creative": ["neural-chat", "dolphin-mixtral"]
        }
        
        models = []
        for model_name in recommendations.get(use_case, []):
            if model_name in self.models:
                models.append(self.models[model_name])
            else:
                # Buscar variantes
                for available_model in self.models.values():
                    if model_name in available_model.name.lower():
                        models.append(available_model)
        
        return models
    
    def _update_stats(self, duration: float, token_count: int):
        """Actualizar estadísticas"""
        self.stats["total_duration"] += duration
        self.stats["total_tokens"] += token_count
        self.stats["last_request"] = datetime.now().isoformat()
        
        # Calcular promedio
        if self.stats["successful_requests"] > 0:
            self.stats["avg_response_time"] = (
                self.stats["total_duration"] / self.stats["successful_requests"]
            )
    
    def get_stats(self) -> Dict:
        """Obtener estadísticas"""
        return self.stats.copy()
    
    def clear_stats(self):
        """Limpiar estadísticas"""
        self.stats = {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "total_tokens": 0,
            "total_duration": 0,
            "avg_response_time": 0,
            "last_request": None
        }
    
    async def health_check(self) -> Dict:
        """Verificar salud del servidor Ollama"""
        try:
            await self.ensure_session()
            
            start_time = time.time()
            async with self.session.get(f"{self.base_url}/api/tags") as response:
                response_time = time.time() - start_time
                
                if response.status == 200:
                    data = await response.json()
                    model_count = len(data.get("models", []))
                    
                    return {
                        "status": "healthy",
                        "response_time": response_time,
                        "model_count": model_count,
                        "server_version": response.headers.get("server", "unknown"),
                        "timestamp": datetime.now().isoformat()
                    }
                else:
                    return {
                        "status": "unhealthy",
                        "response_time": response_time,
                        "error": f"HTTP {response.status}",
                        "timestamp": datetime.now().isoformat()
                    }
        
        except Exception as e:
            return {
                "status": "unreachable",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    async def close(self):
        """Cerrar conexiones"""
        if self.session and not self.session.closed:
            await self.session.close()
            self.session = None
        
        self.connected = False
        logger.info("Cliente Ollama cerrado")
    
    async def __aenter__(self):
        """Context manager entry"""
        await self.connect()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        await self.close()
