"""
Plugin de búsqueda web para Drago-Hub.
"""

from typing import Dict, Any, List
import asyncio

from .base_plugin import ToolPlugin, PluginMetadata, PluginType

__plugin_name__ = "Búsqueda Web"
__version__ = "1.0.0"
__author__ = "Dragoland"
__description__ = "Búsqueda en internet y extracción de contenido"
__plugin_type__ = PluginType.TOOL.value
__icon__ = "🌐"

class WebSearchPlugin(ToolPlugin):
    """Plugin de búsqueda web."""
    
    def __init__(self, metadata: PluginMetadata):
        super().__init__(metadata)
        from core.web_search import WebSearch
        self.web_search = WebSearch()
        
    def register_tools(self):
        """Registrar herramientas."""
        self.tools = {
            'web_search': self.search_web,
            'extract_webpage': self.extract_webpage,
            'verify_facts': self.verify_facts,
            'get_weather': self.get_weather,
            'search_news': self.search_news,
        }
    
    def search_web(
        self,
        query: str,
        engine: str = "ddg",
        max_results: int = 5,
        safe_search: bool = True
    ) -> Dict[str, Any]:
        """
        Buscar en internet.
        
        Args:
            query: Términos de búsqueda
            engine: Motor (ddg, google, bing, news, academic)
            max_results: Resultados máximos
            safe_search: Filtro de contenido
        
        Returns:
            Resultados de búsqueda
        """
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            results = loop.run_until_complete(
                self.web_search.search(query, engine, max_results, safe_search)
            )
            
            loop.close()
            
            return {
                "success": True,
                "query": query,
                "engine": engine,
                "results": [r.__dict__ for r in results],
                "count": len(results)
            }
            
        except Exception as e:
            return {
                "success": False,
                "query": query,
                "error": str(e)
            }
    
    def extract_webpage(self, url: str) -> Dict[str, Any]:
        """
        Extraer contenido de página web.
        
        Args:
            url: URL de la página
        
        Returns:
            Contenido extraído
        """
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            page = loop.run_until_complete(
                self.web_search.extract_content(url)
            )
            
            loop.close()
            
            if page:
                return {
                    "success": True,
                    "url": url,
                    "title": page.title,
                    "content": page.text[:5000],  # Limitar tamaño
                    "summary": page.summary,
                    "metadata": page.metadata
                }
            else:
                return {
                    "success": False,
                    "url": url,
                    "error": "No se pudo extraer contenido"
                }
                
        except Exception as e:
            return {
                "success": False,
                "url": url,
                "error": str(e)
            }
    
    def verify_facts(self, statement: str) -> Dict[str, Any]:
        """
        Verificar hechos en línea.
        
        Args:
            statement: Declaración a verificar
        
        Returns:
            Análisis de veracidad
        """
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            result = loop.run_until_complete(
                self.web_search.check_facts(statement)
            )
            
            loop.close()
            
            return result
            
        except Exception as e:
            return {
                "success": False,
                "statement": statement,
                "error": str(e)
            }
    
    def get_weather(self, location: str, units: str = "metric") -> Dict[str, Any]:
        """
        Obtener clima actual.
        
        Args:
            location: Ciudad/ubicación
            units: Unidades (metric/imperial)
        
        Returns:
            Información del clima
        """
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            result = loop.run_until_complete(
                self.web_search.get_current_weather(location, units)
            )
            
            loop.close()
            
            return result
            
        except Exception as e:
            return {
                "success": False,
                "location": location,
                "error": str(e)
            }
    
    def search_news(self, query: str, max_results: int = 5) -> Dict[str, Any]:
        """
        Buscar noticias.
        
        Args:
            query: Términos de búsqueda
            max_results: Resultados máximos
        
        Returns:
            Noticias relevantes
        """
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            results = loop.run_until_complete(
                self.web_search.search(query, "news", max_results, False)
            )
            
            loop.close()
            
            return {
                "success": True,
                "query": query,
                "results": [r.__dict__ for r in results],
                "count": len(results)
            }
            
        except Exception as e:
            return {
                "success": False,
                "query": query,
                "error": str(e)
            }
    
    def cleanup(self):
        """Limpiar recursos."""
        self.web_search.close()