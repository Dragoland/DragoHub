#!/usr/bin/env python3
"""
FileSystemTool - Herramienta MCP para operaciones de sistema de archivos
"""

import os
import shutil
import json
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
import mimetypes
import stat

from mcp.types import Tool, TextContent

class FileSystemTool:
    """Herramienta para operaciones de sistema de archivos"""
    
    def __init__(self, base_path: Optional[str] = None):
        self.base_path = Path(base_path or os.getcwd()).resolve()
        self.allowed_extensions = None  # None = todas permitidas
        self.max_file_size = 100 * 1024 * 1024  # 100MB
        
    def get_tools(self) -> List[Tool]:
        """Obtener herramientas disponibles"""
        return [
            Tool(
                name="list_files",
                description="Listar archivos y directorios",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Ruta a listar (relativa al directorio base)"
                        },
                        "recursive": {
                            "type": "boolean",
                            "description": "Listar recursivamente"
                        },
                        "show_hidden": {
                            "type": "boolean",
                            "description": "Mostrar archivos ocultos"
                        }
                    }
                }
            ),
            Tool(
                name="read_file",
                description="Leer contenido de archivo",
                inputSchema={
                    "type": "object",
                    "required": ["path"],
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Ruta del archivo a leer"
                        },
                        "encoding": {
                            "type": "string",
                            "description": "Codificación del archivo",
                            "default": "utf-8"
                        },
                        "max_lines": {
                            "type": "integer",
                            "description": "Número máximo de líneas a leer"
                        }
                    }
                }
            ),
            Tool(
                name="write_file",
                description="Escribir contenido a archivo",
                inputSchema={
                    "type": "object",
                    "required": ["path", "content"],
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Ruta del archivo a escribir"
                        },
                        "content": {
                            "type": "string",
                            "description": "Contenido a escribir"
                        },
                        "mode": {
                            "type": "string",
                            "description": "Modo de escritura (append o write)",
                            "enum": ["append", "write"],
                            "default": "write"
                        },
                        "encoding": {
                            "type": "string",
                            "description": "Codificación del archivo",
                            "default": "utf-8"
                        }
                    }
                }
            ),
            Tool(
                name="create_directory",
                description="Crear directorio",
                inputSchema={
                    "type": "object",
                    "required": ["path"],
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Ruta del directorio a crear"
                        },
                        "parents": {
                            "type": "boolean",
                            "description": "Crear directorios padres si no existen",
                            "default": True
                        }
                    }
                }
            ),
            Tool(
                name="delete_path",
                description="Eliminar archivo o directorio",
                inputSchema={
                    "type": "object",
                    "required": ["path"],
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Ruta a eliminar"
                        },
                        "recursive": {
                            "type": "boolean",
                            "description": "Eliminar recursivamente (para directorios)",
                            "default": False
                        }
                    }
                }
            ),
            Tool(
                name="move_path",
                description="Mover/renombrar archivo o directorio",
                inputSchema={
                    "type": "object",
                    "required": ["source", "destination"],
                    "properties": {
                        "source": {
                            "type": "string",
                            "description": "Ruta de origen"
                        },
                        "destination": {
                            "type": "string",
                            "description": "Ruta de destino"
                        }
                    }
                }
            ),
            Tool(
                name="copy_path",
                description="Copiar archivo o directorio",
                inputSchema={
                    "type": "object",
                    "required": ["source", "destination"],
                    "properties": {
                        "source": {
                            "type": "string",
                            "description": "Ruta de origen"
                        },
                        "destination": {
                            "type": "string",
                            "description": "Ruta de destino"
                        },
                        "recursive": {
                            "type": "boolean",
                            "description": "Copiar recursivamente (para directorios)",
                            "default": True
                        }
                    }
                }
            ),
            Tool(
                name="get_file_info",
                description="Obtener información de archivo o directorio",
                inputSchema={
                    "type": "object",
                    "required": ["path"],
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Ruta a analizar"
                        }
                    }
                }
            ),
            Tool(
                name="search_files",
                description="Buscar archivos por nombre o contenido",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "pattern": {
                            "type": "string",
                            "description": "Patrón de búsqueda (glob o regex)"
                        },
                        "search_type": {
                            "type": "string",
                            "description": "Tipo de búsqueda",
                            "enum": ["name", "content", "both"],
                            "default": "name"
                        },
                        "recursive": {
                            "type": "boolean",
                            "description": "Buscar recursivamente",
                            "default": True
                        },
                        "case_sensitive": {
                            "type": "boolean",
                            "description": "Búsqueda sensible a mayúsculas",
                            "default": False
                        }
                    }
                }
            ),
            Tool(
                name="calculate_hash",
                description="Calcular hash de archivo",
                inputSchema={
                    "type": "object",
                    "required": ["path"],
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Ruta del archivo"
                        },
                        "algorithm": {
                            "type": "string",
                            "description": "Algoritmo de hash",
                            "enum": ["md5", "sha1", "sha256", "sha512"],
                            "default": "sha256"
                        }
                    }
                }
            )
        ]
        
    async def handle_tool_call(self, tool_name: str, arguments: Dict) -> List[Any]:
        """Manejar llamada a herramienta"""
        handler = getattr(self, f"handle_{tool_name}", None)
        if not handler:
            raise ValueError(f"Herramienta no encontrada: {tool_name}")
            
        # Validar seguridad de ruta
        if "path" in arguments:
            arguments["path"] = self._secure_path(arguments["path"])
        if "source" in arguments:
            arguments["source"] = self._secure_path(arguments["source"])
        if "destination" in arguments:
            arguments["destination"] = self._secure_path(arguments["destination"])
            
        return await handler(arguments)
        
    def _secure_path(self, path: str) -> Path:
        """Asegurar que la ruta esté dentro del directorio base"""
        # Convertir a Path y hacer absoluta
        if not path:
            return self.base_path
            
        path_obj = Path(path)
        
        # Si es relativa, unir con base_path
        if not path_obj.is_absolute():
            path_obj = self.base_path / path_obj
            
        # Resolver para remover '..' y symlinks
        try:
            resolved = path_obj.resolve()
        except:
            resolved = path_obj
            
        # Verificar que esté dentro de base_path
        try:
            resolved.relative_to(self.base_path)
        except ValueError:
            raise PermissionError(f"Ruta fuera del directorio base: {resolved}")
            
        return resolved
        
    async def handle_list_files(self, args: Dict) -> List[Any]:
        """Listar archivos y directorios"""
        path = args.get("path", ".")
        recursive = args.get("recursive", False)
        show_hidden = args.get("show_hidden", False)
        
        target_path = self._secure_path(path)
        
        if not target_path.exists():
            return [TextContent(type="text", text=f"Ruta no existe: {target_path}")]
            
        if not target_path.is_dir():
            return [TextContent(type="text", text=f"No es un directorio: {target_path}")]
            
        files = []
        
        if recursive:
            for file_path in target_path.rglob("*"):
                if not show_hidden and file_path.name.startswith('.'):
                    continue
                files.append(self._get_file_info_dict(file_path))
        else:
            for file_path in target_path.iterdir():
                if not show_hidden and file_path.name.startswith('.'):
                    continue
                files.append(self._get_file_info_dict(file_path))
                
        # Ordenar: directorios primero, luego por nombre
        files.sort(key=lambda x: (not x["is_directory"], x["name"].lower()))
        
        result_text = f"Archivos en {target_path.relative_to(self.base_path)}:\n\n"
        for file_info in files:
            icon = "📁" if file_info["is_directory"] else "📄"
            size = self._format_size(file_info["size"])
            result_text += f"{icon} {file_info['name']} ({size})\n"
            
        return [TextContent(type="text", text=result_text)]
        
    async def handle_read_file(self, args: Dict) -> List[Any]:
        """Leer contenido de archivo"""
        path = args["path"]
        encoding = args.get("encoding", "utf-8")
        max_lines = args.get("max_lines")
        
        target_path = self._secure_path(path)
        
        if not target_path.exists():
            return [TextContent(type="text", text=f"Archivo no existe: {target_path}")]
            
        if not target_path.is_file():
            return [TextContent(type="text", text=f"No es un archivo: {target_path}")]
            
        # Verificar tamaño
        file_size = target_path.stat().st_size
        if file_size > self.max_file_size:
            return [TextContent(
                type="text", 
                text=f"Archivo demasiado grande: {self._format_size(file_size)} (límite: {self._format_size(self.max_file_size)})"
            )]
            
        try:
            with open(target_path, 'r', encoding=encoding) as f:
                if max_lines:
                    lines = []
                    for i, line in enumerate(f):
                        if i >= max_lines:
                            lines.append(f"... (mostrando {max_lines} de {i+1} líneas)")
                            break
                        lines.append(line.rstrip())
                    content = '\n'.join(lines)
                else:
                    content = f.read()
                    
            # Limitar tamaño de salida
            if len(content) > 10000:
                content = content[:10000] + f"\n\n... (mostrando primeros 10000 de {len(content)} caracteres)"
                
            return [TextContent(type="text", text=content)]
            
        except UnicodeDecodeError:
            return [TextContent(type="text", text="No se puede leer como texto (archivo binario)")]
        except Exception as e:
            return [TextContent(type="text", text=f"Error leyendo archivo: {e}")]
            
    async def handle_write_file(self, args: Dict) -> List[Any]:
        """Escribir contenido a archivo"""
        path = args["path"]
        content = args["content"]
        mode = args.get("mode", "write")
        encoding = args.get("encoding", "utf-8")
        
        target_path = self._secure_path(path)
        
        # Verificar si es directorio
        if target_path.exists() and target_path.is_dir():
            return [TextContent(type="text", text=f"Es un directorio: {target_path}")]
            
        # Crear directorios padres si es necesario
        target_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            write_mode = 'a' if mode == "append" else 'w'
            with open(target_path, write_mode, encoding=encoding) as f:
                f.write(content)
                
            return [TextContent(type="text", text=f"Archivo escrito: {target_path}")]
            
        except Exception as e:
            return [TextContent(type="text", text=f"Error escribiendo archivo: {e}")]
            
    async def handle_create_directory(self, args: Dict) -> List[Any]:
        """Crear directorio"""
        path = args["path"]
        parents = args.get("parents", True)
        
        target_path = self._secure_path(path)
        
        if target_path.exists():
            return [TextContent(type="text", text=f"La ruta ya existe: {target_path}")]
            
        try:
            target_path.mkdir(parents=parents)
            return [TextContent(type="text", text=f"Directorio creado: {target_path}")]
        except Exception as e:
            return [TextContent(type="text", text=f"Error creando directorio: {e}")]
            
    async def handle_delete_path(self, args: Dict) -> List[Any]:
        """Eliminar archivo o directorio"""
        path = args["path"]
        recursive = args.get("recursive", False)
        
        target_path = self._secure_path(path)
        
        if not target_path.exists():
            return [TextContent(type="text", text=f"Ruta no existe: {target_path}")]
            
        # Verificar que no sea el directorio base
        if target_path == self.base_path:
            return [TextContent(type="text", text="No se puede eliminar el directorio base")]
            
        try:
            if target_path.is_file():
                target_path.unlink()
                return [TextContent(type="text", text=f"Archivo eliminado: {target_path}")]
            elif target_path.is_dir():
                if recursive:
                    shutil.rmtree(target_path)
                    return [TextContent(type="text", text=f"Directorio eliminado recursivamente: {target_path}")]
                else:
                    # Verificar que esté vacío
                    if any(target_path.iterdir()):
                        return [TextContent(type="text", text=f"Directorio no vacío. Usa recursive=true para eliminar recursivamente")]
                    target_path.rmdir()
                    return [TextContent(type="text", text=f"Directorio eliminado: {target_path}")]
            else:
                return [TextContent(type="text", text=f"Tipo de ruta desconocido: {target_path}")]
                
        except Exception as e:
            return [TextContent(type="text", text=f"Error eliminando ruta: {e}")]
            
    async def handle_move_path(self, args: Dict) -> List[Any]:
        """Mover/renombrar archivo o directorio"""
        source = args["source"]
        destination = args["destination"]
        
        source_path = self._secure_path(source)
        dest_path = self._secure_path(destination)
        
        if not source_path.exists():
            return [TextContent(type="text", text=f"Ruta de origen no existe: {source_path}")]
            
        # Verificar que destino no exista o sea el mismo
        if dest_path.exists():
            return [TextContent(type="text", text=f"Ruta de destino ya existe: {dest_path}")]
            
        try:
            source_path.rename(dest_path)
            return [TextContent(type="text", text=f"Movido {source_path} a {dest_path}")]
        except Exception as e:
            return [TextContent(type="text", text=f"Error moviendo ruta: {e}")]
            
    async def handle_copy_path(self, args: Dict) -> List[Any]:
        """Copiar archivo o directorio"""
        source = args["source"]
        destination = args["destination"]
        recursive = args.get("recursive", True)
        
        source_path = self._secure_path(source)
        dest_path = self._secure_path(destination)
        
        if not source_path.exists():
            return [TextContent(type="text", text=f"Ruta de origen no existe: {source_path}")]
            
        try:
            if source_path.is_file():
                shutil.copy2(source_path, dest_path)
                return [TextContent(type="text", text=f"Archivo copiado a {dest_path}")]
            elif source_path.is_dir():
                if recursive:
                    shutil.copytree(source_path, dest_path)
                    return [TextContent(type="text", text=f"Directorio copiado recursivamente a {dest_path}")]
                else:
                    # Crear directorio vacío
                    dest_path.mkdir(parents=True, exist_ok=True)
                    return [TextContent(type="text", text=f"Directorio vacío creado en {dest_path}")]
            else:
                return [TextContent(type="text", text=f"Tipo de ruta desconocido: {source_path}")]
                
        except Exception as e:
            return [TextContent(type="text", text=f"Error copiando ruta: {e}")]
            
    async def handle_get_file_info(self, args: Dict) -> List[Any]:
        """Obtener información de archivo o directorio"""
        path = args["path"]
        
        target_path = self._secure_path(path)
        
        if not target_path.exists():
            return [TextContent(type="text", text=f"Ruta no existe: {target_path}")]
            
        info = self._get_file_info_dict(target_path, detailed=True)
        
        # Formatear información
        result_text = f"Información de: {target_path.relative_to(self.base_path)}\n\n"
        
        result_text += f"Nombre: {info['name']}\n"
        result_text += f"Tipo: {'Directorio' if info['is_directory'] else 'Archivo'}\n"
        result_text += f"Tamaño: {self._format_size(info['size'])}\n"
        result_text += f"Ruta absoluta: {info['absolute_path']}\n"
        result_text += f"Ruta relativa: {info['relative_path']}\n"
        result_text += f"Creado: {info['created']}\n"
        result_text += f"Modificado: {info['modified']}\n"
        result_text += f"Acceso: {info['accessed']}\n"
        
        if not info['is_directory']:
            result_text += f"Extensión: {info['extension']}\n"
            result_text += f"Tipo MIME: {info['mime_type']}\n"
            result_text += f"Permisos: {info['permissions']}\n"
            
        return [TextContent(type="text", text=result_text)]
        
    async def handle_search_files(self, args: Dict) -> List[Any]:
        """Buscar archivos por nombre o contenido"""
        pattern = args.get("pattern", "*")
        search_type = args.get("search_type", "name")
        recursive = args.get("recursive", True)
        case_sensitive = args.get("case_sensitive", False)
        
        import re
        
        # Convertir pattern glob a regex si es necesario
        if '*' in pattern or '?' in pattern:
            # Simple conversión glob a regex
            regex_pattern = re.escape(pattern)
            regex_pattern = regex_pattern.replace('\\*', '.*').replace('\\?', '.')
            regex_pattern = f"^{regex_pattern}$"
        else:
            regex_pattern = f".*{re.escape(pattern)}.*"
            
        if not case_sensitive:
            regex_pattern = f"(?i){regex_pattern}"
            
        compiled_pattern = re.compile(regex_pattern)
        
        matches = []
        
        if recursive:
            walk_iter = self.base_path.rglob("*")
        else:
            walk_iter = self.base_path.glob("*")
            
        for file_path in walk_iter:
            # Saltar directorios si solo buscamos archivos
            if search_type != "name" and file_path.is_dir():
                continue
                
            # Verificar nombre
            name_match = compiled_pattern.search(file_path.name)
            
            if search_type == "name":
                if name_match:
                    matches.append(file_path)
            elif search_type == "content":
                if file_path.is_file() and self._search_in_file(file_path, pattern, case_sensitive):
                    matches.append(file_path)
            else:  # both
                content_match = False
                if file_path.is_file():
                    content_match = self._search_in_file(file_path, pattern, case_sensitive)
                    
                if name_match or content_match:
                    matches.append(file_path)
                    
        # Limitar resultados
        matches = matches[:100]
        
        if not matches:
            return [TextContent(type="text", text=f"No se encontraron resultados para: {pattern}")]
            
        result_text = f"Resultados de búsqueda ({len(matches)}):\n\n"
        
        for i, match in enumerate(matches, 1):
            rel_path = match.relative_to(self.base_path)
            icon = "📁" if match.is_dir() else "📄"
            result_text += f"{i}. {icon} {rel_path}\n"
            
        return [TextContent(type="text", text=result_text)]
        
    async def handle_calculate_hash(self, args: Dict) -> List[Any]:
        """Calcular hash de archivo"""
        path = args["path"]
        algorithm = args.get("algorithm", "sha256")
        
        target_path = self._secure_path(path)
        
        if not target_path.exists():
            return [TextContent(type="text", text=f"Archivo no existe: {target_path}")]
            
        if not target_path.is_file():
            return [TextContent(type="text", text=f"No es un archivo: {target_path}")]
            
        # Verificar tamaño
        file_size = target_path.stat().st_size
        if file_size > self.max_file_size:
            return [TextContent(
                type="text", 
                text=f"Archivo demasiado grande para calcular hash: {self._format_size(file_size)}"
            )]
            
        try:
            hash_obj = hashlib.new(algorithm)
            
            with open(target_path, 'rb') as f:
                # Leer en chunks para archivos grandes
                chunk_size = 8192
                while chunk := f.read(chunk_size):
                    hash_obj.update(chunk)
                    
            hash_value = hash_obj.hexdigest()
            
            return [TextContent(
                type="text", 
                text=f"{algorithm.upper()} de {target_path.name}: {hash_value}"
            )]
            
        except Exception as e:
            return [TextContent(type="text", text=f"Error calculando hash: {e}")]
            
    def _get_file_info_dict(self, path: Path, detailed: bool = False) -> Dict:
        """Obtener información de archivo como diccionario"""
        stat_info = path.stat()
        
        info = {
            "name": path.name,
            "absolute_path": str(path),
            "relative_path": str(path.relative_to(self.base_path)),
            "is_directory": path.is_dir(),
            "size": stat_info.st_size if path.is_file() else 0,
            "created": datetime.fromtimestamp(stat_info.st_ctime).isoformat(),
            "modified": datetime.fromtimestamp(stat_info.st_mtime).isoformat(),
            "accessed": datetime.fromtimestamp(stat_info.st_atime).isoformat(),
        }
        
        if detailed and path.is_file():
            info.update({
                "extension": path.suffix,
                "mime_type": mimetypes.guess_type(str(path))[0] or "unknown",
                "permissions": stat.filemode(stat_info.st_mode)
            })
            
        return info
        
    def _format_size(self, size_bytes: int) -> str:
        """Formatear tamaño en bytes a string legible"""
        if size_bytes == 0:
            return "0 B"
            
        units = ['B', 'KB', 'MB', 'GB', 'TB']
        unit_index = 0
        
        while size_bytes >= 1024 and unit_index < len(units) - 1:
            size_bytes /= 1024
            unit_index += 1
            
        return f"{size_bytes:.1f} {units[unit_index]}"
        
    def _search_in_file(self, file_path: Path, pattern: str, case_sensitive: bool) -> bool:
        """Buscar patrón en archivo"""
        try:
            # Verificar si es archivo de texto
            mime_type = mimetypes.guess_type(str(file_path))[0]
            if mime_type and not mime_type.startswith('text/'):
                return False
                
            # Verificar tamaño
            if file_path.stat().st_size > 1024 * 1024:  # 1MB
                return False
                
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                
            if not case_sensitive:
                content = content.lower()
                pattern = pattern.lower()
                
            return pattern in content
            
        except:
            return False
            
    def set_base_path(self, path: str):
        """Establecer nuevo directorio base"""
        self.base_path = Path(path).resolve()
        
    def get_current_path(self) -> str:
        """Obtener ruta actual"""
        return str(self.base_path)