# core/knowledge_base_manager.py
"""
KnowledgeBaseManager - Gestor de bases de conocimiento.
"""

import os
import json
import sqlite3
import hashlib
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Any
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

class KnowledgeBaseManager:
    """Gestiona bases de conocimiento para búsqueda semántica."""
    
    def __init__(self, config):
        self.config = config
        self.data_dir = Path(config.get("data_dir", Path.home() / ".dragohub" / "knowledge"))
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Inicializar modelo de embeddings
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Inicializar ChromaDB
        self.chroma_client = chromadb.PersistentClient(
            path=str(self.data_dir / "chroma"),
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Base de datos para metadatos
        self.db_path = self.data_dir / "knowledge_bases.db"
        self.init_database()
    
    def init_database(self):
        """Inicializa la base de datos SQLite."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Tabla de bases de conocimiento
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS knowledge_bases (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    created_at TIMESTAMP,
                    updated_at TIMESTAMP
                )
            """)
            
            # Tabla de documentos
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    kb_id TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    file_name TEXT NOT NULL,
                    file_size INTEGER,
                    file_type TEXT,
                    content_hash TEXT,
                    processed_at TIMESTAMP,
                    FOREIGN KEY (kb_id) REFERENCES knowledge_bases (id)
                )
            """)
            
            conn.commit()
    
    def create_knowledge_base(self, name: str, description: str = "") -> str:
        """
        Crea una nueva base de conocimiento.
        
        Args:
            name: Nombre de la base
            description: Descripción opcional
        
        Returns:
            ID de la base creada
        """
        kb_id = hashlib.sha256(f"{name}{datetime.now().timestamp()}".encode()).hexdigest()[:16]
        
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO knowledge_bases (id, name, description, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
            """, (kb_id, name, description, datetime.now(), datetime.now()))
            conn.commit()
        
        # Crear colección en ChromaDB
        self.chroma_client.create_collection(
            name=kb_id,
            metadata={"name": name, "description": description}
        )
        
        return kb_id
    
    def list_knowledge_bases(self) -> List[Dict]:
        """Lista todas las bases de conocimiento."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, name, description FROM knowledge_bases ORDER BY name")
            rows = cursor.fetchall()
        
        return [
            {"id": row[0], "name": row[1], "description": row[2]}
            for row in rows
        ]
    
    def load_knowledge_base(self, kb_id: str) -> bool:
        """
        Carga una base de conocimiento.
        
        Args:
            kb_id: ID de la base
        
        Returns:
            True si se cargó correctamente
        """
        try:
            self.current_kb = self.chroma_client.get_collection(kb_id)
            self.current_kb_id = kb_id
            return True
        except:
            return False
    
    def add_document(self, kb_id: str, file_path: str) -> str:
        """
        Añade un documento a la base de conocimiento.
        
        Args:
            kb_id: ID de la base
            file_path: Ruta del documento
        
        Returns:
            ID del documento añadido
        """
        # Verificar que el archivo existe
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"El archivo no existe: {file_path}")
        
        # Calcular hash del contenido
        with open(file_path, 'rb') as f:
            content_hash = hashlib.sha256(f.read()).hexdigest()
        
        # Extraer texto según tipo de archivo
        content = self.extract_text(file_path)
        if not content:
            raise ValueError(f"No se pudo extraer contenido del archivo: {file_path}")
        
        # Dividir en chunks
        chunks = self.split_into_chunks(content)
        
        # Generar embeddings y añadir a ChromaDB
        collection = self.chroma_client.get_collection(kb_id)
        doc_id = hashlib.sha256(f"{file_path}{content_hash}".encode()).hexdigest()[:16]
        
        for i, chunk in enumerate(chunks):
            chunk_id = f"{doc_id}_chunk_{i}"
            embedding = self.embedding_model.encode(chunk).tolist()
            
            collection.add(
                documents=[chunk],
                embeddings=[embedding],
                metadatas=[{
                    "doc_id": doc_id,
                    "file_path": str(file_path),
                    "file_name": path.name,
                    "chunk_index": i
                }],
                ids=[chunk_id]
            )
        
        # Guardar metadatos en SQLite
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO documents (id, kb_id, file_path, file_name, file_size, file_type, content_hash, processed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                doc_id, kb_id, str(file_path), path.name,
                path.stat().st_size, path.suffix, content_hash, datetime.now()
            ))
            conn.commit()
        
        return doc_id
    
    def extract_text(self, file_path: str) -> str:
        """
        Extrae texto de un documento.
        
        Args:
            file_path: Ruta del documento
        
        Returns:
            Texto extraído
        """
        from PyPDF2 import PdfReader
        import docx
        import markdown
        
        path = Path(file_path)
        suffix = path.suffix.lower()
        
        try:
            if suffix == '.pdf':
                reader = PdfReader(file_path)
                text = ""
                for page in reader.pages:
                    text += page.extract_text()
                return text
            
            elif suffix == '.docx':
                doc = docx.Document(file_path)
                return "\n".join([paragraph.text for paragraph in doc.paragraphs])
            
            elif suffix == '.md':
                with open(file_path, 'r', encoding='utf-8') as f:
                    return f.read()
            
            elif suffix == '.txt':
                with open(file_path, 'r', encoding='utf-8') as f:
                    return f.read()
            
            else:
                # Intentar leer como texto plano
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    return f.read()
        
        except Exception as e:
            raise Exception(f"Error extrayendo texto de {file_path}: {e}")
    
    def split_into_chunks(self, text: str, chunk_size: int = 1000, overlap: int = 100) -> List[str]:
        """
        Divide un texto en chunks.
        
        Args:
            text: Texto a dividir
            chunk_size: Tamaño de cada chunk
            overlap: Superposición entre chunks
        
        Returns:
            Lista de chunks
        """
        words = text.split()
        chunks = []
        
        for i in range(0, len(words), chunk_size - overlap):
            chunk = ' '.join(words[i:i + chunk_size])
            chunks.append(chunk)
            
            if i + chunk_size >= len(words):
                break
        
        return chunks
    
    def query(self, kb_id: str, query: str, n_results: int = 5) -> str:
        """
        Realiza una consulta semántica en la base de conocimiento.
        
        Args:
            kb_id: ID de la base
            query: Texto de la consulta
            n_results: Número de resultados a devolver
        
        Returns:
            Resultados formateados
        """
        collection = self.chroma_client.get_collection(kb_id)
        
        # Generar embedding de la consulta
        query_embedding = self.embedding_model.encode(query).tolist()
        
        # Buscar en ChromaDB
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results
        )
        
        # Formatear resultados
        if not results['documents']:
            return "No se encontraron resultados relevantes."
        
        formatted_results = []
        for i, (doc, metadata) in enumerate(zip(results['documents'][0], results['metadatas'][0])):
            formatted_results.append(f"**Resultado {i+1}** (Documento: {metadata['file_name']})\n")
            formatted_results.append(f"{doc}\n")
            formatted_results.append("---\n")
        
        return "\n".join(formatted_results)
    
    def get_documents(self, kb_id: str) -> List[Dict]:
        """Obtiene la lista de documentos en una base."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, file_name, file_size, processed_at
                FROM documents
                WHERE kb_id = ?
                ORDER BY file_name
            """, (kb_id,))
            rows = cursor.fetchall()
        
        return [
            {
                "id": row[0],
                "name": row[1],
                "size": row[2],
                "processed": row[3]
            }
            for row in rows
        ]
    
    def remove_document(self, kb_id: str, doc_id: str):
        """Elimina un documento de la base."""
        # Eliminar de ChromaDB
        collection = self.chroma_client.get_collection(kb_id)
        
        # Buscar chunks del documento
        results = collection.get(where={"doc_id": doc_id})
        if results['ids']:
            collection.delete(ids=results['ids'])
        
        # Eliminar de SQLite
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM documents WHERE id = ? AND kb_id = ?", (doc_id, kb_id))
            conn.commit()
    
    def delete_knowledge_base(self, kb_id: str):
        """Elimina una base de conocimiento completa."""
        # Eliminar colección de ChromaDB
        try:
            self.chroma_client.delete_collection(kb_id)
        except:
            pass
        
        # Eliminar de SQLite
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM knowledge_bases WHERE id = ?", (kb_id,))
            cursor.execute("DELETE FROM documents WHERE kb_id = ?", (kb_id,))
            conn.commit()