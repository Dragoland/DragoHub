import re
from enum import Enum
from typing import Dict, List, Optional, Tuple
from PySide6.QtGui import (
    QSyntaxHighlighter, QTextCharFormat, QColor, QFont,
    QTextDocument
)

class Language(Enum):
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
    HTML = "html"
    CSS = "css"
    SQL = "sql"
    JSON = "json"
    YAML = "yaml"
    XML = "xml"
    MARKDOWN = "markdown"
    BASH = "bash"
    PLAIN_TEXT = "text"

class CodeHighlighter(QSyntaxHighlighter):
    """Resaltador de sintaxis para múltiples lenguajes de programación."""
    
    def __init__(self, document: QTextDocument = None, language: Language = Language.PYTHON):
        super().__init__(document)
        self.language = language
        self.highlighting_rules = []
        self.formats = self._create_formats()
        self._setup_rules()
    
    def _create_formats(self) -> Dict[str, QTextCharFormat]:
        """Crear formatos para diferentes tipos de tokens."""
        formats = {}
        
        # Palabras clave
        keyword_format = QTextCharFormat()
        keyword_format.setForeground(QColor("#CC7832"))  # Naranja
        keyword_format.setFontWeight(QFont.Bold)
        formats["keyword"] = keyword_format
        
        # Tipos
        type_format = QTextCharFormat()
        type_format.setForeground(QColor("#A9B7C6"))  # Gris claro
        type_format.setFontWeight(QFont.Bold)
        formats["type"] = type_format
        
        # Strings
        string_format = QTextCharFormat()
        string_format.setForeground(QColor("#6A8759"))  # Verde
        formats["string"] = string_format
        
        # Comentarios
        comment_format = QTextCharFormat()
        comment_format.setForeground(QColor("#808080"))  # Gris
        comment_format.setFontItalic(True)
        formats["comment"] = comment_format
        
        # Números
        number_format = QTextCharFormat()
        number_format.setForeground(QColor("#6897BB"))  # Azul claro
        formats["number"] = number_format
        
        # Funciones
        function_format = QTextCharFormat()
        function_format.setForeground(QColor("#FFC66D"))  # Amarillo
        formats["function"] = function_format
        
        # Clases
        class_format = QTextCharFormat()
        class_format.setForeground(QColor("#A9B7C6"))  # Gris claro
        class_format.setFontWeight(QFont.Bold)
        formats["class"] = class_format
        
        # Operadores
        operator_format = QTextCharFormat()
        operator_format.setForeground(QColor("#A9B7C6"))  # Gris claro
        formats["operator"] = operator_format
        
        # Preprocesador
        preprocessor_format = QTextCharFormat()
        preprocessor_format.setForeground(QColor("#CC7832"))  # Naranja
        formats["preprocessor"] = preprocessor_format
        
        # Constantes
        constant_format = QTextCharFormat()
        constant_format.setForeground(QColor("#9876AA"))  # Púrpura
        formats["constant"] = constant_format
        
        # Variables
        variable_format = QTextCharFormat()
        variable_format.setForeground(QColor("#A9B7C6"))  # Gris claro
        formats["variable"] = variable_format
        
        # Etiquetas HTML
        tag_format = QTextCharFormat()
        tag_format.setForeground(QColor("#E8BF6A"))  # Amarillo dorado
        formats["tag"] = tag_format
        
        # Atributos HTML
        attribute_format = QTextCharFormat()
        attribute_format.setForeground(QColor("#BABABA"))  # Gris
        formats["attribute"] = attribute_format
        
        # Valores HTML
        value_format = QTextCharFormat()
        value_format.setForeground(QColor("#A5C261"))  # Verde
        formats["value"] = value_format
        
        return formats
    
    def _setup_rules(self):
        """Configurar reglas de resaltado según el lenguaje."""
        self.highlighting_rules = []
        
        if self.language == Language.PYTHON:
            self._setup_python_rules()
        elif self.language == Language.JAVASCRIPT:
            self._setup_javascript_rules()
        elif self.language == Language.JAVA:
            self._setup_java_rules()
        elif self.language == Language.CPP:
            self._setup_cpp_rules()
        elif self.language == Language.HTML:
            self._setup_html_rules()
        elif self.language == Language.CSS:
            self._setup_css_rules()
        elif self.language == Language.SQL:
            self._setup_sql_rules()
        elif self.language == Language.JSON:
            self._setup_json_rules()
        elif self.language == Language.YAML:
            self._setup_yaml_rules()
        elif self.language == Language.XML:
            self._setup_xml_rules()
        elif self.language == Language.MARKDOWN:
            self._setup_markdown_rules()
        elif self.language == Language.BASH:
            self._setup_bash_rules()
    
    def _setup_python_rules(self):
        """Configurar reglas para Python."""
        # Palabras clave de Python
        keywords = [
            'and', 'as', 'assert', 'async', 'await', 'break', 'class', 'continue',
            'def', 'del', 'elif', 'else', 'except', 'False', 'finally', 'for',
            'from', 'global', 'if', 'import', 'in', 'is', 'lambda', 'None',
            'nonlocal', 'not', 'or', 'pass', 'raise', 'return', 'True', 'try',
            'while', 'with', 'yield'
        ]
        
        for keyword in keywords:
            pattern = fr'\b{keyword}\b'
            self.highlighting_rules.append((pattern, self.formats["keyword"]))
        
        # Tipos incorporados
        types = [
            'bool', 'int', 'float', 'complex', 'str', 'list', 'tuple', 'dict',
            'set', 'frozenset', 'bytes', 'bytearray', 'memoryview', 'range'
        ]
        
        for type_name in types:
            pattern = fr'\b{type_name}\b'
            self.highlighting_rules.append((pattern, self.formats["type"]))
        
        # Decoradores
        decorator_pattern = r'@\w+'
        self.highlighting_rules.append((decorator_pattern, self.formats["function"]))
        
        # Funciones incorporadas
        builtins = [
            'abs', 'all', 'any', 'ascii', 'bin', 'bool', 'breakpoint', 'bytearray',
            'bytes', 'callable', 'chr', 'classmethod', 'compile', 'complex', 'delattr',
            'dict', 'dir', 'divmod', 'enumerate', 'eval', 'exec', 'filter', 'float',
            'format', 'frozenset', 'getattr', 'globals', 'hasattr', 'hash', 'help',
            'hex', 'id', 'input', 'int', 'isinstance', 'issubclass', 'iter', 'len',
            'list', 'locals', 'map', 'max', 'memoryview', 'min', 'next', 'object',
            'oct', 'open', 'ord', 'pow', 'print', 'property', 'range', 'repr',
            'reversed', 'round', 'set', 'setattr', 'slice', 'sorted', 'staticmethod',
            'str', 'sum', 'super', 'tuple', 'type', 'vars', 'zip'
        ]
        
        for builtin in builtins:
            pattern = fr'\b{builtin}\b(?=\()'
            self.highlighting_rules.append((pattern, self.formats["function"]))
        
        # Strings (comillas simples, dobles, triples)
        string_patterns = [
            r'\"\"\"[\s\S]*?\"\"\"',  # Triple comilla doble
            r"\'\'\'[\s\S]*?\'\'\'",  # Triple comilla simple
            r'"[^"\\]*(\\.[^"\\]*)*"',  # Comilla doble
            r"'[^'\\]*(\\.[^'\\]*)*'"   # Comilla simple
        ]
        
        for pattern in string_patterns:
            self.highlighting_rules.append((pattern, self.formats["string"]))
        
        # Comentarios
        self.highlighting_rules.append((r'#.*', self.formats["comment"]))
        
        # Números
        number_patterns = [
            r'\b\d+\.?\d*([eE][+-]?\d+)?\b',  # Enteros y floats
            r'\b0[xX][0-9a-fA-F]+\b',  # Hexadecimal
            r'\b0[oO][0-7]+\b',  # Octal
            r'\b0[bB][01]+\b'   # Binario
        ]
        
        for pattern in number_patterns:
            self.highlighting_rules.append((pattern, self.formats["number"]))
        
        # Operadores
        operators = r'[+\-*/%=&|^~<>!]'
        self.highlighting_rules.append((operators, self.formats["operator"]))
        
        # Clases (patrón: class NombreClase)
        class_pattern = r'\bclass\s+(\w+)'
        self.highlighting_rules.append((class_pattern, self.formats["class"]))
        
        # Funciones definidas por el usuario (patrón: def nombre_funcion)
        function_pattern = r'\bdef\s+(\w+)'
        self.highlighting_rules.append((function_pattern, self.formats["function"]))
    
    def _setup_javascript_rules(self):
        """Configurar reglas para JavaScript."""
        # Palabras clave de JavaScript
        keywords = [
            'break', 'case', 'catch', 'class', 'const', 'continue', 'debugger',
            'default', 'delete', 'do', 'else', 'export', 'extends', 'finally',
            'for', 'function', 'if', 'import', 'in', 'instanceof', 'new',
            'return', 'super', 'switch', 'this', 'throw', 'try', 'typeof',
            'var', 'void', 'while', 'with', 'yield', 'await', 'async', 'let'
        ]
        
        for keyword in keywords:
            pattern = fr'\b{keyword}\b'
            self.highlighting_rules.append((pattern, self.formats["keyword"]))
        
        # Constantes literales
        literals = ['true', 'false', 'null', 'undefined', 'NaN', 'Infinity']
        
        for literal in literals:
            pattern = fr'\b{literal}\b'
            self.highlighting_rules.append((pattern, self.formats["constant"]))
        
        # Strings
        string_patterns = [
            r'`[\s\S]*?`',  # Template literals
            r'"[^"\\]*(\\.[^"\\]*)*"',  # Comilla doble
            r"'[^'\\]*(\\.[^'\\]*)*'"   # Comilla simple
        ]
        
        for pattern in string_patterns:
            self.highlighting_rules.append((pattern, self.formats["string"]))
        
        # Comentarios
        self.highlighting_rules.append((r'//.*', self.formats["comment"]))
        self.highlighting_rules.append((r'/\*[\s\S]*?\*/', self.formats["comment"]))
        
        # Números
        number_patterns = [
            r'\b\d+\.?\d*([eE][+-]?\d+)?\b',
            r'\b0[xX][0-9a-fA-F]+\b',
            r'\b0[oO][0-7]+\b',
            r'\b0[bB][01]+\b'
        ]
        
        for pattern in number_patterns:
            self.highlighting_rules.append((pattern, self.formats["number"]))
        
        # Expresiones regulares
        regex_pattern = r'/(?![*/])[^/\\]*(\\.[^/\\]*)*/[gimuy]*'
        self.highlighting_rules.append((regex_pattern, self.formats["string"]))
        
        # Funciones (definiciones)
        function_pattern = r'\bfunction\s+(\w+)|\b(\w+)\s*=\s*(?:function|\([^)]*\)\s*=>)'
        self.highlighting_rules.append((function_pattern, self.formats["function"]))
        
        # Clases
        class_pattern = r'\bclass\s+(\w+)'
        self.highlighting_rules.append((class_pattern, self.formats["class"]))
        
        # Operadores
        operators = r'[+\-*/%=&|^~<>!?:]'
        self.highlighting_rules.append((operators, self.formats["operator"]))
    
    def _setup_java_rules(self):
        """Configurar reglas para Java."""
        # Palabras clave de Java
        keywords = [
            'abstract', 'assert', 'boolean', 'break', 'byte', 'case', 'catch',
            'char', 'class', 'const', 'continue', 'default', 'do', 'double',
            'else', 'enum', 'extends', 'final', 'finally', 'float', 'for',
            'goto', 'if', 'implements', 'import', 'instanceof', 'int', 'interface',
            'long', 'native', 'new', 'package', 'private', 'protected', 'public',
            'return', 'short', 'static', 'strictfp', 'super', 'switch',
            'synchronized', 'this', 'throw', 'throws', 'transient', 'try',
            'void', 'volatile', 'while'
        ]
        
        for keyword in keywords:
            pattern = fr'\b{keyword}\b'
            self.highlighting_rules.append((pattern, self.formats["keyword"]))
        
        # Tipos primitivos
        primitives = ['boolean', 'byte', 'char', 'double', 'float', 'int', 'long', 'short']
        
        for primitive in primitives:
            pattern = fr'\b{primitive}\b'
            self.highlighting_rules.append((pattern, self.formats["type"]))
        
        # Literales
        literals = ['true', 'false', 'null']
        
        for literal in literal:
            pattern = fr'\b{literal}\b'
            self.highlighting_rules.append((pattern, self.formats["constant"]))
        
        # Strings
        string_pattern = r'"[^"\\]*(\\.[^"\\]*)*"'
        self.highlighting_rules.append((string_pattern, self.formats["string"]))
        
        # Comentarios
        self.highlighting_rules.append((r'//.*', self.formats["comment"]))
        self.highlighting_rules.append((r'/\*[\s\S]*?\*/', self.formats["comment"]))
        
        # Números
        number_patterns = [
            r'\b\d+\.?\d*([eE][+-]?\d+)?[fFdD]?\b',
            r'\b0[xX][0-9a-fA-F]+[lL]?\b',
            r'\b0[0-7]+[lL]?\b'
        ]
        
        for pattern in number_patterns:
            self.highlighting_rules.append((pattern, self.formats["number"]))
        
        # Anotaciones
        annotation_pattern = r'@\w+'
        self.highlighting_rules.append((annotation_pattern, self.formats["function"]))
        
        # Clases
        class_pattern = r'\bclass\s+(\w+)'
        self.highlighting_rules.append((class_pattern, self.formats["class"]))
        
        # Operadores
        operators = r'[+\-*/%=&|^~<>!]'
        self.highlighting_rules.append((operators, self.formats["operator"]))
    
    def _setup_cpp_rules(self):
        """Configurar reglas para C++."""
        # Palabras clave de C++
        keywords = [
            'alignas', 'alignof', 'and', 'and_eq', 'asm', 'auto', 'bitand',
            'bitor', 'bool', 'break', 'case', 'catch', 'char', 'char8_t',
            'char16_t', 'char32_t', 'class', 'compl', 'concept', 'const',
            'consteval', 'constexpr', 'const_cast', 'continue', 'co_await',
            'co_return', 'co_yield', 'decltype', 'default', 'delete', 'do',
            'double', 'dynamic_cast', 'else', 'enum', 'explicit', 'export',
            'extern', 'false', 'float', 'for', 'friend', 'goto', 'if', 'inline',
            'int', 'long', 'mutable', 'namespace', 'new', 'noexcept', 'not',
            'not_eq', 'nullptr', 'operator', 'or', 'or_eq', 'private', 'protected',
            'public', 'register', 'reinterpret_cast', 'requires', 'return',
            'short', 'signed', 'sizeof', 'static', 'static_assert', 'static_cast',
            'struct', 'switch', 'template', 'this', 'thread_local', 'throw',
            'true', 'try', 'typedef', 'typeid', 'typename', 'union', 'unsigned',
            'using', 'virtual', 'void', 'volatile', 'wchar_t', 'while', 'xor',
            'xor_eq'
        ]
        
        for keyword in keywords:
            pattern = fr'\b{keyword}\b'
            self.highlighting_rules.append((pattern, self.formats["keyword"]))
        
        # Preprocesador
        preprocessor_pattern = r'^\s*#\s*\w+'
        self.highlighting_rules.append((preprocessor_pattern, self.formats["preprocessor"]))
        
        # Strings
        string_patterns = [
            r'L?"[^"\\]*(\\.[^"\\]*)*"',  # Strings normales y wide
            r"L?'[^'\\]*(\\.[^'\\]*)*'"   # Caracteres
        ]
        
        for pattern in string_patterns:
            self.highlighting_rules.append((pattern, self.formats["string"]))
        
        # Comentarios
        self.highlighting_rules.append((r'//.*', self.formats["comment"]))
        self.highlighting_rules.append((r'/\*[\s\S]*?\*/', self.formats["comment"]))
        
        # Números
        number_patterns = [
            r'\b\d+\.?\d*([eE][+-]?\d+)?[fFlL]?\b',
            r'\b0[xX][0-9a-fA-F]+[uUlL]?\b',
            r'\b0[0-7]+[uUlL]?\b'
        ]
        
        for pattern in number_patterns:
            self.highlighting_rules.append((pattern, self.formats["number"]))
        
        # Clases y estructuras
        class_pattern = r'\b(?:class|struct)\s+(\w+)'
        self.highlighting_rules.append((class_pattern, self.formats["class"]))
        
        # Operadores
        operators = r'[+\-*/%=&|^~<>!?:]'
        self.highlighting_rules.append((operators, self.formats["operator"]))
    
    def _setup_html_rules(self):
        """Configurar reglas para HTML."""
        # Etiquetas HTML
        tag_pattern = r'</?\w+[^>]*>'
        self.highlighting_rules.append((tag_pattern, self.formats["tag"]))
        
        # Atributos
        attribute_pattern = r'\b(\w+)='
        self.highlighting_rules.append((attribute_pattern, self.formats["attribute"]))
        
        # Valores de atributos
        value_pattern = r'=\s*["\'][^"\']*["\']'
        self.highlighting_rules.append((value_pattern, self.formats["value"]))
        
        # Comentarios HTML
        comment_pattern = r'<!--[\s\S]*?-->'
        self.highlighting_rules.append((comment_pattern, self.formats["comment"]))
        
        # Entidades HTML
        entity_pattern = r'&[a-zA-Z]+;'
        self.highlighting_rules.append((entity_pattern, self.formats["constant"]))
    
    def _setup_css_rules(self):
        """Configurar reglas para CSS."""
        # Selectores
        selector_pattern = r'[^{}]*\{'
        self.highlighting_rules.append((selector_pattern, self.formats["tag"]))
        
        # Propiedades
        property_pattern = r'\b[\w-]+\s*:'
        self.highlighting_rules.append((property_pattern, self.formats["attribute"]))
        
        # Valores
        value_pattern = r':[^;]*'
        self.highlighting_rules.append((value_pattern, self.formats["value"]))
        
        # Comentarios
        self.highlighting_rules.append((r'/\*[\s\S]*?\*/', self.formats["comment"]))
        
        # Unidades y colores
        unit_pattern = r'\b\d+(?:px|em|rem|%|vh|vw|vmin|vmax)\b'
        self.highlighting_rules.append((unit_pattern, self.formats["number"]))
        
        color_pattern = r'#[0-9a-fA-F]{3,6}\b|\b(?:rgb|hsl|rgba|hsla)\([^)]+\)'
        self.highlighting_rules.append((color_pattern, self.formats["string"]))
    
    def _setup_sql_rules(self):
        """Configurar reglas para SQL."""
        # Palabras clave SQL
        keywords = [
            'SELECT', 'FROM', 'WHERE', 'INSERT', 'UPDATE', 'DELETE', 'CREATE',
            'DROP', 'ALTER', 'TABLE', 'VIEW', 'INDEX', 'TRIGGER', 'PROCEDURE',
            'FUNCTION', 'DATABASE', 'SCHEMA', 'GRANT', 'REVOKE', 'COMMIT',
            'ROLLBACK', 'SAVEPOINT', 'SET', 'DECLARE', 'EXECUTE', 'BEGIN',
            'END', 'IF', 'ELSE', 'WHILE', 'LOOP', 'CASE', 'WHEN', 'THEN',
            'ELSE', 'AND', 'OR', 'NOT', 'IN', 'BETWEEN', 'LIKE', 'IS', 'NULL',
            'TRUE', 'FALSE', 'UNION', 'INTERSECT', 'EXCEPT', 'JOIN', 'INNER',
            'LEFT', 'RIGHT', 'FULL', 'OUTER', 'ON', 'GROUP', 'BY', 'HAVING',
            'ORDER', 'ASC', 'DESC', 'LIMIT', 'OFFSET', 'DISTINCT', 'ALL',
            'ANY', 'EXISTS', 'UNIQUE', 'PRIMARY', 'KEY', 'FOREIGN', 'REFERENCES',
            'CHECK', 'DEFAULT', 'CONSTRAINT', 'VALUES', 'INTO', 'AS', 'WITH'
        ]
        
        for keyword in keywords:
            pattern = fr'\b{keyword}\b'
            self.highlighting_rules.append((pattern, self.formats["keyword"]))
        
        # Funciones SQL
        functions = [
            'COUNT', 'SUM', 'AVG', 'MIN', 'MAX', 'ABS', 'ROUND', 'CEIL', 'FLOOR',
            'UPPER', 'LOWER', 'TRIM', 'LTRIM', 'RTRIM', 'SUBSTR', 'LENGTH',
            'REPLACE', 'CONCAT', 'COALESCE', 'NULLIF', 'CAST', 'CONVERT',
            'DATE', 'TIME', 'DATETIME', 'YEAR', 'MONTH', 'DAY', 'HOUR', 'MINUTE',
            'SECOND', 'NOW', 'CURRENT_DATE', 'CURRENT_TIME', 'CURRENT_TIMESTAMP'
        ]
        
        for function in functions:
            pattern = fr'\b{function}\b(?=\()'
            self.highlighting_rules.append((pattern, self.formats["function"]))
        
        # Strings
        string_pattern = r"'[^'\\]*(\\.[^'\\]*)*'"
        self.highlighting_rules.append((string_pattern, self.formats["string"]))
        
        # Números
        number_pattern = r'\b\d+\.?\d*\b'
        self.highlighting_rules.append((number_pattern, self.formats["number"]))
        
        # Comentarios
        self.highlighting_rules.append((r'--.*', self.formats["comment"]))
        self.highlighting_rules.append((r'/\*[\s\S]*?\*/', self.formats["comment"]))
    
    def _setup_json_rules(self):
        """Configurar reglas para JSON."""
        # Strings (claves y valores)
        string_pattern = r'"[^"\\]*(\\.[^"\\]*)*"'
        self.highlighting_rules.append((string_pattern, self.formats["string"]))
        
        # Números
        number_pattern = r'\b\d+\.?\d*\b'
        self.highlighting_rules.append((number_pattern, self.formats["number"]))
        
        # Constantes
        constants = ['true', 'false', 'null']
        
        for constant in constants:
            pattern = fr'\b{constant}\b'
            self.highlighting_rules.append((pattern, self.formats["constant"]))
        
        # Separadores
        separators = r'[{}[\],:]'
        self.highlighting_rules.append((separators, self.formats["operator"]))
    
    def _setup_yaml_rules(self):
        """Configurar reglas para YAML."""
        # Claves
        key_pattern = r'^\s*\w+:(?=\s|$)'
        self.highlighting_rules.append((key_pattern, self.formats["attribute"]))
        
        # Strings
        string_patterns = [
            r'"[^"\\]*(\\.[^"\\]*)*"',
            r"'[^'\\]*(\\.[^'\\]*)*'"
        ]
        
        for pattern in string_patterns:
            self.highlighting_rules.append((pattern, self.formats["string"]))
        
        # Números
        number_pattern = r'\b\d+\.?\d*\b'
        self.highlighting_rules.append((number_pattern, self.formats["number"]))
        
        # Constantes
        constants = ['true', 'false', 'null', 'yes', 'no', 'on', 'off']
        
        for constant in constants:
            pattern = fr'\b{constant}\b'
            self.highlighting_rules.append((pattern, self.formats["constant"]))
        
        # Comentarios
        self.highlighting_rules.append((r'#.*', self.formats["comment"]))
        
        # Indicadores especiales
        indicators = r'[&*!|>]'
        self.highlighting_rules.append((indicators, self.formats["operator"]))
    
    def _setup_xml_rules(self):
        """Configurar reglas para XML."""
        # Etiquetas
        tag_pattern = r'</?\w+[^>]*>'
        self.highlighting_rules.append((tag_pattern, self.formats["tag"]))
        
        # Atributos
        attribute_pattern = r'\b\w+='
        self.highlighting_rules.append((attribute_pattern, self.formats["attribute"]))
        
        # Valores de atributos
        value_pattern = r'=\s*"[^"]*"'
        self.highlighting_rules.append((value_pattern, self.formats["value"]))
        
        # Comentarios
        comment_pattern = r'<!--[\s\S]*?-->'
        self.highlighting_rules.append((comment_pattern, self.formats["comment"]))
        
        # Instrucciones de procesamiento
        pi_pattern = r'<\?[\s\S]*?\?>'
        self.highlighting_rules.append((pi_pattern, self.formats["preprocessor"]))
    
    def _setup_markdown_rules(self):
        """Configurar reglas para Markdown."""
        # Encabezados
        header_pattern = r'^#{1,6}\s.*'
        self.highlighting_rules.append((header_pattern, self.formats["keyword"]))
        
        # Negrita y cursiva
        emphasis_pattern = r'\*\*.*?\*\*|__.*?__|\*.*?\*|_.*?_'
        self.highlighting_rules.append((emphasis_pattern, self.formats["string"]))
        
        # Código en línea
        inline_code_pattern = r'`[^`]*`'
        self.highlighting_rules.append((inline_code_pattern, self.formats["function"]))
        
        # Bloques de código
        code_block_pattern = r'```[\s\S]*?```'
        self.highlighting_rules.append((code_block_pattern, self.formats["function"]))
        
        # Enlaces
        link_pattern = r'\[.*?\]\(.*?\)'
        self.highlighting_rules.append((link_pattern, self.formats["constant"]))
        
        # Listas
        list_pattern = r'^[\s]*[-*+]\s+|^[\s]*\d+\.\s+'
        self.highlighting_rules.append((list_pattern, self.formats["operator"]))
        
        # Citas
        blockquote_pattern = r'^>.*'
        self.highlighting_rules.append((blockquote_pattern, self.formats["comment"]))
    
    def _setup_bash_rules(self):
        """Configurar reglas para Bash/Shell."""
        # Palabras clave de shell
        keywords = [
            'if', 'then', 'else', 'elif', 'fi', 'case', 'esac', 'for', 'in',
            'while', 'do', 'done', 'until', 'function', 'select', 'time'
        ]
        
        for keyword in keywords:
            pattern = fr'\b{keyword}\b'
            self.highlighting_rules.append((pattern, self.formats["keyword"]))
        
        # Comandos incorporados
        builtins = [
            'alias', 'bg', 'bind', 'break', 'builtin', 'caller', 'cd', 'command',
            'compgen', 'complete', 'continue', 'declare', 'dirs', 'disown', 'echo',
            'enable', 'eval', 'exec', 'exit', 'export', 'false', 'fc', 'fg',
            'getopts', 'hash', 'help', 'history', 'jobs', 'kill', 'let', 'local',
            'logout', 'mapfile', 'popd', 'printf', 'pushd', 'pwd', 'read',
            'readarray', 'readonly', 'return', 'set', 'shift', 'shopt', 'source',
            'suspend', 'test', 'times', 'trap', 'true', 'type', 'typeset',
            'ulimit', 'umask', 'unalias', 'unset', 'wait'
        ]
        
        for builtin in builtins:
            pattern = fr'\b{builtin}\b'
            self.highlighting_rules.append((pattern, self.formats["function"]))
        
        # Variables
        variable_pattern = r'\$\w+|\${\w+}'
        self.highlighting_rules.append((variable_pattern, self.formats["variable"]))
        
        # Strings
        string_patterns = [
            r'"[^"\\]*(\\.[^"\\]*)*"',
            r"'[^'\\]*(\\.[^'\\]*)*'"
        ]
        
        for pattern in string_patterns:
            self.highlighting_rules.append((pattern, self.formats["string"]))
        
        # Comentarios
        self.highlighting_rules.append((r'#.*', self.formats["comment"]))
        
        # Números
        number_pattern = r'\b\d+\b'
        self.highlighting_rules.append((number_pattern, self.formats["number"]))
        
        # Operadores
        operators = r'[|&;<>]'
        self.highlighting_rules.append((operators, self.formats["operator"]))
        
        # Redirecciones
        redirect_pattern = r'[0-9]*[<>][>&]?[0-9]*'
        self.highlighting_rules.append((redirect_pattern, self.formats["operator"]))
    
    def highlightBlock(self, text: str):
        """Aplicar resaltado de sintaxis a un bloque de texto."""
        for pattern, format in self.highlighting_rules:
            for match in re.finditer(pattern, text):
                start = match.start()
                length = match.end() - start
                self.setFormat(start, length, format)
    
    def setLanguage(self, language: Language):
        """Cambiar el lenguaje de resaltado."""
        self.language = language
        self._setup_rules()
        self.rehighlight()
    
    def detectLanguage(self, text: str) -> Language:
        """Detectar lenguaje automáticamente basado en el contenido."""
        # Buscar patrones específicos de cada lenguaje
        if re.search(r'^\s*import\s+|^\s*def\s+|^\s*class\s+', text, re.MULTILINE):
            return Language.PYTHON
        elif re.search(r'^\s*function\s+|^\s*const\s+|^\s*let\s+|^\s*var\s+', text, re.MULTILINE):
            return Language.JAVASCRIPT
        elif re.search(r'^\s*public\s+class|^\s*import\s+java\.', text, re.MULTILINE):
            return Language.JAVA
        elif re.search(r'^\s*#include|^\s*using\s+namespace', text, re.MULTILINE):
            return Language.CPP
        elif re.search(r'<\s*html|<\s*body|<\s*div', text, re.IGNORECASE):
            return Language.HTML
        elif re.search(r'^\s*SELECT|^\s*INSERT|^\s*UPDATE', text, re.IGNORECASE):
            return Language.SQL
        elif re.search(r'^\s*\{|\}\s*$|"\w+"\s*:', text):
            return Language.JSON
        elif re.search(r'^\s*---|^\w+:\s*\w', text):
            return Language.YAML
        elif re.search(r'^\s*#|^\s*echo\s+|^\s*cd\s+', text):
            return Language.BASH
        else:
            return Language.PLAIN_TEXT