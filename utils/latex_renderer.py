#!/usr/bin/env python3
"""
LaTeXRenderer - Renderizador de ecuaciones y fórmulas LaTeX
"""

import re
import base64
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union
import asyncio
import subprocess

from PySide6.QtGui import QPixmap, QImage
from PySide6.QtCore import QBuffer, QByteArray, Qt

class LaTeXRenderer:
    """Renderizador de ecuaciones LaTeX a imágenes"""
    
    def __init__(self, config_manager=None):
        self.config = config_manager
        self.template = self._load_template()
        self.packages = self._load_packages()
        self.cache = {}  # Cache de imágenes renderizadas
        self.max_cache_size = 100
        
        # Verificar dependencias
        self.dependencies = self._check_dependencies()
        
    def _load_template(self) -> str:
        """Cargar plantilla LaTeX"""
        return r"""
\documentclass[12pt, border=2pt]{standalone}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{amsmath}
\usepackage{amssymb}
\usepackage{amsfonts}
\usepackage{bm}
\usepackage{xcolor}
\usepackage{tikz}
\usetikzlibrary{arrows.meta, positioning, calc, shapes}
\usepackage{siunitx}
\usepackage{physics}
\usepackage{cancel}

%(packages)s

\begin{document}
\thispagestyle{empty}
\setlength{\fboxsep}{0pt}
\begin{tikzpicture}[remember picture, overlay]
\node at (current page.center) {
    \fbox{$
    \displaystyle
    %(content)s
    $}
};
\end{tikzpicture}
\end{document}
"""
    
    def _load_packages(self) -> List[str]:
        """Cargar paquetes LaTeX por defecto"""
        return [
            "\\usepackage{amsmath}",
            "\\usepackage{amssymb}",
            "\\usepackage{amsfonts}",
            "\\usepackage{bm}",
            "\\usepackage{xcolor}",
            "\\usepackage{tikz}",
            "\\usetikzlibrary{arrows.meta, positioning, calc, shapes}",
            "\\usepackage{siunitx}",
            "\\usepackage{physics}",
            "\\usepackage{cancel}"
        ]
        
    def _check_dependencies(self) -> Dict[str, bool]:
        """Verificar dependencias del sistema"""
        deps = {
            "pdflatex": False,
            "pdfcrop": False,
            "convert": False  # ImageMagick
        }
        
        # Verificar pdflatex
        try:
            result = subprocess.run(
                ["pdflatex", "--version"],
                capture_output=True,
                text=True
            )
            deps["pdflatex"] = result.returncode == 0
        except:
            pass
            
        # Verificar pdfcrop
        try:
            result = subprocess.run(
                ["pdfcrop", "--version"],
                capture_output=True,
                text=True
            )
            deps["pdfcrop"] = result.returncode == 0
        except:
            pass
            
        # Verificar convert (ImageMagick)
        try:
            result = subprocess.run(
                ["convert", "--version"],
                capture_output=True,
                text=True
            )
            deps["convert"] = result.returncode == 0
        except:
            pass
            
        return deps
        
    def render(self, latex_code: str, dpi: int = 300, 
               color: str = "black", bg_color: str = "white") -> Optional[QPixmap]:
        """
        Renderizar código LaTeX a QPixmap
        
        Args:
            latex_code: Código LaTeX a renderizar
            dpi: Resolución de la imagen
            color: Color del texto
            bg_color: Color de fondo
            
        Returns:
            QPixmap con la ecuación renderizada o None si hay error
        """
        # Verificar cache
        cache_key = f"{latex_code}_{dpi}_{color}_{bg_color}"
        if cache_key in self.cache:
            return self.cache[cache_key]
            
        # Verificar dependencias
        if not all(self.dependencies.values()):
            print("Advertencia: Faltan dependencias de LaTeX")
            return self._render_fallback(latex_code)
            
        try:
            # Crear archivos temporales
            with tempfile.TemporaryDirectory() as tmpdir:
                tmpdir = Path(tmpdir)
                
                # Crear archivo LaTeX
                tex_file = tmpdir / "equation.tex"
                self._create_latex_file(tex_file, latex_code, color, bg_color)
                
                # Compilar LaTeX a PDF
                pdf_file = tmpdir / "equation.pdf"
                success = self._compile_latex(tex_file, pdf_file)
                if not success:
                    return self._render_fallback(latex_code)
                    
                # Recortar PDF
                cropped_pdf = tmpdir / "equation_cropped.pdf"
                success = self._crop_pdf(pdf_file, cropped_pdf)
                if not success:
                    cropped_pdf = pdf_file
                    
                # Convertir PDF a imagen
                image_file = tmpdir / "equation.png"
                success = self._convert_pdf_to_image(cropped_pdf, image_file, dpi)
                if not success:
                    return self._render_fallback(latex_code)
                    
                # Cargar imagen como QPixmap
                pixmap = QPixmap(str(image_file))
                if pixmap.isNull():
                    return self._render_fallback(latex_code)
                    
                # Añadir a cache
                self._add_to_cache(cache_key, pixmap)
                
                return pixmap
                
        except Exception as e:
            print(f"Error renderizando LaTeX: {e}")
            return self._render_fallback(latex_code)
            
    async def render_async(self, latex_code: str, dpi: int = 300,
                          color: str = "black", bg_color: str = "white") -> Optional[QPixmap]:
        """Renderizar LaTeX asíncronamente"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            self.render,
            latex_code,
            dpi,
            color,
            bg_color
        )
        
    def _create_latex_file(self, tex_file: Path, latex_code: str,
                          color: str, bg_color: str):
        """Crear archivo LaTeX"""
        # Escapar caracteres especiales
        escaped_code = self._escape_latex(latex_code)
        
        # Añadir paquetes personalizados
        packages_text = "\n".join(self.packages)
        
        # Añadir comandos de color
        color_setup = f"\\color{{{color}}}"
        
        # Reemplazar en plantilla
        content = self.template % {
            "packages": packages_text,
            "content": f"{color_setup}\n{escaped_code}"
        }
        
        # Escribir archivo
        with open(tex_file, 'w', encoding='utf-8') as f:
            f.write(content)
            
    def _escape_latex(self, text: str) -> str:
        """Escapar caracteres especiales de LaTeX"""
        escape_map = {
            '\\': '\\textbackslash{}',
            '{': '\\{',
            '}': '\\}',
            '#': '\\#',
            '$': '\\$',
            '%': '\\%',
            '&': '\\&',
            '_': '\\_',
            '^': '\\^{}',
            '~': '\\textasciitilde{}',
            '|': '\\textbar{}',
            '<': '\\textless{}',
            '>': '\\textgreater{}'
        }
        
        # Reemplazar caracteres especiales
        for char, replacement in escape_map.items():
            text = text.replace(char, replacement)
            
        return text
        
    def _compile_latex(self, tex_file: Path, pdf_file: Path) -> bool:
        """Compilar LaTeX a PDF"""
        try:
            # Primera compilación
            result = subprocess.run(
                [
                    "pdflatex",
                    "-interaction=nonstopmode",
                    "-halt-on-error",
                    "-output-directory", str(tex_file.parent),
                    str(tex_file)
                ],
                capture_output=True,
                text=True,
                cwd=tex_file.parent
            )
            
            if result.returncode != 0:
                print(f"Error compilando LaTeX: {result.stderr}")
                return False
                
            # Segunda compilación (para referencias cruzadas)
            subprocess.run(
                [
                    "pdflatex",
                    "-interaction=nonstopmode",
                    "-halt-on-error",
                    "-output-directory", str(tex_file.parent),
                    str(tex_file)
                ],
                capture_output=True,
                text=True,
                cwd=tex_file.parent,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            
            # Verificar que el PDF se generó
            pdf_path = tex_file.with_suffix('.pdf')
            if pdf_path.exists():
                # Renombrar si es necesario
                if pdf_file != pdf_path:
                    pdf_path.rename(pdf_file)
                return True
                
            return False
            
        except Exception as e:
            print(f"Error en compilación LaTeX: {e}")
            return False
            
    def _crop_pdf(self, pdf_file: Path, cropped_file: Path) -> bool:
        """Recortar márgenes del PDF"""
        try:
            result = subprocess.run(
                ["pdfcrop", str(pdf_file), str(cropped_file)],
                capture_output=True,
                text=True
            )
            
            return result.returncode == 0 and cropped_file.exists()
            
        except Exception as e:
            print(f"Error recortando PDF: {e}")
            return False
            
    def _convert_pdf_to_image(self, pdf_file: Path, image_file: Path, dpi: int) -> bool:
        """Convertir PDF a imagen PNG"""
        try:
            result = subprocess.run(
                [
                    "convert",
                    "-density", str(dpi),
                    "-quality", "100",
                    "-background", "white",
                    "-alpha", "remove",
                    "-alpha", "off",
                    str(pdf_file),
                    str(image_file)
                ],
                capture_output=True,
                text=True
            )
            
            return result.returncode == 0 and image_file.exists()
            
        except Exception as e:
            print(f"Error convirtiendo PDF a imagen: {e}")
            return False
            
    def _render_fallback(self, latex_code: str) -> Optional[QPixmap]:
        """Renderizado de fallback cuando no hay dependencias"""
        # Crear imagen simple con el código LaTeX
        from PySide6.QtGui import QPainter, QFont, QFontMetrics
        from PySide6.QtWidgets import QApplication
        
        # Obtener aplicación
        app = QApplication.instance()
        if not app:
            return None
            
        # Crear pixmap
        pixmap = QPixmap(400, 100)
        pixmap.fill(Qt.white)
        
        # Dibujar texto
        painter = QPainter(pixmap)
        font = QFont("Courier", 10)
        painter.setFont(font)
        painter.setPen(Qt.black)
        
        # Dibujar código LaTeX
        painter.drawText(pixmap.rect(), Qt.AlignCenter, f"${latex_code}$")
        painter.end()
        
        return pixmap
        
    def _add_to_cache(self, key: str, pixmap: QPixmap):
        """Añadir imagen a cache"""
        # Limitar tamaño del cache
        if len(self.cache) >= self.max_cache_size:
            # Remover el más antiguo (simplificado)
            oldest_key = next(iter(self.cache))
            del self.cache[oldest_key]
            
        self.cache[key] = pixmap
        
    def clear_cache(self):
        """Limpiar cache"""
        self.cache.clear()
        
    def render_to_base64(self, latex_code: str, dpi: int = 300,
                        color: str = "black", bg_color: str = "white") -> Optional[str]:
        """Renderizar LaTeX a base64"""
        pixmap = self.render(latex_code, dpi, color, bg_color)
        if not pixmap:
            return None
            
        # Convertir QPixmap a base64
        image = pixmap.toImage()
        buffer = QBuffer()
        buffer.open(QBuffer.ReadWrite)
        image.save(buffer, "PNG")
        
        base64_data = base64.b64encode(buffer.data()).decode('utf-8')
        return f"data:image/png;base64,{base64_data}"
        
    def validate_latex(self, latex_code: str) -> Tuple[bool, str]:
        """Validar código LaTeX"""
        # Verificar paréntesis balanceados
        stack = []
        pairs = {
            '(': ')',
            '[': ']',
            '{': '}',
            '\\left(': '\\right)',
            '\\left[': '\\right]',
            '\\left\\{': '\\right\\}'
        }
        
        # Verificar comandos LaTeX básicos
        valid_commands = {
            '\\frac', '\\sqrt', '\\sum', '\\int', '\\prod', '\\lim',
            '\\sin', '\\cos', '\\tan', '\\log', '\\ln', '\\exp',
            '\\alpha', '\\beta', '\\gamma', '\\delta', '\\epsilon',
            '\\infty', '\\pm', '\\mp', '\\times', '\\div', '\\cdot',
            '\\leq', '\\geq', '\\neq', '\\approx', '\\equiv', '\\propto'
        }
        
        # Verificar errores comunes
        errors = []
        
        # Verificar comandos no cerrados
        if latex_code.count('\\begin{') != latex_code.count('\\end{'):
            errors.append("Comandos \\begin y \\end no balanceados")
            
        # Verificar llaves no balanceadas
        if latex_code.count('{') != latex_code.count('}'):
            errors.append("Llaves {} no balanceadas")
            
        # Verificar paréntesis no balanceados
        if latex_code.count('(') != latex_code.count(')'):
            errors.append("Paréntesis () no balanceados")
            
        # Verificar corchetes no balanceados
        if latex_code.count('[') != latex_code.count(']'):
            errors.append("Corchetes [] no balanceados")
            
        if errors:
            return False, "; ".join(errors)
            
        return True, "Código LaTeX válido"
        
    def extract_latex_blocks(self, text: str) -> List[Dict]:
        """Extraer bloques LaTeX del texto"""
        blocks = []
        
        # Patrones para ecuaciones LaTeX
        patterns = [
            (r'\$\$(.*?)\$\$', 'display'),  # $$ ... $$
            (r'\$(.*?)\$', 'inline'),       # $ ... $
            (r'\\\[(.*?)\\\]', 'display'),  # \[ ... \]
            (r'\\\((.*?)\\\)', 'inline'),   # \( ... \)
        ]
        
        for pattern, block_type in patterns:
            matches = re.finditer(pattern, text, re.DOTALL)
            for match in matches:
                blocks.append({
                    'type': block_type,
                    'content': match.group(1),
                    'start': match.start(),
                    'end': match.end(),
                    'raw': match.group(0)
                })
                
        # Ordenar por posición
        blocks.sort(key=lambda x: x['start'])
        
        return blocks
        
    def render_text_with_latex(self, text: str, dpi: int = 150) -> str:
        """Renderizar texto con ecuaciones LaTeX incrustadas"""
        blocks = self.extract_latex_blocks(text)
        
        if not blocks:
            return text
            
        # Reemplazar bloques LaTeX con imágenes
        result_parts = []
        last_pos = 0
        
        for block in blocks:
            # Añadir texto antes del bloque
            if block['start'] > last_pos:
                result_parts.append(text[last_pos:block['start']])
                
            # Renderizar LaTeX
            base64_img = self.render_to_base64(
                block['content'],
                dpi=dpi,
                color="black",
                bg_color="transparent"
            )
            
            if base64_img:
                # Añadir imagen
                img_tag = f'<img src="{base64_img}" alt="{block["content"]}" />'
                result_parts.append(img_tag)
            else:
                # Fallback: mostrar código
                result_parts.append(f'<code>{block["raw"]}</code>')
                
            last_pos = block['end']
            
        # Añadir texto final
        if last_pos < len(text):
            result_parts.append(text[last_pos:])
            
        return ''.join(result_parts)
        
    def get_supported_symbols(self) -> Dict[str, List[str]]:
        """Obtener símbolos LaTeX soportados"""
        return {
            "Griegas": [
                "\\alpha", "\\beta", "\\gamma", "\\delta", "\\epsilon",
                "\\zeta", "\\eta", "\\theta", "\\iota", "\\kappa",
                "\\lambda", "\\mu", "\\nu", "\\xi", "\\pi",
                "\\rho", "\\sigma", "\\tau", "\\upsilon", "\\phi",
                "\\chi", "\\psi", "\\omega"
            ],
            "Operadores": [
                "\\pm", "\\mp", "\\times", "\\div", "\\cdot",
                "\\ast", "\\star", "\\circ", "\\bullet", "\\oplus",
                "\\ominus", "\\otimes", "\\oslash", "\\odot", "\\bigcirc"
            ],
            "Relacionales": [
                "=", "\\neq", "\\equiv", "\\sim", "\\approx",
                "\\propto", "<", ">", "\\leq", "\\geq",
                "\\ll", "\\gg", "\\subset", "\\supset", "\\in"
            ],
            "Conjuntos": [
                "\\mathbb{N}", "\\mathbb{Z}", "\\mathbb{Q}", "\\mathbb{R}", "\\mathbb{C}",
                "\\emptyset", "\\infty", "\\forall", "\\exists", "\\nabla"
            ],
            "Funciones": [
                "\\sin", "\\cos", "\\tan", "\\cot", "\\sec", "\\csc",
                "\\arcsin", "\\arccos", "\\arctan",
                "\\log", "\\ln", "\\exp"
            ],
            "Integrales/Sumas": [
                "\\int", "\\iint", "\\iiint", "\\oint",
                "\\sum", "\\prod", "\\coprod", "\\bigcup", "\\bigcap"
            ],
            "Flechas": [
                "\\to", "\\mapsto", "\\implies", "\\iff",
                "\\uparrow", "\\downarrow", "\\leftarrow", "\\rightarrow",
                "\\Leftarrow", "\\Rightarrow", "\\Leftrightarrow"
            ]
        }
        
    def create_equation_editor(self) -> str:
        """Crear editor de ecuaciones HTML"""
        return """
        <div id="latex-editor">
            <div class="symbols-palette">
                <!-- Aquí irían los botones de símbolos -->
            </div>
            <textarea id="latex-input" placeholder="Escribe tu ecuación LaTeX aquí..."></textarea>
            <div id="latex-preview"></div>
            <button onclick="renderLatex()">Renderizar</button>
        </div>
        <script>
        function renderLatex() {
            const input = document.getElementById('latex-input').value;
            // Llamar al backend para renderizar
            // Actualizar preview
        }
        </script>
        """