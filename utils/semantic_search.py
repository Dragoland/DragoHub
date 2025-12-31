#!/usr/bin/env python3
"""
SemanticSearch - Búsqueda semántica basada en embeddings
"""

import numpy as np
from typing import List, Dict, Optional, Tuple, Any, Union
from dataclasses import dataclass
import logging
from pathlib import Path
import json
import pickle

from .embedding_manager import EmbeddingManager, EmbeddingResult

logger = logging.getLogger(__name__)

@dataclass
class SearchResult:
    """Resultado de búsqueda semántica"""
    id: str
    score: float
    content: str
    metadata: Dict[str, Any]
    embedding: Optional[np.ndarray] = None

class SemanticSearch:
    """Motor de búsqueda semántica"""
    
    def __init__(self, embedding_manager: Optional[EmbeddingManager] = None,
                 index_path: str = "data/search_index"):
        self.embedding_manager = embedding_manager or EmbeddingManager()
        self.index_path = Path(index_path)
        self.index_path.mkdir(exist_ok=True, parents=True)
        
        self.documents: Dict[str, Dict] = {}
        self.embeddings: Dict[str, np.ndarray] = {}
        self.index_loaded = False
        
        # Cargar índice si existe
        self.load_index()
        
    def add_document(self, doc_id: str, content: str, 
                    metadata: Optional[Dict] = None, 
                    embedding: Optional[np.ndarray] = None,
                    model: str = "all-MiniLM-L6-v2") -> bool:
        """
        Añadir documento al índice
        
        Args:
            doc_id: ID único del documento
            content: Contenido del documento
            metadata: Metadatos adicionales
            embedding: Embedding precalculado (opcional)
            model: Modelo a usar para embedding
            
        Returns:
            True si se añadió exitosamente
        """
        if doc_id in self.documents:
            logger.warning(f"Documento {doc_id} ya existe, actualizando")
            
        # Generar embedding si no se proporciona
        if embedding is None:
            result = self.embedding_manager.get_embedding(content, model)
            if result is None:
                logger.error(f"No se pudo generar embedding para documento {doc_id}")
                return False
            embedding = result.vector
        else:
            # Asegurar que es numpy array
            if not isinstance(embedding, np.ndarray):
                embedding = np.array(embedding)
                
        # Guardar documento
        self.documents[doc_id] = {
            'id': doc_id,
            'content': content,
            'metadata': metadata or {},
            'model': model,
            'embedding_hash': self._generate_hash(embedding)
        }
        
        # Guardar embedding
        self.embeddings[doc_id] = embedding
        
        self.index_loaded = True
        return True
        
    def add_documents(self, documents: List[Dict], batch_size: int = 32) -> int:
        """
        Añadir múltiples documentos
        
        Args:
            documents: Lista de documentos con keys: id, content, metadata (opcional)
            batch_size: Tamaño de lote para embeddings
            
        Returns:
            Número de documentos añadidos
        """
        added_count = 0
        
        # Preparar textos para batch processing
        texts = [doc['content'] for doc in documents]
        ids = [doc['id'] for doc in documents]
        metadatas = [doc.get('metadata', {}) for doc in documents]
        
        # Obtener embeddings en batch
        model = "all-MiniLM-L6-v2"  # Modelo por defecto
        results = self.embedding_manager.batch_embed(texts, model, batch_size)
        
        for doc_id, content, metadata, result in zip(ids, texts, metadatas, results):
            if result is not None:
                success = self.add_document(
                    doc_id=doc_id,
                    content=content,
                    metadata=metadata,
                    embedding=result.vector,
                    model=model
                )
                if success:
                    added_count += 1
                    
        # Guardar índice después de añadir
        if added_count > 0:
            self.save_index()
            
        return added_count
        
    def search(self, query: str, top_k: int = 10, 
               model: Optional[str] = None,
               threshold: float = 0.0) -> List[SearchResult]:
        """
        Buscar documentos similares
        
        Args:
            query: Consulta de búsqueda
            top_k: Número de resultados
            model: Modelo a usar para embedding
            threshold: Umbral mínimo de similitud
            
        Returns:
            Lista de resultados ordenados por relevancia
        """
        if not self.documents:
            return []
            
        # Obtener embedding de la consulta
        query_result = self.embedding_manager.get_embedding(query, model)
        if query_result is None:
            return []
            
        query_embedding = query_result.vector
        
        # Calcular similitudes
        similarities = []
        for doc_id, doc_embedding in self.embeddings.items():
            similarity = self.embedding_manager.similarity(query_embedding, doc_embedding)
            if similarity >= threshold:
                similarities.append((doc_id, similarity))
                
        # Ordenar por similitud
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        # Construir resultados
        results = []
        for doc_id, score in similarities[:top_k]:
            doc = self.documents[doc_id]
            result = SearchResult(
                id=doc_id,
                score=score,
                content=doc['content'],
                metadata=doc['metadata'],
                embedding=self.embeddings.get(doc_id)
            )
            results.append(result)
            
        return results
        
    def search_by_embedding(self, query_embedding: np.ndarray, 
                           top_k: int = 10,
                           threshold: float = 0.0) -> List[SearchResult]:
        """
        Buscar usando embedding directamente
        
        Args:
            query_embedding: Embedding de consulta
            top_k: Número de resultados
            threshold: Umbral mínimo de similitud
            
        Returns:
            Lista de resultados ordenados por relevancia
        """
        if not self.documents:
            return []
            
        # Calcular similitudes
        similarities = []
        for doc_id, doc_embedding in self.embeddings.items():
            similarity = self.embedding_manager.similarity(query_embedding, doc_embedding)
            if similarity >= threshold:
                similarities.append((doc_id, similarity))
                
        # Ordenar por similitud
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        # Construir resultados
        results = []
        for doc_id, score in similarities[:top_k]:
            doc = self.documents[doc_id]
            result = SearchResult(
                id=doc_id,
                score=score,
                content=doc['content'],
                metadata=doc['metadata'],
                embedding=self.embeddings.get(doc_id)
            )
            results.append(result)
            
        return results
        
    def remove_document(self, doc_id: str) -> bool:
        """
        Remover documento del índice
        
        Args:
            doc_id: ID del documento a remover
            
        Returns:
            True si se removió exitosamente
        """
        if doc_id in self.documents:
            del self.documents[doc_id]
            
        if doc_id in self.embeddings:
            del self.embeddings[doc_id]
            
        return True
        
    def update_document(self, doc_id: str, content: Optional[str] = None,
                       metadata: Optional[Dict] = None) -> bool:
        """
        Actualizar documento existente
        
        Args:
            doc_id: ID del documento
            content: Nuevo contenido (opcional)
            metadata: Nuevos metadatos (opcional)
            
        Returns:
            True si se actualizó exitosamente
        """
        if doc_id not in self.documents:
            logger.error(f"Documento {doc_id} no encontrado")
            return False
            
        doc = self.documents[doc_id]
        
        if content is not None:
            # Recalcular embedding si el contenido cambió
            result = self.embedding_manager.get_embedding(content, doc['model'])
            if result is None:
                return False
                
            self.embeddings[doc_id] = result.vector
            doc['content'] = content
            doc['embedding_hash'] = self._generate_hash(result.vector)
            
        if metadata is not None:
            doc['metadata'].update(metadata)
            
        return True
        
    def get_document(self, doc_id: str) -> Optional[Dict]:
        """Obtener documento por ID"""
        return self.documents.get(doc_id)
        
    def get_document_count(self) -> int:
        """Obtener número de documentos en índice"""
        return len(self.documents)
        
    def clear_index(self):
        """Limpiar índice completo"""
        self.documents.clear()
        self.embeddings.clear()
        self.index_loaded = False
        
    def save_index(self, path: Optional[str] = None):
        """
        Guardar índice en disco
        
        Args:
            path: Ruta donde guardar (None para usar path por defecto)
        """
        save_path = Path(path) if path else self.index_path
        save_path.mkdir(exist_ok=True, parents=True)
        
        try:
            # Guardar documentos
            docs_file = save_path / "documents.json"
            with open(docs_file, 'w') as f:
                # Convertir numpy arrays a listas para JSON
                json_docs = {}
                for doc_id, doc in self.documents.items():
                    json_doc = doc.copy()
                    # Asegurar que todos los valores sean serializables
                    for key, value in json_doc.items():
                        if isinstance(value, np.ndarray):
                            json_doc[key] = value.tolist()
                    json_docs[doc_id] = json_doc
                    
                json.dump(json_docs, f, indent=2, ensure_ascii=False)
                
            # Guardar embeddings
            embeddings_file = save_path / "embeddings.pkl"
            with open(embeddings_file, 'wb') as f:
                pickle.dump(self.embeddings, f)
                
            logger.info(f"Índice guardado en {save_path}")
            
        except Exception as e:
            logger.error(f"Error guardando índice: {e}")
            
    def load_index(self, path: Optional[str] = None) -> bool:
        """
        Cargar índice desde disco
        
        Args:
            path: Ruta desde donde cargar (None para usar path por defecto)
            
        Returns:
            True si se cargó exitosamente
        """
        load_path = Path(path) if path else self.index_path
        
        try:
            # Cargar documentos
            docs_file = load_path / "documents.json"
            if docs_file.exists():
                with open(docs_file, 'r') as f:
                    json_docs = json.load(f)
                    
                # Convertir listas a numpy arrays
                for doc_id, doc in json_docs.items():
                    self.documents[doc_id] = doc
                    
            # Cargar embeddings
            embeddings_file = load_path / "embeddings.pkl"
            if embeddings_file.exists():
                with open(embeddings_file, 'rb') as f:
                    self.embeddings = pickle.load(f)
                    
            self.index_loaded = True
            logger.info(f"Índice cargado desde {load_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error cargando índice: {e}")
            return False
            
    def _generate_hash(self, embedding: np.ndarray) -> str:
        """Generar hash para embedding"""
        import hashlib
        # Convertir a bytes y hash
        return hashlib.md5(embedding.tobytes()).hexdigest()
        
    def build_index_from_directory(self, directory: str, 
                                  extensions: List[str] = None,
                                  recursive: bool = True) -> int:
        """
        Construir índice desde directorio de archivos
        
        Args:
            directory: Directorio a indexar
            extensions: Extensiones de archivo a incluir
            recursive: Buscar recursivamente en subdirectorios
            
        Returns:
            Número de documentos indexados
        """
        if extensions is None:
            extensions = ['.txt', '.md', '.json', '.xml', '.html', '.pdf']
            
        dir_path = Path(directory)
        if not dir_path.exists():
            logger.error(f"Directorio no existe: {directory}")
            return 0
            
        documents = []
        
        # Buscar archivos
        if recursive:
            file_paths = dir_path.rglob('*')
        else:
            file_paths = dir_path.glob('*')
            
        for file_path in file_paths:
            if file_path.is_file() and file_path.suffix.lower() in extensions:
                try:
                    # Leer contenido según tipo de archivo
                    content = self._read_file_content(file_path)
                    if content:
                        doc_id = f"file:{file_path.relative_to(dir_path)}"
                        
                        documents.append({
                            'id': doc_id,
                            'content': content,
                            'metadata': {
                                'path': str(file_path),
                                'size': file_path.stat().st_size,
                                'modified': file_path.stat().st_mtime
                            }
                        })
                        
                except Exception as e:
                    logger.error(f"Error procesando {file_path}: {e}")
                    
        # Añadir documentos al índice
        added = self.add_documents(documents)
        return added
        
    def _read_file_content(self, file_path: Path) -> Optional[str]:
        """Leer contenido de archivo según tipo"""
        extension = file_path.suffix.lower()
        
        try:
            if extension == '.pdf':
                # Requiere PyPDF2 o pdfminer
                import PyPDF2
                with open(file_path, 'rb') as f:
                    pdf_reader = PyPDF2.PdfReader(f)
                    text = ""
                    for page in pdf_reader.pages:
                        text += page.extract_text()
                    return text
                    
            elif extension in ['.docx', '.doc']:
                # Requiere python-docx
                import docx
                doc = docx.Document(file_path)
                return "\n".join([para.text for para in doc.paragraphs])
                
            elif extension == '.html':
                # Extraer texto de HTML
                from bs4 import BeautifulSoup
                with open(file_path, 'r', encoding='utf-8') as f:
                    soup = BeautifulSoup(f.read(), 'html.parser')
                    return soup.get_text()
                    
            else:
                # Archivos de texto plano
                with open(file_path, 'r', encoding='utf-8') as f:
                    return f.read()
                    
        except ImportError:
            logger.warning(f"Librería no disponible para {extension}, intentando como texto plano")
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    return f.read()
            except:
                return None
                
        except Exception as e:
            logger.error(f"Error leyendo {file_path}: {e}")
            return None
            
    def export_results(self, results: List[SearchResult], 
                      format: str = 'json') -> str:
        """
        Exportar resultados de búsqueda
        
        Args:
            results: Resultados a exportar
            format: Formato de exportación (json, csv, txt)
            
        Returns:
            Resultados formateados como string
        """
        if format == 'json':
            import json
            data = []
            for result in results:
                data.append({
                    'id': result.id,
                    'score': result.score,
                    'content': result.content[:500] + '...' if len(result.content) > 500 else result.content,
                    'metadata': result.metadata
                })
            return json.dumps(data, indent=2, ensure_ascii=False)
            
        elif format == 'csv':
            import csv
            import io
            
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(['ID', 'Score', 'Content', 'Metadata'])
            
            for result in results:
                writer.writerow([
                    result.id,
                    result.score,
                    result.content[:200],
                    str(result.metadata)
                ])
                
            return output.getvalue()
            
        else:  # txt
            lines = []
            for i, result in enumerate(results, 1):
                lines.append(f"{i}. [{result.score:.3f}] {result.id}")
                lines.append(f"   {result.content[:200]}...")
                lines.append("")
            return "\n".join(lines)
            
    def get_statistics(self) -> Dict[str, Any]:
        """Obtener estadísticas del índice"""
        total_docs = len(self.documents)
        
        if total_docs == 0:
            return {"total_documents": 0}
            
        # Calcular estadísticas de embeddings
        embedding_dims = []
        for embedding in self.embeddings.values():
            embedding_dims.append(embedding.shape[0])
            
        avg_dim = np.mean(embedding_dims) if embedding_dims else 0
        
        return {
            "total_documents": total_docs,
            "embedding_dimensions_avg": avg_dim,
            "embedding_dimensions_min": min(embedding_dims) if embedding_dims else 0,
            "embedding_dimensions_max": max(embedding_dims) if embedding_dims else 0,
            "models_used": list(set(doc.get('model', 'unknown') for doc in self.documents.values()))
        }