# utils/session_manager.py
"""
SessionManager - Gestiona sesiones de usuario.
"""

import json
import hashlib
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any
from PySide6.QtCore import QObject, Signal, QTimer

class SessionManager(QObject):
    """Gestiona la sesión del usuario, incluyendo autenticación y preferencias."""
    
    session_started = Signal(str)  # user_id
    session_ended = Signal()
    session_expired = Signal()
    
    def __init__(self, config_dir: Optional[str] = None):
        super().__init__()
        self.config_dir = config_dir or str(Path.home() / ".dragohub")
        self.sessions_dir = os.path.join(self.config_dir, "sessions")
        self.current_session: Optional[Dict] = None
        self.session_timeout = timedelta(hours=24)  # 24 horas
        
        os.makedirs(self.sessions_dir, exist_ok=True)
        
        # Timer para verificar expiración
        self.expiration_timer = QTimer()
        self.expiration_timer.timeout.connect(self.check_session_expiration)
        self.expiration_timer.start(60000)  # Cada minuto
    
    def start_session(self, user_id: str, remember: bool = False) -> bool:
        """
        Inicia una nueva sesión.
        
        Args:
            user_id: Identificador del usuario
            remember: Si se debe recordar la sesión
        
        Returns:
            True si la sesión se inició correctamente
        """
        session_id = hashlib.sha256(f"{user_id}{datetime.now().timestamp()}".encode()).hexdigest()[:16]
        
        self.current_session = {
            "session_id": session_id,
            "user_id": user_id,
            "start_time": datetime.now().isoformat(),
            "last_activity": datetime.now().isoformat(),
            "remember": remember,
            "expires_at": (datetime.now() + self.session_timeout).isoformat()
        }
        
        # Guardar sesión
        if remember:
            session_file = os.path.join(self.sessions_dir, f"{session_id}.json")
            with open(session_file, 'w') as f:
                json.dump(self.current_session, f, indent=2)
        
        self.session_started.emit(user_id)
        return True
    
    def load_session(self, session_id: str) -> bool:
        """
        Carga una sesión existente.
        
        Args:
            session_id: ID de la sesión a cargar
        
        Returns:
            True si la sesión se cargó correctamente
        """
        session_file = os.path.join(self.sessions_dir, f"{session_id}.json")
        
        if os.path.exists(session_file):
            with open(session_file, 'r') as f:
                self.current_session = json.load(f)
            
            # Verificar expiración
            expires_at = datetime.fromisoformat(self.current_session['expires_at'])
            if datetime.now() > expires_at:
                self.end_session()
                return False
            
            self.update_activity()
            self.session_started.emit(self.current_session['user_id'])
            return True
        
        return False
    
    def end_session(self):
        """Termina la sesión actual."""
        if self.current_session:
            session_id = self.current_session['session_id']
            session_file = os.path.join(self.sessions_dir, f"{session_id}.json")
            
            if os.path.exists(session_file):
                os.remove(session_file)
            
            self.current_session = None
            self.session_ended.emit()
    
    def update_activity(self):
        """Actualiza el tiempo de última actividad."""
        if self.current_session:
            self.current_session['last_activity'] = datetime.now().isoformat()
            
            # Extender expiración
            new_expires = datetime.now() + self.session_timeout
            self.current_session['expires_at'] = new_expires.isoformat()
    
    def check_session_expiration(self):
        """Verifica si la sesión actual ha expirado."""
        if self.current_session:
            expires_at = datetime.fromisoformat(self.current_session['expires_at'])
            if datetime.now() > expires_at:
                self.session_expired.emit()
                self.end_session()
    
    def get_session_info(self) -> Optional[Dict]:
        """Obtiene información de la sesión actual."""
        return self.current_session.copy() if self.current_session else None
    
    def is_authenticated(self) -> bool:
        """Verifica si hay una sesión activa."""
        return self.current_session is not None
    
    def get_user_id(self) -> Optional[str]:
        """Obtiene el ID del usuario actual."""
        return self.current_session['user_id'] if self.current_session else None
    
    def set_session_data(self, key: str, value: Any):
        """Almacena datos en la sesión actual."""
        if self.current_session:
            if 'data' not in self.current_session:
                self.current_session['data'] = {}
            self.current_session['data'][key] = value
    
    def get_session_data(self, key: str, default: Any = None) -> Any:
        """Recupera datos de la sesión actual."""
        if self.current_session and 'data' in self.current_session:
            return self.current_session['data'].get(key, default)
        return default