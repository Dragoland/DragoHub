# ui/web_browser.py
"""
WebBrowserWidget - Widget de navegador web integrado.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit,
    QPushButton, QProgressBar, QToolBar
)
from PySide6.QtCore import Qt, Signal, QUrl, QSize
from PySide6.QtGui import QIcon, QKeySequence
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings

class WebBrowserWidget(QWidget):
    """Widget de navegador web integrado."""
    
    url_loaded = Signal(str)  # url
    content_extracted = Signal(str, str)  # url, content
    
    def __init__(self, config, web_search):
        super().__init__()
        self.config = config
        self.web_search = web_search
        
        self.init_ui()
    
    def init_ui(self):
        """Inicializa la interfaz de usuario."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Barra de navegación
        navbar = QToolBar()
        navbar.setIconSize(QSize(20, 20))
        
        # Botones de navegación
        self.back_btn = QPushButton()
        self.back_btn.setIcon(QIcon("assets/icons/back.png"))
        self.back_btn.setToolTip("Atrás")
        self.back_btn.clicked.connect(self.go_back)
        
        self.forward_btn = QPushButton()
        self.forward_btn.setIcon(QIcon("assets/icons/forward.png"))
        self.forward_btn.setToolTip("Adelante")
        self.forward_btn.clicked.connect(self.go_forward)
        
        self.reload_btn = QPushButton()
        self.reload_btn.setIcon(QIcon("assets/icons/reload.png"))
        self.reload_btn.setToolTip("Recargar")
        self.reload_btn.clicked.connect(self.reload_page)
        
        # Barra de dirección
        self.url_bar = QLineEdit()
        self.url_bar.setPlaceholderText("Escribe una URL o búsqueda...")
        self.url_bar.returnPressed.connect(self.navigate_to_url)
        
        # Botón de ir
        self.go_btn = QPushButton("Ir")
        self.go_btn.clicked.connect(self.navigate_to_url)
        
        # Botón de extraer contenido
        self.extract_btn = QPushButton("Extraer")
        self.extract_btn.setIcon(QIcon("assets/icons/extract.png"))
        self.extract_btn.setToolTip("Extraer contenido para IA")
        self.extract_btn.clicked.connect(self.extract_page_content)
        
        # Añadir a la barra
        navbar.addWidget(self.back_btn)
        navbar.addWidget(self.forward_btn)
        navbar.addWidget(self.reload_btn)
        navbar.addWidget(self.url_bar)
        navbar.addWidget(self.go_btn)
        navbar.addWidget(self.extract_btn)
        
        layout.addWidget(navbar)
        
        # Vista web
        self.web_view = QWebEngineView()
        self.web_view.loadStarted.connect(self.on_load_started)
        self.web_view.loadFinished.connect(self.on_load_finished)
        
        # Configurar permisos
        self.web_view.page().settings().setAttribute(
            QWebEngineSettings.LocalStorageEnabled, True
        )
        
        layout.addWidget(self.web_view)
        
        # Barra de progreso
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
    
    def navigate_to_url(self):
        """Navega a la URL especificada."""
        url_text = self.url_bar.text().strip()
        
        if not url_text:
            return
        
        # Si no empieza con http, asumir búsqueda
        if not url_text.startswith(('http://', 'https://')):
            url_text = f"https://www.google.com/search?q={url_text}"
        
        url = QUrl(url_text)
        if not url.isValid():
            url = QUrl(f"http://{url_text}")
        
        self.web_view.load(url)
    
    def go_back(self):
        """Va a la página anterior."""
        if self.web_view.history().canGoBack():
            self.web_view.back()
    
    def go_forward(self):
        """Va a la página siguiente."""
        if self.web_view.history().canGoForward():
            self.web_view.forward()
    
    def reload_page(self):
        """Recarga la página actual."""
        self.web_view.reload()
    
    def extract_page_content(self):
        """Extrae el contenido de la página para la IA."""
        self.web_view.page().toPlainText(self.on_content_extracted)
    
    def on_content_extracted(self, content: str):
        """Maneja el contenido extraído."""
        current_url = self.web_view.url().toString()
        self.content_extracted.emit(current_url, content)
    
    def on_load_started(self):
        """Maneja el inicio de carga."""
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 100)
    
    def on_load_finished(self, success: bool):
        """Maneja el fin de carga."""
        self.progress_bar.setVisible(False)
        
        if success:
            current_url = self.web_view.url().toString()
            self.url_bar.setText(current_url)
            self.url_loaded.emit(current_url)
    
    def load_url(self, url: str):
        """Carga una URL específica."""
        self.url_bar.setText(url)
        self.navigate_to_url()