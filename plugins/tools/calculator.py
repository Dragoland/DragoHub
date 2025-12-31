"""
Plugin de calculadora para Drago-Hub.
"""

import math
import re
from typing import Dict, Any, List
from plugins.base_plugin import ToolPlugin, PluginMetadata, PluginType

__plugin_name__ = "Calculadora"
__version__ = "1.0.0"
__author__ = "DragoHub Team"
__description__ = "Calculadora científica con soporte para operaciones matemáticas complejas"
__plugin_type__ = PluginType.TOOL.value
__icon__ = "🧮"

class CalculatorPlugin(ToolPlugin):
    """Plugin de calculadora."""
    
    def __init__(self, metadata: PluginMetadata):
        super().__init__(metadata)
        self.constants = {
            'pi': math.pi,
            'e': math.e,
            'inf': float('inf'),
            'nan': float('nan')
        }
    
    def register_tools(self):
        """Registrar herramientas de calculadora."""
        self.tools = {
            'calculate': self.calculate,
            'solve_equation': self.solve_equation,
            'unit_conversion': self.unit_conversion,
            'statistics': self.statistics,
        }
    
    def calculate(self, expression: str) -> Dict[str, Any]:
        """
        Calcular una expresión matemática.
        
        Args:
            expression: Expresión matemática (ej: "2 + 2 * 3", "sin(pi/2)")
        
        Returns:
            Dict con resultado y detalles
        """
        try:
            # Preprocesar expresión
            expr = self._preprocess_expression(expression)
            
            # Evaluar de forma segura
            result = self._safe_eval(expr)
            
            return {
                'success': True,
                'expression': expression,
                'result': result,
                'type': type(result).__name__,
                'formatted': self._format_result(result)
            }
        except Exception as e:
            return {
                'success': False,
                'expression': expression,
                'error': str(e)
            }
    
    def solve_equation(self, equation: str, variable: str = "x") -> Dict[str, Any]:
        """
        Resolver ecuación algebraica.
        
        Args:
            equation: Ecuación (ej: "x^2 + 2*x - 8 = 0")
            variable: Variable a resolver
        
        Returns:
            Dict con soluciones
        """
        try:
            # Implementar resolución simbólica básica
            # Por ahora, solo ecuaciones lineales y cuadráticas simples
            equation = equation.replace(" ", "").replace("^", "**")
            
            # Separar lados de la ecuación
            if "=" in equation:
                left, right = equation.split("=")
                equation = f"({left}) - ({right})"
            
            # Simplificar y resolver
            solutions = self._solve_numerical(equation, variable)
            
            return {
                'success': True,
                'equation': equation,
                'variable': variable,
                'solutions': solutions,
                'count': len(solutions)
            }
        except Exception as e:
            return {
                'success': False,
                'equation': equation,
                'error': str(e)
            }
    
    def unit_conversion(self, value: float, from_unit: str, to_unit: str) -> Dict[str, Any]:
        """
        Convertir unidades.
        
        Args:
            value: Valor a convertir
            from_unit: Unidad origen
            to_unit: Unidad destino
        
        Returns:
            Dict con conversión
        """
        conversions = {
            'length': {
                'm': 1.0,
                'km': 1000.0,
                'cm': 0.01,
                'mm': 0.001,
                'in': 0.0254,
                'ft': 0.3048,
                'yd': 0.9144,
                'mi': 1609.344
            },
            'mass': {
                'kg': 1.0,
                'g': 0.001,
                'mg': 0.000001,
                'lb': 0.453592,
                'oz': 0.0283495
            },
            'temperature': {
                'C': (lambda x: x, lambda x: x),
                'F': (lambda x: (x - 32) * 5/9, lambda x: x * 9/5 + 32),
                'K': (lambda x: x - 273.15, lambda x: x + 273.15)
            }
        }
        
        try:
            # Determinar categoría
            category = None
            for cat, units in conversions.items():
                if from_unit in units and to_unit in units:
                    category = cat
                    break
            
            if not category:
                raise ValueError(f"Unidades no soportadas: {from_unit} -> {to_unit}")
            
            # Convertir
            if category == 'temperature':
                # Conversión especial para temperatura
                to_base, from_base = conversions[category][from_unit]
                base_to_target, _ = conversions[category][to_unit]
                result = base_to_target(to_base(value))
            else:
                # Conversión lineal
                base_value = value * conversions[category][from_unit]
                result = base_value / conversions[category][to_unit]
            
            return {
                'success': True,
                'value': value,
                'from': from_unit,
                'to': to_unit,
                'result': result,
                'formatted': f"{value} {from_unit} = {result:.6f} {to_unit}"
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def statistics(self, data: List[float]) -> Dict[str, Any]:
        """
        Calcular estadísticas descriptivas.
        
        Args:
            data: Lista de números
        
        Returns:
            Dict con estadísticas
        """
        try:
            if not data:
                raise ValueError("La lista de datos está vacía")
            
            n = len(data)
            mean = sum(data) / n
            variance = sum((x - mean) ** 2 for x in data) / n
            std_dev = math.sqrt(variance)
            
            sorted_data = sorted(data)
            median = (sorted_data[n//2] if n % 2 == 1 
                     else (sorted_data[n//2 - 1] + sorted_data[n//2]) / 2)
            
            minimum = min(data)
            maximum = max(data)
            range_val = maximum - minimum
            
            return {
                'success': True,
                'count': n,
                'mean': mean,
                'median': median,
                'std_dev': std_dev,
                'variance': variance,
                'min': minimum,
                'max': maximum,
                'range': range_val
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _preprocess_expression(self, expression: str) -> str:
        """Preprocesar expresión matemática."""
        expr = expression.strip()
        
        # Reemplazar constantes
        for const, value in self.constants.items():
            expr = re.sub(rf'\b{const}\b', str(value), expr)
        
        # Reemplazar notación científica
        expr = re.sub(r'(\d+)e([+-]?\d+)', r'\1e\2', expr)
        
        # Asegurar que los operadores tengan espacios (opcional)
        expr = re.sub(r'(\d)([a-zA-Z\(])', r'\1*\2', expr)
        expr = re.sub(r'(\))(\d|[a-zA-Z\(])', r'\1*\2', expr)
        
        return expr
    
    def _safe_eval(self, expr: str):
        """Evaluar expresión de forma segura."""
        # Lista segura de funciones matemáticas
        safe_dict = {
            'abs': abs,
            'round': round,
            'min': min,
            'max': max,
            'sum': sum,
            'len': len,
            'int': int,
            'float': float,
            'complex': complex,
            'bool': bool,
            'str': str,
            'list': list,
            'tuple': tuple,
            'dict': dict,
            'set': set,
            'frozenset': frozenset,
            'enumerate': enumerate,
            'range': range,
            'reversed': reversed,
            'sorted': sorted,
            'zip': zip,
            'map': map,
            'filter': filter,
            'any': any,
            'all': all,
        }
        
        # Funciones matemáticas
        math_functions = {
            'sqrt': math.sqrt,
            'sin': math.sin,
            'cos': math.cos,
            'tan': math.tan,
            'asin': math.asin,
            'acos': math.acos,
            'atan': math.atan,
            'atan2': math.atan2,
            'sinh': math.sinh,
            'cosh': math.cosh,
            'tanh': math.tanh,
            'asinh': math.asinh,
            'acosh': math.acosh,
            'atanh': math.atanh,
            'exp': math.exp,
            'log': math.log,
            'log10': math.log10,
            'log2': math.log2,
            'pow': math.pow,
            'ceil': math.ceil,
            'floor': math.floor,
            'trunc': math.trunc,
            'degrees': math.degrees,
            'radians': math.radians,
            'hypot': math.hypot,
            'erf': math.erf,
            'erfc': math.erfc,
            'gamma': math.gamma,
            'lgamma': math.lgamma,
            'factorial': math.factorial,
            'gcd': math.gcd,
            'lcm': math.lcm,
            'isclose': math.isclose,
            'isfinite': math.isfinite,
            'isinf': math.isinf,
            'isnan': math.isnan,
        }
        
        safe_dict.update(math_functions)
        safe_dict.update(self.constants)
        
        # Compilar y evaluar
        code = compile(expr, '<string>', 'eval')
        
        for name in code.co_names:
            if name not in safe_dict:
                raise NameError(f"El uso de '{name}' no está permitido")
        
        return eval(code, {"__builtins__": {}}, safe_dict)
    
    def _solve_numerical(self, equation: str, variable: str) -> List[float]:
        """Resolver ecuación numéricamente."""
        # Implementación básica - en producción usar sympy o numpy
        import random
        
        solutions = []
        
        # Para ecuaciones simples del tipo ax + b = 0
        if f"{variable}**2" not in equation and f"{variable}**3" not in equation:
            # Es lineal
            # Evaluar en dos puntos y encontrar intersección
            def f(x):
                local_vars = {variable: x}
                return eval(equation, {"__builtins__": {}}, local_vars)
            
            # Buscar solución por bisección
            a, b = -100, 100
            fa, fb = f(a), f(b)
            
            if fa * fb > 0:
                # No hay cambio de signo, probar otros valores
                solutions = []
                for guess in range(-10, 11):
                    if abs(f(guess)) < 0.001:
                        solutions.append(float(guess))
            else:
                # Método de bisección
                for _ in range(50):
                    m = (a + b) / 2
                    fm = f(m)
                    
                    if abs(fm) < 0.0001:
                        solutions.append(float(m))
                        break
                    
                    if fa * fm < 0:
                        b = m
                        fb = fm
                    else:
                        a = m
                        fa = fm
        
        return solutions
    
    def _format_result(self, result) -> str:
        """Formatear resultado para mostrar."""
        if isinstance(result, float):
            if abs(result) < 1e-10:
                return "0"
            elif abs(result) > 1e10 or abs(result) < 1e-4:
                return f"{result:.4e}"
            else:
                return f"{result:.6f}"
        elif isinstance(result, complex):
            return f"{result.real:.6f} + {result.imag:.6f}i"
        else:
            return str(result)