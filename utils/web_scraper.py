#!/usr/bin/env python3
"""
WebScraper - Extracción y limpieza de contenido web
"""

import asyncio
import logging
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from urllib.parse import urlparse, urljoin
import re
import time

# Para parseo de HTML
from bs4 import BeautifulSoup

# Para requests async
import aiohttp
from aiohttp import ClientSession, ClientTimeout

# Para manejo de contenido dinámico (opcional)
try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    HAS_SELENIUM = True
except ImportError:
    HAS_SELENIUM = False

logger = logging.getLogger(__name__)

@dataclass
class ScrapedContent:
    """Contenido web extraído"""
    url: str
    title: str
    content: str
    clean_content: str
    metadata: Dict[str, Any]
    links: List[str]
    images: List[str]
    error: Optional[str] = None
    status_code: int = 200

class WebScraper:
    """Extractor y limpiador de contenido web"""
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        
        # Configuración por defecto
        self.user_agent = self.config.get(
            'user_agent',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        )
        
        self.timeout = self.config.get('timeout', 30)
        self.max_content_length = self.config.get('max_content_length', 10_000_000)  # 10MB
        self.rate_limit = self.config.get('rate_limit', 1.0)  # segundos entre requests
        
        # Cache simple
        self.cache: Dict[str, ScrapedContent] = {}
        self.cache_max_size = self.config.get('cache_size', 100)
        
        # Estadísticas
        self.stats = {
            'requests': 0,
            'successful': 0,
            'failed': 0,
            'cached': 0
        }
        
    async def fetch_url(self, url: str, use_cache: bool = True, 
                       dynamic: bool = False) -> ScrapedContent:
        """
        Obtener y procesar contenido de URL
        
        Args:
            url: URL a obtener
            use_cache: Usar cache si está disponible
            dynamic: Usar renderizado dinámico (Selenium)
            
        Returns:
            ScrapedContent con el contenido procesado
        """
        # Verificar cache
        if use_cache and url in self.cache:
            self.stats['cached'] += 1
            logger.debug(f"Contenido obtenido de cache: {url}")
            return self.cache[url]
            
        self.stats['requests'] += 1
        
        try:
            # Aplicar rate limiting
            await asyncio.sleep(self.rate_limit)
            
            if dynamic and HAS_SELENIUM:
                content = await self._fetch_dynamic(url)
            else:
                content = await self._fetch_static(url)
                
            self.stats['successful'] += 1
            
            # Guardar en cache
            self._add_to_cache(url, content)
            
            return content
            
        except Exception as e:
            self.stats['failed'] += 1
            logger.error(f"Error obteniendo {url}: {e}")
            
            return ScrapedContent(
                url=url,
                title="Error",
                content="",
                clean_content="",
                metadata={},
                links=[],
                images=[],
                error=str(e),
                status_code=0
            )
            
    async def _fetch_static(self, url: str) -> ScrapedContent:
        """Obtener contenido estático con aiohttp"""
        timeout = ClientTimeout(total=self.timeout)
        headers = {
            'User-Agent': self.user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
        }
        
        async with ClientSession(timeout=timeout) as session:
            async with session.get(url, headers=headers) as response:
                status_code = response.status
                
                if status_code != 200:
                    return ScrapedContent(
                        url=url,
                        title=f"Error {status_code}",
                        content="",
                        clean_content="",
                        metadata={'status_code': status_code},
                        links=[],
                        images=[],
                        status_code=status_code
                    )
                    
                # Verificar tamaño de contenido
                content_length = response.headers.get('Content-Length')
                if content_length and int(content_length) > self.max_content_length:
                    return ScrapedContent(
                        url=url,
                        title="Contenido demasiado grande",
                        content="",
                        clean_content="",
                        metadata={'content_length': content_length},
                        links=[],
                        images=[],
                        error=f"Contenido excede tamaño máximo: {content_length}",
                        status_code=status_code
                    )
                    
                # Leer contenido
                html = await response.text()
                
                # Parsear y limpiar
                return self._parse_html(url, html, status_code)
                
    async def _fetch_dynamic(self, url: str) -> ScrapedContent:
        """Obtener contenido dinámico con Selenium"""
        if not HAS_SELENIUM:
            logger.warning("Selenium no disponible, usando método estático")
            return await self._fetch_static(url)
            
        # Configurar opciones de Chrome
        options = Options()
        options.add_argument('--headless')  # Ejecutar sin ventana
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument(f'user-agent={self.user_agent}')
        
        # Ejecutar en thread separado para no bloquear
        loop = asyncio.get_event_loop()
        
        try:
            # Crear driver
            driver = webdriver.Chrome(options=options)
            
            # Navegar a URL
            await loop.run_in_executor(None, driver.get, url)
            
            # Esperar a que cargue
            await asyncio.sleep(2)  # Espera básica
            
            # Obtener HTML
            html = await loop.run_in_executor(None, driver.page_source)
            
            # Cerrar driver
            await loop.run_in_executor(None, driver.quit)
            
            return self._parse_html(url, html, 200)
            
        except Exception as e:
            logger.error(f"Error con Selenium: {e}")
            raise
            
    def _parse_html(self, url: str, html: str, status_code: int) -> ScrapedContent:
        """Parsear y limpiar HTML"""
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            # Extraer título
            title = self._extract_title(soup)
            
            # Extraer contenido principal
            content = self._extract_content(soup)
            
            # Limpiar contenido
            clean_content = self._clean_content(content)
            
            # Extraer metadata
            metadata = self._extract_metadata(soup, url)
            
            # Extraer enlaces
            links = self._extract_links(soup, url)
            
            # Extraer imágenes
            images = self._extract_images(soup, url)
            
            return ScrapedContent(
                url=url,
                title=title,
                content=content,
                clean_content=clean_content,
                metadata=metadata,
                links=links,
                images=images,
                status_code=status_code
            )
            
        except Exception as e:
            logger.error(f"Error parseando HTML de {url}: {e}")
            raise
            
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extraer título de la página"""
        # Intentar varios selectores de título
        title_selectors = [
            'title',
            'h1',
            'meta[property="og:title"]',
            'meta[name="twitter:title"]'
        ]
        
        for selector in title_selectors:
            element = soup.select_one(selector)
            if element:
                if selector == 'title':
                    return element.get_text(strip=True)
                else:
                    content = element.get('content') or element.get_text(strip=True)
                    if content:
                        return content
                        
        return "Sin título"
        
    def _extract_content(self, soup: BeautifulSoup) -> str:
        """Extraer contenido principal"""
        # Algoritmo simple para encontrar contenido principal
        # Se puede mejorar con readability-lxml o similar
        
        # Remover elementos no deseados
        for element in soup(['script', 'style', 'nav', 'footer', 'header', 'aside']):
            element.decompose()
            
        # Intentar encontrar artículo o contenido principal
        content_selectors = [
            'article',
            'main',
            '.content',
            '.post-content',
            '.entry-content',
            '#content',
            '.article-body'
        ]
        
        content_element = None
        for selector in content_selectors:
            element = soup.select_one(selector)
            if element:
                content_element = element
                break
                
        # Si no se encuentra elemento específico, usar body
        if not content_element:
            content_element = soup.find('body') or soup
            
        # Extraer texto
        text = content_element.get_text(separator='\n', strip=True)
        
        return text
        
    def _clean_content(self, content: str) -> str:
        """Limpiar y normalizar contenido"""
        if not content:
            return ""
            
        # Remover espacios múltiples
        content = re.sub(r'\s+', ' ', content)
        
        # Remover líneas vacías múltiples
        content = re.sub(r'\n\s*\n', '\n\n', content)
        
        # Separar párrafos
        lines = content.split('\n')
        cleaned_lines = []
        
        for line in lines:
            line = line.strip()
            if line:
                # Verificar si parece ser un párrafo
                if len(line) > 50 or line.endswith(('.', '!', '?', ':', ';')):
                    cleaned_lines.append(line)
                    
        return '\n\n'.join(cleaned_lines)
        
    def _extract_metadata(self, soup: BeautifulSoup, url: str) -> Dict[str, Any]:
        """Extraer metadatos de la página"""
        metadata = {
            'url': url,
            'domain': urlparse(url).netloc,
            'timestamp': time.time()
        }
        
        # Meta tags comunes
        meta_tags = soup.find_all('meta')
        for tag in meta_tags:
            name = tag.get('name') or tag.get('property')
            content = tag.get('content')
            
            if name and content:
                # Normalizar nombres
                if name.startswith('og:'):
                    name = name[3:]  # Remover 'og:'
                elif name.startswith('twitter:'):
                    name = 'twitter_' + name[8:]  # Convertir a twitter_title
                    
                metadata[name] = content
                
        # Descripción
        if 'description' not in metadata:
            desc_tag = soup.find('meta', attrs={'name': 'description'})
            if desc_tag and desc_tag.get('content'):
                metadata['description'] = desc_tag['content']
                
        # Keywords
        keywords_tag = soup.find('meta', attrs={'name': 'keywords'})
        if keywords_tag and keywords_tag.get('content'):
            metadata['keywords'] = [k.strip() for k in keywords_tag['content'].split(',')]
            
        # Autor
        author_selectors = [
            'meta[name="author"]',
            '.author',
            '[rel="author"]',
            'meta[property="article:author"]'
        ]
        
        for selector in author_selectors:
            element = soup.select_one(selector)
            if element:
                author = element.get('content') or element.get_text(strip=True)
                if author:
                    metadata['author'] = author
                    break
                    
        # Fecha
        date_selectors = [
            'meta[property="article:published_time"]',
            'meta[name="date"]',
            'time',
            '.date',
            '.published'
        ]
        
        for selector in date_selectors:
            element = soup.select_one(selector)
            if element:
                date = element.get('datetime') or element.get('content') or element.get_text(strip=True)
                if date:
                    metadata['date'] = date
                    break
                    
        return metadata
        
    def _extract_links(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """Extraer enlaces de la página"""
        links = []
        base_domain = urlparse(base_url).netloc
        
        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']
            
            # Ignorar enlaces vacíos o javascript
            if not href or href.startswith(('javascript:', 'mailto:', 'tel:', '#')):
                continue
                
            # Convertir a URL absoluta
            absolute_url = urljoin(base_url, href)
            
            # Filtrar por dominio si se desea
            # if urlparse(absolute_url).netloc == base_domain:
            links.append(absolute_url)
            
        # Remover duplicados y limitar
        unique_links = list(set(links))
        return unique_links[:50]  # Limitar a 50 enlaces
        
    def _extract_images(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """Extraer imágenes de la página"""
        images = []
        
        for img_tag in soup.find_all('img', src=True):
            src = img_tag['src']
            
            if not src or src.startswith('data:'):  # Ignorar data URIs
                continue
                
            # Convertir a URL absoluta
            absolute_url = urljoin(base_url, src)
            images.append(absolute_url)
            
        # También considerar meta tags para imágenes sociales
        for meta_tag in soup.find_all('meta', attrs={'property': ['og:image', 'twitter:image']}):
            content = meta_tag.get('content')
            if content:
                absolute_url = urljoin(base_url, content)
                if absolute_url not in images:
                    images.append(absolute_url)
                    
        # Remover duplicados y limitar
        unique_images = list(set(images))
        return unique_images[:20]  # Limitar a 20 imágenes
        
    def _add_to_cache(self, url: str, content: ScrapedContent):
        """Añadir contenido a cache"""
        # Limitar tamaño de cache
        if len(self.cache) >= self.cache_max_size:
            # Remover el más antiguo (simplificado: remover primero)
            oldest_key = next(iter(self.cache))
            del self.cache[oldest_key]
            
        self.cache[url] = content
        
    async def fetch_multiple(self, urls: List[str], max_concurrent: int = 5) -> List[ScrapedContent]:
        """
        Obtener múltiples URLs concurrentemente
        
        Args:
            urls: Lista de URLs
            max_concurrent: Número máximo de requests concurrentes
            
        Returns:
            Lista de contenidos obtenidos
        """
        # Crear semáforo para limitar concurrencia
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def fetch_with_semaphore(url: str) -> ScrapedContent:
            async with semaphore:
                return await self.fetch_url(url)
                
        # Crear tareas
        tasks = [fetch_with_semaphore(url) for url in urls]
        
        # Ejecutar concurrentemente
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Procesar resultados
        processed_results = []
        for url, result in zip(urls, results):
            if isinstance(result, Exception):
                logger.error(f"Error obteniendo {url}: {result}")
                processed_results.append(ScrapedContent(
                    url=url,
                    title="Error",
                    content="",
                    clean_content="",
                    metadata={},
                    links=[],
                    images=[],
                    error=str(result)
                ))
            else:
                processed_results.append(result)
                
        return processed_results
        
    def clear_cache(self):
        """Limpiar cache"""
        self.cache.clear()
        
    def get_stats(self) -> Dict[str, int]:
        """Obtener estadísticas"""
        return self.stats.copy()
        
    def reset_stats(self):
        """Reiniciar estadísticas"""
        self.stats = {
            'requests': 0,
            'successful': 0,
            'failed': 0,
            'cached': 0
        }
        
    def summarize_content(self, content: ScrapedContent, max_length: int = 500) -> str:
        """Resumir contenido"""
        if not content.clean_content:
            return content.metadata.get('description', 'Sin contenido disponible')
            
        # Tomar primeras líneas
        lines = content.clean_content.split('\n\n')
        summary_parts = []
        total_length = 0
        
        for line in lines:
            if total_length + len(line) <= max_length:
                summary_parts.append(line)
                total_length += len(line)
            else:
                # Añadir parte de la línea si hay espacio
                remaining = max_length - total_length
                if remaining > 50:  # Solo si hay suficiente espacio
                    summary_parts.append(line[:remaining] + '...')
                break
                
        summary = '\n\n'.join(summary_parts)
        
        # Añadir puntos suspensivos si se cortó
        if total_length >= max_length:
            summary = summary.rstrip('.') + '...'
            
        return summary
        
    def extract_structured_data(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extraer datos estructurados (JSON-LD, Microdata)"""
        structured_data = {}
        
        # JSON-LD
        json_ld_scripts = soup.find_all('script', type='application/ld+json')
        for script in json_ld_scripts:
            try:
                import json
                data = json.loads(script.string)
                if isinstance(data, dict):
                    structured_data.setdefault('json-ld', []).append(data)
                elif isinstance(data, list):
                    structured_data.setdefault('json-ld', []).extend(data)
            except:
                pass
                
        # Microdata (simplificado)
        # Se puede implementar con extruct o similar
        
        return structured_data
        
    def is_valid_url(self, url: str) -> bool:
        """Verificar si URL es válida"""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except:
            return False
            
    def normalize_url(self, url: str) -> str:
        """Normalizar URL"""
        # Remover fragmentos, parámetros de seguimiento, etc.
        parsed = urlparse(url)
        
        # Remover fragmento
        parsed = parsed._replace(fragment='')
        
        # Remover parámetros de seguimiento comunes
        query_params = []
        if parsed.query:
            for param in parsed.query.split('&'):
                key = param.split('=')[0] if '=' in param else param
                # Mantener parámetros importantes, remover de seguimiento
                if key not in ['utm_source', 'utm_medium', 'utm_campaign', 
                              'utm_term', 'utm_content', 'fbclid', 'gclid']:
                    query_params.append(param)
                    
        parsed = parsed._replace(query='&'.join(query_params) if query_params else '')
        
        return parsed.geturl()