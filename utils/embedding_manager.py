#!/usr/bin/env python3
"""
EmbeddingManager - Gestor de embeddings para búsqueda semántica
"""

import numpy as np
from typing import List, Dict, Optional, Tuple, Any, Union
from dataclasses import dataclass
import logging
import pickle
import hashlib
from pathlib import Path
import json

logger = logging.getLogger(__name__)

@dataclass
class EmbeddingResult:
    """Resultado de embedding"""
    vector: np.ndarray
    model: str
    metadata: Dict[str, Any]
    hash: str

class EmbeddingManager:
    """Gestor de embeddings con soporte para múltiples modelos"""
    
    def __init__(self, cache_dir: str = "data/embeddings", default_model: str = "all-MiniLM-L6-v2"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True, parents=True)
        
        self.default_model = default_model
        self.models = {}
        self.cache = {}
        
        # Cargar modelos disponibles
        self._load_available_models()
        
    def _load_available_models(self):
        """Cargar modelos de embeddings disponibles"""
        try:
            # Intentar cargar sentence-transformers
            import sentence_transformers
            self.models["all-MiniLM-L6-v2"] = {
                "name": "all-MiniLM-L6-v2",
                "dimensions": 384,
                "type": "sentence_transformers"
            }
            self.models["all-mpnet-base-v2"] = {
                "name": "all-mpnet-base-v2",
                "dimensions": 768,
                "type": "sentence_transformers"
            }
            logger.info("Modelos sentence-transformers cargados")
            
        except ImportError:
            logger.warning("sentence-transformers no disponible")
            
        try:
            # Intentar cargar OpenAI (para embeddings remotos)
            import openai
            self.models["text-embedding-ada-002"] = {
                "name": "text-embedding-ada-002",
                "dimensions": 1536,
                "type": "openai",
                "api_key_required": True
            }
            logger.info("Modelo OpenAI disponible (requiere API key)")
            
        except ImportError:
            logger.warning("OpenAI no disponible")
            
        # Modelo simple local (fallback)
        self.models["simple"] = {
            "name": "simple",
            "dimensions": 128,
            "type": "local"
        }
        
    def get_embedding(self, text: str, model: Optional[str] = None, 
                     cache: bool = True) -> Optional[EmbeddingResult]:
        """
        Obtener embedding para texto
        
        Args:
            text: Texto a procesar
            model: Modelo a usar (None para default)
            cache: Usar cache
            
        Returns:
            EmbeddingResult o None si hay error
        """
        model_name = model or self.default_model
        
        # Generar hash para cache
        text_hash = self._generate_hash(text, model_name)
        
        # Verificar cache
        if cache and text_hash in self.cache:
            logger.debug(f"Embedding encontrado en cache: {text_hash[:16]}")
            return self.cache[text_hash]
            
        # Obtener embedding según modelo
        if model_name not in self.models:
            logger.error(f"Modelo no disponible: {model_name}")
            return None
            
        model_info = self.models[model_name]
        embedding = None
        
        try:
            if model_info["type"] == "sentence_transformers":
                embedding = self._get_sentence_transformers_embedding(text, model_name)
            elif model_info["type"] == "openai":
                embedding = self._get_openai_embedding(text, model_name)
            elif model_info["type"] == "local":
                embedding = self._get_simple_embedding(text)
            else:
                logger.error(f"Tipo de modelo no soportado: {model_info['type']}")
                return None
                
        except Exception as e:
            logger.error(f"Error obteniendo embedding: {e}")
            return None
            
        if embedding is None:
            return None
            
        # Crear resultado
        result = EmbeddingResult(
            vector=embedding,
            model=model_name,
            metadata={
                "text_length": len(text),
                "model_dimensions": model_info["dimensions"]
            },
            hash=text_hash
        )
        
        # Guardar en cache
        if cache:
            self.cache[text_hash] = result
            self._save_to_cache(text_hash, result)
            
        return result
        
    def _get_sentence_transformers_embedding(self, text: str, model_name: str) -> Optional[np.ndarray]:
        """Obtener embedding usando sentence-transformers"""
        try:
            from sentence_transformers import SentenceTransformer
            
            # Cargar modelo (cache local)
            model_key = f"st_{model_name}"
            if model_key not in self.models:
                logger.info(f"Cargando modelo: {model_name}")
                model = SentenceTransformer(model_name)
                self.models[model_key] = model
            else:
                model = self.models[model_key]
                
            # Generar embedding
            embedding = model.encode(text, show_progress_bar=False)
            return embedding
            
        except Exception as e:
            logger.error(f"Error con sentence-transformers: {e}")
            return None
            
    def _get_openai_embedding(self, text: str, model_name: str) -> Optional[np.ndarray]:
        """Obtener embedding usando OpenAI"""
        try:
            import openai
            
            # Verificar API key
            if not hasattr(openai, 'api_key') or not openai.api_key:
                logger.error("OpenAI API key no configurada")
                return None
                
            response = openai.Embedding.create(
                model=model_name,
                input=text
            )
            
            embedding = np.array(response['data'][0]['embedding'])
            return embedding
            
        except Exception as e:
            logger.error(f"Error con OpenAI: {e}")
            return None
            
    def _get_simple_embedding(self, text: str) -> np.ndarray:
        """Embedding simple local (basado en hash)"""
        # Este es un embedding dummy para pruebas
        # En producción, usar un modelo real
        
        # Generar vector pseudoaleatorio basado en hash del texto
        text_hash = hashlib.md5(text.encode()).hexdigest()
        
        # Convertir hash a vector de 128 dimensiones
        vector = np.zeros(128, dtype=np.float32)
        
        for i in range(0, min(32, len(text_hash)), 2):
            hex_pair = text_hash[i:i+2]
            try:
                value = int(hex_pair, 16) / 255.0
                vector[i//2] = value
            except:
                pass
                
        # Normalizar
        norm = np.linalg.norm(vector)
        if norm > 0:
            vector = vector / norm
            
        return vector
        
    def _generate_hash(self, text: str, model: str) -> str:
        """Generar hash para texto y modelo"""
        content = f"{model}:{text}"
        return hashlib.md5(content.encode()).hexdigest()
        
    def _save_to_cache(self, hash_key: str, result: EmbeddingResult):
        """Guardar embedding en cache de disco"""
        try:
            cache_file = self.cache_dir / f"{hash_key}.pkl"
            
            # Preparar datos para serialización
            data = {
                'vector': result.vector,
                'model': result.model,
                'metadata': result.metadata,
                'hash': result.hash
            }
            
            with open(cache_file, 'wb') as f:
                pickle.dump(data, f)
                
        except Exception as e:
            logger.error(f"Error guardando en cache: {e}")
            
    def _load_from_cache(self, hash_key: str) -> Optional[EmbeddingResult]:
        """Cargar embedding desde cache de disco"""
        try:
            cache_file = self.cache_dir / f"{hash_key}.pkl"
            
            if not cache_file.exists():
                return None
                
            with open(cache_file, 'rb') as f:
                data = pickle.load(f)
                
            result = EmbeddingResult(
                vector=data['vector'],
                model=data['model'],
                metadata=data['metadata'],
                hash=data['hash']
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Error cargando desde cache: {e}")
            return None
            
    def batch_embed(self, texts: List[str], model: Optional[str] = None,
                   batch_size: int = 32) -> List[Optional[EmbeddingResult]]:
        """
        Obtener embeddings para múltiples textos
        
        Args:
            texts: Lista de textos
            model: Modelo a usar
            batch_size: Tamaño de lote
            
        Returns:
            Lista de EmbeddingResult
        """
        model_name = model or self.default_model
        
        # Verificar si el modelo soporta batch
        model_info = self.models.get(model_name, {})
        if model_info.get("type") == "sentence_transformers":
            return self._batch_sentence_transformers(texts, model_name, batch_size)
        elif model_info.get("type") == "openai":
            return self._batch_openai(texts, model_name, batch_size)
        else:
            # Procesar uno por uno
            results = []
            for text in texts:
                result = self.get_embedding(text, model_name)
                results.append(result)
            return results
            
    def _batch_sentence_transformers(self, texts: List[str], model_name: str,
                                    batch_size: int) -> List[Optional[EmbeddingResult]]:
        """Batch processing con sentence-transformers"""
        try:
            from sentence_transformers import SentenceTransformer
            
            model_key = f"st_{model_name}"
            if model_key not in self.models:
                model = SentenceTransformer(model_name)
                self.models[model_key] = model
            else:
                model = self.models[model_key]
                
            embeddings = model.encode(texts, show_progress_bar=False, batch_size=batch_size)
            
            results = []
            for text, embedding in zip(texts, embeddings):
                text_hash = self._generate_hash(text, model_name)
                
                result = EmbeddingResult(
                    vector=embedding,
                    model=model_name,
                    metadata={
                        "text_length": len(text),
                        "model_dimensions": embedding.shape[0]
                    },
                    hash=text_hash
                )
                
                # Guardar en cache
                self.cache[text_hash] = result
                results.append(result)
                
            return results
            
        except Exception as e:
            logger.error(f"Error en batch sentence-transformers: {e}")
            return [None] * len(texts)
            
    def _batch_openai(self, texts: List[str], model_name: str,
                     batch_size: int) -> List[Optional[EmbeddingResult]]:
        """Batch processing con OpenAI"""
        try:
            import openai
            
            if not hasattr(openai, 'api_key') or not openai.api_key:
                logger.error("OpenAI API key no configurada")
                return [None] * len(texts)
                
            # OpenAI tiene límites de batch
            max_batch_size = 2048  # Límite de OpenAI
            
            all_results = []
            
            for i in range(0, len(texts), max_batch_size):
                batch = texts[i:i+max_batch_size]
                
                response = openai.Embedding.create(
                    model=model_name,
                    input=batch
                )
                
                for text, data in zip(batch, response['data']):
                    text_hash = self._generate_hash(text, model_name)
                    
                    result = EmbeddingResult(
                        vector=np.array(data['embedding']),
                        model=model_name,
                        metadata={
                            "text_length": len(text),
                            "model_dimensions": len(data['embedding'])
                        },
                        hash=text_hash
                    )
                    
                    self.cache[text_hash] = result
                    all_results.append(result)
                    
            return all_results
            
        except Exception as e:
            logger.error(f"Error en batch OpenAI: {e}")
            return [None] * len(texts)
            
    def similarity(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """
        Calcular similitud entre embeddings
        
        Args:
            embedding1: Primer embedding
            embedding2: Segundo embedding
            
        Returns:
            Score de similitud (0-1)
        """
        # Asegurar que sean arrays numpy
        if not isinstance(embedding1, np.ndarray):
            embedding1 = np.array(embedding1)
        if not isinstance(embedding2, np.ndarray):
            embedding2 = np.array(embedding2)
            
        # Normalizar
        norm1 = np.linalg.norm(embedding1)
        norm2 = np.linalg.norm(embedding2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
            
        embedding1_norm = embedding1 / norm1
        embedding2_norm = embedding2 / norm2
        
        # Producto punto (cosine similarity)
        similarity = np.dot(embedding1_norm, embedding2_norm)
        
        # Asegurar rango [-1, 1]
        similarity = max(-1.0, min(1.0, similarity))
        
        # Convertir a [0, 1]
        return (similarity + 1) / 2
        
    def find_similar(self, query_embedding: np.ndarray, 
                    candidate_embeddings: List[np.ndarray],
                    top_k: int = 10) -> List[Tuple[int, float]]:
        """
        Encontrar embeddings más similares
        
        Args:
            query_embedding: Embedding de consulta
            candidate_embeddings: Lista de embeddings candidatos
            top_k: Número de resultados a retornar
            
        Returns:
            Lista de (índice, similitud)
        """
        similarities = []
        
        for i, candidate in enumerate(candidate_embeddings):
            sim = self.similarity(query_embedding, candidate)
            similarities.append((i, sim))
            
        # Ordenar por similitud descendente
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        return similarities[:top_k]
        
    def extract_keywords(self, text: str, top_n: int = 10, 
                        model: Optional[str] = None) -> List[Tuple[str, float]]:
        """
        Extraer palabras clave usando embeddings
        
        Args:
            text: Texto a analizar
            top_n: Número de palabras clave
            model: Modelo a usar
            
        Returns:
            Lista de (palabra, relevancia)
        """
        # Tokenizar texto
        words = text.lower().split()
        
        # Filtrar palabras comunes y cortas
        stop_words = {"el", "la", "los", "las", "un", "una", "unos", "unas",
                     "y", "o", "de", "en", "a", "por", "para", "con", "sin",
                     "sobre", "entre", "hasta", "desde", "que", "se", "su",
                     "sus", "al", "del", "lo", "como", "más", "pero", "este",
                     "esta", "esto", "estos", "estas", "ese", "esa", "eso",
                     "esos", "esas", "aquel", "aquella", "aquello", "aquellos",
                     "aquellas"}
        
        filtered_words = [w for w in words if len(w) > 2 and w not in stop_words]
        
        if not filtered_words:
            return []
            
        # Obtener embedding del texto completo
        text_embedding = self.get_embedding(text, model)
        if text_embedding is None:
            return []
            
        # Obtener embeddings para cada palabra
        word_embeddings = []
        valid_words = []
        
        for word in filtered_words:
            word_embedding = self.get_embedding(word, model)
            if word_embedding is not None:
                word_embeddings.append(word_embedding.vector)
                valid_words.append(word)
                
        if not word_embeddings:
            return []
            
        # Calcular similitud de cada palabra con el texto
        keywords = []
        for word, embedding in zip(valid_words, word_embeddings):
            similarity = self.similarity(text_embedding.vector, embedding)
            keywords.append((word, similarity))
            
        # Ordenar por similitud
        keywords.sort(key=lambda x: x[1], reverse=True)
        
        # Agrupar palabras similares
        final_keywords = []
        used_words = set()
        
        for word, score in keywords:
            if word not in used_words:
                final_keywords.append((word, score))
                used_words.add(word)
                
                # Saltar palabras muy similares
                if len(final_keywords) >= top_n:
                    break
                    
        return final_keywords
        
    def get_model_info(self, model_name: str) -> Optional[Dict]:
        """Obtener información del modelo"""
        return self.models.get(model_name)
        
    def list_models(self) -> List[str]:
        """Listar modelos disponibles"""
        return list(self.models.keys())
        
    def clear_cache(self):
        """Limpiar cache"""
        self.cache.clear()
        
    def save_model(self, model_name: str, path: str):
        """Guardar modelo en disco"""
        # Implementación específica según tipo de modelo
        pass
        
    def load_model(self, path: str) -> bool:
        """Cargar modelo desde disco"""
        # Implementación específica según tipo de modelo
        pass