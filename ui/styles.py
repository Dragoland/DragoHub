"""
Sistema de estilos y temas unificado para Drago-Hub.
"""

from dataclasses import dataclass
from typing import Dict, Any, Optional
from enum import Enum
import json

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette, QFont
from PySide6.QtWidgets import QApplication

class ColorScheme(Enum):
    """Esquemas de color disponibles."""
    DRACULA = "dracula"
    NORD = "nord"
    SOLARIZED = "solarized"
    GRUVBOX = "gruvbox"
    ONE_DARK = "one_dark"
    VS_CODE = "vs_code"
    CUSTOM = "custom"

@dataclass
class DragoColorPalette:
    """Paleta de colores Drago-Hub."""
    
    # Colores base
    background: QColor
    foreground: QColor
    primary: QColor
    secondary: QColor
    accent: QColor
    
    # Estados
    success: QColor
    warning: QColor
    error: QColor
    info: QColor
    
    # Elementos UI
    border: QColor
    surface: QColor
    surface_variant: QColor
    on_surface: QColor
    
    # Chat específicos
    user_message: QColor
    assistant_message: QColor
    system_message: QColor
    
    @classmethod
    def from_scheme(cls, scheme: ColorScheme) -> 'DragoColorPalette':
        """Crear paleta desde esquema predefinido."""
        schemes = {
            ColorScheme.DRACULA: cls(
                background=QColor("#282a36"),
                foreground=QColor("#f8f8f2"),
                primary=QColor("#bd93f9"),
                secondary=QColor("#6272a4"),
                accent=QColor("#ff79c6"),
                success=QColor("#50fa7b"),
                warning=QColor("#f1fa8c"),
                error=QColor("#ff5555"),
                info=QColor("#8be9fd"),
                border=QColor("#44475a"),
                surface=QColor("#383a59"),
                surface_variant=QColor("#21222c"),
                on_surface=QColor("#f8f8f2"),
                user_message=QColor("#44475a"),
                assistant_message=QColor("#383a59"),
                system_message=QColor("#21222c"),
            ),
            ColorScheme.NORD: cls(
                background=QColor("#2e3440"),
                foreground=QColor("#d8dee9"),
                primary=QColor("#81a1c1"),
                secondary=QColor("#5e81ac"),
                accent=QColor("#88c0d0"),
                success=QColor("#a3be8c"),
                warning=QColor("#ebcb8b"),
                error=QColor("#bf616a"),
                info=QColor("#b48ead"),
                border=QColor("#4c566a"),
                surface=QColor("#3b4252"),
                surface_variant=QColor("#434c5e"),
                on_surface=QColor("#e5e9f0"),
                user_message=QColor("#4c566a"),
                assistant_message=QColor("#3b4252"),
                system_message=QColor("#434c5e"),
            ),
            ColorScheme.ONE_DARK: cls(
                background=QColor("#282c34"),
                foreground=QColor("#abb2bf"),
                primary=QColor("#61afef"),
                secondary=QColor("#c678dd"),
                accent=QColor("#e5c07b"),
                success=QColor("#98c379"),
                warning=QColor("#e5c07b"),
                error=QColor("#e06c75"),
                info=QColor("#56b6c2"),
                border=QColor("#3e4451"),
                surface=QColor("#2c323c"),
                surface_variant=QColor("#21252b"),
                on_surface=QColor("#abb2bf"),
                user_message=QColor("#3e4451"),
                assistant_message=QColor("#2c323c"),
                system_message=QColor("#21252b"),
            ),
        }
        
        return schemes.get(scheme, schemes[ColorScheme.DRACULA])
    
    def to_css_dict(self) -> Dict[str, str]:
        """Convertir a diccionario CSS."""
        return {
            '--background': self.background.name(),
            '--foreground': self.foreground.name(),
            '--primary': self.primary.name(),
            '--secondary': self.secondary.name(),
            '--accent': self.accent.name(),
            '--success': self.success.name(),
            '--warning': self.warning.name(),
            '--error': self.error.name(),
            '--info': self.info.name(),
            '--border': self.border.name(),
            '--surface': self.surface.name(),
            '--surface-variant': self.surface_variant.name(),
            '--on-surface': self.on_surface.name(),
            '--user-message': self.user_message.name(),
            '--assistant-message': self.assistant_message.name(),
            '--system-message': self.system_message.name(),
        }

class DragoTypography:
    """Sistema tipográfico Drago-Hub."""
    
    def __init__(self):
        self.font_family = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"
        self.mono_font = "'JetBrains Mono', 'Cascadia Code', 'Fira Code', Consolas, monospace"
        
        self.sizes = {
            'xs': '10px',
            'sm': '12px',
            'base': '14px',
            'lg': '16px',
            'xl': '18px',
            '2xl': '20px',
            '3xl': '24px',
            '4xl': '30px',
        }
        
        self.weights = {
            'light': 300,
            'normal': 400,
            'medium': 500,
            'semibold': 600,
            'bold': 700,
        }
    
    def get_font_css(self) -> str:
        """Obtener CSS para fuentes."""
        return f"""
        @font-face {{
            font-family: 'Inter';
            src: url('assets/fonts/Inter-Regular.woff2') format('woff2');
            font-weight: normal;
            font-style: normal;
        }}
        
        @font-face {{
            font-family: 'JetBrains Mono';
            src: url('assets/fonts/JetBrainsMono-Regular.woff2') format('woff2');
            font-weight: normal;
            font-style: normal;
        }}
        
        body {{
            font-family: {self.font_family};
            font-size: {self.sizes['base']};
            line-height: 1.6;
        }}
        
        code, pre, .mono {{
            font-family: {self.mono_font};
        }}
        """

class DragoTheme:
    """Tema completo Drago-Hub."""
    
    def __init__(self, scheme: ColorScheme = ColorScheme.DRACULA):
        self.scheme = scheme
        self.colors = DragoColorPalette.from_scheme(scheme)
        self.typography = DragoTypography()
        self.radius = {
            'none': '0',
            'sm': '4px',
            'md': '8px',
            'lg': '12px',
            'xl': '16px',
            'full': '9999px',
        }
        self.shadows = {
            'sm': '0 1px 2px 0 rgba(0, 0, 0, 0.05)',
            'md': '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
            'lg': '0 10px 15px -3px rgba(0, 0, 0, 0.1)',
            'xl': '0 20px 25px -5px rgba(0, 0, 0, 0.1)',
        }
    
    def apply_to_app(self, app: QApplication):
        """Aplicar tema a la aplicación."""
        palette = QPalette()
        
        # Configurar paleta Qt
        palette.setColor(QPalette.Window, self.colors.background)
        palette.setColor(QPalette.WindowText, self.colors.foreground)
        palette.setColor(QPalette.Base, self.colors.surface)
        palette.setColor(QPalette.AlternateBase, self.colors.surface_variant)
        palette.setColor(QPalette.ToolTipBase, self.colors.surface)
        palette.setColor(QPalette.ToolTipText, self.colors.foreground)
        palette.setColor(QPalette.Text, self.colors.foreground)
        palette.setColor(QPalette.Button, self.colors.surface)
        palette.setColor(QPalette.ButtonText, self.colors.foreground)
        palette.setColor(QPalette.BrightText, Qt.red)
        palette.setColor(QPalette.Link, self.colors.primary)
        palette.setColor(QPalette.Highlight, self.colors.accent)
        palette.setColor(QPalette.HighlightedText, Qt.black)
        
        app.setPalette(palette)
    
    def get_stylesheet(self) -> str:
        """Obtener hoja de estilos completa."""
        color_dict = self.colors.to_css_dict()
        
        # Variables CSS
        css_vars = ":root {\n"
        for var_name, value in color_dict.items():
            css_vars += f"  {var_name}: {value};\n"
        
        # Añadir radios
        for name, value in self.radius.items():
            css_vars += f"  --radius-{name}: {value};\n"
        
        # Añadir sombras
        for name, value in self.shadows.items():
            css_vars += f"  --shadow-{name}: {value};\n"
        
        css_vars += "}\n\n"
        
        # Estilos base
        base_styles = f"""
        /* Estilos base */
        QWidget {{
            background-color: {self.colors.background.name()};
            color: {self.colors.foreground.name()};
            font-family: {self.typography.font_family};
            font-size: {self.typography.sizes['base']};
            border: none;
        }}
        
        QMainWindow {{
            background-color: {self.colors.background.name()};
        }}
        
        /* Botones */
        QPushButton {{
            background-color: {self.colors.surface.name()};
            color: {self.colors.foreground.name()};
            border: 1px solid {self.colors.border.name()};
            border-radius: var(--radius-md);
            padding: 8px 16px;
            font-weight: {self.typography.weights['medium']};
        }}
        
        QPushButton:hover {{
            background-color: {self.colors.surface_variant.name()};
            border-color: {self.colors.primary.name()};
        }}
        
        QPushButton:pressed {{
            background-color: {self.colors.primary.name()};
            color: {self.colors.background.name()};
        }}
        
        QPushButton:disabled {{
            background-color: {self.colors.surface.name()};
            color: {self.colors.border.name()};
            border-color: {self.colors.border.name()};
        }}
        
        /* Botones primarios */
        QPushButton.primary {{
            background-color: {self.colors.primary.name()};
            color: {self.colors.background.name()};
            border: none;
        }}
        
        QPushButton.primary:hover {{
            background-color: {self.colors.accent.name()};
        }}
        
        /* Campos de entrada */
        QLineEdit, QTextEdit, QPlainTextEdit {{
            background-color: {self.colors.surface.name()};
            color: {self.colors.foreground.name()};
            border: 1px solid {self.colors.border.name()};
            border-radius: var(--radius-md);
            padding: 8px 12px;
            selection-background-color: {self.colors.primary.name()};
        }}
        
        QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
            border-color: {self.colors.primary.name()};
            outline: none;
        }}
        
        /* Combobox */
        QComboBox {{
            background-color: {self.colors.surface.name()};
            color: {self.colors.foreground.name()};
            border: 1px solid {self.colors.border.name()};
            border-radius: var(--radius-md);
            padding: 8px 12px;
            min-height: 36px;
        }}
        
        QComboBox::drop-down {{
            border: none;
        }}
        
        QComboBox QAbstractItemView {{
            background-color: {self.colors.surface.name()};
            color: {self.colors.foreground.name()};
            border: 1px solid {self.colors.border.name()};
            selection-background-color: {self.colors.primary.name()};
        }}
        
        /* Checkbox y Radio buttons */
        QCheckBox, QRadioButton {{
            spacing: 8px;
            color: {self.colors.foreground.name()};
        }}
        
        QCheckBox::indicator, QRadioButton::indicator {{
            width: 18px;
            height: 18px;
            border: 2px solid {self.colors.border.name()};
            border-radius: var(--radius-sm);
        }}
        
        QCheckBox::indicator:checked {{
            background-color: {self.colors.primary.name()};
            border-color: {self.colors.primary.name()};
        }}
        
        QRadioButton::indicator:checked {{
            background-color: {self.colors.primary.name()};
            border-color: {self.colors.primary.name()};
            border-radius: 9px;
        }}
        
        /* Slider */
        QSlider::groove:horizontal {{
            background: {self.colors.surface_variant.name()};
            height: 4px;
            border-radius: 2px;
        }}
        
        QSlider::handle:horizontal {{
            background: {self.colors.primary.name()};
            width: 16px;
            height: 16px;
            margin: -6px 0;
            border-radius: 8px;
        }}
        
        /* Progress bar */
        QProgressBar {{
            background: {self.colors.surface_variant.name()};
            border: none;
            border-radius: var(--radius-md);
            text-align: center;
            color: {self.colors.foreground.name()};
        }}
        
        QProgressBar::chunk {{
            background: {self.colors.primary.name()};
            border-radius: var(--radius-md);
        }}
        
        /* Scrollbar */
        QScrollBar:vertical {{
            background: {self.colors.surface.name()};
            width: 12px;
            border-radius: 6px;
        }}
        
        QScrollBar::handle:vertical {{
            background: {self.colors.border.name()};
            border-radius: 6px;
            min-height: 20px;
        }}
        
        QScrollBar::handle:vertical:hover {{
            background: {self.colors.primary.name()};
        }}
        
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            border: none;
            background: none;
        }}
        
        /* Tab widget */
        QTabWidget::pane {{
            background: {self.colors.surface.name()};
            border: 1px solid {self.colors.border.name()};
            border-radius: var(--radius-md);
        }}
        
        QTabBar::tab {{
            background: {self.colors.surface.name()};
            color: {self.colors.foreground.name()};
            padding: 8px 16px;
            margin-right: 2px;
            border-top-left-radius: var(--radius-md);
            border-top-right-radius: var(--radius-md);
        }}
        
        QTabBar::tab:selected {{
            background: {self.colors.primary.name()};
            color: {self.colors.background.name()};
        }}
        
        QTabBar::tab:hover:!selected {{
            background: {self.colors.surface_variant.name()};
        }}
        
        /* Group box */
        QGroupBox {{
            font-weight: bold;
            border: 1px solid {self.colors.border.name()};
            border-radius: var(--radius-md);
            margin-top: 10px;
            padding-top: 10px;
        }}
        
        QGroupBox::title {{
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px 0 5px;
        }}
        
        /* Tooltip */
        QToolTip {{
            background-color: {self.colors.surface.name()};
            color: {self.colors.foreground.name()};
            border: 1px solid {self.colors.border.name()};
            border-radius: var(--radius-md);
            padding: 8px;
        }}
        
        /* Menu */
        QMenu {{
            background-color: {self.colors.surface.name()};
            color: {self.colors.foreground.name()};
            border: 1px solid {self.colors.border.name()};
            border-radius: var(--radius-md);
            padding: 4px;
        }}
        
        QMenu::item {{
            padding: 8px 24px 8px 12px;
            border-radius: var(--radius-sm);
        }}
        
        QMenu::item:selected {{
            background-color: {self.colors.primary.name()};
            color: {self.colors.background.name()};
        }}
        
        /* Separator */
        QFrame[frameShape="4"] {{ /* HLine */
            background: {self.colors.border.name()};
            max-height: 1px;
            border: none;
        }}
        
        /* Estilos específicos para componentes Drago-Hub */
        
        /* Message bubbles */
        .message-bubble-user {{
            background-color: {self.colors.user_message.name()};
            color: {self.colors.foreground.name()};
            border-radius: var(--radius-lg) var(--radius-lg) var(--radius-sm) var(--radius-lg);
            padding: 12px 16px;
            margin: 8px 0;
            max-width: 80%;
            align-self: flex-end;
        }}
        
        .message-bubble-assistant {{
            background-color: {self.colors.assistant_message.name()};
            color: {self.colors.foreground.name()};
            border-radius: var(--radius-lg) var(--radius-lg) var(--radius-lg) var(--radius-sm);
            padding: 12px 16px;
            margin: 8px 0;
            max-width: 80%;
            align-self: flex-start;
        }}
        
        .message-bubble-system {{
            background-color: {self.colors.system_message.name()};
            color: {self.colors.foreground.name()};
            border-radius: var(--radius-md);
            padding: 8px 12px;
            margin: 8px 0;
            font-style: italic;
            font-size: {self.typography.sizes['sm']};
            align-self: center;
        }}
        
        /* Sidebar */
        .sidebar {{
            background-color: {self.colors.surface.name()};
            border-right: 1px solid {self.colors.border.name()};
        }}
        
        .sidebar-item {{
            padding: 12px 16px;
            border-radius: var(--radius-md);
            margin: 4px 8px;
        }}
        
        .sidebar-item:hover {{
            background-color: {self.colors.surface_variant.name()};
        }}
        
        .sidebar-item-selected {{
            background-color: {self.colors.primary.name()};
            color: {self.colors.background.name()};
        }}
        
        /* Header */
        .header {{
            background-color: {self.colors.surface.name()};
            border-bottom: 1px solid {self.colors.border.name()};
            padding: 12px 24px;
        }}
        
        /* Status indicators */
        .status-online {{
            color: {self.colors.success.name()};
        }}
        
        .status-offline {{
            color: {self.colors.error.name()};
        }}
        
        .status-warning {{
            color: {self.colors.warning.name()};
        }}
        
        /* Code blocks */
        .code-block {{
            background-color: {self.colors.surface_variant.name()};
            border: 1px solid {self.colors.border.name()};
            border-radius: var(--radius-md);
            padding: 12px;
            font-family: {self.typography.mono_font};
            font-size: {self.typography.sizes['sm']};
            overflow-x: auto;
        }}
        
        /* Thinking indicator */
        .thinking-indicator {{
            color: {self.colors.accent.name()};
            font-style: italic;
        }}
        
        .thinking-dots::after {{
            content: '';
            animation: dots 1.5s steps(4, end) infinite;
        }}
        
        @keyframes dots {{
            0%, 20% {{ content: '.'; }}
            40% {{ content: '..'; }}
            60% {{ content: '...'; }}
            80%, 100% {{ content: ''; }}
        }}
        """
        
        return css_vars + base_styles + self.typography.get_font_css()
    
    def save_to_file(self, filepath: str):
        """Guardar tema en archivo."""
        theme_data = {
            'scheme': self.scheme.value,
            'colors': {k: v.name() for k, v in self.colors.__dict__.items()},
            'typography': {
                'font_family': self.typography.font_family,
                'mono_font': self.typography.mono_font,
                'sizes': self.typography.sizes,
                'weights': self.typography.weights,
            },
            'radius': self.radius,
            'shadows': self.shadows,
        }
        
        with open(filepath, 'w') as f:
            json.dump(theme_data, f, indent=2)
    
    @classmethod
    def load_from_file(cls, filepath: str) -> 'DragoTheme':
        """Cargar tema desde archivo."""
        with open(filepath, 'r') as f:
            theme_data = json.load(f)
        
        theme = cls(ColorScheme(theme_data['scheme']))
        
        # Sobrescribir colores personalizados
        for key, value in theme_data['colors'].items():
            if hasattr(theme.colors, key):
                setattr(theme.colors, key, QColor(value))
        
        # Sobrescribir tipografía
        if 'typography' in theme_data:
            theme.typography.font_family = theme_data['typography'].get('font_family', theme.typography.font_family)
            theme.typography.mono_font = theme_data['typography'].get('mono_font', theme.typography.mono_font)
            theme.typography.sizes.update(theme_data['typography'].get('sizes', {}))
            theme.typography.weights.update(theme_data['typography'].get('weights', {}))
        
        # Sobrescribir otros valores
        theme.radius.update(theme_data.get('radius', {}))
        theme.shadows.update(theme_data.get('shadows', {}))
        
        return theme