import asyncio
import re
from enum import Enum
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import markdown
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors

class DocumentFormat(Enum):
    MARKDOWN = "markdown"
    HTML = "html"
    PDF = "pdf"
    DOCX = "docx"
    PLAIN_TEXT = "text"

class DocumentType(Enum):
    REPORT = "report"
    PROPOSAL = "proposal"
    SPECIFICATION = "specification"
    MANUAL = "manual"
    ARTICLE = "article"
    EMAIL = "email"
    PRESENTATION = "presentation"

class DocumentGenerator:
    """Generador de documentos estructurados a partir de descripciones."""
    
    def __init__(self, ollama_client=None):
        self.ollama = ollama_client
        self.templates = self._load_templates()
        
    def _load_templates(self) -> Dict[str, Dict]:
        """Cargar plantillas de documentos."""
        return {
            DocumentType.REPORT.value: {
                "sections": [
                    "Portada",
                    "Resumen Ejecutivo",
                    "Introducción",
                    "Metodología",
                    "Resultados",
                    "Discusión",
                    "Conclusiones",
                    "Recomendaciones",
                    "Anexos"
                ],
                "style": "formal"
            },
            DocumentType.PROPOSAL.value: {
                "sections": [
                    "Portada",
                    "Resumen",
                    "Introducción",
                    "Antecedentes",
                    "Propuesta",
                    "Metodología",
                    "Cronograma",
                    "Presupuesto",
                    "Equipo",
                    "Anexos"
                ],
                "style": "persuasive"
            },
            DocumentType.SPECIFICATION.value: {
                "sections": [
                    "Introducción",
                    "Alcance",
                    "Requisitos Funcionales",
                    "Requisitos No Funcionales",
                    "Interfaces",
                    "Restricciones",
                    "Supuestos",
                    "Glosario"
                ],
                "style": "technical"
            },
            DocumentType.MANUAL.value: {
                "sections": [
                    "Introducción",
                    "Instalación",
                    "Configuración",
                    "Uso Básico",
                    "Características Avanzadas",
                    "Solución de Problemas",
                    "FAQ",
                    "Referencia"
                ],
                "style": "instructional"
            },
            DocumentType.ARTICLE.value: {
                "sections": [
                    "Título",
                    "Resumen",
                    "Introducción",
                    "Desarrollo",
                    "Discusión",
                    "Conclusión",
                    "Referencias"
                ],
                "style": "academic"
            }
        }
    
    def generate(self, description: str, doc_type: DocumentType = DocumentType.REPORT,
                 format: DocumentFormat = DocumentFormat.MARKDOWN,
                 title: Optional[str] = None,
                 author: Optional[str] = None,
                 context: Optional[List[str]] = None) -> str:
        """
        Generar documento a partir de descripción.
        
        Args:
            description: Descripción del contenido del documento
            doc_type: Tipo de documento
            format: Formato de salida
            title: Título del documento (opcional)
            author: Autor (opcional)
            context: Contexto adicional
            
        Returns:
            Documento generado en el formato solicitado
        """
        # Determinar título si no se proporciona
        if not title:
            title = self._generate_title(description, doc_type)
        
        # Generar estructura del documento
        structure = self._create_structure(description, doc_type, title, author, context)
        
        # Generar contenido según el formato
        if format == DocumentFormat.MARKDOWN:
            return self._generate_markdown(structure, doc_type)
        elif format == DocumentFormat.HTML:
            return self._generate_html(structure, doc_type)
        elif format == DocumentFormat.PDF:
            return self._generate_pdf(structure, doc_type, title)
        elif format == DocumentFormat.DOCX:
            return self._generate_docx(structure, doc_type, title)
        else:
            return self._generate_plain_text(structure, doc_type)
    
    def _generate_title(self, description: str, doc_type: DocumentType) -> str:
        """Generar título apropiado para el documento."""
        # Extraer palabras clave de la descripción
        words = re.findall(r'\b[A-Z][a-z]+\b', description)
        
        if words:
            # Usar las primeras 3-5 palabras significativas
            keywords = [w for w in words if len(w) > 3][:5]
            if keywords:
                base_title = ' '.join(keywords)
            else:
                base_title = "Documento Generado"
        else:
            base_title = "Documento Generado"
        
        # Añadir prefijo según tipo
        type_prefix = {
            DocumentType.REPORT: "Informe",
            DocumentType.PROPOSAL: "Propuesta",
            DocumentType.SPECIFICATION: "Especificación",
            DocumentType.MANUAL: "Manual",
            DocumentType.ARTICLE: "Artículo",
            DocumentType.EMAIL: "Correo",
            DocumentType.PRESENTATION: "Presentación"
        }
        
        prefix = type_prefix.get(doc_type, "Documento")
        return f"{prefix}: {base_title}"
    
    def _create_structure(self, description: str, doc_type: DocumentType,
                          title: str, author: Optional[str], context: Optional[List[str]]) -> Dict:
        """Crear estructura del documento."""
        structure = {
            "metadata": {
                "title": title,
                "author": author or "DragoHub AI",
                "date": datetime.now().strftime("%Y-%m-%d"),
                "type": doc_type.value,
                "version": "1.0"
            },
            "sections": {}
        }
        
        # Obtener secciones según el tipo de documento
        template = self.templates.get(doc_type.value, self.templates[DocumentType.REPORT.value])
        sections = template["sections"]
        
        # Generar contenido para cada sección
        for section in sections:
            if self.ollama:
                content = self._generate_section_content(section, description, doc_type, context)
            else:
                content = self._generate_basic_section_content(section, description, doc_type)
            
            structure["sections"][section] = content
        
        return structure
    
    def _generate_section_content(self, section: str, description: str,
                                  doc_type: DocumentType, context: Optional[List[str]]) -> str:
        """Generar contenido de sección usando IA."""
        prompt = self._build_section_prompt(section, description, doc_type, context)
        
        try:
            response = asyncio.run(self.ollama.generate(prompt, stream=False))
            return self._clean_section_content(response)
        except Exception as e:
            print(f"Error generando sección con IA: {e}")
            return self._generate_basic_section_content(section, description, doc_type)
    
    def _build_section_prompt(self, section: str, description: str,
                              doc_type: DocumentType, context: Optional[List[str]]) -> str:
        """Construir prompt para generación de sección."""
        prompt_parts = [
            f"Escribe la sección '{section}' para un documento de tipo '{doc_type.value}'.",
            f"Tema general: {description}",
            "",
            "Instrucciones:",
            "- Sé claro y conciso",
            "- Usa lenguaje apropiado para el tipo de documento",
            "- Incluye detalles relevantes",
            "- Estructura el contenido de manera lógica",
            "- Añade ejemplos si es apropiado",
            "",
            "Contenido de la sección:"
        ]
        
        if context:
            prompt_parts.append("\nContexto adicional:")
            for ctx in context:
                prompt_parts.append(f"- {ctx}")
        
        return "\n".join(prompt_parts)
    
    def _clean_section_content(self, content: str) -> str:
        """Limpiar contenido generado por IA."""
        # Remover indicaciones o metainstrucciones
        lines = content.split('\n')
        cleaned_lines = []
        
        for line in lines:
            # Saltar líneas que parezcan ser parte del prompt
            if not re.match(r'^(?:Instrucciones|Contenido|Sección|Nota):', line, re.IGNORECASE):
                cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines).strip()
    
    def _generate_basic_section_content(self, section: str, description: str,
                                        doc_type: DocumentType) -> str:
        """Generar contenido básico para sección (sin IA)."""
        section_templates = {
            "Portada": f"# {description}\n\n*Documento generado automáticamente*\n*Fecha: {datetime.now().strftime('%Y-%m-%d')}*",
            "Introducción": f"Este documento trata sobre {description.lower()}.",
            "Resumen Ejecutivo": f"Resumen de los puntos clave relacionados con {description.lower()}.",
            "Conclusión": f"En conclusión, {description.lower()} es un tema importante que requiere consideración.",
            "Recomendaciones": f"Se recomienda realizar más investigación sobre {description.lower()}."
        }
        
        if section in section_templates:
            return section_templates[section]
        else:
            return f"Contenido de la sección '{section}' relacionado con {description.lower()}."
    
    def _generate_markdown(self, structure: Dict, doc_type: DocumentType) -> str:
        """Generar documento en formato Markdown."""
        md_parts = []
        
        # Título principal
        md_parts.append(f"# {structure['metadata']['title']}\n")
        
        # Metadatos
        md_parts.append(f"**Autor**: {structure['metadata']['author']}  \n")
        md_parts.append(f"**Fecha**: {structure['metadata']['date']}  \n")
        md_parts.append(f"**Tipo**: {structure['metadata']['type']}  \n")
        md_parts.append(f"**Versión**: {structure['metadata']['version']}  \n")
        
        md_parts.append("\n---\n")
        
        # Secciones
        for section, content in structure['sections'].items():
            if section == "Portada":
                # La portada ya se incluyó en el título
                continue
            
            md_parts.append(f"\n## {section}\n")
            md_parts.append(f"{content}\n")
        
        return '\n'.join(md_parts)
    
    def _generate_html(self, structure: Dict, doc_type: DocumentType) -> str:
        """Generar documento en formato HTML."""
        html_parts = [
            '<!DOCTYPE html>',
            '<html lang="es">',
            '<head>',
            '<meta charset="UTF-8">',
            '<meta name="viewport" content="width=device-width, initial-scale=1.0">',
            f'<title>{structure["metadata"]["title"]}</title>',
            '<style>',
            'body { font-family: Arial, sans-serif; line-height: 1.6; max-width: 800px; margin: 0 auto; padding: 20px; }',
            'h1 { color: #333; border-bottom: 2px solid #3498db; }',
            'h2 { color: #2c3e50; margin-top: 30px; }',
            '.metadata { background-color: #f5f5f5; padding: 15px; border-radius: 5px; margin-bottom: 20px; }',
            '.metadata p { margin: 5px 0; }',
            '</style>',
            '</head>',
            '<body>'
        ]
        
        # Título
        html_parts.append(f'<h1>{structure["metadata"]["title"]}</h1>')
        
        # Metadatos
        html_parts.append('<div class="metadata">')
        html_parts.append(f'<p><strong>Autor:</strong> {structure["metadata"]["author"]}</p>')
        html_parts.append(f'<p><strong>Fecha:</strong> {structure["metadata"]["date"]}</p>')
        html_parts.append(f'<p><strong>Tipo:</strong> {structure["metadata"]["type"]}</p>')
        html_parts.append(f'<p><strong>Versión:</strong> {structure["metadata"]["version"]}</p>')
        html_parts.append('</div>')
        
        # Secciones
        for section, content in structure['sections'].items():
            if section == "Portada":
                continue
            
            html_parts.append(f'<h2>{section}</h2>')
            # Convertir Markdown a HTML si es necesario
            if '#' in content or '*' in content:
                html_content = markdown.markdown(content)
                html_parts.append(f'<div>{html_content}</div>')
            else:
                html_parts.append(f'<p>{content.replace(chr(10), "<br>")}</p>')
        
        html_parts.append('</body>')
        html_parts.append('</html>')
        
        return '\n'.join(html_parts)
    
    def _generate_pdf(self, structure: Dict, doc_type: DocumentType, title: str) -> str:
        """Generar documento en formato PDF."""
        import tempfile
        import os
        
        # Crear archivo temporal
        temp_file = tempfile.NamedTemporaryFile(suffix='.pdf', delete=False)
        temp_path = temp_file.name
        temp_file.close()
        
        # Crear documento PDF
        doc = SimpleDocTemplate(
            temp_path,
            pagesize=letter,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=72
        )
        
        # Estilos
        styles = getSampleStyleSheet()
        
        # Contenido
        content = []
        
        # Título
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            alignment=1  # Centrado
        )
        content.append(Paragraph(structure['metadata']['title'], title_style))
        
        # Metadatos
        meta_style = ParagraphStyle(
            'Metadata',
            parent=styles['Normal'],
            fontSize=10,
            textColor=colors.gray,
            alignment=1,
            spaceAfter=20
        )
        
        meta_text = f"Autor: {structure['metadata']['author']} | " \
                   f"Fecha: {structure['metadata']['date']} | " \
                   f"Tipo: {structure['metadata']['type']}"
        
        content.append(Paragraph(meta_text, meta_style))
        content.append(Spacer(1, 20))
        
        # Secciones
        for section, section_content in structure['sections'].items():
            if section == "Portada":
                continue
            
            # Título de sección
            content.append(Paragraph(section, styles['Heading2']))
            content.append(Spacer(1, 12))
            
            # Contenido de sección
            para_style = ParagraphStyle(
                'SectionContent',
                parent=styles['Normal'],
                fontSize=11,
                spaceAfter=6
            )
            
            # Dividir contenido en párrafos
            paragraphs = section_content.split('\n\n')
            for para in paragraphs:
                if para.strip():
                    content.append(Paragraph(para, para_style))
            
            content.append(Spacer(1, 20))
        
        # Construir PDF
        doc.build(content)
        
        # Leer contenido del archivo
        with open(temp_path, 'rb') as f:
            pdf_content = f.read()
        
        # Limpiar archivo temporal
        os.unlink(temp_path)
        
        return pdf_content
    
    def _generate_docx(self, structure: Dict, doc_type: DocumentType, title: str) -> bytes:
        """Generar documento en formato DOCX."""
        import io
        
        # Crear documento
        doc = Document()
        
        # Título
        title_para = doc.add_paragraph()
        title_run = title_para.add_run(structure['metadata']['title'])
        title_run.font.size = Pt(24)
        title_run.font.bold = True
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # Metadatos
        meta_para = doc.add_paragraph()
        meta_text = f"Autor: {structure['metadata']['author']} | " \
                   f"Fecha: {structure['metadata']['date']} | " \
                   f"Tipo: {structure['metadata']['type']} | " \
                   f"Versión: {structure['metadata']['version']}"
        meta_run = meta_para.add_run(meta_text)
        meta_run.font.size = Pt(10)
        meta_run.font.color.rgb = RGBColor(128, 128, 128)
        meta_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        doc.add_paragraph()  # Espacio
        
        # Secciones
        for section, content in structure['sections'].items():
            if section == "Portada":
                continue
            
            # Título de sección
            heading = doc.add_heading(section, level=1)
            
            # Contenido
            for para_text in content.split('\n\n'):
                if para_text.strip():
                    para = doc.add_paragraph(para_text)
                    para.style = 'Normal'
        
        # Guardar en buffer
        buffer = io.BytesIO()
        doc.save(buffer)
        buffer.seek(0)
        
        return buffer.read()
    
    def _generate_plain_text(self, structure: Dict, doc_type: DocumentType) -> str:
        """Generar documento en texto plano."""
        text_parts = []
        
        # Título
        text_parts.append(structure['metadata']['title'])
        text_parts.append('=' * len(structure['metadata']['title']))
        text_parts.append('')
        
        # Metadatos
        text_parts.append(f"Autor: {structure['metadata']['author']}")
        text_parts.append(f"Fecha: {structure['metadata']['date']}")
        text_parts.append(f"Tipo: {structure['metadata']['type']}")
        text_parts.append(f"Versión: {structure['metadata']['version']}")
        text_parts.append('')
        text_parts.append('-' * 50)
        text_parts.append('')
        
        # Secciones
        for section, content in structure['sections'].items():
            if section == "Portada":
                continue
            
            text_parts.append(section.upper())
            text_parts.append('-' * len(section))
            text_parts.append('')
            text_parts.append(content)
            text_parts.append('')
        
        return '\n'.join(text_parts)
    
    def export(self, document: str, format: DocumentFormat, filename: str) -> str:
        """
        Exportar documento a archivo.
        
        Args:
            document: Contenido del documento
            format: Formato del documento
            filename: Nombre del archivo (sin extensión)
            
        Returns:
            Ruta al archivo generado
        """
        import os
        
        output_dir = "exports/documents"
        os.makedirs(output_dir, exist_ok=True)
        
        extension = {
            DocumentFormat.MARKDOWN: "md",
            DocumentFormat.HTML: "html",
            DocumentFormat.PDF: "pdf",
            DocumentFormat.DOCX: "docx",
            DocumentFormat.PLAIN_TEXT: "txt"
        }[format]
        
        filepath = os.path.join(output_dir, f"{filename}.{extension}")
        
        try:
            if isinstance(document, bytes):
                with open(filepath, 'wb') as f:
                    f.write(document)
            else:
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(document)
            
            return filepath
        except Exception as e:
            print(f"Error exportando documento: {e}")
            return ""