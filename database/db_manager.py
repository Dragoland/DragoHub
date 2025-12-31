"""
Gestión de base de datos SQLite para Drago-Hub.
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
import logging

logger = logging.getLogger(__name__)

@dataclass
class Conversation:
    """Modelo de conversación."""
    id: Optional[int] = None
    title: str = "Nueva conversación"
    model: str = ""
    created_at: str = ""
    updated_at: str = ""
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
        if not self.updated_at:
            self.updated_at = self.created_at

@dataclass
class Message:
    """Modelo de mensaje."""
    id: Optional[int] = None
    conversation_id: int = 0
    role: str = "user"  # user, assistant, system
    content: str = ""
    metadata: Dict[str, Any] = None
    timestamp: str = ""
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()

@dataclass
class Document:
    """Modelo de documento."""
    id: Optional[int] = None
    name: str = ""
    path: str = ""
    type: str = ""  # pdf, docx, txt, image, etc.
    size: int = 0
    processed: bool = False
    embedding: Optional[bytes] = None
    metadata: Dict[str, Any] = None
    created_at: str = ""
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        if not self.created_at:
            self.created_at = datetime.now().isoformat()

class Database:
    """Clase principal de gestión de base de datos."""
    
    def __init__(self, db_path: Optional[Path] = None):
        if db_path is None:
            from core.config_manager import ConfigManager
            config = ConfigManager()
            db_path = Path(config.get("database/path", "data/databases/drago.db"))
        
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.db_path = db_path
        self.connection = None
        self.cursor = None
        self.connect()
        self.create_tables()
    
    def connect(self):
        """Conectar a la base de datos."""
        try:
            self.connection = sqlite3.connect(
                str(self.db_path),
                check_same_thread=False,
                timeout=30
            )
            self.connection.row_factory = sqlite3.Row
            self.cursor = self.connection.cursor()
            
            # Habilitar WAL para mejor concurrencia
            self.cursor.execute("PRAGMA journal_mode=WAL")
            self.cursor.execute("PRAGMA foreign_keys=ON")
            self.cursor.execute("PRAGMA synchronous=NORMAL")
            
            logger.info(f"Base de datos conectada: {self.db_path}")
        except sqlite3.Error as e:
            logger.error(f"Error al conectar a la base de datos: {e}")
            raise
    
    def create_tables(self):
        """Crear tablas necesarias."""
        try:
            # Tabla de conversaciones
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    model TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    metadata TEXT DEFAULT '{}'
                )
            """)
            
            # Tabla de mensajes
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    metadata TEXT DEFAULT '{}',
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY (conversation_id) 
                        REFERENCES conversations(id) ON DELETE CASCADE
                )
            """)
            
            # Tabla de documentos
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    path TEXT UNIQUE NOT NULL,
                    type TEXT NOT NULL,
                    size INTEGER NOT NULL,
                    processed BOOLEAN DEFAULT 0,
                    embedding BLOB,
                    metadata TEXT DEFAULT '{}',
                    created_at TEXT NOT NULL
                )
            """)
            
            # Tabla de perfiles
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    settings TEXT DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    is_active BOOLEAN DEFAULT 0
                )
            """)
            
            # Tabla de plugins
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS plugins (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    enabled BOOLEAN DEFAULT 1,
                    settings TEXT DEFAULT '{}',
                    installed_at TEXT NOT NULL
                )
            """)
            
            # Índices para mejor rendimiento
            self.cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_messages_conversation 
                ON messages(conversation_id)
            """)
            
            self.cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_conversations_updated 
                ON conversations(updated_at DESC)
            """)
            
            self.connection.commit()
            logger.info("Tablas creadas/verificadas correctamente")
            
        except sqlite3.Error as e:
            logger.error(f"Error al crear tablas: {e}")
            raise
    
    # ========== OPERACIONES CONVERSACIONES ==========
    
    def create_conversation(self, conversation: Conversation) -> int:
        """Crear nueva conversación."""
        try:
            self.cursor.execute("""
                INSERT INTO conversations 
                (title, model, created_at, updated_at, metadata)
                VALUES (?, ?, ?, ?, ?)
            """, (
                conversation.title,
                conversation.model,
                conversation.created_at,
                conversation.updated_at,
                json.dumps(conversation.metadata)
            ))
            conversation_id = self.cursor.lastrowid
            self.connection.commit()
            return conversation_id
        except sqlite3.Error as e:
            logger.error(f"Error al crear conversación: {e}")
            raise
    
    def get_conversations(self, limit: int = 100, offset: int = 0) -> List[Dict]:
        """Obtener lista de conversaciones."""
        try:
            self.cursor.execute("""
                SELECT * FROM conversations 
                ORDER BY updated_at DESC 
                LIMIT ? OFFSET ?
            """, (limit, offset))
            
            conversations = []
            for row in self.cursor.fetchall():
                conv = dict(row)
                conv['metadata'] = json.loads(conv['metadata'])
                conversations.append(conv)
            
            return conversations
        except sqlite3.Error as e:
            logger.error(f"Error al obtener conversaciones: {e}")
            return []
    
    def update_conversation(self, conversation_id: int, **kwargs):
        """Actualizar conversación."""
        try:
            if 'metadata' in kwargs and isinstance(kwargs['metadata'], dict):
                kwargs['metadata'] = json.dumps(kwargs['metadata'])
            
            set_clause = ", ".join([f"{k} = ?" for k in kwargs.keys()])
            values = list(kwargs.values())
            values.append(conversation_id)
            
            query = f"UPDATE conversations SET {set_clause} WHERE id = ?"
            self.cursor.execute(query, values)
            self.connection.commit()
            
        except sqlite3.Error as e:
            logger.error(f"Error al actualizar conversación: {e}")
            raise
    
    def delete_conversation(self, conversation_id: int):
        """Eliminar conversación y sus mensajes."""
        try:
            self.cursor.execute(
                "DELETE FROM conversations WHERE id = ?",
                (conversation_id,)
            )
            self.connection.commit()
        except sqlite3.Error as e:
            logger.error(f"Error al eliminar conversación: {e}")
            raise
    
    # ========== OPERACIONES MENSAJES ==========
    
    def add_message(self, message: Message) -> int:
        """Añadir mensaje a una conversación."""
        try:
            self.cursor.execute("""
                INSERT INTO messages 
                (conversation_id, role, content, metadata, timestamp)
                VALUES (?, ?, ?, ?, ?)
            """, (
                message.conversation_id,
                message.role,
                message.content,
                json.dumps(message.metadata),
                message.timestamp
            ))
            message_id = self.cursor.lastrowid
            
            # Actualizar fecha de modificación de la conversación
            self.cursor.execute("""
                UPDATE conversations 
                SET updated_at = ? 
                WHERE id = ?
            """, (datetime.now().isoformat(), message.conversation_id))
            
            self.connection.commit()
            return message_id
            
        except sqlite3.Error as e:
            logger.error(f"Error al añadir mensaje: {e}")
            raise
    
    def get_messages(self, conversation_id: int, limit: int = 100) -> List[Dict]:
        """Obtener mensajes de una conversación."""
        try:
            self.cursor.execute("""
                SELECT * FROM messages 
                WHERE conversation_id = ? 
                ORDER BY timestamp ASC 
                LIMIT ?
            """, (conversation_id, limit))
            
            messages = []
            for row in self.cursor.fetchall():
                msg = dict(row)
                msg['metadata'] = json.loads(msg['metadata'])
                messages.append(msg)
            
            return messages
        except sqlite3.Error as e:
            logger.error(f"Error al obtener mensajes: {e}")
            return []
    
    def update_message(self, message_id: int, **kwargs):
        """Actualizar mensaje."""
        try:
            if 'metadata' in kwargs and isinstance(kwargs['metadata'], dict):
                kwargs['metadata'] = json.dumps(kwargs['metadata'])
            
            set_clause = ", ".join([f"{k} = ?" for k in kwargs.keys()])
            values = list(kwargs.values())
            values.append(message_id)
            
            query = f"UPDATE messages SET {set_clause} WHERE id = ?"
            self.cursor.execute(query, values)
            self.connection.commit()
            
        except sqlite3.Error as e:
            logger.error(f"Error al actualizar mensaje: {e}")
            raise
    
    # ========== OPERACIONES DOCUMENTOS ==========
    
    def add_document(self, document: Document) -> int:
        """Añadir documento a la base de datos."""
        try:
            self.cursor.execute("""
                INSERT INTO documents 
                (name, path, type, size, processed, embedding, metadata, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                document.name,
                document.path,
                document.type,
                document.size,
                int(document.processed),
                document.embedding,
                json.dumps(document.metadata),
                document.created_at
            ))
            document_id = self.cursor.lastrowid
            self.connection.commit()
            return document_id
        except sqlite3.Error as e:
            logger.error(f"Error al añadir documento: {e}")
            raise
    
    def get_documents(self, limit: int = 100) -> List[Dict]:
        """Obtener lista de documentos."""
        try:
            self.cursor.execute("""
                SELECT * FROM documents 
                ORDER BY created_at DESC 
                LIMIT ?
            """, (limit,))
            
            documents = []
            for row in self.cursor.fetchall():
                doc = dict(row)
                doc['metadata'] = json.loads(doc['metadata'])
                doc['processed'] = bool(doc['processed'])
                documents.append(doc)
            
            return documents
        except sqlite3.Error as e:
            logger.error(f"Error al obtener documentos: {e}")
            return []
    
    def search_documents(self, query: str) -> List[Dict]:
        """Buscar documentos por nombre o contenido."""
        try:
            self.cursor.execute("""
                SELECT * FROM documents 
                WHERE name LIKE ? OR path LIKE ?
                ORDER BY created_at DESC
            """, (f"%{query}%", f"%{query}%"))
            
            documents = []
            for row in self.cursor.fetchall():
                doc = dict(row)
                doc['metadata'] = json.loads(doc['metadata'])
                documents.append(doc)
            
            return documents
        except sqlite3.Error as e:
            logger.error(f"Error al buscar documentos: {e}")
            return []
    
    # ========== OPERACIONES PERFILES ==========
    
    def create_profile(self, name: str, settings: Dict = None) -> int:
        """Crear nuevo perfil."""
        try:
            if settings is None:
                settings = {}
            
            self.cursor.execute("""
                INSERT INTO profiles (name, settings, created_at, is_active)
                VALUES (?, ?, ?, 0)
            """, (name, json.dumps(settings), datetime.now().isoformat()))
            
            profile_id = self.cursor.lastrowid
            self.connection.commit()
            return profile_id
        except sqlite3.Error as e:
            logger.error(f"Error al crear perfil: {e}")
            raise
    
    def activate_profile(self, profile_id: int):
        """Activar un perfil y desactivar los demás."""
        try:
            # Desactivar todos los perfiles
            self.cursor.execute("UPDATE profiles SET is_active = 0")
            
            # Activar el perfil seleccionado
            self.cursor.execute(
                "UPDATE profiles SET is_active = 1 WHERE id = ?",
                (profile_id,)
            )
            
            self.connection.commit()
        except sqlite3.Error as e:
            logger.error(f"Error al activar perfil: {e}")
            raise
    
    def get_active_profile(self) -> Optional[Dict]:
        """Obtener perfil activo."""
        try:
            self.cursor.execute(
                "SELECT * FROM profiles WHERE is_active = 1"
            )
            row = self.cursor.fetchone()
            if row:
                profile = dict(row)
                profile['settings'] = json.loads(profile['settings'])
                return profile
            return None
        except sqlite3.Error as e:
            logger.error(f"Error al obtener perfil activo: {e}")
            return None
    
    # ========== UTILIDADES ==========
    
    def backup(self, backup_path: Path):
        """Crear copia de seguridad de la base de datos."""
        try:
            import shutil
            shutil.copy2(self.db_path, backup_path)
            logger.info(f"Copia de seguridad creada: {backup_path}")
        except Exception as e:
            logger.error(f"Error al crear copia de seguridad: {e}")
            raise
    
    def vacuum(self):
        """Optimizar base de datos."""
        try:
            self.cursor.execute("VACUUM")
            self.connection.commit()
            logger.info("Base de datos optimizada")
        except sqlite3.Error as e:
            logger.error(f"Error al optimizar base de datos: {e}")
    
    def close(self):
        """Cerrar conexión a la base de datos."""
        if self.connection:
            self.connection.close()
            logger.info("Conexión a base de datos cerrada")
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()