#!/usr/bin/env python3
"""
Drago-Hub - Widget de Búsqueda Web
"""

import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
from urllib.parse import quote_plus

from PySide6.QtWidgets import *
from PySide6.QtCore import *
from PySide6.QtGui import *
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings

from config import ConfigManager
from utils.web_scraper import WebScraper

class SearchResultItem(QFrame):
    """Elemento de resultado de búsqueda"""
    
    def __init__(self, result: Dict, parent=None):
        super().__init__(parent)
        self.result = result
        
        self.setObjectName("searchResult")
        self.setStyleSheet("""
            QFrame#searchResult {
                background: #2d2d30;
                border: 1px solid #3e3e42;
                border-radius: 8px;
                padding: 12px;
                margin: 5px;
            }
            QFrame#searchResult:hover {
                border-color: #007acc;
                background: #323234;
            }
        """)
        
        self.setCursor(Qt.PointingHandCursor)
        
        self.init_ui()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        
        # Título
        title_label = QLabel(self.result.get('title', 'Sin título'))
        title_label.setStyleSheet("""
            QLabel {
                font-weight: bold;
                font-size: 14px;
                color: #4ec9b0;
            }
        """)
        title_label.setWordWrap(True)
        layout.addWidget(title_label)
        
        # URL/dominio
        url = self.result.get('link', '')
        domain_label = QLabel(url[:80] + "..." if len(url) > 80 else url)
        domain_label.setStyleSheet("color: #888; font-size: 11px;")
        layout.addWidget(domain_label)
        
        # Fragmento
        if 'snippet' in self.result:
            snippet_label = QLabel(self.result['snippet'])
            snippet_label.setWordWrap(True)
            snippet_label.setStyleSheet("color: #aaa; font-size: 12px; margin-top: 5px;")
            layout.addWidget(snippet_label)
        
        # Metadatos
        self.create_metadata(layout)
    
    def create_metadata(self, layout: QVBoxLayout):
        """Crear sección de metadatos"""
        meta_layout = QHBoxLayout()
        
        # Fuente
        if 'source' in self.result:
            source_label = QLabel(f"🔗 {self.result['source']}")
            source_label.setStyleSheet("color: #888; font-size: 11px;")
            meta_layout.addWidget(source_label)
        
        # Fecha
        if 'date' in self.result:
            date_label = QLabel(f"📅 {self.result['date']}")
            date_label.setStyleSheet("color: #888; font-size: 11px;")
            meta_layout.addWidget(date_label)
        
        meta_layout.addStretch()
        
        # Relevancia
        if 'relevance' in self.result:
            rel_label = QLabel(f"⭐ {self.result['relevance']}/10")
            rel_label.setStyleSheet("color: #FF9800; font-size: 11px;")
            meta_layout.addWidget(rel_label)
        
        layout.addLayout(meta_layout)
    
    def mousePressEvent(self, event):
        """Manejar clic"""
        if event.button() == Qt.LeftButton:
            self.open_result()
    
    def open_result(self):
        """Abrir resultado"""
        url = self.result.get('link')
        if url:
            QDesktopServices.openUrl(QUrl(url))

class SearchEngineSelector(QWidget):
    """Selector de motor de búsqueda"""
    
    engine_changed = Signal(str)
    
    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config
        
        self.init_ui()
        self.load_settings()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Selector de motor
        self.engine_combo = QComboBox()
        self.engine_combo.addItems([
            "Google",
            "DuckDuckGo",
            "Bing",
            "Wikipedia",
            "Custom"
        ])
        self.engine_combo.currentTextChanged.connect(self.engine_changed.emit)
        layout.addWidget(QLabel("Motor:"))
        layout.addWidget(self.engine_combo)
        
        # Configuración del motor
        self.config_btn = QToolButton()
        self.config_btn.setIcon(QIcon("assets/icons/settings.png"))
        self.config_btn.setToolTip("Configurar motor")
        self.config_btn.clicked.connect(self.show_engine_config)
        layout.addWidget(self.config_btn)
        
        layout.addStretch()
    
    def load_settings(self):
        """Cargar configuración"""
        engine = self.config.get("search_engine", "DuckDuckGo")
        self.engine_combo.setCurrentText(engine)
    
    @Slot()
    def show_engine_config(self):
        """Mostrar configuración del motor"""
        engine = self.engine_combo.currentText()
        
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Configuración: {engine}")
        dialog.resize(400, 300)
        
        layout = QVBoxLayout(dialog)
        
        if engine == "Custom":
            # Configuración personalizada
            form_layout = QFormLayout()
            
            api_key_input = QLineEdit()
            api_key_input.setEchoMode(QLineEdit.Password)
            form_layout.addRow("API Key:", api_key_input)
            
            endpoint_input = QLineEdit()
            endpoint_input.setPlaceholderText("https://api.search.com/v1/search")
            form_layout.addRow("Endpoint:", endpoint_input)
            
            layout.addLayout(form_layout)
        else:
            # Información del motor
            info_label = QLabel(f"""
            <h3>{engine}</h3>
            <p>Motor de búsqueda configurado.</p>
            <p>No se requiere configuración adicional.</p>
            """)
            info_label.setWordWrap(True)
            layout.addWidget(info_label)
        
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        
        dialog.exec()

class SearchWidget(QWidget):
    """Widget principal de búsqueda web"""
    
    search_completed = Signal(list)
    search_error = Signal(str)
    result_selected = Signal(dict)
    
    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config
        self.web_scraper = WebScraper(config)
        self.current_results = []
        self.search_history = []
        
        self.init_ui()
        self.init_shortcuts()
        self.load_history()
    
    def init_ui(self):
        """Inicializar UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Barra de búsqueda
        self.create_search_bar(layout)
        
        # Filtros de búsqueda
        self.create_filters(layout)
        
        # Resultados
        self.create_results_area(layout)
        
        # Navegador web integrado
        self.create_browser(layout)
    
    def create_search_bar(self, layout: QVBoxLayout):
        """Crear barra de búsqueda"""
        search_layout = QHBoxLayout()
        
        # Selector de motor
        self.engine_selector = SearchEngineSelector(self.config)
        self.engine_selector.engine_changed.connect(self.change_search_engine)
        search_layout.addWidget(self.engine_selector)
        
        # Campo de búsqueda
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar en la web...")
        self.search_input.returnPressed.connect(self.perform_search)
        search_layout.addWidget(self.search_input, 1)
        
        # Botón de búsqueda
        search_btn = QPushButton("🔍")
        search_btn.setToolTip("Buscar (Enter)")
        search_btn.clicked.connect(self.perform_search)
        search_layout.addWidget(search_btn)
        
        # Botón de voz
        voice_btn = QPushButton("🎤")
        voice_btn.setToolTip("Búsqueda por voz")
        voice_btn.clicked.connect(self.voice_search)
        search_layout.addWidget(voice_btn)
        
        layout.addLayout(search_layout)
    
    def create_filters(self, layout: QVBoxLayout):
        """Crear filtros de búsqueda"""
        filter_layout = QHBoxLayout()
        
        # Tipo de contenido
        self.content_type = QComboBox()
        self.content_type.addItems([
            "Todo",
            "Noticias",
            "Imágenes",
            "Videos",
            "Documentos",
            "Foros",
            "Académico"
        ])
        filter_layout.addWidget(QLabel("Tipo:"))
        filter_layout.addWidget(self.content_type)
        
        # Idioma
        self.language = QComboBox()
        self.language.addItems([
            "Cualquiera",
            "Español",
            "English",
            "Français",
            "Deutsch"
        ])
        filter_layout.addWidget(QLabel("Idioma:"))
        filter_layout.addWidget(self.language)
        
        # Rango de tiempo
        self.time_range = QComboBox()
        self.time_range.addItems([
            "Cualquier fecha",
            "Última hora",
            "Últimas 24h",
            "Última semana",
            "Último mes",
            "Último año"
        ])
        filter_layout.addWidget(QLabel("Fecha:"))
        filter_layout.addWidget(self.time_range)
        
        # Safe search
        self.safe_search = QCheckBox("Safe Search")
        self.safe_search.setChecked(True)
        filter_layout.addWidget(self.safe_search)
        
        filter_layout.addStretch()
        
        # Botón filtros avanzados
        advanced_btn = QPushButton("Filtros avanzados")
        advanced_btn.clicked.connect(self.show_advanced_filters)
        filter_layout.addWidget(advanced_btn)
        
        layout.addLayout(filter_layout)
    
    def create_results_area(self, layout: QVBoxLayout):
        """Crear área de resultados"""
        splitter = QSplitter(Qt.Horizontal)
        
        # Panel de resultados
        results_widget = QWidget()
        results_layout = QVBoxLayout(results_widget)
        
        # Estadísticas
        self.stats_label = QLabel("0 resultados")
        self.stats_label.setStyleSheet("color: #888; font-size: 12px;")
        results_layout.addWidget(self.stats_label)
        
        # Lista de resultados
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        
        self.results_widget = QWidget()
        self.results_layout = QVBoxLayout(self.results_widget)
        self.results_layout.addStretch()
        
        scroll_area.setWidget(self.results_widget)
        results_layout.addWidget(scroll_area)
        
        # Controles de resultados
        controls_layout = QHBoxLayout()
        
        prev_btn = QPushButton("← Anterior")
        prev_btn.clicked.connect(self.previous_page)
        controls_layout.addWidget(prev_btn)
        
        self.page_label = QLabel("Página 1")
        controls_layout.addWidget(self.page_label)
        
        next_btn = QPushButton("Siguiente →")
        next_btn.clicked.connect(self.next_page)
        controls_layout.addWidget(next_btn)
        
        controls_layout.addStretch()
        
        save_btn = QPushButton("Guardar búsqueda")
        save_btn.clicked.connect(self.save_search)
        controls_layout.addWidget(save_btn)
        
        results_layout.addLayout(controls_layout)
        
        splitter.addWidget(results_widget)
        
        # Panel de vista previa
        self.preview_widget = QWebEngineView()
        self.preview_widget.setUrl(QUrl("about:blank"))
        splitter.addWidget(self.preview_widget)
        
        splitter.setSizes([400, 600])
        layout.addWidget(splitter, 1)
    
    def create_browser(self, layout: QVBoxLayout):
        """Crear navegador web integrado"""
        self.browser_tabs = QTabWidget()
        self.browser_tabs.setTabsClosable(True)
        self.browser_tabs.tabCloseRequested.connect(self.close_browser_tab)
        
        # Barra de navegación del navegador
        browser_bar = QHBoxLayout()
        
        back_btn = QPushButton("←")
        back_btn.clicked.connect(self.browser_back)
        browser_bar.addWidget(back_btn)
        
        forward_btn = QPushButton("→")
        forward_btn.clicked.connect(self.browser_forward)
        browser_bar.addWidget(forward_btn)
        
        refresh_btn = QPushButton("↻")
        refresh_btn.clicked.connect(self.browser_refresh)
        browser_bar.addWidget(refresh_btn)
        
        self.browser_url = QLineEdit()
        self.browser_url.returnPressed.connect(self.browser_go)
        browser_bar.addWidget(self.browser_url, 1)
        
        go_btn = QPushButton("Ir")
        go_btn.clicked.connect(self.browser_go)
        browser_bar.addWidget(go_btn)
        
        new_tab_btn = QPushButton("+")
        new_tab_btn.clicked.connect(self.new_browser_tab)
        browser_bar.addWidget(new_tab_btn)
        
        layout.addLayout(browser_bar)
        layout.addWidget(self.browser_tabs)
        
        # Crear pestaña inicial
        self.new_browser_tab()
    
    def init_shortcuts(self):
        """Inicializar atajos de teclado"""
        shortcuts = {
            "Ctrl+F": lambda: self.search_input.setFocus(),
            "F5": self.refresh_search,
            "Esc": self.clear_search,
            "Ctrl+Enter": self.perform_search,
            "Ctrl+S": self.save_search,
            "Ctrl+P": self.print_results
        }
        
        for key, slot in shortcuts.items():
            QShortcut(QKeySequence(key), self, slot)
    
    def load_history(self):
        """Cargar historial de búsquedas"""
        history_file = Path.home() / ".drago-hub" / "search_history.json"
        if history_file.exists():
            try:
                with open(history_file, 'r', encoding='utf-8') as f:
                    self.search_history = json.load(f)
            except:
                self.search_history = []
    
    def save_history(self):
        """Guardar historial de búsquedas"""
        history_file = Path.home() / ".drago-hub" / "search_history.json"
        history_file.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            with open(history_file, 'w', encoding='utf-8') as f:
                json.dump(self.search_history[-100:], f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error guardando historial: {e}")
    
    # ====================
    # BÚSQUEDA WEB
    # ====================
    
    @Slot()
    def perform_search(self):
        """Realizar búsqueda"""
        query = self.search_input.text().strip()
        if not query:
            return
        
        # Guardar en historial
        if not self.search_history or self.search_history[-1] != query:
            self.search_history.append(query)
            self.save_history()
        
        # Limpiar resultados anteriores
        self.clear_results()
        
        # Mostrar indicador de carga
        self.stats_label.setText("Buscando...")
        
        # Realizar búsqueda en hilo separado
        import threading
        thread = threading.Thread(target=self.search_thread, args=(query,), daemon=True)
        thread.start()
    
    def search_thread(self, query: str):
        """Hilo de búsqueda"""
        try:
            # Obtener parámetros de búsqueda
            engine = self.engine_selector.engine_combo.currentText()
            content_type = self.content_type.currentText()
            language = self.language.currentText()
            time_range = self.time_range.currentText()
            safe_search = self.safe_search.isChecked()
            
            # Realizar búsqueda
            results = self.web_scraper.search(
                query=query,
                engine=engine,
                content_type=content_type,
                language=language,
                time_range=time_range,
                safe_search=safe_search,
                max_results=50
            )
            
            # Actualizar UI en el hilo principal
            self.search_completed.emit(results)
            
        except Exception as e:
            self.search_error.emit(str(e))
    
    @Slot(list)
    def display_results(self, results: List[Dict]):
        """Mostrar resultados"""
        self.current_results = results
        self.clear_results()
        
        for result in results:
            item = SearchResultItem(result)
            item.mousePressEvent = lambda e, r=result: self.on_result_clicked(r)
            self.results_layout.insertWidget(self.results_layout.count() - 1, item)
        
        # Actualizar estadísticas
        self.stats_label.setText(f"{len(results)} resultados encontrados")
        self.page_label.setText("Página 1/1")
    
    @Slot(str)
    def show_search_error(self, error: str):
        """Mostrar error de búsqueda"""
        self.stats_label.setText(f"Error: {error}")
        QMessageBox.critical(self, "Error de búsqueda", error)
    
    @Slot(dict)
    def on_result_clicked(self, result: Dict):
        """Manejar clic en resultado"""
        url = result.get('link')
        if url:
            # Cargar en vista previa
            self.preview_widget.setUrl(QUrl(url))
            
            # Cargar en navegador activo
            current_browser = self.browser_tabs.currentWidget()
            if isinstance(current_browser, QWebEngineView):
                current_browser.setUrl(QUrl(url))
                self.browser_url.setText(url)
            
            # Emitir señal
            self.result_selected.emit(result)
    
    def clear_results(self):
        """Limpiar resultados"""
        while self.results_layout.count() > 1:
            item = self.results_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        self.current_results = []
        self.stats_label.setText("0 resultados")
    
    def clear_search(self):
        """Limpiar búsqueda"""
        self.search_input.clear()
        self.clear_results()
        self.preview_widget.setUrl(QUrl("about:blank"))
    
    def refresh_search(self):
        """Refrescar búsqueda actual"""
        if self.search_input.text().strip():
            self.perform_search()
    
    def previous_page(self):
        """Página anterior"""
        # TODO: Implementar paginación
        pass
    
    def next_page(self):
        """Página siguiente"""
        # TODO: Implementar paginación
        pass
    
    @Slot()
    def voice_search(self):
        """Búsqueda por voz"""
        # TODO: Implementar búsqueda por voz
        QMessageBox.information(self, "Búsqueda por voz", "Función no implementada aún")
    
    @Slot()
    def show_advanced_filters(self):
        """Mostrar filtros avanzados"""
        dialog = QDialog(self)
        dialog.setWindowTitle("Filtros avanzados de búsqueda")
        dialog.resize(500, 400)
        
        layout = QVBoxLayout(dialog)
        
        # Dominios específicos
        domain_group = QGroupBox("Dominios específicos")
        domain_layout = QVBoxLayout()
        
        self.domain_list = QListWidget()
        domain_layout.addWidget(self.domain_list)
        
        domain_controls = QHBoxLayout()
        add_domain_btn = QPushButton("Añadir dominio")
        add_domain_btn.clicked.connect(lambda: self.add_domain())
        domain_controls.addWidget(add_domain_btn)
        
        remove_domain_btn = QPushButton("Eliminar seleccionado")
        remove_domain_btn.clicked.connect(lambda: self.remove_selected_domain())
        domain_controls.addWidget(remove_domain_btn)
        
        domain_layout.addLayout(domain_controls)
        domain_group.setLayout(domain_layout)
        layout.addWidget(domain_group)
        
        # Palabras clave excluidas
        exclude_group = QGroupBox("Palabras excluidas")
        exclude_layout = QVBoxLayout()
        
        self.exclude_list = QListWidget()
        exclude_layout.addWidget(self.exclude_list)
        
        exclude_controls = QHBoxLayout()
        add_exclude_btn = QPushButton("Añadir palabra")
        add_exclude_btn.clicked.connect(lambda: self.add_excluded_word())
        exclude_controls.addWidget(add_exclude_btn)
        
        remove_exclude_btn = QPushButton("Eliminar seleccionada")
        remove_exclude_btn.clicked.connect(lambda: self.remove_selected_exclude())
        exclude_controls.addWidget(remove_exclude_btn)
        
        exclude_layout.addLayout(exclude_controls)
        exclude_group.setLayout(exclude_layout)
        layout.addWidget(exclude_group)
        
        # Filtro de sitio
        site_group = QGroupBox("Filtrar por sitio")
        site_layout = QFormLayout()
        
        self.site_filter = QLineEdit()
        self.site_filter.setPlaceholderText("ejemplo.com")
        site_layout.addRow("Sitio:", self.site_filter)
        
        site_group.setLayout(site_layout)
        layout.addWidget(site_group)
        
        # Botones
        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        
        dialog.exec()
    
    def add_domain(self):
        """Añadir dominio a la lista"""
        domain, ok = QInputDialog.getText(
            self, "Añadir dominio", "Dominio (ej: example.com):"
        )
        if ok and domain:
            self.domain_list.addItem(domain.strip())
    
    def remove_selected_domain(self):
        """Eliminar dominio seleccionado"""
        for item in self.domain_list.selectedItems():
            self.domain_list.takeItem(self.domain_list.row(item))
    
    def add_excluded_word(self):
        """Añadir palabra excluida"""
        word, ok = QInputDialog.getText(
            self, "Excluir palabra", "Palabra a excluir:"
        )
        if ok and word:
            self.exclude_list.addItem(word.strip())
    
    def remove_selected_exclude(self):
        """Eliminar palabra excluida seleccionada"""
        for item in self.exclude_list.selectedItems():
            self.exclude_list.takeItem(self.exclude_list.row(item))
    
    @Slot()
    def save_search(self):
        """Guardar resultados de búsqueda"""
        if not self.current_results:
            QMessageBox.warning(self, "Sin resultados", "No hay resultados para guardar")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar resultados",
            f"busqueda_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            "Archivos JSON (*.json);;Archivos de texto (*.txt)"
        )
        
        if file_path:
            try:
                data = {
                    "query": self.search_input.text(),
                    "timestamp": datetime.now().isoformat(),
                    "engine": self.engine_selector.engine_combo.currentText(),
                    "results": self.current_results
                }
                
                if file_path.endswith('.json'):
                    with open(file_path, 'w', encoding='utf-8') as f:
                        json.dump(data, f, indent=2, ensure_ascii=False)
                else:
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(f"Búsqueda: {data['query']}\n")
                        f.write(f"Fecha: {data['timestamp']}\n")
                        f.write(f"Motor: {data['engine']}\n")
                        f.write("=" * 50 + "\n\n")
                        
                        for i, result in enumerate(data['results'], 1):
                            f.write(f"{i}. {result.get('title', 'Sin título')}\n")
                            f.write(f"   URL: {result.get('link', '')}\n")
                            if 'snippet' in result:
                                f.write(f"   {result['snippet'][:200]}...\n")
                            f.write("\n")
                
                QMessageBox.information(
                    self,
                    "Búsqueda guardada",
                    f"Resultados guardados en {file_path}"
                )
            except Exception as e:
                QMessageBox.critical(self, "Error", f"No se pudieron guardar los resultados: {e}")
    
    @Slot()
    def print_results(self):
        """Imprimir resultados"""
        # TODO: Implementar impresión
        QMessageBox.information(self, "Imprimir", "Función de impresión no implementada")
    
    # ====================
    # NAVEGADOR WEB
    # ====================
    
    def new_browser_tab(self, url: str = "about:blank"):
        """Nueva pestaña del navegador"""
        browser = QWebEngineView()
        browser.setUrl(QUrl(url))
        
        # Conectar señales
        browser.urlChanged.connect(
            lambda url, b=browser: self.on_browser_url_changed(url, b)
        )
        browser.titleChanged.connect(
            lambda title, b=browser: self.on_browser_title_changed(title, b)
        )
        
        # Añadir pestaña
        index = self.browser_tabs.addTab(browser, "Nueva pestaña")
        self.browser_tabs.setCurrentIndex(index)
        
        # Configurar URL si se proporciona
        if url != "about:blank":
            self.browser_url.setText(url)
    
    def close_browser_tab(self, index: int):
        """Cerrar pestaña del navegador"""
        if self.browser_tabs.count() > 1:
            widget = self.browser_tabs.widget(index)
            if widget:
                widget.deleteLater()
            self.browser_tabs.removeTab(index)
        else:
            # Si es la última pestaña, crear una nueva
            self.browser_tabs.widget(0).setUrl(QUrl("about:blank"))
            self.browser_tabs.setTabText(0, "Nueva pestaña")
            self.browser_url.clear()
    
    def on_browser_url_changed(self, url: QUrl, browser: QWebEngineView):
        """Manejar cambio de URL"""
        if self.browser_tabs.currentWidget() == browser:
            self.browser_url.setText(url.toString())
    
    def on_browser_title_changed(self, title: str, browser: QWebEngineView):
        """Manejar cambio de título"""
        index = self.browser_tabs.indexOf(browser)
        if index >= 0:
            # Limitar longitud del título
            if len(title) > 30:
                title = title[:27] + "..."
            self.browser_tabs.setTabText(index, title or "Nueva pestaña")
    
    @Slot()
    def browser_back(self):
        """Ir atrás en el navegador"""
        current_browser = self.browser_tabs.currentWidget()
        if isinstance(current_browser, QWebEngineView):
            current_browser.back()
    
    @Slot()
    def browser_forward(self):
        """Ir adelante en el navegador"""
        current_browser = self.browser_tabs.currentWidget()
        if isinstance(current_browser, QWebEngineView):
            current_browser.forward()
    
    @Slot()
    def browser_refresh(self):
        """Refrescar navegador"""
        current_browser = self.browser_tabs.currentWidget()
        if isinstance(current_browser, QWebEngineView):
            current_browser.reload()
    
    @Slot()
    def browser_go(self):
        """Ir a URL en navegador"""
        url = self.browser_url.text().strip()
        if url:
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
            
            current_browser = self.browser_tabs.currentWidget()
            if isinstance(current_browser, QWebEngineView):
                current_browser.setUrl(QUrl(url))
    
    @Slot(str)
    def change_search_engine(self, engine: str):
        """Cambiar motor de búsqueda"""
        self.config.set("search_engine", engine)