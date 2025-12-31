#!/usr/bin/env python3
"""
Gestor de temas para Drago-Hub
"""

from pathlib import Path
import json
from typing import Dict, Any, Optional

from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtCore import QFile, QTextStream, QSettings, Qt
from PySide6.QtGui import QPalette, QColor, QFont

class ThemeManager:
    """Gestor de temas de la aplicación"""
    
    def __init__(self, config):
        self.config = config
        self.themes_dir = Path("themes")
        self.themes_dir.mkdir(exist_ok=True)
        
        self.current_theme = "dark"
        self.custom_themes = {}
        
        self.load_themes()
    
    def load_themes(self):
        """Cargar temas disponibles"""
        # Temas por defecto
        default_themes = {
            "dark": self.get_dark_theme(),
            "light": self.get_light_theme(),
            "dracula": self.get_dracula_theme(),
            "solarized": self.get_solarized_theme()
        }
        
        # Guardar temas por defecto
        for name, theme in default_themes.items():
            self.save_theme(name, theme)
        
        # Cargar temas personalizados
        for theme_file in self.themes_dir.glob("*.json"):
            try:
                with open(theme_file, 'r') as f:
                    theme_data = json.load(f)
                    theme_name = theme_file.stem
                    self.custom_themes[theme_name] = theme_data
            except:
                pass
        
        # Cargar tema actual
        self.current_theme = self.config.get("theme", "dark")
    
    def apply_theme(self, widget: QWidget):
        """Aplicar tema a un widget"""
        theme = self.get_theme(self.current_theme)
        
        # Aplicar QSS
        qss = self.generate_qss(theme)
        widget.setStyleSheet(qss)
        
        # Aplicar paleta de colores
        palette = self.create_palette(theme)
        QApplication.instance().setPalette(palette)
        
        # Aplicar fuente
        font = self.get_font(theme)
        QApplication.instance().setFont(font)
    
    def set_theme(self, theme_name: str):
        """Establecer tema activo"""
        if theme_name in self.get_available_themes():
            self.current_theme = theme_name
            self.config.set("theme", theme_name)
            return True
        return False
    
    def get_theme(self, theme_name: str) -> Dict[str, Any]:
        """Obtener datos de un tema"""
        if theme_name in self.custom_themes:
            return self.custom_themes[theme_name]
        
        # Temas por defecto
        themes = {
            "dark": self.get_dark_theme(),
            "light": self.get_light_theme(),
            "dracula": self.get_dracula_theme(),
            "solarized": self.get_solarized_theme()
        }
        
        return themes.get(theme_name, self.get_dark_theme())
    
    def get_available_themes(self) -> list:
        """Obtener lista de temas disponibles"""
        themes = ["dark", "light", "dracula", "solarized"]
        themes.extend(self.custom_themes.keys())
        return sorted(set(themes))
    
    def create_custom_theme(self, name: str, theme_data: Dict[str, Any]):
        """Crear tema personalizado"""
        self.custom_themes[name] = theme_data
        self.save_theme(name, theme_data)
    
    def save_theme(self, name: str, theme_data: Dict[str, Any]):
        """Guardar tema en archivo"""
        theme_file = self.themes_dir / f"{name}.json"
        with open(theme_file, 'w') as f:
            json.dump(theme_data, f, indent=2)
    
    # ====================
    # TEMAS POR DEFECTO
    # ====================
    
    def get_dark_theme(self) -> Dict[str, Any]:
        """Tema oscuro por defecto"""
        return {
            "name": "dark",
            "type": "dark",
            "colors": {
                "primary": "#007ACC",
                "secondary": "#4CAF50",
                "accent": "#FF9800",
                "background": "#1E1E1E",
                "surface": "#252526",
                "surface2": "#2D2D30",
                "text": "#D4D4D4",
                "text_secondary": "#858585",
                "border": "#3E3E42",
                "success": "#4CAF50",
                "warning": "#FF9800",
                "error": "#F44336",
                "info": "#2196F3"
            },
            "fonts": {
                "family": "Segoe UI, Roboto, sans-serif",
                "mono": "Consolas, Monaco, monospace",
                "size": 13,
                "title_size": 16
            },
            "spacing": {
                "small": 4,
                "medium": 8,
                "large": 16,
                "xlarge": 24
            },
            "radius": {
                "small": 4,
                "medium": 8,
                "large": 12
            }
        }
    
    def get_light_theme(self) -> Dict[str, Any]:
        """Tema claro por defecto"""
        return {
            "name": "light",
            "type": "light",
            "colors": {
                "primary": "#007ACC",
                "secondary": "#4CAF50",
                "accent": "#FF9800",
                "background": "#F5F5F5",
                "surface": "#FFFFFF",
                "surface2": "#F0F0F0",
                "text": "#333333",
                "text_secondary": "#666666",
                "border": "#DDDDDD",
                "success": "#4CAF50",
                "warning": "#FF9800",
                "error": "#F44336",
                "info": "#2196F3"
            },
            "fonts": {
                "family": "Segoe UI, Roboto, sans-serif",
                "mono": "Consolas, Monaco, monospace",
                "size": 13,
                "title_size": 16
            },
            "spacing": {
                "small": 4,
                "medium": 8,
                "large": 16,
                "xlarge": 24
            },
            "radius": {
                "small": 4,
                "medium": 8,
                "large": 12
            }
        }
    
    def get_dracula_theme(self) -> Dict[str, Any]:
        """Tema Dracula"""
        return {
            "name": "dracula",
            "type": "dark",
            "colors": {
                "primary": "#BD93F9",
                "secondary": "#50FA7B",
                "accent": "#FFB86C",
                "background": "#282A36",
                "surface": "#44475A",
                "surface2": "#6272A4",
                "text": "#F8F8F2",
                "text_secondary": "#6272A4",
                "border": "#6272A4",
                "success": "#50FA7B",
                "warning": "#FFB86C",
                "error": "#FF5555",
                "info": "#8BE9FD"
            },
            "fonts": self.get_dark_theme()["fonts"],
            "spacing": self.get_dark_theme()["spacing"],
            "radius": self.get_dark_theme()["radius"]
        }
    
    def get_solarized_theme(self) -> Dict[str, Any]:
        """Tema Solarized"""
        return {
            "name": "solarized",
            "type": "dark",
            "colors": {
                "primary": "#2AA198",
                "secondary": "#859900",
                "accent": "#CB4B16",
                "background": "#002B36",
                "surface": "#073642",
                "surface2": "#586E75",
                "text": "#839496",
                "text_secondary": "#657B83",
                "border": "#586E75",
                "success": "#859900",
                "warning": "#B58900",
                "error": "#DC322F",
                "info": "#268BD2"
            },
            "fonts": self.get_dark_theme()["fonts"],
            "spacing": self.get_dark_theme()["spacing"],
            "radius": self.get_dark_theme()["radius"]
        }
    
    # ====================
    # GENERADOR QSS
    # ====================
    
    def generate_qss(self, theme: Dict[str, Any]) -> str:
        """Generar QSS a partir del tema"""
        colors = theme["colors"]
        fonts = theme["fonts"]
        spacing = theme["spacing"]
        radius = theme["radius"]
        
        qss = f"""
        /* Drago-Hub Theme: {theme['name']} */
        
        QMainWindow {{
            background-color: {colors['background']};
        }}
        
        QWidget {{
            color: {colors['text']};
            font-family: {fonts['family']};
            font-size: {fonts['size']}px;
        }}
        
        /* Botones */
        QPushButton {{
            background-color: {colors['surface2']};
            border: 1px solid {colors['border']};
            border-radius: {radius['medium']}px;
            padding: {spacing['small']}px {spacing['medium']}px;
            color: {colors['text']};
        }}
        
        QPushButton:hover {{
            background-color: {colors['surface']};
            border-color: {colors['primary']};
        }}
        
        QPushButton:pressed {{
            background-color: {colors['primary']};
            color: white;
        }}
        
        QPushButton:disabled {{
            background-color: {colors['surface2']};
            color: {colors['text_secondary']};
            border-color: {colors['border']};
        }}
        
        /* Botones primarios */
        QPushButton.primary {{
            background-color: {colors['primary']};
            border-color: {colors['primary']};
            color: white;
            font-weight: bold;
        }}
        
        QPushButton.primary:hover {{
            background-color: {self.lighten_color(colors['primary'], 20)};
        }}
        
        /* ToolButtons */
        QToolButton {{
            background: transparent;
            border: none;
            border-radius: {radius['small']}px;
            padding: {spacing['small']}px;
        }}
        
        QToolButton:hover {{
            background-color: rgba(255, 255, 255, 0.1);
        }}
        
        QToolButton:pressed {{
            background-color: rgba(255, 255, 255, 0.2);
        }}
        
        /* Labels */
        QLabel {{
            color: {colors['text']};
        }}
        
        QLabel.header {{
            font-size: {fonts['title_size']}px;
            font-weight: bold;
            color: {colors['primary']};
        }}
        
        QLabel.secondary {{
            color: {colors['text_secondary']};
        }}
        
        /* LineEdits y TextEdits */
        QLineEdit, QTextEdit, QPlainTextEdit {{
            background-color: {colors['surface2']};
            border: 1px solid {colors['border']};
            border-radius: {radius['medium']}px;
            padding: {spacing['small']}px {spacing['medium']}px;
            color: {colors['text']};
            selection-background-color: {colors['primary']};
        }}
        
        QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
            border: 2px solid {colors['primary']};
            padding: {spacing['small'] - 1}px {spacing['medium'] - 1}px;
        }}
        
        /* Listas */
        QListWidget, QTreeWidget {{
            background-color: {colors['surface2']};
            border: 1px solid {colors['border']};
            border-radius: {radius['medium']}px;
            outline: none;
        }}
        
        QListWidget::item, QTreeWidget::item {{
            padding: {spacing['small']}px {spacing['medium']}px;
            border-radius: {radius['small']}px;
            margin: 1px;
        }}
        
        QListWidget::item:selected, QTreeWidget::item:selected {{
            background-color: rgba({self.hex_to_rgb(colors['primary'])}, 0.3);
            border-left: 3px solid {colors['primary']};
        }}
        
        QListWidget::item:hover, QTreeWidget::item:hover {{
            background-color: rgba(255, 255, 255, 0.1);
        }}
        
        /* Scrollbars */
        QScrollBar:vertical {{
            background: {colors['surface2']};
            width: 12px;
            border-radius: 6px;
        }}
        
        QScrollBar::handle:vertical {{
            background: {colors['border']};
            border-radius: 6px;
            min-height: 20px;
        }}
        
        QScrollBar::handle:vertical:hover {{
            background: {colors['primary']};
        }}
        
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            border: none;
            background: none;
        }}
        
        /* Progress Bars */
        QProgressBar {{
            border: 1px solid {colors['border']};
            border-radius: {radius['medium']}px;
            text-align: center;
            color: {colors['text']};
        }}
        
        QProgressBar::chunk {{
            background-color: {colors['primary']};
            border-radius: {radius['medium'] - 2}px;
        }}
        
        /* Group Boxes */
        QGroupBox {{
            border: 1px solid {colors['border']};
            border-radius: {radius['medium']}px;
            margin-top: {spacing['medium']}px;
            padding-top: {spacing['medium']}px;
            font-weight: bold;
        }}
        
        QGroupBox::title {{
            subcontrol-origin: margin;
            subcontrol-position: top left;
            padding: 0 {spacing['small']}px;
            background-color: {colors['background']};
        }}
        
        /* Tabs */
        QTabWidget::pane {{
            border: 1px solid {colors['border']};
            background-color: {colors['surface2']};
        }}
        
        QTabBar::tab {{
            background-color: {colors['surface']};
            color: {colors['text_secondary']};
            padding: {spacing['small']}px {spacing['medium']}px;
            margin-right: 2px;
            border-top-left-radius: {radius['small']}px;
            border-top-right-radius: {radius['small']}px;
        }}
        
        QTabBar::tab:selected {{
            background-color: {colors['surface2']};
            color: {colors['text']};
            border-bottom: 2px solid {colors['primary']};
        }}
        
        QTabBar::tab:hover {{
            background-color: {colors['surface2']};
            color: {colors['text']};
        }}
        
        /* Menús */
        QMenuBar {{
            background-color: {colors['surface']};
            color: {colors['text']};
        }}
        
        QMenuBar::item {{
            padding: {spacing['small']}px {spacing['medium']}px;
            background-color: transparent;
        }}
        
        QMenuBar::item:selected {{
            background-color: rgba(255, 255, 255, 0.1);
        }}
        
        QMenu {{
            background-color: {colors['surface2']};
            border: 1px solid {colors['border']};
            color: {colors['text']};
        }}
        
        QMenu::item {{
            padding: {spacing['small']}px {spacing['medium']}px;
        }}
        
        QMenu::item:selected {{
            background-color: {colors['primary']};
            color: white;
        }}
        
        /* Tooltips */
        QToolTip {{
            background-color: {colors['surface2']};
            color: {colors['text']};
            border: 1px solid {colors['border']};
            padding: {spacing['small']}px;
            border-radius: {radius['small']}px;
        }}
        
        /* Separadores */
        QFrame[frameShape="4"] {{ /* HLine */
            background: {colors['border']};
            max-height: 1px;
        }}
        
        QFrame[frameShape="5"] {{ /* VLine */
            background: {colors['border']};
            max-width: 1px;
        }}
        
        /* Mensajes de estado */
        .success {{
            color: {colors['success']};
        }}
        
        .warning {{
            color: {colors['warning']};
        }}
        
        .error {{
            color: {colors['error']};
        }}
        
        .info {{
            color: {colors['info']};
        }}
        
        /* Burbujas de chat */
        #user_message {{
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 {colors['primary']}, stop:1 {self.lighten_color(colors['primary'], -20)});
            border-radius: {radius['large']}px;
            border-top-right-radius: {radius['small']}px;
            color: white;
        }}
        
        #assistant_message {{
            background-color: {colors['surface2']};
            border-radius: {radius['large']}px;
            border-top-left-radius: {radius['small']}px;
            border-left: 3px solid {colors['primary']};
        }}
        
        /* Código */
        .code-block {{
            background-color: #1E1E1E;
            border: 1px solid {colors['border']};
            border-radius: {radius['medium']}px;
            padding: {spacing['medium']}px;
            font-family: {fonts['mono']};
        }}
        
        .inline-code {{
            background-color: {colors['surface']};
            border-radius: {radius['small']}px;
            padding: 2px 4px;
            font-family: {fonts['mono']};
        }}
        
        /* LaTeX */
        .latex-block {{
            background-color: {colors['surface']};
            padding: {spacing['medium']}px;
            border-radius: {radius['medium']}px;
            border-left: 3px solid {colors['secondary']};
        }}
        """
        
        return qss
    
    def create_palette(self, theme: Dict[str, Any]) -> QPalette:
        """Crear paleta de colores Qt"""
        colors = theme["colors"]
        
        palette = QPalette()
        
        # Colores básicos
        palette.setColor(QPalette.Window, QColor(colors["background"]))
        palette.setColor(QPalette.WindowText, QColor(colors["text"]))
        palette.setColor(QPalette.Base, QColor(colors["surface2"]))
        palette.setColor(QPalette.AlternateBase, QColor(colors["surface"]))
        palette.setColor(QPalette.ToolTipBase, QColor(colors["surface2"]))
        palette.setColor(QPalette.ToolTipText, QColor(colors["text"]))
        palette.setColor(QPalette.Text, QColor(colors["text"]))
        palette.setColor(QPalette.Button, QColor(colors["surface2"]))
        palette.setColor(QPalette.ButtonText, QColor(colors["text"]))
        palette.setColor(QPalette.BrightText, Qt.white)
        palette.setColor(QPalette.Link, QColor(colors["primary"]))
        palette.setColor(QPalette.Highlight, QColor(colors["primary"]))
        palette.setColor(QPalette.HighlightedText, Qt.white)
        
        # Colores desactivados
        palette.setColor(QPalette.Disabled, QPalette.WindowText, 
                        QColor(colors["text_secondary"]))
        palette.setColor(QPalette.Disabled, QPalette.Text, 
                        QColor(colors["text_secondary"]))
        palette.setColor(QPalette.Disabled, QPalette.ButtonText, 
                        QColor(colors["text_secondary"]))
        
        return palette
    
    def get_font(self, theme: Dict[str, Any]) -> QFont:
        """Obtener fuente del tema"""
        fonts = theme["fonts"]
        font = QFont(fonts["family"], fonts["size"])
        return font
    
    # ====================
    # UTILIDADES
    # ====================
    
    def hex_to_rgb(self, hex_color: str) -> str:
        """Convertir HEX a RGB para QSS"""
        hex_color = hex_color.lstrip('#')
        r = int(hex_color[0:2], 16)
        g = int(hex_color[2:4], 16)
        b = int(hex_color[4:6], 16)
        return f"{r}, {g}, {b}"
    
    def lighten_color(self, hex_color: str, percent: int) -> str:
        """Aclarar color"""
        import colorsys
        
        hex_color = hex_color.lstrip('#')
        r = int(hex_color[0:2], 16) / 255.0
        g = int(hex_color[2:4], 16) / 255.0
        b = int(hex_color[4:6], 16) / 255.0
        
        # Convertir a HLS
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        
        # Ajustar luminosidad
        l = max(0, min(1, l + percent / 100.0))
        
        # Convertir de vuelta a RGB
        r, g, b = colorsys.hls_to_rgb(h, l, s)
        
        # Devolver como HEX
        return f"#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}"