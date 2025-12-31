"""
Sistema de artefactos para Drago-Hub.
"""

import base64
import io
import json
import logging
import shutil
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
from enum import Enum

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import svgwrite

logger = logging.getLogger(__name__)

class ArtifactType(Enum):
    """Tipos de artefactos."""
    IMAGE = "image"
    CHART = "chart"
    HTML = "html"
    SVG = "svg"
    MARKDOWN = "markdown"
    CODE = "code"
    DATA = "data"
    TEXT = "text"
    PDF = "pdf"

class ArtifactFormat(Enum):
    """Formatos de artefactos."""
    PNG = "png"
    JPEG = "jpeg"
    SVG = "svg"
    HTML = "html"
    JSON = "json"
    CSV = "csv"
    TXT = "txt"
    PDF = "pdf"
    MARKDOWN = "md"

@dataclass
class Artifact:
    """Artefacto generado por la IA."""
    id: str
    type: ArtifactType
    format: ArtifactFormat
    data: Any
    metadata: Dict[str, Any] = field(default_factory=dict)
    title: str = ""
    description: str = ""
    created_at: str = ""
    conversation_id: Optional[int] = None
    
    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
    
    def save(self, path: Path) -> bool:
        """Guardar artefacto en archivo."""
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            
            if self.type == ArtifactType.IMAGE:
                if isinstance(self.data, (Image.Image, np.ndarray)):
                    if isinstance(self.data, np.ndarray):
                        img = Image.fromarray(self.data)
                    else:
                        img = self.data
                    
                    if self.format == ArtifactFormat.PNG:
                        img.save(path, 'PNG')
                    elif self.format == ArtifactFormat.JPEG:
                        img.save(path, 'JPEG', quality=95)
                    elif self.format == ArtifactFormat.SVG:
                        # Convertir a SVG
                        self._image_to_svg(img, path)
                    else:
                        img.save(path)
                
            elif self.type == ArtifactType.HTML:
                if isinstance(self.data, str):
                    path.write_text(self.data, encoding='utf-8')
                else:
                    path.write_text(str(self.data), encoding='utf-8')
            
            elif self.type == ArtifactType.MARKDOWN:
                path.write_text(self.data, encoding='utf-8')
            
            elif self.type == ArtifactType.CODE:
                path.write_text(self.data, encoding='utf-8')
            
            elif self.type == ArtifactType.DATA:
                if self.format == ArtifactFormat.JSON:
                    path.write_text(json.dumps(self.data, indent=2), encoding='utf-8')
                elif self.format == ArtifactFormat.CSV:
                    import pandas as pd
                    pd.DataFrame(self.data).to_csv(path, index=False)
                else:
                    path.write_text(str(self.data), encoding='utf-8')
            
            elif self.type == ArtifactType.TEXT:
                path.write_text(self.data, encoding='utf-8')
            
            elif self.type == ArtifactType.CHART:
                if self.format == ArtifactFormat.PNG:
                    self.data.savefig(path, dpi=300, bbox_inches='tight')
                    plt.close(self.data)
                elif self.format == ArtifactFormat.SVG:
                    self.data.savefig(path, format='svg', bbox_inches='tight')
                    plt.close(self.data)
                elif self.format == ArtifactFormat.HTML:
                    path.write_text(self.data, encoding='utf-8')
            
            return True
            
        except Exception as e:
            logger.error(f"Error guardando artefacto: {e}")
            return False
    
    def to_base64(self) -> Optional[str]:
        """Convertir artefacto a base64."""
        try:
            import io
            
            if self.type == ArtifactType.IMAGE:
                if isinstance(self.data, (Image.Image, np.ndarray)):
                    if isinstance(self.data, np.ndarray):
                        img = Image.fromarray(self.data)
                    else:
                        img = self.data
                    
                    buffer = io.BytesIO()
                    
                    if self.format == ArtifactFormat.PNG:
                        img.save(buffer, 'PNG')
                        mime_type = 'image/png'
                    elif self.format == ArtifactFormat.JPEG:
                        img.save(buffer, 'JPEG', quality=95)
                        mime_type = 'image/jpeg'
                    else:
                        img.save(buffer, 'PNG')
                        mime_type = 'image/png'
                    
                    buffer.seek(0)
                    encoded = base64.b64encode(buffer.read()).decode('utf-8')
                    return f"data:{mime_type};base64,{encoded}"
            
            elif self.type == ArtifactType.HTML:
                encoded = base64.b64encode(self.data.encode('utf-8')).decode('utf-8')
                return f"data:text/html;base64,{encoded}"
            
            elif self.type in [ArtifactType.MARKDOWN, ArtifactType.CODE, ArtifactType.TEXT]:
                encoded = base64.b64encode(self.data.encode('utf-8')).decode('utf-8')
                return f"data:text/plain;base64,{encoded}"
            
            return None
            
        except Exception as e:
            logger.error(f"Error convirtiendo a base64: {e}")
            return None
    
    def to_html_embed(self) -> str:
        """Convertir artefacto a HTML para incrustar."""
        if self.type == ArtifactType.IMAGE:
            b64 = self.to_base64()
            if b64:
                return f'<img src="{b64}" alt="{self.title}" style="max-width: 100%;">'
        
        elif self.type == ArtifactType.HTML:
            return self.data
        
        elif self.type == ArtifactType.MARKDOWN:
            import markdown
            html = markdown.markdown(self.data)
            return f'<div class="markdown-content">{html}</div>'
        
        elif self.type == ArtifactType.CODE:
            from pygments import highlight
            from pygments.lexers import get_lexer_by_name
            from pygments.formatters import HtmlFormatter
            
            try:
                lexer = get_lexer_by_name(self.metadata.get('language', 'python'))
                formatter = HtmlFormatter(style='monokai', cssclass='codehilite')
                highlighted = highlight(self.data, lexer, formatter)
                
                # Extraer CSS
                css = formatter.get_style_defs('.codehilite')
                
                return f'''
                <style>{css}</style>
                <div class="code-container">
                    {highlighted}
                </div>
                '''
            except:
                return f'<pre><code>{self.data}</code></pre>'
        
        elif self.type == ArtifactType.CHART:
            if self.format == ArtifactFormat.HTML:
                return self.data
            else:
                b64 = self.to_base64()
                if b64:
                    return f'<img src="{b64}" alt="{self.title}">'
        
        elif self.type == ArtifactType.SVG:
            return self.data
        
        return f'<div class="artifact">{self.title}: {self.type.value}</div>'
    
    def _image_to_svg(self, image: Image.Image, path: Path):
        """Convertir imagen a SVG."""
        try:
            width, height = image.size
            
            dwg = svgwrite.Drawing(str(path), size=(width, height))
            
            # Convertir a PNG temporalmente
            import tempfile
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                image.save(tmp.name, 'PNG')
                tmp_path = tmp.name
            
            # Añadir imagen como base64
            with open(tmp_path, 'rb') as f:
                img_data = base64.b64encode(f.read()).decode('utf-8')
            
            dwg.add(dwg.image(
                href=f'data:image/png;base64,{img_data}',
                size=(width, height)
            ))
            
            dwg.save()
            
            # Limpiar
            import os
            os.unlink(tmp_path)
            
        except Exception as e:
            logger.error(f"Error convirtiendo a SVG: {e}")
            # Fallback a PNG
            image.save(path, 'PNG')

class ArtifactGenerator:
    """Generador de artefactos."""
    
    def __init__(self):
        self.artifacts_dir = Path("data/artifacts")
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)
    
    def create_chart(
        self,
        data: Dict[str, Any],
        chart_type: str = "line",
        title: str = "",
        width: int = 800,
        height: int = 600,
        format: ArtifactFormat = ArtifactFormat.PNG
    ) -> Optional[Artifact]:
        """Crear gráfico."""
        try:
            if chart_type == "line":
                fig = self._create_line_chart(data, title, width, height)
            elif chart_type == "bar":
                fig = self._create_bar_chart(data, title, width, height)
            elif chart_type == "pie":
                fig = self._create_pie_chart(data, title, width, height)
            elif chart_type == "scatter":
                fig = self._create_scatter_chart(data, title, width, height)
            elif chart_type == "histogram":
                fig = self._create_histogram(data, title, width, height)
            else:
                raise ValueError(f"Tipo de gráfico no soportado: {chart_type}")
            
            if format == ArtifactFormat.HTML:
                html = fig.to_html(include_plotlyjs='cdn')
                return Artifact(
                    type=ArtifactType.CHART,
                    format=format,
                    data=html,
                    title=title,
                    metadata={
                        "chart_type": chart_type,
                        "width": width,
                        "height": height
                    }
                )
            else:
                # Convertir a imagen
                if format == ArtifactFormat.PNG:
                    img_bytes = fig.to_image(format="png", width=width, height=height)
                    img = Image.open(io.BytesIO(img_bytes))
                    return Artifact(
                        type=ArtifactType.IMAGE,
                        format=format,
                        data=img,
                        title=title,
                        metadata={
                            "chart_type": chart_type,
                            "width": width,
                            "height": height
                        }
                    )
                elif format == ArtifactFormat.SVG:
                    svg = fig.to_image(format="svg")
                    return Artifact(
                        type=ArtifactType.SVG,
                        format=format,
                        data=svg,
                        title=title,
                        metadata={
                            "chart_type": chart_type,
                            "width": width,
                            "height": height
                        }
                    )
            
        except Exception as e:
            logger.error(f"Error creando gráfico: {e}")
            return None
    
    def _create_line_chart(self, data, title, width, height):
        """Crear gráfico de líneas."""
        fig = go.Figure()
        
        if isinstance(data, dict):
            for label, values in data.items():
                if isinstance(values, (list, tuple)):
                    fig.add_trace(go.Scatter(
                        y=values,
                        mode='lines',
                        name=label
                    ))
        elif isinstance(data, (list, tuple)):
            fig.add_trace(go.Scatter(
                y=data,
                mode='lines',
                name='Data'
            ))
        
        fig.update_layout(
            title=title,
            width=width,
            height=height,
            template="plotly_dark"
        )
        
        return fig
    
    def _create_bar_chart(self, data, title, width, height):
        """Crear gráfico de barras."""
        fig = go.Figure()
        
        if isinstance(data, dict):
            labels = list(data.keys())
            values = list(data.values())
            fig.add_trace(go.Bar(
                x=labels,
                y=values,
                name='Data'
            ))
        
        fig.update_layout(
            title=title,
            width=width,
            height=height,
            template="plotly_dark"
        )
        
        return fig
    
    def _create_pie_chart(self, data, title, width, height):
        """Crear gráfico circular."""
        fig = go.Figure()
        
        if isinstance(data, dict):
            labels = list(data.keys())
            values = list(data.values())
            fig.add_trace(go.Pie(
                labels=labels,
                values=values
            ))
        
        fig.update_layout(
            title=title,
            width=width,
            height=height,
            template="plotly_dark"
        )
        
        return fig
    
    def _create_scatter_chart(self, data, title, width, height):
        """Crear gráfico de dispersión."""
        fig = go.Figure()
        
        if isinstance(data, dict) and 'x' in data and 'y' in data:
            fig.add_trace(go.Scatter(
                x=data['x'],
                y=data['y'],
                mode='markers',
                name='Data'
            ))
        
        fig.update_layout(
            title=title,
            width=width,
            height=height,
            template="plotly_dark"
        )
        
        return fig
    
    def _create_histogram(self, data, title, width, height):
        """Crear histograma."""
        fig = go.Figure()
        
        if isinstance(data, (list, tuple)):
            fig.add_trace(go.Histogram(
                x=data,
                name='Data'
            ))
        
        fig.update_layout(
            title=title,
            width=width,
            height=height,
            template="plotly_dark"
        )
        
        return fig
    
    def create_data_table(
        self,
        data: List[Dict[str, Any]],
        columns: Optional[List[str]] = None,
        title: str = ""
    ) -> Optional[Artifact]:
        """Crear tabla de datos."""
        try:
            import pandas as pd
            
            df = pd.DataFrame(data)
            
            if columns:
                df = df[columns]
            
            # Crear HTML
            html = f'''
            <div class="data-table">
                <h3>{title}</h3>
                {df.to_html(classes='table table-striped', index=False)}
            </div>
            '''
            
            return Artifact(
                type=ArtifactType.HTML,
                format=ArtifactFormat.HTML,
                data=html,
                title=title,
                metadata={
                    "rows": len(df),
                    "columns": len(df.columns),
                    "column_names": list(df.columns)
                }
            )
            
        except Exception as e:
            logger.error(f"Error creando tabla: {e}")
            return None
    
    def create_mind_map(
        self,
        nodes: List[Dict[str, Any]],
        title: str = "Mind Map"
    ) -> Optional[Artifact]:
        """Crear mapa mental."""
        try:
            # Crear HTML con D3.js para mapa mental
            html = f'''
            <!DOCTYPE html>
            <html>
            <head>
                <title>{title}</title>
                <script src="https://d3js.org/d3.v7.min.js"></script>
                <style>
                    body {{
                        margin: 0;
                        padding: 20px;
                        background-color: #1e1e1e;
                        color: #e0e0e0;
                        font-family: Arial, sans-serif;
                    }}
                    .node circle {{
                        fill: #3b82f6;
                        stroke: #1d4ed8;
                        stroke-width: 2px;
                    }}
                    .node text {{
                        font-size: 12px;
                        fill: white;
                    }}
                    .link {{
                        fill: none;
                        stroke: #6b7280;
                        stroke-width: 1.5px;
                    }}
                </style>
            </head>
            <body>
                <h2>{title}</h2>
                <svg width="800" height="600"></svg>
                
                <script>
                    const data = {json.dumps(nodes)};
                    
                    const svg = d3.select("svg");
                    const width = +svg.attr("width");
                    const height = +svg.attr("height");
                    
                    // Crear jerarquía
                    const root = d3.hierarchy({{children: data}});
                    
                    // Crear layout
                    const treeLayout = d3.tree().size([width - 100, height - 100]);
                    treeLayout(root);
                    
                    // Dibujar enlaces
                    svg.selectAll(".link")
                        .data(root.links())
                        .enter().append("path")
                        .attr("class", "link")
                        .attr("d", d3.linkHorizontal()
                            .x(d => d.y)
                            .y(d => d.x));
                    
                    // Dibujar nodos
                    const node = svg.selectAll(".node")
                        .data(root.descendants())
                        .enter().append("g")
                        .attr("class", "node")
                        .attr("transform", d => `translate(${d.y},${d.x})`);
                    
                    node.append("circle")
                        .attr("r", 6);
                    
                    node.append("text")
                        .attr("dy", ".35em")
                        .attr("x", d => d.children ? -10 : 10)
                        .style("text-anchor", d => d.children ? "end" : "start")
                        .text(d => d.data.name || "Node");
                </script>
            </body>
            </html>
            '''
            
            return Artifact(
                type=ArtifactType.HTML,
                format=ArtifactFormat.HTML,
                data=html,
                title=title,
                metadata={
                    "node_count": len(nodes),
                    "type": "mind_map"
                }
            )
            
        except Exception as e:
            logger.error(f"Error creando mapa mental: {e}")
            return None
    
    def create_code_snippet(
        self,
        code: str,
        language: str = "python",
        title: str = "Código"
    ) -> Artifact:
        """Crear snippet de código."""
        return Artifact(
            type=ArtifactType.CODE,
            format=ArtifactFormat.TXT,
            data=code,
            title=title,
            metadata={
                "language": language,
                "lines": code.count('\n') + 1
            }
        )
    
    def create_markdown_document(
        self,
        content: str,
        title: str = "Documento"
    ) -> Artifact:
        """Crear documento Markdown."""
        return Artifact(
            type=ArtifactType.MARKDOWN,
            format=ArtifactFormat.MARKDOWN,
            data=content,
            title=title,
            metadata={
                "word_count": len(content.split()),
                "char_count": len(content)
            }
        )

class ArtifactManager:
    """Gestor de artefactos."""
    
    def __init__(self, artifacts_dir: Optional[Path] = None):
        if artifacts_dir is None:
            artifacts_dir = Path("data/artifacts")
        
        self.artifacts_dir = artifacts_dir
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)
        
        self.generator = ArtifactGenerator()
        self.artifacts: Dict[str, Artifact] = {}
        
        # Cargar artefactos existentes
        self.load_artifacts()
    
    def load_artifacts(self):
        """Cargar artefactos desde disco."""
        try:
            metadata_file = self.artifacts_dir / "artifacts.json"
            
            if metadata_file.exists():
                with open(metadata_file, 'r', encoding='utf-8') as f:
                    artifacts_data = json.load(f)
                
                for art_data in artifacts_data:
                    try:
                        # Reconstruir artefacto
                        artifact = Artifact(**art_data)
                        self.artifacts[artifact.id] = artifact
                    except Exception as e:
                        logger.warning(f"Error cargando artefacto: {e}")
            
            logger.info(f"Artefactos cargados: {len(self.artifacts)}")
            
        except Exception as e:
            logger.error(f"Error cargando artefactos: {e}")
    
    def save_artifacts(self):
        """Guardar metadatos de artefactos."""
        try:
            metadata_file = self.artifacts_dir / "artifacts.json"
            
            artifacts_data = []
            for artifact in self.artifacts.values():
                art_dict = {
                    "id": artifact.id,
                    "type": artifact.type.value,
                    "format": artifact.format.value,
                    "title": artifact.title,
                    "description": artifact.description,
                    "metadata": artifact.metadata,
                    "created_at": artifact.created_at,
                    "conversation_id": artifact.conversation_id
                }
                artifacts_data.append(art_dict)
            
            with open(metadata_file, 'w', encoding='utf-8') as f:
                json.dump(artifacts_data, f, indent=2, ensure_ascii=False)
            
        except Exception as e:
            logger.error(f"Error guardando artefactos: {e}")
    
    def create_artifact(
        self,
        artifact: Artifact,
        save_to_disk: bool = True
    ) -> str:
        """Crear nuevo artefacto."""
        try:
            # Añadir a registro
            self.artifacts[artifact.id] = artifact
            
            # Guardar en disco
            if save_to_disk:
                # Generar nombre de archivo
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"{artifact.type.value}_{timestamp}_{artifact.id[:8]}"
                
                # Añadir extensión
                extensions = {
                    ArtifactFormat.PNG: ".png",
                    ArtifactFormat.JPEG: ".jpg",
                    ArtifactFormat.SVG: ".svg",
                    ArtifactFormat.HTML: ".html",
                    ArtifactFormat.JSON: ".json",
                    ArtifactFormat.CSV: ".csv",
                    ArtifactFormat.TXT: ".txt",
                    ArtifactFormat.PDF: ".pdf",
                    ArtifactFormat.MARKDOWN: ".md",
                }
                
                ext = extensions.get(artifact.format, ".bin")
                filepath = self.artifacts_dir / f"{filename}{ext}"
                
                # Guardar archivo
                artifact.save(filepath)
                
                # Actualizar metadatos
                artifact.metadata["filepath"] = str(filepath)
            
            # Guardar metadatos
            self.save_artifacts()
            
            logger.info(f"Artefacto creado: {artifact.id} - {artifact.title}")
            return artifact.id
            
        except Exception as e:
            logger.error(f"Error creando artefacto: {e}")
            raise
    
    def get_artifact(self, artifact_id: str) -> Optional[Artifact]:
        """Obtener artefacto por ID."""
        return self.artifacts.get(artifact_id)
    
    def get_conversation_artifacts(
        self,
        conversation_id: int,
        limit: int = 20
    ) -> List[Artifact]:
        """Obtener artefactos de una conversación."""
        artifacts = [
            artifact for artifact in self.artifacts.values()
            if artifact.conversation_id == conversation_id
        ]
        
        # Ordenar por fecha de creación
        artifacts.sort(key=lambda x: x.created_at, reverse=True)
        
        return artifacts[:limit]
    
    def delete_artifact(self, artifact_id: str) -> bool:
        """Eliminar artefacto."""
        try:
            if artifact_id not in self.artifacts:
                return False
            
            artifact = self.artifacts[artifact_id]
            
            # Eliminar archivo si existe
            if "filepath" in artifact.metadata:
                filepath = Path(artifact.metadata["filepath"])
                if filepath.exists():
                    filepath.unlink()
            
            # Eliminar de registro
            del self.artifacts[artifact_id]
            
            # Guardar cambios
            self.save_artifacts()
            
            logger.info(f"Artefacto eliminado: {artifact_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error eliminando artefacto: {e}")
            return False
    
    def export_artifacts(
        self,
        export_dir: Path,
        format: str = "zip"
    ) -> Optional[Path]:
        """Exportar artefactos."""
        try:
            export_dir.mkdir(parents=True, exist_ok=True)
            
            if format == "zip":
                import zipfile
                
                zip_path = export_dir / f"artifacts_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
                
                with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    # Añadir metadatos
                    metadata_file = export_dir / "artifacts_metadata.json"
                    self.save_artifacts_to(metadata_file)
                    zipf.write(metadata_file, "artifacts_metadata.json")
                    
                    # Añadir archivos
                    for artifact in self.artifacts.values():
                        if "filepath" in artifact.metadata:
                            filepath = Path(artifact.metadata["filepath"])
                            if filepath.exists():
                                arcname = f"artifacts/{filepath.name}"
                                zipf.write(filepath, arcname)
                
                metadata_file.unlink()  # Limpiar temporal
                
                return zip_path
            
            else:
                # Exportar como directorio
                export_artifacts_dir = export_dir / f"artifacts_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                export_artifacts_dir.mkdir()
                
                # Copiar archivos
                for artifact in self.artifacts.values():
                    if "filepath" in artifact.metadata:
                        filepath = Path(artifact.metadata["filepath"])
                        if filepath.exists():
                            shutil.copy2(filepath, export_artifacts_dir)
                
                # Guardar metadatos
                metadata_file = export_artifacts_dir / "metadata.json"
                self.save_artifacts_to(metadata_file)
                
                return export_artifacts_dir
            
        except Exception as e:
            logger.error(f"Error exportando artefactos: {e}")
            return None
    
    def save_artifacts_to(self, path: Path):
        """Guardar metadatos de artefactos a archivo específico."""
        artifacts_data = []
        for artifact in self.artifacts.values():
            art_dict = {
                "id": artifact.id,
                "type": artifact.type.value,
                "format": artifact.format.value,
                "title": artifact.title,
                "description": artifact.description,
                "metadata": artifact.metadata,
                "created_at": artifact.created_at,
                "conversation_id": artifact.conversation_id
            }
            artifacts_data.append(art_dict)
        
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(artifacts_data, f, indent=2, ensure_ascii=False)
    
    def cleanup_old_artifacts(self, max_age_days: int = 30):
        """Limpiar artefactos antiguos."""
        try:
            cutoff_date = datetime.now() - timedelta(days=max_age_days)
            deleted_count = 0
            
            artifacts_to_delete = []
            
            for artifact_id, artifact in self.artifacts.items():
                artifact_date = datetime.fromisoformat(artifact.created_at)
                
                if artifact_date < cutoff_date:
                    artifacts_to_delete.append(artifact_id)
            
            for artifact_id in artifacts_to_delete:
                if self.delete_artifact(artifact_id):
                    deleted_count += 1
            
            logger.info(f"Artefactos antiguos limpiados: {deleted_count}")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Error limpiando artefactos: {e}")
            return 0