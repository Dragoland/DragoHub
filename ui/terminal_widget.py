#!/usr/bin/env python3
"""
Drago-Hub - Terminal Integrada
"""

import os
import sys
import signal
import subprocess
import threading
import queue
from typing import Optional, List, Dict
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit,
    QLineEdit, QPushButton, QLabel, QComboBox,
    QGroupBox, QFormLayout, QCheckBox, QSpinBox,
    QTabWidget, QSplitter, QFrame, QScrollArea,
    QMessageBox, QMenu, QInputDialog, QFileDialog,
    QListWidget, QListWidgetItem, QProgressBar
)
from PySide6.QtCore import (
    Qt, Signal, Slot, QThread, pyqtSignal,
    QTimer, QProcess, QProcessEnvironment,
    QByteArray, QTextStream, QIODevice,
    QMimeData, QUrl, QPoint
)
from PySide6.QtGui import (
    QTextCursor, QColor, QFont, QTextCharFormat,
    QKeySequence, QShortcut, QAction, QIcon,
    QTextDocument, QSyntaxHighlighter, QDragEnterEvent,
    QDropEvent, QDesktopServices
)

from config import ConfigManager

class TerminalHighlighter(QSyntaxHighlighter):
    """Resaltador de sintaxis para terminal"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Definir formatos
        self.error_format = QTextCharFormat()
        self.error_format.setForeground(QColor("#f44336"))
        self.error_format.setFontWeight(QFont.Bold)
        
        self.warning_format = QTextCharFormat()
        self.warning_format.setForeground(QColor("#ff9800"))
        
        self.success_format = QTextCharFormat()
        self.success_format.setForeground(QColor("#4CAF50"))
        
        self.command_format = QTextCharFormat()
        self.command_format.setForeground(QColor("#007acc"))
        self.command_format.setFontWeight(QFont.Bold)
        
        self.path_format = QTextCharFormat()
        self.path_format.setForeground(QColor("#9c27b0"))
        
        self.prompt_format = QTextCharFormat()
        self.prompt_format.setForeground(QColor("#888"))
    
    def highlightBlock(self, text):
        """Resaltar bloque de texto"""
        # Líneas de error
        if any(keyword in text.lower() for keyword in ['error', 'failed', 'exception', 'traceback']):
            self.setFormat(0, len(text), self.error_format)
        
        # Líneas de advertencia
        elif any(keyword in text.lower() for keyword in ['warning', 'deprecated', 'note']):
            self.setFormat(0, len(text), self.warning_format)
        
        # Líneas de éxito
        elif any(keyword in text.lower() for keyword in ['success', 'done', 'completed', 'ok']):
            self.setFormat(0, len(text), self.success_format)
        
        # Comandos (líneas que comienzan con $ o >)
        if text.startswith('$ ') or text.startswith('> '):
            self.setFormat(0, len(text), self.command_format)
        
        # Rutas de archivos
        if '/' in text or '\\' in text:
            # Buscar patrones de ruta
            import re
            path_pattern = r'[/\\][\w\.\-_/\\]+'
            for match in re.finditer(path_pattern, text):
                self.setFormat(match.start(), match.end() - match.start(), self.path_format)
        
        # Prompt
        if text.startswith('drago@') or text.endswith('$') or text.endswith('>'):
            self.setFormat(0, len(text), self.prompt_format)

class TerminalWidget(QWidget):
    """Widget de terminal integrada"""
    
    command_executed = Signal(str, str)  # command, output
    process_started = Signal(str)
    process_finished = Signal(str, int)  # command, exit_code
    output_received = Signal(str)
    
    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config
        
        self.current_process = None
        self.current_working_dir = str(Path.home())
        self.processes = []
        self.history = []
        self.history_index = 0
        
        self.init_ui()
        self.init_shortcuts()
        self.load_history()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Barra de herramientas
        self.create_toolbar(layout)
        
        # Área de salida de terminal
        self.create_output_area(layout)
        
        # Entrada de comandos
        self.create_input_area(layout)
        
        # Panel lateral (opcional)
        self.create_side_panel(layout)
    
    def create_toolbar(self, layout: QVBoxLayout):
        """Crear barra de herramientas"""
        toolbar = QHBoxLayout()
        
        # Botón nueva terminal
        new_btn = QPushButton("Nueva Terminal")
        new_btn.setIcon(QIcon("assets/icons/plus.png"))
        new_btn.clicked.connect(self.new_terminal)
        toolbar.addWidget(new_btn)
        
        # Selector de shell
        self.shell_combo = QComboBox()
        self.shell_combo.addItems(["bash", "cmd", "powershell", "zsh", "fish"])
        self.shell_combo.setCurrentText(self.detect_shell())
        toolbar.addWidget(QLabel("Shell:"))
        toolbar.addWidget(self.shell_combo)
        
        # Directorio actual
        self.dir_label = QLabel(f"📁 {self.current_working_dir}")
        self.dir_label.setStyleSheet("color: #888;")
        toolbar.addWidget(self.dir_label)
        
        toolbar.addStretch()
        
        # Botón limpiar
        clear_btn = QPushButton("Limpiar")
        clear_btn.setIcon(QIcon("assets/icons/clear.png"))
        clear_btn.clicked.connect(self.clear_output)
        toolbar.addWidget(clear_btn)
        
        # Botón detener
        self.stop_btn = QPushButton("Detener")
        self.stop_btn.setIcon(QIcon("assets/icons/stop.png"))
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.stop_process)
        toolbar.addWidget(self.stop_btn)
        
        layout.addLayout(toolbar)
    
    def create_output_area(self, layout: QVBoxLayout):
        """Crear área de salida"""
        self.output_text = QTextEdit()
        self.output_text.setReadOnly(True)
        self.output_text.setStyleSheet("""
            QTextEdit {
                background: #1e1e1e;
                color: #d4d4d4;
                font-family: 'Consolas', 'Monaco', monospace;
                font-size: 12px;
                border: none;
                selection-background-color: #007acc;
            }
        """)
        
        # Configurar resaltador
        self.highlighter = TerminalHighlighter(self.output_text.document())
        
        # Permitir copiar
        self.output_text.setContextMenuPolicy(Qt.CustomContextMenu)
        self.output_text.customContextMenuRequested.connect(self.show_output_menu)
        
        layout.addWidget(self.output_text, 1)
    
    def create_input_area(self, layout: QVBoxLayout):
        """Crear área de entrada"""
        input_frame = QFrame()
        input_layout = QHBoxLayout(input_frame)
        input_layout.setContentsMargins(5, 5, 5, 5)
        
        # Prompt
        prompt_label = QLabel("$")
        prompt_label.setStyleSheet("color: #4CAF50; font-weight: bold;")
        input_layout.addWidget(prompt_label)
        
        # Entrada de comandos
        self.input_line = QLineEdit()
        self.input_line.setPlaceholderText("Escribe un comando...")
        self.input_line.returnPressed.connect(self.execute_command)
        input_layout.addWidget(self.input_line, 1)
        
        # Botón ejecutar
        exec_btn = QPushButton("Ejecutar")
        exec_btn.setIcon(QIcon("assets/icons/play.png"))
        exec_btn.clicked.connect(self.execute_command)
        input_layout.addWidget(exec_btn)
        
        layout.addWidget(input_frame)
    
    def create_side_panel(self, layout: QVBoxLayout):
        """Crear panel lateral"""
        splitter = QSplitter(Qt.Horizontal)
        
        # Área principal (terminal)
        main_widget = QWidget()
        main_layout = QVBoxLayout(main_widget)
        main_layout.addWidget(self.output_text, 1)
        main_layout.addWidget(self.input_line.parent())
        
        splitter.addWidget(main_widget)
        
        # Panel lateral
        side_widget = QWidget()
        side_layout = QVBoxLayout(side_widget)
        
        # Comandos comunes
        common_group = QGroupBox("Comandos comunes")
        common_layout = QVBoxLayout()
        
        common_commands = [
            ("📁 Listar archivos", "ls -la"),
            ("📊 Espacio disco", "df -h"),
            ("💾 Memoria libre", "free -h"),
            ("🌐 IP pública", "curl ifconfig.me"),
            ("📦 Actualizar sistema", "sudo apt update && sudo apt upgrade"),
            ("🔍 Buscar archivo", "find . -name '*.py'"),
            ("🐍 Python version", "python --version"),
            ("📝 Editor nano", "nano archivo.txt")
        ]
        
        for name, cmd in common_commands:
            btn = QPushButton(name)
            btn.setToolTip(cmd)
            btn.clicked.connect(lambda checked, c=cmd: self.insert_command(c))
            btn.setStyleSheet("""
                QPushButton {
                    text-align: left;
                    padding: 8px;
                    border: none;
                }
                QPushButton:hover {
                    background: rgba(255, 255, 255, 0.1);
                }
            """)
            common_layout.addWidget(btn)
        
        common_group.setLayout(common_layout)
        side_layout.addWidget(common_group)
        
        # Historial de comandos
        history_group = QGroupBox("Historial")
        history_layout = QVBoxLayout()
        
        self.history_list = QListWidget()
        self.history_list.itemDoubleClicked.connect(
            lambda item: self.insert_command(item.text())
        )
        history_layout.addWidget(self.history_list)
        
        history_group.setLayout(history_layout)
        side_layout.addWidget(history_group)
        
        splitter.addWidget(side_widget)
        splitter.setSizes([700, 300])
        
        layout.addWidget(splitter, 1)
    
    def init_shortcuts(self):
        """Inicializar atajos de teclado"""
        shortcuts = {
            "Ctrl+L": self.clear_output,
            "Ctrl+C": self.interrupt_process,
            "Ctrl+D": self.send_eof,
            "Ctrl+U": self.clear_input,
            "Up": self.previous_command,
            "Down": self.next_command,
            "Ctrl+Shift+C": self.copy_selection,
            "Ctrl+Shift+V": self.paste_to_input,
            "Tab": self.auto_complete,
        }
        
        for key, slot in shortcuts.items():
            QShortcut(QKeySequence(key), self, slot)
    
    def detect_shell(self) -> str:
        """Detectar shell del sistema"""
        if sys.platform == "win32":
            return "powershell" if os.path.exists(r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe") else "cmd"
        else:
            # Unix-like systems
            if os.path.exists("/bin/bash"):
                return "bash"
            elif os.path.exists("/bin/zsh"):
                return "zsh"
            else:
                return "sh"
    
    # ====================
    # MÉTODOS DE TERMINAL
    # ====================
    
    def execute_command(self, command: str = None):
        """Ejecutar comando"""
        if command is None:
            command = self.input_line.text().strip()
        
        if not command:
            return
        
        # Añadir a historial
        if not self.history or self.history[-1] != command:
            self.history.append(command)
            self.history_index = len(self.history)
            self.update_history_list()
        
        # Mostrar comando en salida
        self.append_output(f"$ {command}\n", "command")
        
        # Limpiar entrada
        self.input_line.clear()
        
        # Ejecutar comando
        self.run_command(command)
    
    def run_command(self, command: str):
        """Ejecutar comando en subprocess"""
        # Actualizar UI
        self.stop_btn.setEnabled(True)
        self.process_started.emit(command)
        
        # Determinar shell y argumentos
        shell = self.shell_combo.currentText()
        
        if sys.platform == "win32":
            if shell == "cmd":
                args = ["cmd", "/c", command]
            else:  # powershell
                args = ["powershell", "-Command", command]
        else:
            if shell in ["bash", "zsh", "fish"]:
                args = [shell, "-c", command]
            else:
                args = ["sh", "-c", command]
        
        try:
            # Crear proceso
            self.current_process = subprocess.Popen(
                args,
                cwd=self.current_working_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                stdin=subprocess.PIPE,
                text=True,
                bufsize=1,
                universal_newlines=True,
                shell=False
            )
            
            # Capturar salida en hilos separados
            threading.Thread(
                target=self.read_output,
                args=(self.current_process.stdout, "stdout"),
                daemon=True
            ).start()
            
            threading.Thread(
                target=self.read_output,
                args=(self.current_process.stderr, "stderr"),
                daemon=True
            ).start()
            
            # Esperar a que termine
            threading.Thread(
                target=self.wait_for_process,
                args=(self.current_process, command),
                daemon=True
            ).start()
            
        except Exception as e:
            self.append_output(f"Error: {e}\n", "error")
            self.stop_btn.setEnabled(False)
    
    def read_output(self, pipe, pipe_name: str):
        """Leer salida del proceso"""
        try:
            for line in iter(pipe.readline, ''):
                if line:
                    # Emitir señal para actualizar UI en el hilo principal
                    self.output_received.emit(f"[{pipe_name}] {line}")
                    
                    # Añadir a la salida
                    self.append_output(line, pipe_name)
        
        except Exception as e:
            self.append_output(f"Error leyendo {pipe_name}: {e}\n", "error")
        finally:
            pipe.close()
    
    def wait_for_process(self, process, command: str):
        """Esperar a que termine el proceso"""
        exit_code = process.wait()
        
        # Emitir señal en hilo principal
        self.process_finished.emit(command, exit_code)
        
        # Actualizar UI
        self.stop_btn.setEnabled(False)
        
        # Mostrar código de salida
        if exit_code == 0:
            self.append_output(f"\n✅ Comando terminado exitosamente (código: {exit_code})\n", "success")
        else:
            self.append_output(f"\n❌ Comando terminado con error (código: {exit_code})\n", "error")
    
    def append_output(self, text: str, output_type: str = "normal"):
        """Añadir texto a la salida"""
        # Colores según tipo
        colors = {
            "command": "#007acc",
            "stdout": "#d4d4d4",
            "stderr": "#f44336",
            "error": "#f44336",
            "success": "#4CAF50",
            "warning": "#ff9800"
        }
        
        color = colors.get(output_type, "#d4d4d4")
        
        # Añadir al widget
        cursor = self.output_text.textCursor()
        cursor.movePosition(QTextCursor.End)
        
        # Aplicar formato
        format = QTextCharFormat()
        format.setForeground(QColor(color))
        
        cursor.insertText(text, format)
        
        # Desplazar al final
        self.output_text.setTextCursor(cursor)
        self.output_text.ensureCursorVisible()
    
    def stop_process(self):
        """Detener proceso actual"""
        if self.current_process and self.current_process.poll() is None:
            try:
                if sys.platform == "win32":
                    self.current_process.terminate()
                else:
                    os.kill(self.current_process.pid, signal.SIGTERM)
                
                self.append_output("\n⚠ Proceso detenido por el usuario\n", "warning")
                self.stop_btn.setEnabled(False)
                
            except Exception as e:
                self.append_output(f"Error deteniendo proceso: {e}\n", "error")
    
    def interrupt_process(self):
        """Interrumpir proceso (Ctrl+C)"""
        if self.current_process and self.current_process.poll() is None:
            try:
                if sys.platform == "win32":
                    self.current_process.send_signal(signal.CTRL_C_EVENT)
                else:
                    os.kill(self.current_process.pid, signal.SIGINT)
                
                self.append_output("^C\n", "command")
                
            except Exception as e:
                self.append_output(f"Error interrumpiendo proceso: {e}\n", "error")
    
    def send_eof(self):
        """Enviar EOF (Ctrl+D)"""
        if self.current_process and self.current_process.poll() is None:
            try:
                self.current_process.stdin.close()
                self.append_output("^D\n", "command")
            except Exception as e:
                self.append_output(f"Error enviando EOF: {e}\n", "error")
        else:
            # Si no hay proceso, salir de la terminal
            self.append_output("exit\n", "command")
            # TODO: Manejar cierre de terminal
    
    def clear_output(self):
        """Limpiar salida"""
        self.output_text.clear()
    
    def clear_input(self):
        """Limpiar entrada"""
        self.input_line.clear()
    
    def previous_command(self):
        """Comando anterior del historial"""
        if self.history:
            if self.history_index > 0:
                self.history_index -= 1
                self.input_line.setText(self.history[self.history_index])
    
    def next_command(self):
        """Siguiente comando del historial"""
        if self.history:
            if self.history_index < len(self.history) - 1:
                self.history_index += 1
                self.input_line.setText(self.history[self.history_index])
            elif self.history_index == len(self.history) - 1:
                self.history_index = len(self.history)
                self.input_line.clear()
    
    def insert_command(self, command: str):
        """Insertar comando en la entrada"""
        self.input_line.setText(command)
        self.input_line.setFocus()
    
    def copy_selection(self):
        """Copiar selección"""
        cursor = self.output_text.textCursor()
        if cursor.hasSelection():
            text = cursor.selectedText()
            from PySide6.QtGui import QClipboard
            clipboard = QClipboard()
            clipboard.setText(text)
    
    def paste_to_input(self):
        """Pegar en entrada"""
        from PySide6.QtGui import QClipboard
        clipboard = QClipboard()
        text = clipboard.text()
        if text:
            self.input_line.insert(text)
    
    def auto_complete(self):
        """Autocompletar"""
        # TODO: Implementar autocompletado
        pass
    
    # ====================
    # MÉTODOS DE HISTORIAL
    # ====================
    
    def load_history(self):
        """Cargar historial desde archivo"""
        history_file = Path.home() / ".drago-hub" / "terminal_history.txt"
        if history_file.exists():
            try:
                with open(history_file, 'r', encoding='utf-8') as f:
                    self.history = [line.strip() for line in f.readlines() if line.strip()]
                self.history_index = len(self.history)
                self.update_history_list()
            except Exception as e:
                print(f"Error cargando historial: {e}")
    
    def save_history(self):
        """Guardar historial en archivo"""
        history_file = Path.home() / ".drago-hub" / "terminal_history.txt"
        history_file.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            with open(history_file, 'w', encoding='utf-8') as f:
                for command in self.history[-100:]:  # Guardar últimos 100 comandos
                    f.write(command + "\n")
        except Exception as e:
            print(f"Error guardando historial: {e}")
    
    def update_history_list(self):
        """Actualizar lista de historial"""
        self.history_list.clear()
        for command in reversed(self.history[-20:]):  # Mostrar últimos 20 comandos
            self.history_list.addItem(command)
    
    # ====================
    # MÉTODOS DE UTILIDAD
    # ====================
    
    def new_terminal(self):
        """Nueva terminal"""
        # TODO: Implementar múltiples terminales
        QMessageBox.information(
            self,
            "Nueva Terminal",
            "Función de múltiples terminales no implementada aún"
        )
    
    def show_output_menu(self, position: QPoint):
        """Mostrar menú contextual para salida"""
        menu = QMenu()
        
        copy_action = QAction("Copiar", self)
        copy_action.triggered.connect(self.copy_selection)
        menu.addAction(copy_action)
        
        select_all_action = QAction("Seleccionar todo", self)
        select_all_action.triggered.connect(self.output_text.selectAll)
        menu.addAction(select_all_action)
        
        menu.addSeparator()
        
        clear_action = QAction("Limpiar terminal", self)
        clear_action.triggered.connect(self.clear_output)
        menu.addAction(clear_action)
        
        menu.exec_(self.output_text.mapToGlobal(position))
    
    def change_directory(self, directory: str):
        """Cambiar directorio de trabajo"""
        if os.path.isdir(directory):
            self.current_working_dir = directory
            self.dir_label.setText(f"📁 {directory}")
            
            # Actualizar prompt
            self.append_output(f"$ cd {directory}\n", "command")
            self.append_output(f"Directorio cambiado a: {directory}\n", "success")
        else:
            self.append_output(f"Directorio no encontrado: {directory}\n", "error")
    
    def stop_processes(self):
        """Detener todos los procesos"""
        if self.current_process and self.current_process.poll() is None:
            self.stop_process()
        
        # Guardar historial
        self.save_history()