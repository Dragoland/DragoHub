import ast
import asyncio
import re
from typing import Dict, List, Optional, Tuple
from enum import Enum

class ProgrammingLanguage(Enum):
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    JAVA = "java"
    CPP = "cpp"
    CSHARP = "csharp"
    GO = "go"
    RUST = "rust"
    PHP = "php"
    RUBY = "ruby"
    SWIFT = "swift"
    KOTLIN = "kotlin"

class CodeStyle(Enum):
    CLEAN = "clean"
    VERBOSE = "verbose"
    CONCISE = "concise"
    COMMENTED = "commented"
    ENTERPRISE = "enterprise"

class CodeGenerator:
    """Generador de código a partir de descripciones en lenguaje natural."""
    
    def __init__(self, ollama_client=None):
        self.ollama = ollama_client
        self.language_templates = self._load_templates()
        
    def _load_templates(self) -> Dict[str, Dict]:
        """Cargar plantillas por lenguaje."""
        return {
            ProgrammingLanguage.PYTHON.value: {
                "imports": "import {modules}\n",
                "function": "def {name}({params}) -> {return_type}:\n    \"\"\"{docstring}\"\"\"\n    {body}",
                "class": "class {name}:\n    \"\"\"{docstring}\"\"\"\n\n    def __init__(self{params}):\n        {init_body}\n\n    {methods}",
                "main": "if __name__ == \"__main__\":\n    {body}"
            },
            ProgrammingLanguage.JAVASCRIPT.value: {
                "function": "function {name}({params}) {{\n    // {docstring}\n    {body}\n}}",
                "class": "class {name} {{\n    // {docstring}\n    constructor({params}) {{\n        {init_body}\n    }}\n\n    {methods}\n}}",
                "export": "export {statement};",
                "module": "const {name} = require('{module}');"
            }
        }
    
    def generate(self, description: str, language: ProgrammingLanguage = ProgrammingLanguage.PYTHON,
                 style: CodeStyle = CodeStyle.CLEAN, context: Optional[List[str]] = None) -> str:
        """
        Genera código a partir de una descripción.
        
        Args:
            description: Descripción en lenguaje natural del código a generar
            language: Lenguaje de programación
            style: Estilo del código
            context: Contexto adicional (código existente, especificaciones, etc.)
            
        Returns:
            Código generado
        """
        if self.ollama:
            return self._generate_with_ai(description, language, style, context)
        else:
            return self._generate_with_templates(description, language, style, context)
    
    def _generate_with_ai(self, description: str, language: ProgrammingLanguage,
                          style: CodeStyle, context: Optional[List[str]]) -> str:
        """Generar código usando IA (Ollama)."""
        prompt = self._build_ai_prompt(description, language, style, context)
        
        try:
            # Usar Ollama para generar código
            response = asyncio.run(self.ollama.generate(prompt, stream=False))
            return self._clean_ai_response(response, language)
        except Exception as e:
            print(f"Error generando código con IA: {e}")
            return self._generate_with_templates(description, language, style, context)
    
    def _build_ai_prompt(self, description: str, language: ProgrammingLanguage,
                         style: CodeStyle, context: Optional[List[str]]) -> str:
        """Construir prompt para IA."""
        prompt_parts = [
            f"Genera código {language.value} con estilo {style.value}.",
            f"Descripción: {description}",
            "\nRequisitos:",
            "- Código limpio y bien estructurado",
            "- Comentarios apropiados según el estilo",
            "- Manejo de errores cuando sea apropiado",
            "- Seguir las mejores prácticas del lenguaje",
        ]
        
        if context:
            prompt_parts.append("\nContexto adicional:")
            for ctx in context:
                prompt_parts.append(f"- {ctx}")
        
        prompt_parts.append("\nCódigo:")
        
        return "\n".join(prompt_parts)
    
    def _clean_ai_response(self, response: str, language: ProgrammingLanguage) -> str:
        """Limpiar respuesta de IA (remover markdown, texto extra)."""
        # Remover bloques de código markdown si existen
        code_block_pattern = r"```(?:python|javascript|typescript|java|cpp|csharp|go|rust|php|ruby|swift|kotlin)?\n?(.*?)```"
        matches = re.findall(code_block_pattern, response, re.DOTALL)
        
        if matches:
            # Tomar el primer bloque de código encontrado
            cleaned = matches[0].strip()
        else:
            # Buscar líneas que parezcan código
            lines = response.split('\n')
            code_lines = []
            in_code = False
            
            for line in lines:
                # Heurística simple para detectar código
                if re.match(r'^\s*(def |class |function |import |export |const |let |var |public |private |protected )', line):
                    in_code = True
                
                if in_code or re.match(r'^\s*[a-zA-Z0-9_]+.*[=(){}\[\]]', line):
                    code_lines.append(line)
                elif code_lines and line.strip() == '':
                    code_lines.append(line)
            
            cleaned = '\n'.join(code_lines).strip()
        
        # Validar sintaxis básica según lenguaje
        try:
            self._validate_code(cleaned, language)
        except SyntaxError as e:
            print(f"Advertencia: Código generado tiene problemas de sintaxis: {e}")
        
        return cleaned
    
    def _validate_code(self, code: str, language: ProgrammingLanguage):
        """Validar sintaxis básica del código."""
        if language == ProgrammingLanguage.PYTHON:
            ast.parse(code)
        # Para otros lenguajes, podríamos usar validadores externos
    
    def _generate_with_templates(self, description: str, language: ProgrammingLanguage,
                                 style: CodeStyle, context: Optional[List[str]]) -> str:
        """Generar código usando plantillas (fallback)."""
        # Análisis simple de la descripción
        description_lower = description.lower()
        
        # Determinar tipo de código a generar
        if any(word in description_lower for word in ['función', 'function', 'método', 'method']):
            return self._generate_function(description, language, style)
        elif any(word in description_lower for word in ['clase', 'class', 'objeto', 'object']):
            return self._generate_class(description, language, style)
        elif any(word in description_lower for word in ['script', 'programa', 'program']):
            return self._generate_script(description, language, style)
        else:
            # Generar fragmento genérico
            return self._generate_generic(description, language, style)
    
    def _generate_function(self, description: str, language: ProgrammingLanguage, style: CodeStyle) -> str:
        """Generar una función."""
        # Extraer información de la descripción
        name_match = re.search(r'(?:función|function|método|method)\s+([a-zA-Z_][a-zA-Z0-9_]*)', description, re.IGNORECASE)
        func_name = name_match.group(1) if name_match else "process_data"
        
        # Parámetros simples
        params = []
        if 'parámetro' in description.lower() or 'parameter' in description.lower():
            param_matches = re.findall(r'(?:parámetro|parameter)\s+([a-zA-Z_][a-zA-Z0-9_]*)', description, re.IGNORECASE)
            params = param_matches[:3]  # Máximo 3 parámetros
        
        if not params:
            params = ['data', 'options']
        
        # Cuerpo de la función
        body_lines = []
        
        if 'calcular' in description.lower() or 'calculate' in description.lower():
            body_lines.append("result = 0")
            body_lines.append("# Implementar cálculo aquí")
            body_lines.append("return result")
        elif 'procesar' in description.lower() or 'process' in description.lower():
            body_lines.append("# Procesar datos")
            body_lines.append("processed = []")
            body_lines.append("for item in data:")
            body_lines.append("    processed.append(item * 2)")
            body_lines.append("return processed")
        else:
            body_lines.append("# Implementar funcionalidad aquí")
            body_lines.append("pass")
        
        body = "\n    ".join(body_lines)
        
        # Aplicar plantilla según lenguaje
        if language == ProgrammingLanguage.PYTHON:
            template = self.language_templates[language.value]["function"]
            return template.format(
                name=func_name,
                params=", ".join(params),
                return_type="Any",
                docstring=f"Función generada: {description[:50]}...",
                body=body
            )
        elif language == ProgrammingLanguage.JAVASCRIPT:
            template = self.language_templates[language.value]["function"]
            return template.format(
                name=func_name,
                params=", ".join(params),
                docstring=f"Función generada: {description[:50]}...",
                body=body.replace("    ", "    ")
            )
        else:
            return f"# Código {language.value} para: {description}\n# Implementación pendiente"
    
    def _generate_class(self, description: str, language: ProgrammingLanguage, style: CodeStyle) -> str:
        """Generar una clase."""
        # Similar a _generate_function pero para clases
        name_match = re.search(r'(?:clase|class)\s+([a-zA-Z_][a-zA-Z0-9_]*)', description, re.IGNORECASE)
        class_name = name_match.group(1) if name_match else "DataProcessor"
        
        if language == ProgrammingLanguage.PYTHON:
            template = self.language_templates[language.value]["class"]
            return template.format(
                name=class_name,
                docstring=f"Clase generada: {description[:50]}...",
                params="",
                init_body="self.data = None",
                methods="def process(self):\n        \"\"\"Procesar datos.\"\"\"\n        pass"
            )
        else:
            return f"// Clase {language.value} para: {description}\n// Implementación pendiente"
    
    def _generate_script(self, description: str, language: ProgrammingLanguage, style: CodeStyle) -> str:
        """Generar un script completo."""
        if language == ProgrammingLanguage.PYTHON:
            main_body = "print('Script ejecutado correctamente')"
            template = self.language_templates[language.value]["main"]
            main_section = template.format(body=main_body)
            
            code = "#!/usr/bin/env python3\n"
            code += "\"\"\"Script generado automáticamente.\"\"\"\n\n"
            code += "import sys\nimport os\n\n"
            code += "def main():\n"
            code += "    \"\"\"Función principal.\"\"\"\n"
            code += "    " + main_body.replace("\n", "\n    ") + "\n\n"
            code += main_section
            code += "\n    main()"
            
            return code
        else:
            return f"// Script {language.value} para: {description}\n// Implementación pendiente"
    
    def _generate_generic(self, description: str, language: ProgrammingLanguage, style: CodeStyle) -> str:
        """Generar código genérico."""
        if language == ProgrammingLanguage.PYTHON:
            return f"\"\"\"Código generado para: {description}\"\"\"\n\n# Implementación aquí\nresult = None\nprint(result)"
        else:
            return f"// Código {language.value} para: {description}\n// Implementación aquí"
    
    def analyze_code(self, code: str, language: ProgrammingLanguage) -> Dict:
        """
        Analizar código existente.
        
        Returns:
            Dict con métricas y sugerencias
        """
        analysis = {
            "lines": len(code.split('\n')),
            "complexity": "low",
            "issues": [],
            "suggestions": []
        }
        
        # Análisis básico
        lines = code.split('\n')
        
        # Contar imports/funciones/clases
        imports = sum(1 for line in lines if re.match(r'^\s*(import|from)', line))
        functions = sum(1 for line in lines if re.match(r'^\s*def\s+', line))
        classes = sum(1 for line in lines if re.match(r'^\s*class\s+', line))
        
        analysis["imports"] = imports
        analysis["functions"] = functions
        analysis["classes"] = classes
        
        # Detectar problemas comunes
        for i, line in enumerate(lines, 1):
            # Líneas muy largas
            if len(line) > 100:
                analysis["issues"].append(f"Línea {i} demasiado larga ({len(line)} caracteres)")
            
            # Comentarios faltantes en funciones complejas
            if re.match(r'^\s*def\s+', line) and not any('"""' in l or "'''" in l for l in lines[max(0, i-3):i]):
                analysis["suggestions"].append(f"Considera añadir docstring a la función en línea {i}")
        
        # Calcular complejidad simple
        if functions > 10 or classes > 5:
            analysis["complexity"] = "high"
        elif functions > 5 or classes > 2:
            analysis["complexity"] = "medium"
        
        return analysis
    
    def refactor(self, code: str, language: ProgrammingLanguage, 
                 target_style: CodeStyle = CodeStyle.CLEAN) -> str:
        """
        Refactorizar código al estilo especificado.
        """
        if self.ollama:
            prompt = f"""Refactoriza el siguiente código {language.value} al estilo {target_style.value}:

{code}

Instrucciones:
- Mantener la misma funcionalidad
- Aplicar mejores prácticas
- Mejorar legibilidad
- Añadir comentarios si es necesario
- Optimizar si es posible

Código refactorizado:"""
            
            try:
                response = asyncio.run(self.ollama.generate(prompt, stream=False))
                return self._clean_ai_response(response, language)
            except Exception as e:
                print(f"Error refactorizando con IA: {e}")
                return code
        else:
            # Refactorización básica sin IA
            return self._basic_refactor(code, language, target_style)
    
    def _basic_refactor(self, code: str, language: ProgrammingLanguage, target_style: CodeStyle) -> str:
        """Refactorización básica sin IA."""
        lines = code.split('\n')
        refactored = []
        
        for line in lines:
            # Simplificar espacios en blanco
            line = re.sub(r'\s+', ' ', line.strip())
            
            # Añadir espacios alrededor de operadores (estilo clean)
            if target_style == CodeStyle.CLEAN:
                line = re.sub(r'([=+*/%-])(?!=)', r' \1 ', line)
                line = re.sub(r'\s+', ' ', line)
            
            refactored.append(line)
        
        return '\n'.join(refactored)