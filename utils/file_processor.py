import pdfplumber
from docx import Document
import markdown
from PIL import Image
import pytesseract
import cv2
import numpy as np
from pathlib import Path
import json
import yaml
import csv
from typing import Dict, Any, List, Optional, Union
import io
import chardet
import mimetypes

class FileProcessor:
    """Procesa diferentes tipos de archivos para extraer texto"""
    
    def __init__(self):
        # Configurar Tesseract si está disponible
        try:
            pytesseract.get_tesseract_version()
        except:
            print("Advertencia: Tesseract no está instalado. El OCR no funcionará.")
    
    def process_file(self, file_path: Union[str, Path]) -> str:
        """Procesa un archivo y extrae su contenido como texto"""
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"Archivo no encontrado: {file_path}")
        
        # Determinar tipo de archivo
        mime_type, _ = mimetypes.guess_type(str(file_path))
        
        try:
            if mime_type:
                if mime_type.startswith('text/'):
                    return self._process_text_file(file_path)
                elif mime_type == 'application/pdf':
                    return self._process_pdf(file_path)
                elif mime_type in ['application/msword', 
                                  'application/vnd.openxmlformats-officedocument.wordprocessingml.document']:
                    return self._process_docx(file_path)
                elif mime_type.startswith('image/'):
                    return self._process_image(file_path)
                elif mime_type in ['application/json']:
                    return self._process_json(file_path)
                elif mime_type in ['text/csv', 'application/csv']:
                    return self._process_csv(file_path)
                elif mime_type in ['text/markdown', 'text/x-markdown']:
                    return self._process_markdown(file_path)
            
            # Por extensión de archivo como fallback
            ext = file_path.suffix.lower()
            
            if ext == '.txt':
                return self._process_text_file(file_path)
            elif ext == '.pdf':
                return self._process_pdf(file_path)
            elif ext in ['.doc', '.docx']:
                return self._process_docx(file_path)
            elif ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff']:
                return self._process_image(file_path)
            elif ext == '.json':
                return self._process_json(file_path)
            elif ext == '.csv':
                return self._process_csv(file_path)
            elif ext in ['.md', '.markdown']:
                return self._process_markdown(file_path)
            elif ext in ['.py', '.js', '.html', '.css', '.java', '.cpp', '.c']:
                return self._process_code_file(file_path)
            else:
                # Intentar como texto plano
                return self._process_text_file(file_path)
                
        except Exception as e:
            raise Exception(f"Error al procesar {file_path}: {str(e)}")
    
    def _process_text_file(self, file_path: Path) -> str:
        """Procesa archivos de texto plano"""
        # Detectar encoding
        with open(file_path, 'rb') as f:
            raw_data = f.read()
            result = chardet.detect(raw_data)
            encoding = result['encoding'] or 'utf-8'
        
        # Leer con encoding detectado
        with open(file_path, 'r', encoding=encoding, errors='replace') as f:
            return f.read()
    
    def _process_pdf(self, file_path: Path) -> str:
        """Extrae texto de archivos PDF"""
        text_parts = []
        
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
                
                # Intentar extraer tablas
                tables = page.extract_tables()
                for table in tables:
                    if table:
                        for row in table:
                            text_parts.append(' | '.join(str(cell) for cell in row if cell))
        
        return '\n\n'.join(text_parts)
    
    def _process_docx(self, file_path: Path) -> str:
        """Extrae texto de archivos DOCX"""
        doc = Document(file_path)
        text_parts = []
        
        # Texto de párrafos
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_parts.append(paragraph.text)
        
        # Texto de tablas
        for table in doc.tables:
            for row in table.rows:
                row_text = []
                for cell in row.cells:
                    if cell.text.strip():
                        row_text.append(cell.text)
                if row_text:
                    text_parts.append(' | '.join(row_text))
        
        return '\n\n'.join(text_parts)
    
    def _process_image(self, file_path: Path) -> str:
        """Extrae texto de imágenes usando OCR"""
        try:
            # Cargar imagen
            img = Image.open(file_path)
            
            # Convertir a escala de grises si es necesario
            if img.mode != 'L':
                img = img.convert('L')
            
            # Aplicar OCR
            text = pytesseract.image_to_string(img, lang='spa+eng')
            
            return text if text.strip() else "No se pudo extraer texto de la imagen"
            
        except Exception as e:
            return f"Error en OCR: {str(e)}"
    
    def _process_json(self, file_path: Path) -> str:
        """Formatea archivos JSON como texto legible"""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        return json.dumps(data, indent=2, ensure_ascii=False)
    
    def _process_csv(self, file_path: Path) -> str:
        """Formatea archivos CSV como texto legible"""
        text_parts = []
        
        with open(file_path, 'r', encoding='utf-8', newline='') as f:
            reader = csv.reader(f)
            for i, row in enumerate(reader):
                text_parts.append(' | '.join(row))
                
                # Limitar para archivos grandes
                if i > 100:  # Mostrar solo primeras 100 filas
                    text_parts.append(f"... (archivo grande, {i+1} filas en total)")
                    break
        
        return '\n'.join(text_parts)
    
    def _process_markdown(self, file_path: Path) -> str:
        """Procesa archivos Markdown"""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Convertir Markdown a texto plano (sin formato)
        # Podríamos usar markdown.markdown() para convertir a HTML,
        # pero para análisis de IA es mejor texto plano
        return content
    
    def _process_code_file(self, file_path: Path) -> str:
        """Procesa archivos de código"""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Añadir información del lenguaje
        lang = file_path.suffix[1:]  # Eliminar el punto
        return f"```{lang}\n{content}\n```"
    
    def get_file_info(self, file_path: Path) -> Dict[str, Any]:
        """Obtiene información sobre un archivo"""
        info = {
            "name": file_path.name,
            "path": str(file_path),
            "size": file_path.stat().st_size,
            "modified": file_path.stat().st_mtime,
            "type": mimetypes.guess_type(str(file_path))[0] or "unknown",
        }
        
        # Intentar determinar el tipo de contenido
        try:
            content = self.process_file(file_path)
            info["content_preview"] = content[:500]  # Primeros 500 caracteres
            info["content_length"] = len(content)
            info["estimated_tokens"] = len(content.split()) // 0.75  # Estimación aproximada
        except Exception as e:
            info["error"] = str(e)
        
        return info
    
    def batch_process(self, file_paths: List[Union[str, Path]]) -> List[Dict[str, Any]]:
        """Procesa múltiples archivos en lote"""
        results = []
        
        for file_path in file_paths:
            try:
                content = self.process_file(file_path)
                results.append({
                    "file": str(file_path),
                    "content": content,
                    "success": True
                })
            except Exception as e:
                results.append({
                    "file": str(file_path),
                    "error": str(e),
                    "success": False
                })
        
        return results