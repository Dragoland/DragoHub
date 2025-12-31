"""
Búsqueda web inteligente con caché y extracción de contenido.
"""

import asyncio
import hashlib
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from urllib.parse import urlparse, quote_plus

import aiohttp
from duckduckgo_search import DDGS
from bs4 import BeautifulSoup
import requests
from readability import Document
import feedparser

logger = logging.getLogger(__name__)

@dataclass
class SearchResult:
    """Resultado de búsqueda."""
    title: str
    url: str
    snippet: str
    source: str = "web"
    relevance: float = 1.0
    timestamp: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()

@dataclass
class WebPage:
    """Página web extraída."""
    url: str
    title: str
    content: str
    text: str
    summary: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    extracted_at: str = ""
    
    def __post_init__(self):
        if not self.extracted_at:
            self.extracted_at = datetime.now().isoformat()

class SearchCache:
    """Caché de búsquedas."""
    
    def __init__(self, cache_dir: str = "data/cache/search"):
        import os
        os.makedirs(cache_dir, exist_ok=True)
        self.cache_dir = cache_dir
        self.cache = {}
        self.load_cache()
    
    def get_key(self, query: str, engine: str = "ddg") -> str:
        """Generar clave de caché."""
        key_str = f"{engine}:{query.lower().strip()}"
        return hashlib.md5(key_str.encode()).hexdigest()
    
    def get(self, query: str, engine: str = "ddg", max_age_hours: int = 24) -> Optional[List[Dict]]:
        """Obtener resultados de caché."""
        key = self.get_key(query, engine)
        
        if key in self.cache:
            cached = self.cache[key]
            cached_time = datetime.fromisoformat(cached["timestamp"])
            
            if datetime.now() - cached_time < timedelta(hours=max_age_hours):
                return cached["results"]
        
        return None
    
    def set(self, query: str, results: List[Dict], engine: str = "ddg"):
        """Guardar resultados en caché."""
        key = self.get_key(query, engine)
        
        self.cache[key] = {
            "query": query,
            "engine": engine,
            "results": results,
            "timestamp": datetime.now().isoformat()
        }
        
        # Guardar en disco
        cache_file = f"{self.cache_dir}/{key}.json"
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump(self.cache[key], f, ensure_ascii=False, indent=2)
    
    def load_cache(self):
        """Cargar caché desde disco."""
        import glob
        import json
        
        cache_files = glob.glob(f"{self.cache_dir}/*.json")
        
        for cache_file in cache_files:
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    key = self.get_key(data["query"], data["engine"])
                    self.cache[key] = data
            except Exception as e:
                logger.warning(f"Error cargando caché {cache_file}: {e}")
        
        logger.info(f"Caché cargada: {len(self.cache)} entradas")

class WebSearch:
    """Motor de búsqueda web inteligente."""
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.cache = SearchCache()
        self.session = None
        self.user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        
        # Configuración por defecto
        self.default_engine = self.config.get("search_engine", "ddg")
        self.max_results = self.config.get("max_results", 5)
        self.timeout = self.config.get("timeout", 10)
        self.safe_search = self.config.get("safe_search", True)
        
    async def search(
        self,
        query: str,
        engine: Optional[str] = None,
        max_results: Optional[int] = None,
        safe_search: Optional[bool] = None
    ) -> List[SearchResult]:
        """Buscar en la web."""
        engine = engine or self.default_engine
        max_results = max_results or self.max_results
        safe_search = safe_search or self.safe_search
        
        # Verificar caché primero
        cached = self.cache.get(query, engine)
        if cached:
            logger.info(f"Resultados de caché para: {query}")
            return [SearchResult(**r) for r in cached]
        
        try:
            if engine == "ddg":
                results = await self._search_duckduckgo(query, max_results, safe_search)
            elif engine == "google":
                results = await self._search_google(query, max_results, safe_search)
            elif engine == "bing":
                results = await self._search_bing(query, max_results, safe_search)
            elif engine == "news":
                results = await self._search_news(query, max_results)
            elif engine == "academic":
                results = await self._search_academic(query, max_results)
            else:
                raise ValueError(f"Motor no soportado: {engine}")
            
            # Guardar en caché
            self.cache.set(query, [r.__dict__ for r in results], engine)
            
            return results
            
        except Exception as e:
            logger.error(f"Error en búsqueda: {e}")
            return []
    
    async def _search_duckduckgo(
        self,
        query: str,
        max_results: int,
        safe_search: bool
    ) -> List[SearchResult]:
        """Buscar usando DuckDuckGo."""
        try:
            results = []
            
            with DDGS() as ddgs:
                for r in ddgs.text(
                    query,
                    max_results=max_results,
                    safesearch='On' if safe_search else 'Off'
                ):
                    result = SearchResult(
                        title=r.get('title', 'Sin título'),
                        url=r.get('href', ''),
                        snippet=r.get('body', ''),
                        source='duckduckgo',
                        relevance=1.0
                    )
                    results.append(result)
            
            return results
            
        except Exception as e:
            logger.error(f"Error en DuckDuckGo: {e}")
            return []
    
    async def _search_google(
        self,
        query: str,
        max_results: int,
        safe_search: bool
    ) -> List[SearchResult]:
        """Buscar usando Google (requiere API key o scraping)."""
        try:
            # Esta es una implementación básica
            # En producción, usaría la API oficial de Google Search
            results = []
            
            # Usar DuckDuckGo como fallback si no hay API key
            return await self._search_duckduckgo(query, max_results, safe_search)
            
        except Exception as e:
            logger.error(f"Error en Google: {e}")
            return []
    
    async def _search_bing(
        self,
        query: str,
        max_results: int,
        safe_search: bool
    ) -> List[SearchResult]:
        """Buscar usando Bing."""
        try:
            # Similar a Google, requiere API key
            results = []
            
            # Usar DuckDuckGo como fallback
            return await self._search_duckduckgo(query, max_results, safe_search)
            
        except Exception as e:
            logger.error(f"Error en Bing: {e}")
            return []
    
    async def _search_news(
        self,
        query: str,
        max_results: int
    ) -> List[SearchResult]:
        """Buscar noticias."""
        try:
            results = []
            
            # Buscar en feeds RSS de noticias
            news_sources = [
                "https://news.google.com/rss",
                "https://feeds.bbci.co.uk/news/rss.xml",
                "https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml"
            ]
            
            for source in news_sources[:2]:  # Limitar a 2 fuentes
                try:
                    feed = feedparser.parse(source)
                    
                    for entry in feed.entries[:max_results//2]:
                        if query.lower() in (entry.title + entry.summary).lower():
                            result = SearchResult(
                                title=entry.title,
                                url=entry.link,
                                snippet=entry.summary[:200] if hasattr(entry, 'summary') else '',
                                source='news',
                                relevance=0.9
                            )
                            results.append(result)
                            
                            if len(results) >= max_results:
                                break
                                
                except Exception as e:
                    logger.warning(f"Error en fuente de noticias {source}: {e}")
            
            return results
            
        except Exception as e:
            logger.error(f"Error en búsqueda de noticias: {e}")
            return []
    
    async def _search_academic(
        self,
        query: str,
        max_results: int
    ) -> List[SearchResult]:
        """Buscar contenido académico."""
        try:
            # Búsqueda en Google Scholar (básica)
            results = []
            
            # Usar DuckDuckGo con filtros académicos
            academic_query = f"site:arxiv.org OR site:researchgate.net OR site:scholar.google.com {query}"
            
            return await self._search_duckduckgo(academic_query, max_results, False)
            
        except Exception as e:
            logger.error(f"Error en búsqueda académica: {e}")
            return []
    
    async def extract_content(self, url: str) -> Optional[WebPage]:
        """Extraer contenido de una página web."""
        try:
            if self.session is None:
                self.session = aiohttp.ClientSession(
                    headers={"User-Agent": self.user_agent}
                )
            
            async with self.session.get(url, timeout=self.timeout) as response:
                if response.status != 200:
                    return None
                
                html = await response.text()
                
                # Usar readability para extraer contenido principal
                doc = Document(html)
                title = doc.title()
                content_html = doc.summary()
                
                # Convertir HTML a texto
                soup = BeautifulSoup(content_html, 'html.parser')
                text = soup.get_text(separator='\n', strip=True)
                
                # Generar resumen
                summary = text[:500] + ("..." if len(text) > 500 else "")
                
                # Extraer metadatos
                metadata = {
                    'content_type': response.headers.get('Content-Type', ''),
                    'content_length': len(html),
                    'encoding': response.get_encoding(),
                    'last_modified': response.headers.get('Last-Modified', ''),
                }
                
                page = WebPage(
                    url=url,
                    title=title,
                    content=content_html,
                    text=text,
                    summary=summary,
                    metadata=metadata
                )
                
                return page
                
        except Exception as e:
            logger.error(f"Error extrayendo contenido de {url}: {e}")
            return None
    
    async def search_and_extract(
        self,
        query: str,
        extract_content: bool = True,
        max_pages: int = 3
    ) -> Dict[str, Any]:
        """Buscar y extraer contenido de resultados."""
        try:
            # Buscar
            search_results = await self.search(query, max_results=max_pages*2)
            
            if not search_results:
                return {"success": False, "error": "No se encontraron resultados"}
            
            # Filtrar y extraer contenido
            extracted_pages = []
            for result in search_results[:max_pages]:
                try:
                    page = await self.extract_content(result.url)
                    if page:
                        extracted_pages.append({
                            "search_result": result.__dict__,
                            "page": page.__dict__
                        })
                except Exception as e:
                    logger.warning(f"Error extrayendo {result.url}: {e}")
            
            # Sintetizar información
            summary = self._synthesize_information(extracted_pages, query)
            
            return {
                "success": True,
                "query": query,
                "search_results": [r.__dict__ for r in search_results],
                "extracted_pages": extracted_pages,
                "summary": summary,
                "total_results": len(search_results),
                "extracted_count": len(extracted_pages)
            }
            
        except Exception as e:
            logger.error(f"Error en búsqueda y extracción: {e}")
            return {"success": False, "error": str(e)}
    
    def _synthesize_information(
        self,
        extracted_pages: List[Dict],
        query: str
    ) -> str:
        """Sintetizar información de múltiples fuentes."""
        if not extracted_pages:
            return "No se pudo extraer información relevante."
        
        # Combinar contenido relevante
        combined_text = ""
        for item in extracted_pages:
            page = item["page"]
            combined_text += f"\n\nFuente: {page['title']}\n"
            combined_text += f"URL: {page['url']}\n"
            combined_text += f"Contenido: {page['summary']}\n"
        
        # Resumir (en producción usaría un modelo de resumen)
        lines = combined_text.split('\n')
        unique_lines = []
        seen = set()
        
        for line in lines:
            line_stripped = line.strip()
            if line_stripped and line_stripped not in seen:
                seen.add(line_stripped)
                unique_lines.append(line)
        
        summary = '\n'.join(unique_lines[:20])  # Limitar a 20 líneas
        
        if len(summary) > 2000:
            summary = summary[:2000] + "..."
        
        return summary
    
    async def check_facts(
        self,
        statement: str,
        sources: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Verificar hechos en línea."""
        try:
            # Buscar información relacionada
            search_results = await self.search(statement, max_results=5)
            
            if not search_results:
                return {
                    "success": False,
                    "statement": statement,
                    "verdict": "No se encontró información suficiente",
                    "confidence": 0.0
                }
            
            # Analizar resultados (simplificado)
            supporting = 0
            contradicting = 0
            neutral = 0
            
            statement_lower = statement.lower()
            
            for result in search_results:
                content = (result.title + " " + result.snippet).lower()
                
                # Análisis básico de sentimiento
                positive_words = ["confirm", "true", "correct", "accurate", "yes", "support"]
                negative_words = ["false", "incorrect", "wrong", "debunk", "no", "deny", "misinformation"]
                
                positive_count = sum(1 for word in positive_words if word in content)
                negative_count = sum(1 for word in negative_words if word in content)
                
                if positive_count > negative_count:
                    supporting += 1
                elif negative_count > positive_count:
                    contradicting += 1
                else:
                    neutral += 1
            
            # Determinar veredicto
            total = supporting + contradicting + neutral
            
            if total == 0:
                confidence = 0.0
                verdict = "Indeterminado"
            elif supporting > contradicting:
                confidence = supporting / total
                verdict = "Probablemente verdadero"
            elif contradicting > supporting:
                confidence = contradicting / total
                verdict = "Probablemente falso"
            else:
                confidence = 0.5
                verdict = "Contradictorio"
            
            return {
                "success": True,
                "statement": statement,
                "verdict": verdict,
                "confidence": confidence,
                "supporting_sources": supporting,
                "contradicting_sources": contradicting,
                "neutral_sources": neutral,
                "total_sources": total,
                "sources": [r.url for r in search_results]
            }
            
        except Exception as e:
            logger.error(f"Error verificando hechos: {e}")
            return {
                "success": False,
                "statement": statement,
                "error": str(e)
            }
    
    async def get_current_weather(
        self,
        location: str,
        units: str = "metric"
    ) -> Dict[str, Any]:
        """Obtener clima actual."""
        try:
            # Usar API de OpenWeatherMap o similar
            # Esta es una implementación simplificada
            import requests
            
            # En producción, usaría una API real
            api_key = self.config.get("weather_api_key", "")
            
            if api_key:
                url = f"http://api.openweathermap.org/data/2.5/weather?q={location}&units={units}&appid={api_key}"
                response = requests.get(url)
                data = response.json()
                
                return {
                    "success": True,
                    "location": location,
                    "temperature": data["main"]["temp"],
                    "conditions": data["weather"][0]["description"],
                    "humidity": data["main"]["humidity"],
                    "wind_speed": data["wind"]["speed"]
                }
            else:
                # Fallback a búsqueda web
                query = f"clima actual en {location}"
                results = await self.search(query, max_results=3)
                
                if results:
                    return {
                        "success": True,
                        "location": location,
                        "source": "web_search",
                        "info": results[0].snippet
                    }
                else:
                    return {
                        "success": False,
                        "error": "No se pudo obtener información del clima"
                    }
                    
        except Exception as e:
            logger.error(f"Error obteniendo clima: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def close(self):
        """Cerrar sesión."""
        if self.session:
            asyncio.run(self.session.close())