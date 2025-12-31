"""
Procesador de documentos para extraer texto de múltiples formatos.
"""

import os
import logging
from pathlib import Path
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

import PyPDF2
import pdfplumber
from docx import Document
from PIL import Image
import pytesseract
import pandas as pd
import numpy as np
import cv2

logger = logging.getLogger(__name__)

@dataclass
class DocumentInfo:
    """Información del documento procesado."""
    path: str
    name: str
    extension: str
    size: int
    text: str
    metadata: Dict[str, Any]
    pages: int = 0
    processed: bool = False
    error: Optional[str] = None

class DocumentProcessor:
    """Procesador de documentos para múltiples formatos."""
    
    SUPPORTED_EXTENSIONS = {
        '.pdf': 'PDF',
        '.docx': 'Word',
        '.doc': 'Word',
        '.txt': 'Text',
        '.md': 'Markdown',
        '.py': 'Python',
        '.json': 'JSON',
        '.csv': 'CSV',
        '.xlsx': 'Excel',
        '.xls': 'Excel',
        '.jpg': 'Image',
        '.jpeg': 'Image',
        '.png': 'Image',
        '.bmp': 'Image',
        '.tiff': 'Image',
        '.gif': 'Image',
    }
    
    def __init__(self, tesseract_path: Optional[str] = None):
        """Inicializar procesador de documentos.
        
        Args:
            tesseract_path: Ruta a tesseract para OCR (opcional)
        """
        if tesseract_path:
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
        
        self.ocr_languages = ['spa', 'eng']  # Español e inglés por defecto
    
    def process_document(self, file_path: str) -> DocumentInfo:
        """Procesar documento y extraer texto."""
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"El archivo no existe: {file_path}")
        
        # Obtener información básica
        info = DocumentInfo(
            path=str(path),
            name=path.name,
            extension=path.suffix.lower(),
            size=path.stat().st_size,
            text="",
            metadata={}
        )
        
        try:
            # Procesar según extensión
            if info.extension in ['.pdf']:
                info = self._process_pdf(path, info)
            elif info.extension in ['.docx', '.doc']:
                info = self._process_word(path, info)
            elif info.extension in ['.txt', '.md', '.py', '.json']:
                info = self._process_text(path, info)
            elif info.extension in ['.csv']:
                info = self._process_csv(path, info)
            elif info.extension in ['.xlsx', '.xls']:
                info = self._process_excel(path, info)
            elif info.extension in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.gif']:
                info = self._process_image(path, info)
            else:
                info.error = f"Formato no soportado: {info.extension}"
                logger.warning(info.error)
            
            info.processed = info.error is None
            
        except Exception as e:
            info.error = str(e)
            info.processed = False
            logger.error(f"Error procesando {file_path}: {e}")
        
        return info
    
    def _process_pdf(self, path: Path, info: DocumentInfo) -> DocumentInfo:
        """Procesar archivo PDF."""
        text_parts = []
        metadata = {}
        
        try:
            # Intentar con pdfplumber primero (mejor para extracción)
            with pdfplumber.open(path) as pdf:
                info.pages = len(pdf.pages)
                metadata.update(pdf.metadata or {})
                
                for i, page in enumerate(pdf.pages, 1):
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(f"--- Página {i} ---\n{page_text}")
                    else:
                        # Si no hay texto, intentar OCR
                        logger.debug(f"PDF página {i}: sin texto, intentando OCR")
                        img = page.to_image(resolution=150)
                        ocr_text = pytesseract.image_to_string(
                            img.original,
                            lang='+'.join(self.ocr_languages)
                        )
                        if ocr_text:
                            text_parts.append(f"--- Página {i} (OCR) ---\n{ocr_text}")
            
            info.text = "\n\n".join(text_parts)
            
        except Exception as e:
            logger.warning(f"pdfplumber falló para {path}: {e}")
            # Fallback a PyPDF2
            with open(path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                info.pages = len(pdf_reader.pages)
                metadata.update(pdf_reader.metadata or {})
                
                for i, page in enumerate(pdf_reader.pages, 1):
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(f"--- Página {i} ---\n{page_text}")
                
                info.text = "\n\n".join(text_parts)
        
        info.metadata = metadata
        return info
    
    def _process_word(self, path: Path, info: DocumentInfo) -> DocumentInfo:
        """Procesar archivo Word."""
        try:
            doc = Document(path)
            info.metadata = {
                'core_properties': {
                    'title': doc.core_properties.title,
                    'author': doc.core_properties.author,
                    'created': str(doc.core_properties.created),
                }
            }
            
            text_parts = []
            
            # Extraer texto de párrafos
            for para in doc.paragraphs:
                if para.text.strip():
                    text_parts.append(para.text)
            
            # Extraer texto de tablas
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text)
                    if row_text:
                        text_parts.append(" | ".join(row_text))
            
            info.text = "\n".join(text_parts)
            
        except Exception as e:
            raise Exception(f"Error procesando Word: {e}")
        
        return info
    
    def _process_text(self, path: Path, info: DocumentInfo) -> DocumentInfo:
        """Procesar archivo de texto."""
        try:
            # Detectar codificación
            import chardet
            
            with open(path, 'rb') as file:
                raw_data = file.read()
                result = chardet.detect(raw_data)
                encoding = result['encoding'] or 'utf-8'
            
            # Leer con la codificación detectada
            with open(path, 'r', encoding=encoding, errors='ignore') as file:
                info.text = file.read()
                
        except UnicodeDecodeError:
            # Intentar con diferentes codificaciones
            encodings = ['utf-8', 'latin-1', 'cp1252']
            for encoding in encodings:
                try:
                    with open(path, 'r', encoding=encoding) as file:
                        info.text = file.read()
                        break
                except UnicodeDecodeError:
                    continue
        
        return info
    
    def _process_csv(self, path: Path, info: DocumentInfo) -> DocumentInfo:
        """Procesar archivo CSV."""
        try:
            # Leer CSV con pandas
            df = pd.read_csv(path)
            
            # Convertir a texto legible
            text_parts = []
            
            # Encabezados
            text_parts.append(" | ".join(df.columns.tolist()))
            text_parts.append("-" * 50)
            
            # Filas (limitado para no hacerlo muy largo)
            for i, row in df.head(100).iterrows():  # Primeras 100 filas
                row_text = " | ".join([str(val) for val in row.tolist()])
                text_parts.append(row_text)
            
            if len(df) > 100:
                text_parts.append(f"... y {len(df) - 100} filas más")
            
            info.text = "\n".join(text_parts)
            info.metadata = {
                'rows': len(df),
                'columns': len(df.columns),
                'columns_list': df.columns.tolist()
            }
            
        except Exception as e:
            raise Exception(f"Error procesando CSV: {e}")
        
        return info
    
    def _process_excel(self, path: Path, info: DocumentInfo) -> DocumentInfo:
        """Procesar archivo Excel."""
        try:
            # Leer Excel con pandas
            excel_file = pd.ExcelFile(path)
            
            text_parts = []
            metadata = {
                'sheets': excel_file.sheet_names
            }
            
            # Procesar cada hoja
            for sheet_name in excel_file.sheet_names:
                df = pd.read_excel(path, sheet_name=sheet_name)
                
                text_parts.append(f"=== Hoja: {sheet_name} ===")
                text_parts.append(" | ".join(df.columns.tolist()))
                text_parts.append("-" * 50)
                
                # Filas (limitado)
                for i, row in df.head(50).iterrows():  # Primeras 50 filas por hoja
                    row_text = " | ".join([str(val) for val in row.tolist()])
                    text_parts.append(row_text)
                
                if len(df) > 50:
                    text_parts.append(f"... y {len(df) - 50} filas más")
                
                text_parts.append("")  # Línea en blanco entre hojas
            
            info.text = "\n".join(text_parts)
            info.metadata = metadata
            
        except Exception as e:
            raise Exception(f"Error procesando Excel: {e}")
        
        return info
    
    def _process_image(self, path: Path, info: DocumentInfo) -> DocumentInfo:
        """Procesar imagen con OCR."""
        try:
            # Abrir imagen
            image = Image.open(path)
            
            # Preprocesar imagen para mejorar OCR
            processed_image = self._preprocess_image(image)
            
            # Aplicar OCR
            ocr_text = pytesseract.image_to_string(
                processed_image,
                lang='+'.join(self.ocr_languages)
            )
            
            info.text = ocr_text
            info.metadata = {
                'dimensions': image.size,
                'mode': image.mode,
                'format': image.format
            }
            
        except Exception as e:
            raise Exception(f"Error procesando imagen: {e}")
        
        return info
    
    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """Preprocesar imagen para mejorar OCR."""
        try:
            # Convertir a escala de grises
            if image.mode != 'L':
                image = image.convert('L')
            
            # Convertir a numpy array para OpenCV
            img_array = np.array(image)
            
            # Aplicar threshold (binarización)
            _, img_array = cv2.threshold(
                img_array, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
            )
            
            # Reducir ruido
            img_array = cv2.medianBlur(img_array, 3)
            
            # Volver a PIL Image
            processed_image = Image.fromarray(img_array)
            
            return processed_image
            
        except Exception as e:
            logger.warning(f"Error en preprocesamiento de imagen: {e}")
            return image  # Devolver imagen original si falla
    
    def batch_process(self, directory: str, extensions: List[str] = None) -> List[DocumentInfo]:
        """Procesar múltiples documentos en un directorio."""
        if extensions is None:
            extensions = list(self.SUPPORTED_EXTENSIONS.keys())
        
        directory_path = Path(directory)
        if not directory_path.exists() or not directory_path.is_dir():
            raise ValueError(f"Directorio no válido: {directory}")
        
        results = []
        for file_path in directory_path.rglob("*"):
            if file_path.suffix.lower() in extensions and file_path.is_file():
                try:
                    result = self.process_document(str(file_path))
                    results.append(result)
                except Exception as e:
                    logger.error(f"Error procesando {file_path}: {e}")
        
        return results
    
    def extract_chunks(self, text: str, chunk_size: int = 1000, overlap: int = 100) -> List[str]:
        """Dividir texto en chunks superpuestos."""
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            
            # Asegurar que no cortemos en medio de una palabra
            if end < len(text):
                # Buscar último espacio dentro del rango
                last_space = text.rfind(' ', start, end)
                if last_space != -1 and last_space > start:
                    end = last_space
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - overlap
        
        return chunks
    
    def create_embeddings(self, text: str) -> Optional[np.ndarray]:
        """Crear embeddings del texto."""
        try:
            from sentence_transformers import SentenceTransformer
            
            # Cargar modelo (se descarga la primera vez)
            model = SentenceTransformer('all-MiniLM-L6-v2')
            
            # Crear embedding
            embedding = model.encode(text)
            
            return embedding
            
        except ImportError:
            logger.warning("Sentence Transformers no está instalado")
            return None
        except Exception as e:
            logger.error(f"Error creando embeddings: {e}")
            return None