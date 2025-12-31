# utils/diagram_generator.py
import re
from enum import Enum
from typing import Dict, List, Optional, Tuple
from graphviz import Digraph, Source
import matplotlib.pyplot as plt
import networkx as nx
from PIL import Image, ImageDraw, ImageFont
import io

class DiagramType(Enum):
    FLOWCHART = "flowchart"
    SEQUENCE = "sequence"
    CLASS = "class"
    ER = "er"
    ARCHITECTURE = "architecture"
    MINDMAP = "mindmap"

class DiagramGenerator:
    """Generador de diagramas a partir de descripciones en texto."""
    
    def __init__(self, ollama_client=None):
        self.ollama = ollama_client
        self.styles = self._load_styles()
        
    def _load_styles(self) -> Dict:
        """Cargar estilos predefinidos para diagramas."""
        return {
            "default": {
                "node_color": "#3498db",
                "edge_color": "#2c3e50",
                "font_color": "#2c3e50",
                "bg_color": "#ffffff"
            },
            "dark": {
                "node_color": "#2980b9",
                "edge_color": "#ecf0f1",
                "font_color": "#ecf0f1",
                "bg_color": "#2c3e50"
            },
            "corporate": {
                "node_color": "#2c3e50",
                "edge_color": "#7f8c8d",
                "font_color": "#2c3e50",
                "bg_color": "#f5f7fa"
            }
        }
    
    def generate(self, description: str, diagram_type: DiagramType = DiagramType.FLOWCHART,
                 style: str = "default", output_format: str = "svg") -> str:
        """
        Generar diagrama a partir de descripción.
        
        Args:
            description: Descripción del diagrama
            diagram_type: Tipo de diagrama
            style: Estilo visual
            output_format: Formato de salida (svg, png, mermaid)
            
        Returns:
            Código del diagrama o ruta al archivo generado
        """
        if diagram_type == DiagramType.FLOWCHART:
            return self._generate_flowchart(description, style, output_format)
        elif diagram_type == DiagramType.SEQUENCE:
            return self._generate_sequence_diagram(description, style, output_format)
        elif diagram_type == DiagramType.CLASS:
            return self._generate_class_diagram(description, style, output_format)
        elif diagram_type == DiagramType.ER:
            return self._generate_er_diagram(description, style, output_format)
        elif diagram_type == DiagramType.ARCHITECTURE:
            return self._generate_architecture_diagram(description, style, output_format)
        elif diagram_type == DiagramType.MINDMAP:
            return self._generate_mindmap(description, style, output_format)
        else:
            return self._generate_generic_diagram(description, style, output_format)
    
    def _generate_flowchart(self, description: str, style: str, output_format: str) -> str:
        """Generar diagrama de flujo."""
        # Analizar descripción para extraer pasos
        steps = self._extract_steps(description)
        
        # Crear código Mermaid
        mermaid_code = "graph TD\n"
        mermaid_code += f"    style graph fill:{self.styles[style]['bg_color']}\n"
        
        # Añadir nodos
        node_ids = {}
        for i, step in enumerate(steps):
            node_id = f"step{i+1}"
            node_ids[step] = node_id
            mermaid_code += f'    {node_id}["{step}"]\n'
            mermaid_code += f'    style {node_id} fill:{self.styles[style]["node_color"]},stroke:{self.styles[style]["edge_color"]},color:{self.styles[style]["font_color"]}\n'
        
        # Añadir conexiones (simplificado - asume secuencia lineal)
        for i in range(len(steps) - 1):
            mermaid_code += f"    {node_ids[steps[i]]} --> {node_ids[steps[i+1]]}\n"
        
        if output_format == "mermaid":
            return mermaid_code
        else:
            return self._render_mermaid(mermaid_code, output_format)
    
    def _generate_sequence_diagram(self, description: str, style: str, output_format: str) -> str:
        """Generar diagrama de secuencia."""
        # Extraer participantes y mensajes
        participants = self._extract_participants(description)
        messages = self._extract_messages(description)
        
        mermaid_code = "sequenceDiagram\n"
        
        # Añadir participantes
        for participant in participants:
            mermaid_code += f"    participant {participant}\n"
        
        # Añadir mensajes
        for i, message in enumerate(messages):
            if i < len(messages) - 1:
                from_part = participants[i % len(participants)]
                to_part = participants[(i + 1) % len(participants)]
                mermaid_code += f"    {from_part}->>{to_part}: {message}\n"
        
        if output_format == "mermaid":
            return mermaid_code
        else:
            return self._render_mermaid(mermaid_code, output_format)
    
    def _generate_class_diagram(self, description: str, style: str, output_format: str) -> str:
        """Generar diagrama de clases."""
        # Extraer clases y relaciones
        classes = self._extract_classes(description)
        
        mermaid_code = "classDiagram\n"
        
        for class_name, class_info in classes.items():
            mermaid_code += f"    class {class_name} {{\n"
            
            if "attributes" in class_info:
                for attr in class_info["attributes"]:
                    mermaid_code += f"        {attr}\n"
            
            if "methods" in class_info:
                for method in class_info["methods"]:
                    mermaid_code += f"        {method}()\n"
            
            mermaid_code += "    }\n"
        
        # Añadir relaciones
        if "relations" in classes:
            for rel in classes["relations"]:
                mermaid_code += f"    {rel}\n"
        
        if output_format == "mermaid":
            return mermaid_code
        else:
            return self._render_mermaid(mermaid_code, output_format)
    
    def _generate_er_diagram(self, description: str, style: str, output_format: str) -> str:
        """Generar diagrama entidad-relación."""
        entities = self._extract_entities(description)
        relationships = self._extract_relationships(description)
        
        mermaid_code = "erDiagram\n"
        
        for entity, attributes in entities.items():
            mermaid_code += f"    {entity} {{\n"
            for attr in attributes:
                mermaid_code += f"        {attr}\n"
            mermaid_code += "    }\n"
        
        for rel in relationships:
            mermaid_code += f"    {rel}\n"
        
        if output_format == "mermaid":
            return mermaid_code
        else:
            return self._render_mermaid(mermaid_code, output_format)
    
    def _generate_architecture_diagram(self, description: str, style: str, output_format: str) -> str:
        """Generar diagrama de arquitectura."""
        components = self._extract_components(description)
        connections = self._extract_connections(description)
        
        # Usar Graphviz para diagramas de arquitectura más complejos
        dot = Digraph(comment='Diagrama de Arquitectura')
        dot.attr(bgcolor=self.styles[style]['bg_color'])
        
        for comp_name, comp_type in components.items():
            shape = self._get_component_shape(comp_type)
            dot.node(comp_name, comp_name, 
                    shape=shape,
                    style='filled',
                    fillcolor=self.styles[style]['node_color'],
                    fontcolor=self.styles[style]['font_color'])
        
        for conn_from, conn_to in connections:
            dot.edge(conn_from, conn_to,
                    color=self.styles[style]['edge_color'])
        
        if output_format == "dot":
            return dot.source
        elif output_format == "svg":
            svg_data = dot.pipe(format='svg').decode('utf-8')
            return svg_data
        else:
            # Por defecto devolver código DOT
            return dot.source
    
    def _generate_mindmap(self, description: str, style: str, output_format: str) -> str:
        """Generar mapa mental."""
        # Extraer ideas centrales y relacionadas
        central_idea = self._extract_central_idea(description)
        related_ideas = self._extract_related_ideas(description)
        
        mermaid_code = "mindmap\n"
        mermaid_code += f"  root(({central_idea}))\n"
        
        for category, ideas in related_ideas.items():
            mermaid_code += f"    {category}\n"
            for idea in ideas:
                mermaid_code += f"      {idea}\n"
        
        if output_format == "mermaid":
            return mermaid_code
        else:
            return self._render_mermaid(mermaid_code, output_format)
    
    def _generate_generic_diagram(self, description: str, style: str, output_format: str) -> str:
        """Generar diagrama genérico cuando el tipo no está especificado."""
        # Intentar determinar el tipo automáticamente
        desc_lower = description.lower()
        
        if any(word in desc_lower for word in ['flujo', 'proceso', 'flow', 'process']):
            return self._generate_flowchart(description, style, output_format)
        elif any(word in desc_lower for word in ['secuencia', 'interacción', 'sequence']):
            return self._generate_sequence_diagram(description, style, output_format)
        elif any(word in desc_lower for word in ['clase', 'objeto', 'class', 'object']):
            return self._generate_class_diagram(description, style, output_format)
        elif any(word in desc_lower for word in ['entidad', 'relación', 'entity', 'relationship']):
            return self._generate_er_diagram(description, style, output_format)
        elif any(word in desc_lower for word in ['arquitectura', 'sistema', 'architecture', 'system']):
            return self._generate_architecture_diagram(description, style, output_format)
        elif any(word in desc_lower for word in ['mente', 'ideas', 'mind', 'ideas']):
            return self._generate_mindmap(description, style, output_format)
        else:
            # Por defecto, diagrama de flujo
            return self._generate_flowchart(description, style, output_format)
    
    def _extract_steps(self, description: str) -> List[str]:
        """Extraer pasos de una descripción de proceso."""
        steps = []
        
        # Buscar números, viñetas o pasos enumerados
        patterns = [
            r'(?:paso|step)\s+\d+[:.]?\s*(.*?)(?=(?:paso|step)\s+\d+|$)',
            r'\d+[\.\)]\s*(.*?)(?=\n\d+[\.\)]|\n\n|$)',
            r'[-*]\s*(.*?)(?=\n[-*]|\n\n|$)'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, description, re.IGNORECASE | re.DOTALL)
            if matches:
                steps.extend([m.strip() for m in matches if m.strip()])
        
        if not steps:
            # Dividir por oraciones
            sentences = re.split(r'[.!?]+', description)
            steps = [s.strip() for s in sentences if len(s.strip()) > 10][:10]  # Máximo 10 pasos
        
        return steps if steps else ["Inicio", "Proceso", "Fin"]
    
    def _extract_participants(self, description: str) -> List[str]:
        """Extraer participantes de una descripción."""
        participants = []
        
        # Buscar nombres propios o roles
        words = re.findall(r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b', description)
        participants = list(set(words))[:5]  # Máximo 5 participantes únicos
        
        if not participants:
            participants = ["Usuario", "Sistema", "Base de Datos"]
        
        return participants
    
    def _extract_messages(self, description: str) -> List[str]:
        """Extraer mensajes de una descripción."""
        messages = []
        
        # Buscar frases entre comillas o que describan comunicación
        quote_pattern = r'["\'](.*?)["\']'
        messages = re.findall(quote_pattern, description)
        
        if not messages:
            # Buscar verbos de comunicación
            comm_pattern = r'(?:dice|pregunta|responde|envía|solicita|pide)\s+(.*?)[.!?]'
            messages = re.findall(comm_pattern, description, re.IGNORECASE)
        
        return messages if messages else ["Mensaje 1", "Mensaje 2", "Mensaje 3"]
    
    def _extract_classes(self, description: str) -> Dict:
        """Extraer información de clases de una descripción."""
        classes = {}
        
        # Buscar menciones de clases
        class_pattern = r'(?:clase|class)\s+([A-Z][a-zA-Z0-9_]*)'
        class_names = re.findall(class_pattern, description, re.IGNORECASE)
        
        for class_name in class_names:
            classes[class_name] = {
                "attributes": [f"+ attribute: type"],
                "methods": [f"+ method()"],
                "relations": []
            }
        
        if not classes:
            classes["MiClase"] = {
                "attributes": ["+ atributo: tipo"],
                "methods": ["+ metodo()"],
                "relations": []
            }
        
        return classes
    
    def _extract_entities(self, description: str) -> Dict[str, List[str]]:
        """Extraer entidades y atributos."""
        entities = {}
        
        # Buscar nombres de entidades (sustantivos en mayúscula o específicos)
        entity_pattern = r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b(?:.*?)(?:tiene|contiene|con)\s+(.*?)[.!?]'
        matches = re.findall(entity_pattern, description, re.IGNORECASE)
        
        for entity, attrs_text in matches:
            # Extraer atributos individuales
            attrs = re.findall(r'\b([a-z_]+)\b', attrs_text)
            if attrs:
                entities[entity] = [f"{attr} string" for attr in attrs[:3]]  # Máximo 3 atributos
        
        if not entities:
            entities["Usuario"] = ["id int", "nombre string", "email string"]
            entities["Producto"] = ["id int", "nombre string", "precio float"]
        
        return entities
    
    def _extract_relationships(self, description: str) -> List[str]:
        """Extraer relaciones entre entidades."""
        relationships = []
        
        # Patrones comunes de relaciones
        rel_patterns = [
            r'(\w+)\s+(?:tiene uno a muchos|uno a muchos)\s+(\w+)',
            r'(\w+)\s+(?:pertenece a|es parte de)\s+(\w+)',
            r'(\w+)\s+y\s+(\w+)\s+(?:están relacionados|se relacionan)'
        ]
        
        for pattern in rel_patterns:
            matches = re.findall(pattern, description, re.IGNORECASE)
            for match in matches:
                if len(match) == 2:
                    relationships.append(f"{match[0]} ||--o{{ {match[1]} : relacion")
        
        return relationships
    
    def _extract_components(self, description: str) -> Dict[str, str]:
        """Extraer componentes de arquitectura."""
        components = {}
        
        # Buscar tipos comunes de componentes
        comp_types = {
            'servidor': 'server',
            'cliente': 'client',
            'base de datos': 'database',
            'api': 'api',
            'servicio': 'service',
            'frontend': 'component',
            'backend': 'component',
            'load balancer': 'component'
        }
        
        for comp_name, comp_type in comp_types.items():
            if comp_name in description.lower():
                components[comp_name.title()] = comp_type
        
        if not components:
            components = {
                "Cliente": "client",
                "Servidor": "server",
                "Base de Datos": "database"
            }
        
        return components
    
    def _extract_connections(self, description: str) -> List[Tuple[str, str]]:
        """Extraer conexiones entre componentes."""
        connections = []
        
        # Buscar verbos de conexión
        conn_pattern = r'(\w+)\s+(?:se conecta a|envía datos a|comunica con)\s+(\w+)'
        matches = re.findall(conn_pattern, description, re.IGNORECASE)
        
        for match in matches:
            if len(match) == 2:
                connections.append((match[0], match[1]))
        
        if not connections:
            connections = [("Cliente", "Servidor"), ("Servidor", "Base de Datos")]
        
        return connections
    
    def _extract_central_idea(self, description: str) -> str:
        """Extraer idea central para mapa mental."""
        # Primera oración o palabra clave
        sentences = re.split(r'[.!?]+', description)
        if sentences:
            # Remover palabras comunes y tomar las primeras palabras significativas
            words = sentences[0].split()
            central = ' '.join(words[:5])
            return central.strip()
        
        return "Idea Central"
    
    def _extract_related_ideas(self, description: str) -> Dict[str, List[str]]:
        """Extraer ideas relacionadas categorizadas."""
        related = {}
        
        # Buscar categorías naturales
        categories = ['Ventajas', 'Desventajas', 'Características', 'Usos', 'Ejemplos']
        
        for category in categories:
            if category.lower() in description.lower():
                # Extraer elementos de lista relacionados con esta categoría
                pattern = fr'{category}.*?[:.]\s*(.*?)(?=(?:{categories})|$)'
                match = re.search(pattern, description, re.IGNORECASE | re.DOTALL)
                if match:
                    items_text = match.group(1)
                    items = re.findall(r'[-*•]\s*(.*?)(?=\n[-*•]|\n\n|$)', items_text)
                    if not items:
                        items = re.findall(r'\d+[\.\)]\s*(.*?)(?=\n\d+[\.\)]|\n\n|$)', items_text)
                    
                    if items:
                        related[category] = [item.strip() for item in items[:5]]  # Máximo 5 por categoría
        
        if not related:
            related = {
                "Categoría 1": ["Idea 1", "Idea 2"],
                "Categoría 2": ["Idea 3", "Idea 4"]
            }
        
        return related
    
    def _get_component_shape(self, comp_type: str) -> str:
        """Obtener forma Graphviz para tipo de componente."""
        shapes = {
            'server': 'cylinder',
            'database': 'cylinder',
            'client': 'box',
            'api': 'component',
            'service': 'box',
            'component': 'box'
        }
        return shapes.get(comp_type, 'box')
    
    def _render_mermaid(self, mermaid_code: str, output_format: str) -> str:
        """Renderizar código Mermaid a formato específico."""
        try:
            # En producción, usaría la librería mermaid o una API
            # Por ahora, devolver el código Mermaid para renderizado en cliente
            if output_format == "svg":
                # Nota: Esto requeriría mermaid CLI o API
                return f"<!-- Mermaid SVG no disponible en este entorno -->\n{mermaid_code}"
            else:
                return mermaid_code
        except Exception as e:
            print(f"Error renderizando Mermaid: {e}")
            return mermaid_code
    
    def export(self, diagram_code: str, output_format: str, filename: str) -> str:
        """
        Exportar diagrama a archivo.
        
        Args:
            diagram_code: Código del diagrama (Mermaid, DOT, etc.)
            output_format: Formato de salida
            filename: Nombre del archivo (sin extensión)
            
        Returns:
            Ruta al archivo generado
        """
        import os
        
        output_dir = "exports/diagrams"
        os.makedirs(output_dir, exist_ok=True)
        
        filepath = os.path.join(output_dir, f"{filename}.{output_format}")
        
        try:
            if diagram_code.startswith("graph") or diagram_code.startswith("sequenceDiagram"):
                # Código Mermaid
                with open(filepath, 'w') as f:
                    f.write(diagram_code)
            elif diagram_code.startswith("digraph"):
                # Código DOT (Graphviz)
                with open(filepath, 'w') as f:
                    f.write(diagram_code)
            else:
                # Asumir que es SVG o PNG binario
                if isinstance(diagram_code, bytes):
                    with open(filepath, 'wb') as f:
                        f.write(diagram_code)
                else:
                    with open(filepath, 'w') as f:
                        f.write(diagram_code)
            
            return filepath
        except Exception as e:
            print(f"Error exportando diagrama: {e}")
            return ""