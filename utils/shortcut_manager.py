#!/usr/bin/env python3
"""
ShortcutManager - Gestor de atajos de teclado configurables
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Callable, Any, Union
from dataclasses import dataclass, field, fields
from enum import Enum

from PySide6.QtCore import Qt, QObject, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import *

logger = logging.getLogger(__name__)

class ShortcutContext(Enum):
    """Contexto de atajo"""
    WINDOW = "window"
    APPLICATION = "application"
    WIDGET = "widget"

@dataclass
class ShortcutConfig:
    """Configuración de un atajo"""
    name: str
    description: str
    default_keys: List[str]
    enabled: bool = True
    context: ShortcutContext = ShortcutContext.WINDOW
    configurable: bool = True

class ShortcutManager(QObject):
    """Gestor de atajos de teclado configurables"""
    
    shortcut_triggered = Signal(str)  # shortcut_name
    shortcut_conflict = Signal(str, str)  # shortcut_name, conflicting_keys
    
    def __init__(self, parent: Optional[QWidget] = None, config_file: Optional[str] = None):
        super().__init__(parent)
        
        self.parent = parent
        self.config_file = config_file
        self.shortcuts: Dict[str, QShortcut] = {}
        self.shortcut_configs: Dict[str, ShortcutConfig] = {}
        self.shortcut_actions: Dict[str, Callable] = {}
        self.key_mappings: Dict[str, QKeySequence] = {}
        
        # Cargar configuración
        self.load_default_shortcuts()
        self.load_config()
        
    def load_default_shortcuts(self):
        """Cargar atajos por defecto"""
        default_shortcuts = [
            ShortcutConfig(
                name="new_conversation",
                description="Nueva conversación",
                default_keys=["Ctrl+N"],
                context=ShortcutContext.APPLICATION
            ),
            ShortcutConfig(
                name="send_message",
                description="Enviar mensaje",
                default_keys=["Ctrl+Return", "Ctrl+Enter"],
                context=ShortcutContext.WIDGET
            ),
            ShortcutConfig(
                name="focus_input",
                description="Enfocar entrada de texto",
                default_keys=["Ctrl+I"],
                context=ShortcutContext.WINDOW
            ),
            ShortcutConfig(
                name="toggle_voice",
                description="Activar/desactivar voz",
                default_keys=["Ctrl+Shift+V"],
                context=ShortcutContext.APPLICATION
            ),
            ShortcutConfig(
                name="toggle_vision",
                description="Activar/desactivar visión",
                default_keys=["Ctrl+Shift+C"],
                context=ShortcutContext.APPLICATION
            ),
            ShortcutConfig(
                name="quick_search",
                description="Búsqueda rápida",
                default_keys=["Ctrl+K"],
                context=ShortcutContext.WINDOW
            ),
            ShortcutConfig(
                name="command_palette",
                description="Paleta de comandos",
                default_keys=["Ctrl+P"],
                context=ShortcutContext.APPLICATION
            ),
            ShortcutConfig(
                name="screenshot",
                description="Capturar pantalla",
                default_keys=["Ctrl+Shift+S"],
                context=ShortcutContext.APPLICATION
            ),
            ShortcutConfig(
                name="export_chat",
                description="Exportar chat",
                default_keys=["Ctrl+Shift+E"],
                context=ShortcutContext.WINDOW
            ),
            ShortcutConfig(
                name="toggle_sidebar",
                description="Mostrar/ocultar sidebar",
                default_keys=["Ctrl+B"],
                context=ShortcutContext.WINDOW
            ),
            ShortcutConfig(
                name="toggle_tools",
                description="Mostrar/ocultar herramientas",
                default_keys=["Ctrl+T"],
                context=ShortcutContext.WINDOW
            ),
            ShortcutConfig(
                name="fullscreen",
                description="Pantalla completa",
                default_keys=["F11"],
                context=ShortcutContext.APPLICATION
            ),
            ShortcutConfig(
                name="escape",
                description="Cancelar/cerrar",
                default_keys=["Escape"],
                context=ShortcutContext.WIDGET
            ),
            ShortcutConfig(
                name="copy",
                description="Copiar",
                default_keys=["Ctrl+C"],
                context=ShortcutContext.WIDGET
            ),
            ShortcutConfig(
                name="paste",
                description="Pegar",
                default_keys=["Ctrl+V"],
                context=ShortcutContext.WIDGET
            ),
            ShortcutConfig(
                name="cut",
                description="Cortar",
                default_keys=["Ctrl+X"],
                context=ShortcutContext.WIDGET
            ),
            ShortcutConfig(
                name="undo",
                description="Deshacer",
                default_keys=["Ctrl+Z"],
                context=ShortcutContext.WIDGET
            ),
            ShortcutConfig(
                name="redo",
                description="Rehacer",
                default_keys=["Ctrl+Y", "Ctrl+Shift+Z"],
                context=ShortcutContext.WIDGET
            ),
            ShortcutConfig(
                name="save",
                description="Guardar",
                default_keys=["Ctrl+S"],
                context=ShortcutContext.WINDOW
            ),
            ShortcutConfig(
                name="open",
                description="Abrir",
                default_keys=["Ctrl+O"],
                context=ShortcutContext.WINDOW
            ),
            ShortcutConfig(
                name="print",
                description="Imprimir",
                default_keys=["Ctrl+P"],
                context=ShortcutContext.WINDOW
            ),
            ShortcutConfig(
                name="zoom_in",
                description="Acercar",
                default_keys=["Ctrl++", "Ctrl+="],
                context=ShortcutContext.WINDOW
            ),
            ShortcutConfig(
                name="zoom_out",
                description="Alejar",
                default_keys=["Ctrl+-"],
                context=ShortcutContext.WINDOW
            ),
            ShortcutConfig(
                name="reset_zoom",
                description="Restablecer zoom",
                default_keys=["Ctrl+0"],
                context=ShortcutContext.WINDOW
            ),
            ShortcutConfig(
                name="find",
                description="Buscar",
                default_keys=["Ctrl+F"],
                context=ShortcutContext.WINDOW
            ),
            ShortcutConfig(
                name="replace",
                description="Reemplazar",
                default_keys=["Ctrl+H"],
                context=ShortcutContext.WINDOW
            ),
            ShortcutConfig(
                name="select_all",
                description="Seleccionar todo",
                default_keys=["Ctrl+A"],
                context=ShortcutContext.WIDGET
            ),
        ]
        
        for config in default_shortcuts:
            self.shortcut_configs[config.name] = config
            
    def load_config(self):
        """Cargar configuración desde archivo"""
        if not self.config_file:
            return
            
        try:
            path = Path(self.config_file)
            if path.exists():
                with open(path, 'r') as f:
                    data = json.load(f)
                    
                # Actualizar configuraciones
                for name, config_data in data.get('shortcuts', {}).items():
                    if name in self.shortcut_configs:
                        if 'keys' in config_data:
                            # Actualizar teclas personalizadas
                            self.key_mappings[name] = QKeySequence(config_data['keys'])
                        if 'enabled' in config_data:
                            self.shortcut_configs[name].enabled = config_data['enabled']
                            
        except Exception as e:
            logger.error(f"Error cargando configuración de atajos: {e}")
            
    def save_config(self):
        """Guardar configuración a archivo"""
        if not self.config_file:
            return
            
        try:
            data = {
                'shortcuts': {}
            }
            
            for name, config in self.shortcut_configs.items():
                key_sequence = self.key_mappings.get(name)
                data['shortcuts'][name] = {
                    'keys': key_sequence.toString() if key_sequence else config.default_keys[0],
                    'enabled': config.enabled
                }
                
            with open(self.config_file, 'w') as f:
                json.dump(data, f, indent=2)
                
        except Exception as e:
            logger.error(f"Error guardando configuración de atajos: {e}")
            
    def register_shortcut(self, name: str, keys: Union[str, List[str]], 
                         callback: Callable, context: ShortcutContext = None,
                         widget: Optional[QWidget] = None) -> bool:
        """
        Registrar un atajo
        
        Args:
            name: Nombre del atajo
            keys: Teclas del atajo (string o lista)
            callback: Función a llamar
            context: Contexto del atajo
            widget: Widget específico (opcional)
            
        Returns:
            True si se registró exitosamente
        """
        # Verificar si ya existe
        if name in self.shortcuts:
            logger.warning(f"Atajo '{name}' ya registrado")
            return False
            
        # Obtener configuración
        config = self.shortcut_configs.get(name)
        if not config:
            config = ShortcutConfig(
                name=name,
                description=name,
                default_keys=[keys] if isinstance(keys, str) else keys,
                context=context or ShortcutContext.WINDOW
            )
            self.shortcut_configs[name] = config
            
        # Verificar si está habilitado
        if not config.enabled:
            logger.info(f"Atajo '{name}' deshabilitado")
            return False
            
        # Determinar teclas a usar
        key_sequence = self.key_mappings.get(name)
        if not key_sequence:
            default_keys = config.default_keys
            key_sequence = QKeySequence(default_keys[0])
            
        # Verificar conflictos
        conflict = self.check_conflict(name, key_sequence.toString())
        if conflict:
            logger.warning(f"Conflicto de atajo: {name} con {conflict}")
            self.shortcut_conflict.emit(name, conflict)
            
        # Determinar widget objetivo
        target_widget = widget or self.parent
        if not target_widget:
            logger.error(f"No hay widget objetivo para atajo '{name}'")
            return False
            
        # Crear atajo Qt
        shortcut = QShortcut(key_sequence, target_widget)
        shortcut.setContext(self._qt_context(config.context))
        
        # Conectar señal
        shortcut.activated.connect(callback)
        
        # Guardar referencia
        self.shortcuts[name] = shortcut
        self.shortcut_actions[name] = callback
        
        logger.debug(f"Atajo registrado: {name} -> {key_sequence.toString()}")
        return True
        
    def _qt_context(self, context: ShortcutContext) -> Qt.ShortcutContext:
        """Convertir contexto a Qt"""
        mapping = {
            ShortcutContext.WINDOW: Qt.WindowShortcut,
            ShortcutContext.APPLICATION: Qt.ApplicationShortcut,
            ShortcutContext.WIDGET: Qt.WidgetShortcut
        }
        return mapping.get(context, Qt.WindowShortcut)
        
    def check_conflict(self, shortcut_name: str, keys: str) -> Optional[str]:
        """Verificar conflicto con atajos existentes"""
        for name, shortcut in self.shortcuts.items():
            if name != shortcut_name:
                if shortcut.key().toString() == keys:
                    return name
        return None
        
    def unregister_shortcut(self, name: str):
        """Eliminar registro de atajo"""
        if name in self.shortcuts:
            shortcut = self.shortcuts.pop(name)
            shortcut.deleteLater()
            
        if name in self.shortcut_actions:
            del self.shortcut_actions[name]
            
    def update_shortcut_keys(self, name: str, keys: str) -> bool:
        """Actualizar teclas de un atajo"""
        if name not in self.shortcuts:
            logger.error(f"Atajo '{name}' no encontrado")
            return False
            
        # Verificar conflicto
        conflict = self.check_conflict(name, keys)
        if conflict:
            logger.error(f"Conflicto con atajo '{conflict}'")
            return False
            
        # Actualizar atajo
        shortcut = self.shortcuts[name]
        shortcut.setKey(QKeySequence(keys))
        
        # Actualizar mapeo
        self.key_mappings[name] = QKeySequence(keys)
        
        # Guardar configuración
        self.save_config()
        
        return True
        
    def enable_shortcut(self, name: str):
        """Habilitar atajo"""
        if name in self.shortcut_configs:
            self.shortcut_configs[name].enabled = True
            self.save_config()
            
    def disable_shortcut(self, name: str):
        """Deshabilitar atajo"""
        if name in self.shortcut_configs:
            self.shortcut_configs[name].enabled = False
            self.save_config()
            
    def get_shortcut_info(self, name: str) -> Optional[Dict]:
        """Obtener información de atajo"""
        if name not in self.shortcut_configs:
            return None
            
        config = self.shortcut_configs[name]
        shortcut = self.shortcuts.get(name)
        
        info = {
            'name': config.name,
            'description': config.description,
            'default_keys': config.default_keys,
            'current_keys': shortcut.key().toString() if shortcut else config.default_keys[0],
            'enabled': config.enabled,
            'context': config.context.value,
            'configurable': config.configurable
        }
        
        return info
        
    def list_shortcuts(self) -> List[Dict]:
        """Listar todos los atajos"""
        shortcuts = []
        
        for name in self.shortcut_configs:
            info = self.get_shortcut_info(name)
            if info:
                shortcuts.append(info)
                
        return shortcuts
        
    def create_shortcut_editor(self) -> 'ShortcutEditor':
        """Crear editor de atajos"""
        return ShortcutEditor(self)
        
    def reset_to_defaults(self):
        """Restablecer todos los atajos a valores por defecto"""
        self.key_mappings.clear()
        
        # Recrear atajos
        for name, shortcut in list(self.shortcuts.items()):
            self.unregister_shortcut(name)
            
        # Volver a registrar con valores por defecto
        for name, config in self.shortcut_configs.items():
            if config.enabled and name in self.shortcut_actions:
                self.register_shortcut(
                    name,
                    config.default_keys[0],
                    self.shortcut_actions[name],
                    config.context
                )
                
        self.save_config()
        
    def trigger_shortcut(self, name: str):
        """Disparar atajo manualmente"""
        if name in self.shortcut_actions:
            try:
                self.shortcut_actions[name]()
                self.shortcut_triggered.emit(name)
            except Exception as e:
                logger.error(f"Error disparando atajo '{name}': {e}")
                
    def get_key_sequence(self, name: str) -> Optional[QKeySequence]:
        """Obtener secuencia de teclas de un atajo"""
        if name in self.shortcuts:
            return self.shortcuts[name].key()
        return None
        
    def set_parent(self, parent: QWidget):
        """Establecer widget padre"""
        self.parent = parent
        
        # Actualizar contexto de atajos existentes
        for name, shortcut in self.shortcuts.items():
            config = self.shortcut_configs.get(name)
            if config:
                shortcut.setParent(parent)
                shortcut.setContext(self._qt_context(config.context))
                
    def clear(self):
        """Limpiar todos los atajos"""
        for name in list(self.shortcuts.keys()):
            self.unregister_shortcut(name)
            
        self.shortcut_configs.clear()
        self.key_mappings.clear()
        self.shortcut_actions.clear()


class ShortcutEditor(QWidget):
    """Editor de atajos de teclado"""
    
    def __init__(self, manager: ShortcutManager, parent=None):
        super().__init__(parent)
        self.manager = manager
        self.setup_ui()
        
    def setup_ui(self):
        """Configurar interfaz"""
        from PySide6.QtWidgets import (
            QVBoxLayout, QHBoxLayout, QTreeWidget, QTreeWidgetItem,
            QPushButton, QLabel, QLineEdit, QMessageBox, QDialog,
            QDialogButtonBox, QFormLayout, QComboBox
        )
        
        layout = QVBoxLayout(self)
        
        # Lista de atajos
        self.tree_widget = QTreeWidget()
        self.tree_widget.setHeaderLabels(["Atajo", "Descripción", "Teclas", "Contexto", "Habilitado"])
        self.tree_widget.setColumnWidth(0, 200)
        self.tree_widget.setColumnWidth(1, 300)
        self.tree_widget.setColumnWidth(2, 150)
        self.tree_widget.setColumnWidth(3, 100)
        self.tree_widget.setColumnWidth(4, 80)
        
        layout.addWidget(self.tree_widget)
        
        # Botones
        button_layout = QHBoxLayout()
        
        self.edit_button = QPushButton("✏️ Editar")
        self.edit_button.clicked.connect(self.edit_shortcut)
        button_layout.addWidget(self.edit_button)
        
        self.reset_button = QPushButton("↩️ Restablecer")
        self.reset_button.clicked.connect(self.reset_shortcut)
        button_layout.addWidget(self.reset_button)
        
        self.enable_button = QPushButton("✅ Habilitar")
        self.enable_button.clicked.connect(self.toggle_enable)
        button_layout.addWidget(self.enable_button)
        
        self.reset_all_button = QPushButton("🔄 Restablecer Todo")
        self.reset_all_button.clicked.connect(self.reset_all)
        button_layout.addWidget(self.reset_all_button)
        
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        # Cargar datos
        self.load_shortcuts()
        
    def load_shortcuts(self):
        """Cargar atajos en el árbol"""
        self.tree_widget.clear()
        
        shortcuts = self.manager.list_shortcuts()
        for shortcut in shortcuts:
            item = QTreeWidgetItem(self.tree_widget)
            item.setText(0, shortcut['name'])
            item.setText(1, shortcut['description'])
            item.setText(2, shortcut['current_keys'])
            item.setText(3, shortcut['context'])
            item.setText(4, "Sí" if shortcut['enabled'] else "No")
            item.setData(0, 100, shortcut)  # Guardar datos completos
            
    def edit_shortcut(self):
        """Editar atajo seleccionado"""
        item = self.tree_widget.currentItem()
        if not item:
            QMessageBox.warning(self, "Editar Atajo", "Selecciona un atajo para editar")
            return
            
        shortcut_data = item.data(0, 100)
        if not shortcut_data.get('configurable', True):
            QMessageBox.warning(self, "Editar Atajo", "Este atajo no es configurable")
            return
            
        # Crear diálogo de edición
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Editar Atajo: {shortcut_data['name']}")
        
        layout = QFormLayout(dialog)
        
        # Campo para teclas
        key_input = QLineEdit()
        key_input.setText(shortcut_data['current_keys'])
        layout.addRow("Teclas:", key_input)
        
        # Botones
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)
        
        if dialog.exec():
            new_keys = key_input.text().strip()
            if new_keys:
                success = self.manager.update_shortcut_keys(shortcut_data['name'], new_keys)
                if success:
                    self.load_shortcuts()
                else:
                    QMessageBox.critical(self, "Error", "No se pudo actualizar el atajo. Verifica que no haya conflictos.")
                    
    def reset_shortcut(self):
        """Restablecer atajo seleccionado a valores por defecto"""
        item = self.tree_widget.currentItem()
        if not item:
            return
            
        shortcut_data = item.data(0, 100)
        
        reply = QMessageBox.question(
            self,
            "Restablecer Atajo",
            f"¿Restablecer '{shortcut_data['name']}' a valores por defecto?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            default_keys = shortcut_data['default_keys'][0]
            self.manager.update_shortcut_keys(shortcut_data['name'], default_keys)
            self.load_shortcuts()
            
    def toggle_enable(self):
        """Alternar habilitación de atajo"""
        item = self.tree_widget.currentItem()
        if not item:
            return
            
        shortcut_data = item.data(0, 100)
        name = shortcut_data['name']
        
        if shortcut_data['enabled']:
            self.manager.disable_shortcut(name)
        else:
            self.manager.enable_shortcut(name)
            
        self.load_shortcuts()
        
    def reset_all(self):
        """Restablecer todos los atajos"""
        reply = QMessageBox.question(
            self,
            "Restablecer Todo",
            "¿Restablecer todos los atajos a valores por defecto?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.manager.reset_to_defaults()
            self.load_shortcuts()
            
    def showEvent(self, event):
        """Mostrar evento"""
        self.load_shortcuts()
        super().showEvent(event)