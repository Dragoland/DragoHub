import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit,
    QPushButton, QToolBar, QProgressBar, QLabel,
    QMenu, QTabWidget, QMessageBox
)
from PySide6.QtCore import Qt, QUrl, Signal, Slot
from PySide6.QtGui import QIcon, QAction, QKeySequence
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineSettings, QWebEngineProfile

class WebBrowser(QWidget):
    """Navegador web integrado"""
    
    # Señales
    url_changed = Signal(str)       # URL actual
    title_changed = Signal(str)     # Título de la página
    load_progress = Signal(int)     # Progreso de carga
    load_finished = Signal(bool)    # Carga completada (éxito/fallo)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Configuración del perfil web
        self.profile = QWebEngineProfile.defaultProfile()
        
        # Configurar caché y almacenamiento
        cache_path = os.path.expanduser("~/.dragohub/web_cache")
        self.profile.setCachePath(cache_path)
        self.profile.setPersistentStoragePath(cache_path)
        
        # Habilitar características
        self.profile.setHttpCacheType(QWebEngineProfile.DiskHttpCache)
        self.profile.setPersistentCookiesPolicy(QWebEngineProfile.AllowPersistentCookies)
        
        # Configurar vista web
        self.web_view = QWebEngineView()
        self.web_view.setUrl(QUrl("https://www.google.com"))
        
        # Configurar settings
        settings = self.web_view.settings()
        settings.setAttribute(QWebEngineSettings.JavascriptEnabled, True)
        settings.setAttribute(QWebEngineSettings.LocalStorageEnabled, True)
        settings.setAttribute(QWebEngineSettings.PluginsEnabled, True)
        settings.setAttribute(QWebEngineSettings.FullScreenSupportEnabled, True)
        settings.setAttribute(QWebEngineSettings.ScrollAnimatorEnabled, True)
        settings.setAttribute(QWebEngineSettings.ErrorPageEnabled, True)
        settings.setAttribute(QWebEngineSettings.PlaybackRequiresUserGesture, False)
        
        # Configurar UI
        self.setup_ui()
        self.setup_connections()
        
    def setup_ui(self):
        """Configurar interfaz de usuario"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Barra de herramientas
        self.toolbar = QToolBar()
        self.toolbar.setMovable(False)
        
        # Botón atrás
        self.back_button = QPushButton()
        self.back_button.setIcon(QIcon.fromTheme("go-previous"))
        self.back_button.setToolTip("Atrás")
        self.toolbar.addWidget(self.back_button)
        
        # Botón adelante
        self.forward_button = QPushButton()
        self.forward_button.setIcon(QIcon.fromTheme("go-next"))
        self.forward_button.setToolTip("Adelante")
        self.toolbar.addWidget(self.forward_button)
        
        # Botón recargar
        self.reload_button = QPushButton()
        self.reload_button.setIcon(QIcon.fromTheme("view-refresh"))
        self.reload_button.setToolTip("Recargar")
        self.toolbar.addWidget(self.reload_button)
        
        # Botón inicio
        self.home_button = QPushButton()
        self.home_button.setIcon(QIcon.fromTheme("go-home"))
        self.home_button.setToolTip("Página de inicio")
        self.toolbar.addWidget(self.home_button)
        
        self.toolbar.addSeparator()
        
        # Barra de dirección
        self.url_bar = QLineEdit()
        self.url_bar.setPlaceholderText("Introduce una URL o términos de búsqueda")
        self.toolbar.addWidget(self.url_bar)
        
        # Botón ir
        self.go_button = QPushButton("Ir")
        self.toolbar.addWidget(self.go_button)
        
        self.toolbar.addSeparator()
        
        # Barra de progreso
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(150)
        self.progress_bar.setVisible(False)
        self.toolbar.addWidget(self.progress_bar)
        
        # Indicador de carga
        self.loading_label = QLabel()
        self.loading_label.setVisible(False)
        self.toolbar.addWidget(self.loading_label)
        
        layout.addWidget(self.toolbar)
        
        # Vista web
        layout.addWidget(self.web_view, 1)
        
        # Barra de estado
        self.status_bar = QLabel()
        self.status_bar.setStyleSheet("background-color: #f0f0f0; padding: 2px;")
        layout.addWidget(self.status_bar)
        
    def setup_connections(self):
        """Configurar conexiones de señales"""
        # Botones
        self.back_button.clicked.connect(self.web_view.back)
        self.forward_button.clicked.connect(self.web_view.forward)
        self.reload_button.clicked.connect(self.web_view.reload)
        self.home_button.clicked.connect(self.go_home)
        self.go_button.clicked.connect(self.navigate_to_url)
        self.url_bar.returnPressed.connect(self.navigate_to_url)
        
        # Señales web
        self.web_view.urlChanged.connect(self.on_url_changed)
        self.web_view.titleChanged.connect(self.on_title_changed)
        self.web_view.loadProgress.connect(self.on_load_progress)
        self.web_view.loadFinished.connect(self.on_load_finished)
        
        # Habilitar/deshabilitar botones de navegación
        self.web_view.history().canGoBackChanged.connect(
            self.back_button.setEnabled
        )
        self.web_view.history().canGoForwardChanged.connect(
            self.forward_button.setEnabled
        )
        
    def navigate_to_url(self):
        """Navegar a la URL ingresada"""
        text = self.url_bar.text().strip()
        
        if not text:
            return
        
        # Verificar si es una URL válida
        if not text.startswith(('http://', 'https://', 'ftp://', 'file://')):
            # Si no es una URL, hacer búsqueda en Google
            text = f"https://www.google.com/search?q={text.replace(' ', '+')}"
        
        url = QUrl(text)
        if url.isValid():
            self.web_view.setUrl(url)
        else:
            QMessageBox.warning(self, "URL inválida", 
                               "La URL ingresada no es válida")
    
    def go_home(self):
        """Ir a la página de inicio"""
        self.web_view.setUrl(QUrl("https://www.google.com"))
    
    @Slot(QUrl)
    def on_url_changed(self, url: QUrl):
        """Manejar cambio de URL"""
        url_str = url.toString()
        self.url_bar.setText(url_str)
        self.url_bar.setCursorPosition(0)
        self.url_changed.emit(url_str)
        
        # Actualizar barra de estado
        self.status_bar.setText(f"URL: {url_str}")
    
    @Slot(str)
    def on_title_changed(self, title: str):
        """Manejar cambio de título"""
        self.title_changed.emit(title)
    
    @Slot(int)
    def on_load_progress(self, progress: int):
        """Manejar progreso de carga"""
        self.progress_bar.setValue(progress)
        self.progress_bar.setVisible(progress < 100)
        self.loading_label.setVisible(progress < 100)
        
        if progress < 100:
            self.loading_label.setText(f"Cargando... {progress}%")
        
        self.load_progress.emit(progress)
    
    @Slot(bool)
    def on_load_finished(self, success: bool):
        """Manejar finalización de carga"""
        self.progress_bar.setVisible(False)
        self.loading_label.setVisible(False)
        self.load_finished.emit(success)
        
        if not success:
            self.status_bar.setText("Error al cargar la página")
    
    def get_current_url(self) -> str:
        """Obtener URL actual"""
        return self.web_view.url().toString()
    
    def get_current_title(self) -> str:
        """Obtener título actual"""
        return self.web_view.title()
    
    def get_page_html(self) -> str:
        """Obtener HTML de la página actual"""
        html = ""
        
        def callback(result):
            nonlocal html
            html = result
        
        self.web_view.page().toHtml(callback)
        return html
    
    def get_page_text(self) -> str:
        """Obtener texto de la página actual"""
        text = ""
        
        def callback(result):
            nonlocal text
            text = result
        
        self.web_view.page().toPlainText(callback)
        return text
    
    def execute_js(self, javascript: str):
        """Ejecutar JavaScript en la página actual"""
        self.web_view.page().runJavaScript(javascript)
    
    def find_text(self, text: str):
        """Buscar texto en la página"""
        self.web_view.findText(text)
    
    def zoom_in(self):
        """Acercar zoom"""
        current_zoom = self.web_view.zoomFactor()
        self.web_view.setZoomFactor(current_zoom + 0.1)
    
    def zoom_out(self):
        """Alejar zoom"""
        current_zoom = self.web_view.zoomFactor()
        self.web_view.setZoomFactor(max(0.1, current_zoom - 0.1))
    
    def reset_zoom(self):
        """Restablecer zoom"""
        self.web_view.setZoomFactor(1.0)
    
    def print_page(self):
        """Imprimir página actual"""
        self.web_view.page().print()
    
    def save_page(self, file_path: str):
        """Guardar página actual"""
        # Implementar guardado de página
        pass
    
    def clear_cache(self):
        """Limpiar caché del navegador"""
        self.profile.clearHttpCache()
        self.profile.clearAllVisitedLinks()
        
        # Limpiar cookies
        cookie_store = self.profile.cookieStore()
        cookie_store.deleteAllCookies()
        
        QMessageBox.information(self, "Caché limpiada", 
                               "La caché del navegador ha sido limpiada")
    
    def get_browser_info(self) -> dict:
        """Obtener información del navegador"""
        return {
            "current_url": self.get_current_url(),
            "current_title": self.get_current_title(),
            "zoom_factor": self.web_view.zoomFactor(),
            "can_go_back": self.web_view.history().canGoBack(),
            "can_go_forward": self.web_view.history().canGoForward()
        }

class TabbedWebBrowser(QWidget):
    """Navegador web con pestañas"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.setup_ui()
        self.setup_connections()
        
        # Crear primera pestaña
        self.add_new_tab()
    
    def setup_ui(self):
        """Configurar interfaz de usuario"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Barra de herramientas superior
        self.top_toolbar = QToolBar()
        
        # Botón nueva pestaña
        self.new_tab_button = QPushButton()
        self.new_tab_button.setIcon(QIcon.fromTheme("tab-new"))
        self.new_tab_button.setToolTip("Nueva pestaña")
        self.top_toolbar.addWidget(self.new_tab_button)
        
        # Botón cerrar pestaña
        self.close_tab_button = QPushButton()
        self.close_tab_button.setIcon(QIcon.fromTheme("tab-close"))
        self.close_tab_button.setToolTip("Cerrar pestaña actual")
        self.top_toolbar.addWidget(self.close_tab_button)
        
        self.top_toolbar.addSeparator()
        
        # Botón limpiar caché
        self.clear_cache_button = QPushButton("Limpiar Caché")
        self.clear_cache_button.setToolTip("Limpiar caché del navegador")
        self.top_toolbar.addWidget(self.clear_cache_button)
        
        layout.addWidget(self.top_toolbar)
        
        # Widget de pestañas
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.setMovable(True)
        
        layout.addWidget(self.tab_widget, 1)
    
    def setup_connections(self):
        """Configurar conexiones de señales"""
        self.new_tab_button.clicked.connect(self.add_new_tab)
        self.close_tab_button.clicked.connect(self.close_current_tab)
        self.clear_cache_button.clicked.connect(self.clear_all_cache)
        self.tab_widget.tabCloseRequested.connect(self.close_tab)
    
    def add_new_tab(self, url: str = None):
        """Añadir nueva pestaña"""
        browser = WebBrowser()
        
        if url:
            browser.web_view.setUrl(QUrl(url))
        
        # Crear índice de pestaña
        tab_index = self.tab_widget.addTab(browser, "Nueva pestaña")
        self.tab_widget.setCurrentIndex(tab_index)
        
        # Conectar señales para actualizar título
        browser.title_changed.connect(
            lambda title: self.update_tab_title(tab_index, title)
        )
        
        return browser
    
    def close_current_tab(self):
        """Cerrar pestaña actual"""
        current_index = self.tab_widget.currentIndex()
        if current_index >= 0:
            self.close_tab(current_index)
    
    def close_tab(self, index: int):
        """Cerrar pestaña específica"""
        # No permitir cerrar la última pestaña
        if self.tab_widget.count() <= 1:
            return
        
        widget = self.tab_widget.widget(index)
        self.tab_widget.removeTab(index)
        
        # Eliminar widget
        if widget:
            widget.deleteLater()
    
    def update_tab_title(self, tab_index: int, title: str):
        """Actualizar título de la pestaña"""
        if tab_index < 0 or tab_index >= self.tab_widget.count():
            return
        
        # Limitar longitud del título
        if len(title) > 30:
            title = title[:27] + "..."
        
        self.tab_widget.setTabText(tab_index, title)
        self.tab_widget.setTabToolTip(tab_index, title)
    
    def clear_all_cache(self):
        """Limpiar caché de todas las pestañas"""
        for i in range(self.tab_widget.count()):
            browser = self.tab_widget.widget(i)
            if isinstance(browser, WebBrowser):
                browser.clear_cache()
    
    def get_current_browser(self) -> WebBrowser:
        """Obtener navegador actual"""
        widget = self.tab_widget.currentWidget()
        if isinstance(widget, WebBrowser):
            return widget
        return None
    
    def get_browser_at(self, index: int) -> WebBrowser:
        """Obtener navegador en índice específico"""
        widget = self.tab_widget.widget(index)
        if isinstance(widget, WebBrowser):
            return widget
        return None