import asyncio
import base64
import io
import json
import tempfile
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any, BinaryIO
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import cv2

try:
    import pytesseract
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False

try:
    import easyocr
    EASYOCR_AVAILABLE = True
except ImportError:
    EASYOCR_AVAILABLE = False

class VisionMode(Enum):
    """Modos de procesamiento de visión."""
    TEXT_RECOGNITION = "text"
    OBJECT_DETECTION = "objects"
    FACE_DETECTION = "faces"
    SCENE_ANALYSIS = "scene"
    OCR = "ocr"
    IMAGE_CAPTION = "caption"
    COLOR_ANALYSIS = "color"

@dataclass
class DetectionResult:
    """Resultado de detección de objetos."""
    label: str
    confidence: float
    bbox: Tuple[int, int, int, int]  # x, y, width, height
    class_id: int
    color: Optional[Tuple[int, int, int]] = None

@dataclass
class TextRegion:
    """Región de texto reconocido."""
    text: str
    confidence: float
    bbox: Tuple[int, int, int, int]
    language: str

@dataclass
class FaceDetection:
    """Detección de rostro."""
    bbox: Tuple[int, int, int, int]
    confidence: float
    landmarks: Optional[List[Tuple[int, int]]] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    emotion: Optional[str] = None

@dataclass
class ImageAnalysis:
    """Análisis completo de imagen."""
    width: int
    height: int
    format: str
    mode: str
    size_bytes: int
    dominant_colors: List[Tuple[int, int, int]]
    objects: List[DetectionResult]
    text_regions: List[TextRegion]
    faces: List[FaceDetection]
    caption: Optional[str] = None
    tags: List[str] = None
    metadata: Dict[str, Any] = None

class VisionProcessor:
    """Procesador de visión para análisis de imágenes."""
    
    def __init__(self, config_manager, ollama_client=None):
        self.config = config_manager
        self.ollama = ollama_client
        
        # Cargar modelos
        self.models = {}
        self._load_models()
        
        # Configuración
        self.min_confidence = 0.5
        self.max_detections = 20
        
        # Inicializar OCR
        self.reader = None
        if EASYOCR_AVAILABLE:
            self.reader = easyocr.Reader(['en', 'es'])
        
        # Cargar clasificadores Haar para detección de rostros
        self.face_cascade = None
        try:
            self.face_cascade = cv2.CascadeClassifier(
                cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            )
        except:
            print("Advertencia: No se pudo cargar el clasificador de rostros")
        
        # Estadísticas
        self.stats = {
            "images_processed": 0,
            "total_processing_time": 0,
            "objects_detected": 0,
            "text_regions_found": 0,
            "faces_detected": 0
        }
    
    def _load_models(self):
        """Cargar modelos de visión."""
        try:
            # Intentar cargar modelos de detección de objetos
            import torch
            from transformers import pipeline
            
            # Modelo para descripción de imágenes
            self.models["caption"] = pipeline(
                "image-to-text",
                model="nlpconnect/vit-gpt2-image-captioning"
            )
            
            # Modelo para detección de objetos
            self.models["detection"] = pipeline(
                "object-detection",
                model="facebook/detr-resnet-50"
            )
            
            # Modelo para clasificación de imágenes
            self.models["classification"] = pipeline(
                "image-classification",
                model="google/vit-base-patch16-224"
            )
            
        except ImportError:
            print("Advertencia: Transformers no está disponible")
            self.models = {}
        except Exception as e:
            print(f"Error cargando modelos: {e}")
            self.models = {}
    
    async def process_image(self, image_path: str, 
                           modes: List[VisionMode] = None) -> ImageAnalysis:
        """
        Procesar imagen con múltiples modos.
        
        Args:
            image_path: Ruta a la imagen
            modes: Lista de modos de procesamiento
            
        Returns:
            Análisis completo de la imagen
        """
        if modes is None:
            modes = [VisionMode.OBJECT_DETECTION, VisionMode.TEXT_RECOGNITION]
        
        start_time = asyncio.get_event_loop().time()
        
        try:
            # Cargar imagen
            image = Image.open(image_path)
            width, height = image.size
            
            # Información básica
            analysis = ImageAnalysis(
                width=width,
                height=height,
                format=image.format,
                mode=image.mode,
                size_bytes=Path(image_path).stat().st_size,
                dominant_colors=[],
                objects=[],
                text_regions=[],
                faces=[],
                tags=[],
                metadata={}
            )
            
            # Procesar según modos
            for mode in modes:
                if mode == VisionMode.OBJECT_DETECTION:
                    analysis.objects = await self.detect_objects(image)
                elif mode == VisionMode.TEXT_RECOGNITION:
                    analysis.text_regions = await self.extract_text(image)
                elif mode == VisionMode.FACE_DETECTION:
                    analysis.faces = await self.detect_faces(image)
                elif mode == VisionMode.IMAGE_CAPTION:
                    analysis.caption = await self.generate_caption(image)
                elif mode == VisionMode.COLOR_ANALYSIS:
                    analysis.dominant_colors = await self.analyze_colors(image)
                elif mode == VisionMode.SCENE_ANALYSIS:
                    analysis.tags = await self.analyze_scene(image)
            
            # Actualizar estadísticas
            duration = asyncio.get_event_loop().time() - start_time
            self.stats["images_processed"] += 1
            self.stats["total_processing_time"] += duration
            self.stats["objects_detected"] += len(analysis.objects)
            self.stats["text_regions_found"] += len(analysis.text_regions)
            self.stats["faces_detected"] += len(analysis.faces)
            
            return analysis
            
        except Exception as e:
            print(f"Error procesando imagen: {e}")
            raise
    
    async def detect_objects(self, image: Image.Image) -> List[DetectionResult]:
        """
        Detectar objetos en una imagen.
        
        Args:
            image: Imagen PIL
            
        Returns:
            Lista de objetos detectados
        """
        objects = []
        
        if "detection" in self.models:
            try:
                # Usar modelo de transformers
                detections = self.models["detection"](image)
                
                for det in detections:
                    if det['score'] >= self.min_confidence:
                        bbox = det['box']
                        objects.append(DetectionResult(
                            label=det['label'],
                            confidence=float(det['score']),
                            bbox=(int(bbox['xmin']), int(bbox['ymin']), 
                                  int(bbox['xmax'] - bbox['xmin']), 
                                  int(bbox['ymax'] - bbox['ymin'])),
                            class_id=hash(det['label']) % 1000,
                            color=self._get_color_for_label(det['label'])
                        ))
                
                # Limitar número de detecciones
                objects.sort(key=lambda x: x.confidence, reverse=True)
                objects = objects[:self.max_detections]
                
            except Exception as e:
                print(f"Error en detección de objetos con transformers: {e}")
                # Fallback a detección simple basada en colores
                objects = await self._simple_object_detection(image)
        else:
            # Usar detección simple
            objects = await self._simple_object_detection(image)
        
        return objects
    
    async def _simple_object_detection(self, image: Image.Image) -> List[DetectionResult]:
        """Detección simple de objetos basada en colores y bordes."""
        objects = []
        
        try:
            # Convertir a OpenCV
            cv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
            
            # Detectar bordes
            gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 50, 150)
            
            # Encontrar contornos
            contours, _ = cv2.findContours(
                edges, 
                cv2.RETR_EXTERNAL, 
                cv2.CHAIN_APPROX_SIMPLE
            )
            
            for contour in contours[:10]:  # Máximo 10 objetos
                area = cv2.contourArea(contour)
                if area < 100:  # Filtrar objetos muy pequeños
                    continue
                
                x, y, w, h = cv2.boundingRect(contour)
                
                # Determinar color predominante en el contorno
                mask = np.zeros(gray.shape, np.uint8)
                cv2.drawContours(mask, [contour], 0, 255, -1)
                mean_color = cv2.mean(cv_image, mask=mask)[:3]
                
                # Determinar tipo de objeto basado en forma y color
                aspect_ratio = w / h if h > 0 else 1
                label = self._classify_by_shape(aspect_ratio, area)
                
                objects.append(DetectionResult(
                    label=label,
                    confidence=0.5,  # Confianza baja para detección simple
                    bbox=(x, y, w, h),
                    class_id=hash(label) % 1000,
                    color=tuple(map(int, mean_color))
                ))
            
        except Exception as e:
            print(f"Error en detección simple: {e}")
        
        return objects
    
    def _classify_by_shape(self, aspect_ratio: float, area: float) -> str:
        """Clasificar objeto por su forma."""
        if aspect_ratio > 1.5:
            return "rectángulo horizontal"
        elif aspect_ratio < 0.67:
            return "rectángulo vertical"
        elif 0.8 < aspect_ratio < 1.2:
            if area > 10000:
                return "objeto grande"
            else:
                return "objeto pequeño"
        else:
            return "objeto"
    
    def _get_color_for_label(self, label: str) -> Tuple[int, int, int]:
        """Obtener color para etiqueta de objeto."""
        color_map = {
            "person": (255, 0, 0),      # Rojo
            "car": (0, 255, 0),         # Verde
            "dog": (0, 0, 255),         # Azul
            "cat": (255, 255, 0),       # Amarillo
            "chair": (255, 0, 255),     # Magenta
            "table": (0, 255, 255),     # Cian
            "book": (128, 0, 0),        # Marrón
            "phone": (0, 128, 0),       # Verde oscuro
            "computer": (0, 0, 128),    # Azul oscuro
            "bottle": (128, 128, 0)     # Oliva
        }
        
        # Buscar coincidencias parciales
        for key, color in color_map.items():
            if key in label.lower():
                return color
        
        # Color por defecto (gris)
        return (128, 128, 128)
    
    async def extract_text(self, image: Image.Image, 
                          languages: List[str] = None) -> List[TextRegion]:
        """
        Extraer texto de una imagen (OCR).
        
        Args:
            image: Imagen PIL
            languages: Idiomas para OCR
            
        Returns:
            Lista de regiones de texto
        """
        text_regions = []
        
        if languages is None:
            languages = ['es', 'en']
        
        try:
            # Intentar con EasyOCR primero
            if self.reader:
                # Convertir a OpenCV
                cv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
                
                # Realizar OCR
                results = self.reader.readtext(cv_image)
                
                for bbox, text, confidence in results:
                    # Convertir bbox a formato (x, y, width, height)
                    points = np.array(bbox).astype(int)
                    x = points[:, 0].min()
                    y = points[:, 1].min()
                    w = points[:, 0].max() - x
                    h = points[:, 1].max() - y
                    
                    # Detectar idioma (simple)
                    language = self._detect_language(text)
                    
                    text_regions.append(TextRegion(
                        text=text,
                        confidence=confidence,
                        bbox=(x, y, w, h),
                        language=language
                    ))
            
            # Si no hay EasyOCR, intentar con Tesseract
            elif TESSERACT_AVAILABLE:
                # Configurar idiomas
                lang = '+'.join(languages)
                
                # Realizar OCR
                text = pytesseract.image_to_string(image, lang=lang)
                
                if text.strip():
                    # Obtener datos detallados
                    data = pytesseract.image_to_data(
                        image, 
                        lang=lang, 
                        output_type=pytesseract.Output.DICT
                    )
                    
                    for i in range(len(data['text'])):
                        if data['text'][i].strip():
                            text_regions.append(TextRegion(
                                text=data['text'][i],
                                confidence=float(data['conf'][i]) / 100.0,
                                bbox=(data['left'][i], data['top'][i],
                                      data['width'][i], data['height'][i]),
                                language=languages[0]
                            ))
            
            # Si no hay OCR disponible, usar IA
            elif self.ollama:
                # Convertir imagen a base64
                buffered = io.BytesIO()
                image.save(buffered, format="PNG")
                img_str = base64.b64encode(buffered.getvalue()).decode()
                
                # Prompt para extracción de texto
                prompt = f"""Extrae todo el texto visible en esta imagen. 
                Devuelve solo el texto encontrado, sin explicaciones adicionales.
                Si no hay texto, devuelve "No se encontró texto"."""
                
                response = await self.ollama.generate_with_image(
                    prompt=prompt,
                    image_data=img_str,
                    image_format="png"
                )
                
                if response and response.strip() != "No se encontró texto":
                    text_regions.append(TextRegion(
                        text=response.strip(),
                        confidence=0.7,
                        bbox=(0, 0, image.width, image.height),
                        language="unknown"
                    ))
        
        except Exception as e:
            print(f"Error extrayendo texto: {e}")
        
        return text_regions
    
    def _detect_language(self, text: str) -> str:
        """Detectar idioma del texto (simple)."""
        # Contar caracteres típicos de cada idioma
        spanish_chars = set('áéíóúñÁÉÍÓÚÑ')
        english_chars = set('thshch')  # No es perfecto, pero ayuda
        
        text_lower = text.lower()
        
        spanish_count = sum(1 for char in text_lower if char in spanish_chars)
        
        if spanish_count > 0:
            return "es"
        elif any(word in text_lower for word in ['the', 'and', 'for', 'with']):
            return "en"
        else:
            return "unknown"
    
    async def detect_faces(self, image: Image.Image) -> List[FaceDetection]:
        """
        Detectar rostros en una imagen.
        
        Args:
            image: Imagen PIL
            
        Returns:
            Lista de rostros detectados
        """
        faces = []
        
        try:
            # Convertir a OpenCV
            cv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
            gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
            
            if self.face_cascade:
                # Detectar rostros
                detected_faces = self.face_cascade.detectMultiScale(
                    gray,
                    scaleFactor=1.1,
                    minNeighbors=5,
                    minSize=(30, 30)
                )
                
                for (x, y, w, h) in detected_faces:
                    # Calcular confianza simple basada en tamaño
                    confidence = min(w * h / 10000, 1.0)
                    
                    faces.append(FaceDetection(
                        bbox=(x, y, w, h),
                        confidence=float(confidence)
                    ))
            
            # Si no hay clasificador Haar, intentar con IA
            elif self.ollama and len(faces) == 0:
                # Convertir imagen a base64
                buffered = io.BytesIO()
                image.save(buffered, format="PNG")
                img_str = base64.b64encode(buffered.getvalue()).decode()
                
                prompt = """¿Hay rostros humanos en esta imagen? 
                Si hay rostros, describe cuántos y su posición aproximada.
                Responde en formato JSON con la estructura:
                {"faces": [{"x": 100, "y": 100, "width": 50, "height": 50}]}"""
                
                response = await self.ollama.generate_with_image(
                    prompt=prompt,
                    image_data=img_str,
                    image_format="png"
                )
                
                try:
                    data = json.loads(response)
                    if "faces" in data:
                        for face in data["faces"]:
                            faces.append(FaceDetection(
                                bbox=(face.get("x", 0), face.get("y", 0),
                                      face.get("width", 0), face.get("height", 0)),
                                confidence=0.6
                            ))
                except:
                    pass
        
        except Exception as e:
            print(f"Error detectando rostros: {e}")
        
        return faces
    
    async def generate_caption(self, image: Image.Image) -> Optional[str]:
        """
        Generar descripción (caption) para una imagen.
        
        Args:
            image: Imagen PIL
            
        Returns:
            Descripción de la imagen
        """
        caption = None
        
        try:
            # Usar modelo de transformers si está disponible
            if "caption" in self.models:
                result = self.models["caption"](image)
                if result:
                    caption = result[0]['generated_text']
            
            # Si no hay modelo o falla, usar IA
            elif self.ollama:
                # Convertir imagen a base64
                buffered = io.BytesIO()
                image.save(buffered, format="PNG")
                img_str = base64.b64encode(buffered.getvalue()).decode()
                
                prompt = """Describe esta imagen en detalle en español.
                Incluye objetos, personas, acciones, colores y contexto.
                Sé descriptivo pero conciso."""
                
                response = await self.ollama.generate_with_image(
                    prompt=prompt,
                    image_data=img_str,
                    image_format="png"
                )
                
                caption = response.strip()
        
        except Exception as e:
            print(f"Error generando descripción: {e}")
        
        return caption
    
    async def analyze_colors(self, image: Image.Image, 
                            n_colors: int = 5) -> List[Tuple[int, int, int]]:
        """
        Analizar colores dominantes en una imagen.
        
        Args:
            image: Imagen PIL
            n_colors: Número de colores a extraer
            
        Returns:
            Lista de colores dominantes (RGB)
        """
        try:
            # Reducir imagen para procesamiento más rápido
            small_image = image.resize((100, 100))
            
            # Convertir a array numpy
            img_array = np.array(small_image)
            
            # Aplanar a lista de píxeles
            pixels = img_array.reshape(-1, 3)
            
            # Usar k-means para encontrar colores dominantes
            from sklearn.cluster import KMeans
            
            kmeans = KMeans(n_clusters=n_colors, random_state=42, n_init=10)
            kmeans.fit(pixels)
            
            # Obtener colores de los centroides
            colors = kmeans.cluster_centers_.astype(int)
            
            # Ordenar por frecuencia
            labels = kmeans.labels_
            unique, counts = np.unique(labels, return_counts=True)
            sorted_indices = np.argsort(counts)[::-1]
            
            dominant_colors = []
            for idx in sorted_indices:
                color = tuple(colors[idx])
                dominant_colors.append(color)
            
            return dominant_colors
            
        except ImportError:
            # Fallback simple si no hay sklearn
            return await self._simple_color_analysis(image, n_colors)
        except Exception as e:
            print(f"Error analizando colores: {e}")
            return []
    
    async def _simple_color_analysis(self, image: Image.Image, 
                                    n_colors: int = 5) -> List[Tuple[int, int, int]]:
        """Análisis simple de colores sin sklearn."""
        # Reducir paleta de colores
        quantized = image.convert('P', palette=Image.ADAPTIVE, colors=n_colors)
        
        # Obtener colores de la paleta
        palette = quantized.getpalette()
        if palette:
            colors = []
            for i in range(n_colors):
                idx = i * 3
                color = (palette[idx], palette[idx + 1], palette[idx + 2])
                colors.append(color)
            return colors
        
        return []
    
    async def analyze_scene(self, image: Image.Image) -> List[str]:
        """
        Analizar escena y generar etiquetas.
        
        Args:
            image: Imagen PIL
            
        Returns:
            Lista de etiquetas descriptivas
        """
        tags = []
        
        try:
            # Usar modelo de clasificación si está disponible
            if "classification" in self.models:
                results = self.models["classification"](image)
                for result in results[:5]:  # Top 5 etiquetas
                    if result['score'] >= 0.1:  # Umbral bajo
                        tags.append(result['label'])
            
            # Si no hay modelo, usar IA
            elif self.ollama:
                # Convertir imagen a base64
                buffered = io.BytesIO()
                image.save(buffered, format="PNG")
                img_str = base64.b64encode(buffered.getvalue()).decode()
                
                prompt = """Genera etiquetas descriptivas para esta imagen.
                Las etiquetas deben ser palabras clave en español separadas por comas.
                Incluye objetos, escenas, colores, emociones y acciones.
                Ejemplo: persona, playa, sol, feliz, caminando"""
                
                response = await self.ollama.generate_with_image(
                    prompt=prompt,
                    image_data=img_str,
                    image_format="png"
                )
                
                # Parsear etiquetas
                tag_text = response.strip()
                tags = [tag.strip() for tag in tag_text.split(',') if tag.strip()]
        
        except Exception as e:
            print(f"Error analizando escena: {e}")
        
        return tags[:10]  # Limitar a 10 etiquetas
    
    async def draw_detections(self, image: Image.Image, 
                             analysis: ImageAnalysis) -> Image.Image:
        """
        Dibujar detecciones sobre la imagen original.
        
        Args:
            image: Imagen original
            analysis: Análisis de la imagen
            
        Returns:
            Imagen con detecciones dibujadas
        """
        # Crear una copia para dibujar
        draw_image = image.copy()
        draw = ImageDraw.Draw(draw_image)
        
        try:
            # Cargar fuente para texto
            try:
                font = ImageFont.truetype("arial.ttf", 14)
            except:
                font = ImageFont.load_default()
            
            # Dibujar objetos
            for obj in analysis.objects:
                x, y, w, h = obj.bbox
                color = obj.color or (255, 0, 0)
                
                # Dibujar rectángulo
                draw.rectangle([x, y, x + w, y + h], 
                              outline=color, 
                              width=2)
                
                # Dibujar etiqueta
                label = f"{obj.label} ({obj.confidence:.0%})"
                text_bbox = draw.textbbox((x, y - 20), label, font=font)
                draw.rectangle(text_bbox, fill=color)
                draw.text((x, y - 20), label, fill=(255, 255, 255), font=font)
            
            # Dibujar texto reconocido
            for text_region in analysis.text_regions:
                x, y, w, h = text_region.bbox
                
                # Dibujar rectángulo verde para texto
                draw.rectangle([x, y, x + w, y + h], 
                              outline=(0, 255, 0), 
                              width=1)
                
                # Mostrar texto (truncado si es muy largo)
                text = text_region.text[:30] + "..." if len(text_region.text) > 30 else text_region.text
                label = f"'{text}' ({text_region.confidence:.0%})"
                text_bbox = draw.textbbox((x, y + h + 5), label, font=font)
                draw.rectangle(text_bbox, fill=(0, 255, 0, 128))
                draw.text((x, y + h + 5), label, fill=(0, 0, 0), font=font)
            
            # Dibujar rostros
            for face in analysis.faces:
                x, y, w, h = face.bbox
                
                # Dibujar rectángulo azul para rostros
                draw.rectangle([x, y, x + w, y + h], 
                              outline=(0, 0, 255), 
                              width=2)
                
                label = f"Rostro ({face.confidence:.0%})"
                text_bbox = draw.textbbox((x, y - 20), label, font=font)
                draw.rectangle(text_bbox, fill=(0, 0, 255))
                draw.text((x, y - 20), label, fill=(255, 255, 255), font=font)
        
        except Exception as e:
            print(f"Error dibujando detecciones: {e}")
        
        return draw_image
    
    async def save_analysis(self, analysis: ImageAnalysis, 
                           output_path: str) -> bool:
        """
        Guardar análisis en archivo JSON.
        
        Args:
            analysis: Análisis a guardar
            output_path: Ruta de salida
            
        Returns:
            True si se guardó correctamente
        """
        try:
            # Convertir a diccionario
            analysis_dict = {
                "width": analysis.width,
                "height": analysis.height,
                "format": analysis.format,
                "mode": analysis.mode,
                "size_bytes": analysis.size_bytes,
                "dominant_colors": analysis.dominant_colors,
                "objects": [
                    {
                        "label": obj.label,
                        "confidence": obj.confidence,
                        "bbox": obj.bbox,
                        "class_id": obj.class_id,
                        "color": obj.color
                    }
                    for obj in analysis.objects
                ],
                "text_regions": [
                    {
                        "text": region.text,
                        "confidence": region.confidence,
                        "bbox": region.bbox,
                        "language": region.language
                    }
                    for region in analysis.text_regions
                ],
                "faces": [
                    {
                        "bbox": face.bbox,
                        "confidence": face.confidence,
                        "landmarks": face.landmarks,
                        "age": face.age,
                        "gender": face.gender,
                        "emotion": face.emotion
                    }
                    for face in analysis.faces
                ],
                "caption": analysis.caption,
                "tags": analysis.tags,
                "metadata": analysis.metadata,
                "stats": self.stats.copy()
            }
            
            # Guardar como JSON
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(analysis_dict, f, indent=2, ensure_ascii=False)
            
            return True
            
        except Exception as e:
            print(f"Error guardando análisis: {e}")
            return False
    
    async def compare_images(self, image1_path: str, 
                            image2_path: str) -> Dict[str, Any]:
        """
        Comparar dos imágenes.
        
        Args:
            image1_path: Ruta a primera imagen
            image2_path: Ruta a segunda imagen
            
        Returns:
            Diccionario con resultados de comparación
        """
        try:
            # Cargar imágenes
            img1 = Image.open(image1_path)
            img2 = Image.open(image2_path)
            
            # Convertir a arrays numpy
            arr1 = np.array(img1)
            arr2 = np.array(img2)
            
            # Calcular diferencias
            if arr1.shape == arr2.shape:
                # Diferencia absoluta
                diff = np.abs(arr1.astype(float) - arr2.astype(float))
                mean_diff = np.mean(diff)
                max_diff = np.max(diff)
                
                # SSIM (Structural Similarity Index)
                from skimage.metrics import structural_similarity as ssim
                if len(arr1.shape) == 3:
                    ssim_value = ssim(arr1, arr2, channel_axis=2, data_range=255)
                else:
                    ssim_value = ssim(arr1, arr2, data_range=255)
                
                # Porcentaje de similitud
                similarity_percentage = ssim_value * 100
                
                return {
                    "similarity": similarity_percentage,
                    "mean_difference": float(mean_diff),
                    "max_difference": float(max_diff),
                    "ssim": float(ssim_value),
                    "same_dimensions": True,
                    "dimensions1": arr1.shape,
                    "dimensions2": arr2.shape
                }
            else:
                return {
                    "similarity": 0,
                    "mean_difference": None,
                    "max_difference": None,
                    "ssim": None,
                    "same_dimensions": False,
                    "dimensions1": arr1.shape,
                    "dimensions2": arr2.shape,
                    "error": "Las imágenes tienen dimensiones diferentes"
                }
                
        except ImportError:
            # Fallback sin scikit-image
            return {
                "similarity": None,
                "error": "Se requiere scikit-image para comparación de imágenes"
            }
        except Exception as e:
            return {
                "similarity": None,
                "error": str(e)
            }
    
    def get_stats(self) -> Dict[str, Any]:
        """Obtener estadísticas de procesamiento."""
        return self.stats.copy()
    
    def reset_stats(self):
        """Reiniciar estadísticas."""
        self.stats = {
            "images_processed": 0,
            "total_processing_time": 0,
            "objects_detected": 0,
            "text_regions_found": 0,
            "faces_detected": 0
        }
    
    def is_available(self) -> bool:
        """Verificar si el procesador de visión está disponible."""
        try:
            # Verificar que se pueda cargar una imagen
            test_image = Image.new('RGB', (100, 100), color='red')
            
            # Verificar OpenCV
            cv2.__version__
            
            return True
        except:
            return False