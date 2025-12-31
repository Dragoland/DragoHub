#!/usr/bin/env python3
"""
Renderizador de Markdown para Drago-Hub
"""

import re
import html
from typing import Dict, List, Optional
import markdown
from markdown.extensions.codehilite import CodeHiliteExtension
from markdown.extensions.fenced_code import FencedCodeExtension
from markdown.extensions.tables import TableExtension
from markdown.extensions.toc import TocExtension

from pygments import highlight
from pygments.lexers import get_lexer_by_name, guess_lexer, TextLexer
from pygments.formatters import HtmlFormatter

class MarkdownRenderer:
    """Renderizador de Markdown con resaltado de código"""
    
    def __init__(self):
        # Configurar extensiones de Markdown
        self.extensions = [
            'fenced_code',
            'codehilite',
            'tables',
            'nl2br',
            'sane_lists',
            'mdx_math',  # Para matemáticas
            'attr_list',  # Para atributos
            'md_in_html',  # Para HTML dentro de Markdown
            TocExtension(permalink=True)  # Tabla de contenidos
        ]
        
        # Configurar resaltador de código
        self.formatter = HtmlFormatter(
            style='monokai',
            cssclass='codehilite',
            linenos=False,
            noclasses=False
        )
        
        # Inicializar procesador Markdown
        self.md = markdown.Markdown(
            extensions=self.extensions,
            output_format='html5'
        )
    
    def render(self, text: str) -> str:
        """Renderizar texto Markdown a HTML"""
        if not text:
            return ""
        
        # Preprocesar para bloques de código personalizados
        text = self._preprocess_code_blocks(text)
        
        # Renderizar Markdown
        html_output = self.md.convert(text)
        
        # Postprocesar para mejor integración
        html_output = self._postprocess_html(html_output)
        
        return html_output
    
    def _preprocess_code_blocks(self, text: str) -> str:
        """Preprocesar bloques de código para mejor resaltado"""
        # Encontrar bloques de código con backticks
        pattern = r'```(\w+)?\n(.*?)\n```'
        
        def replace_code_block(match):
            language = match.group(1) or ''
            code = match.group(2)
            
            # Limpiar lenguaje
            language = language.strip().lower()
            
            # Resaltar código
            highlighted = self._highlight_code(code, language)
            
            return f'<div class="code-block">{highlighted}</div>'
        
        # Reemplazar bloques de código
        text = re.sub(pattern, replace_code_block, text, flags=re.DOTALL)
        
        # Procesar código inline
        text = self._process_inline_code(text)
        
        return text
    
    def _highlight_code(self, code: str, language: str) -> str:
        """Resaltar código con Pygments"""
        try:
            # Determinar lexer
            if language:
                try:
                    lexer = get_lexer_by_name(language, stripall=True)
                except:
                    lexer = TextLexer()
            else:
                try:
                    lexer = guess_lexer(code)
                except:
                    lexer = TextLexer()
            
            # Resaltar
            highlighted = highlight(code, lexer, self.formatter)
            return highlighted
            
        except Exception as e:
            # Fallback: código sin resaltar
            print(f"Error resaltando código: {e}")
            escaped_code = html.escape(code)
            return f'<pre><code>{escaped_code}</code></pre>'
    
    def _process_inline_code(self, text: str) -> str:
        """Procesar código inline"""
        # Encontrar código inline con backticks simples
        pattern = r'`([^`]+)`'
        
        def replace_inline_code(match):
            code = match.group(1)
            escaped = html.escape(code)
            return f'<code class="inline-code">{escaped}</code>'
        
        return re.sub(pattern, replace_inline_code, text)
    
    def _postprocess_html(self, html_text: str) -> str:
        """Postprocesar HTML para mejor integración"""
        # Añadir clases a tablas
        html_text = re.sub(r'<table>', '<table class="markdown-table">', html_text)
        
        # Añadir clases a bloques de citas
        html_text = re.sub(r'<blockquote>', '<blockquote class="markdown-quote">', html_text)
        
        # Añadir clases a listas
        html_text = re.sub(r'<ul>', '<ul class="markdown-list">', html_text)
        html_text = re.sub(r'<ol>', '<ol class="markdown-list">', html_text)
        
        # Añadir anchos a encabezados
        for i in range(1, 7):
            html_text = re.sub(
                f'<h{i}>', 
                f'<h{i} class="markdown-header">', 
                html_text
            )
        
        return html_text
    
    def extract_toc(self, text: str) -> List[Dict]:
        """Extraer tabla de contenidos del texto"""
        toc = []
        
        # Buscar encabezados
        pattern = r'^(#{1,6})\s+(.+)$'
        
        for line in text.split('\n'):
            match = re.match(pattern, line)
            if match:
                level = len(match.group(1))
                title = match.group(2).strip()
                
                # Generar ID para el encabezado
                header_id = re.sub(r'[^\w\s-]', '', title.lower())
                header_id = re.sub(r'[-\s]+', '-', header_id).strip('-')
                
                toc.append({
                    'level': level,
                    'title': title,
                    'id': header_id
                })
        
        return toc