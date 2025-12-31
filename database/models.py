"""
Modelos de base de datos SQLite
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, JSON, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker, Session

Base = declarative_base()

class Profile(Base):
    """Modelo de perfil de usuario"""
    __tablename__ = 'profiles'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    settings = Column(JSON)  # Configuración específica del perfil
    
    # Relaciones
    conversations = relationship("Conversation", back_populates="profile", cascade="all, delete-orphan")

class Conversation(Base):
    """Modelo de conversación"""
    __tablename__ = 'conversations'
    
    id = Column(Integer, primary_key=True)
    title = Column(String(200))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    profile_id = Column(Integer, ForeignKey('profiles.id'), nullable=False)
    
    # Relaciones
    profile = relationship("Profile", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")
    branches = relationship("ConversationBranch", back_populates="parent_conversation")

class Message(Base):
    """Modelo de mensaje"""
    __tablename__ = 'messages'
    
    id = Column(Integer, primary_key=True)
    conversation_id = Column(Integer, ForeignKey('conversations.id'), nullable=False)
    role = Column(String(20), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    metadata = Column(JSON)  # Metadatos adicionales (modelo usado, tokens, etc.)
    
    # Para mensajes con archivos adjuntos
    attachments = Column(JSON)  # Lista de rutas a archivos adjuntos
    
    # Relaciones
    conversation = relationship("Conversation", back_populates="messages")

class ConversationBranch(Base):
    """Modelo para conversaciones ramificadas"""
    __tablename__ = 'conversation_branches'
    
    id = Column(Integer, primary_key=True)
    parent_conversation_id = Column(Integer, ForeignKey('conversations.id'), nullable=False)
    branch_name = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)
    fork_message_id = Column(Integer)  # ID del mensaje donde se bifurca
    
    # Relaciones
    parent_conversation = relationship("Conversation", back_populates="branches")
    messages = relationship("BranchMessage", back_populates="branch", cascade="all, delete-orphan")

class BranchMessage(Base):
    """Mensajes en ramas de conversación"""
    __tablename__ = 'branch_messages'
    
    id = Column(Integer, primary_key=True)
    branch_id = Column(Integer, ForeignKey('conversation_branches.id'), nullable=False)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    # Relaciones
    branch = relationship("ConversationBranch", back_populates="messages")

class Document(Base):
    """Modelo para documentos cargados"""
    __tablename__ = 'documents'
    
    id = Column(Integer, primary_key=True)
    filename = Column(String(255), nullable=False)
    filepath = Column(String(500), nullable=False)
    filetype = Column(String(50))  # pdf, docx, txt, etc.
    size = Column(Integer)  # Tamaño en bytes
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    processed = Column(Boolean, default=False)
    embeddings = Column(JSON)  # Embeddings del documento
    metadata = Column(JSON)  # Metadatos del documento
    
    # Para búsqueda semántica
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")

class DocumentChunk(Base):
    """Fragmentos de documentos para búsqueda semántica"""
    __tablename__ = 'document_chunks'
    
    id = Column(Integer, primary_key=True)
    document_id = Column(Integer, ForeignKey('documents.id'), nullable=False)
    chunk_index = Column(Integer)
    content = Column(Text, nullable=False)
    embeddings = Column(JSON)
    
    # Relaciones
    document = relationship("Document", back_populates="chunks")

class Plugin(Base):
    """Modelo para plugins MCP"""
    __tablename__ = 'plugins'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text)
    enabled = Column(Boolean, default=True)
    config = Column(JSON)  # Configuración específica del plugin
    installed_at = Column(DateTime, default=datetime.utcnow)
    version = Column(String(20))