# 🐉 Drago-Hub - Asistente de IA Local Multimodal Avanzado

![Drago-Hub Banner](assets/icons/logo.png)

**Tu J.A.R.V.I.S. personal para productividad con IA local, 100% privado y con control total.**

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![PySide6](https://img.shields.io/badge/PySide6-6.5+-green.svg)](https://pypi.org/project/PySide6/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Ollama Required](https://img.shields.io/badge/Ollama-Required-important)](https://ollama.ai/)

## ✨ Características Destacadas

### 🎨 **Interfaz Profesional Moderna**
- **Tema oscuro/claro** elegante con diseño fluido
- **Optimizado para pantallas táctiles** (IdeaFlex 5i, Surface, etc.)
- **Sidebar inteligente** con múltiples paneles plegables
- **Animaciones fluidas** y transiciones suaves
- **Responsive design** que se adapta a cualquier tamaño
- **Soporte para arrastrar y soltar** con efectos visuales

### 🧠 **IA Local Potente con Ollama**
- **Modelos locales variados**: llama3.2, LLaVA, Mistral, Phi, Mixtral
- **Funcionamiento 100% offline** - Tus datos nunca salen de tu PC
- **Visión por computadora** integrada para análisis de imágenes
- **Streaming en tiempo real** - Ve las respuestas mientras se generan
- **Contexto extendido** de hasta 128K tokens
- **Generación de artefactos** (código, diagramas, documentos)

### 📁 **Gestión Inteligente de Contenido**
- **Base de datos SQLite local** - Todo queda en tu computadora
- **Chat con documentos** (PDF, Word, Excel, PowerPoint, imágenes, texto)
- **Administrador de archivos integrado** con vista previa
- **Historial ilimitado** de conversaciones con búsqueda
- **Base de conocimiento personal** para contexto permanente
- **Sistema de etiquetas y categorías** para organizar

### 🔊 **Multimodalidad Completa**
- **Voz a texto** - Habla naturalmente con Drago-Hub
- **Texto a voz** - Drago-Hub te responde hablando (múltiples voces)
- **Soporte multilenguaje** (Español, Inglés, Francés, Alemán, etc.)
- **Traducción en tiempo real** integrada
- **Reconocimiento de comandos por voz** para controlar la aplicación

### 🔌 **Ecosistema Extensible**
- **Plugins MCP** (Model Context Protocol) con un clic
- **Conexión con herramientas externas** (APIs, bases de datos, servicios)
- **Marketplace de plugins** integrado
- **API para desarrolladores** para crear extensiones personalizadas
- **Sistema de herramientas** que la IA puede usar

### 🎯 **Características Únicas Avanzadas**
- **Cadena de Pensamiento (CoT)** - Ve el razonamiento paso a paso de la IA
- **Conversaciones Ramificadas** - Explora múltiples caminos de diálogo
- **Artefactos en tiempo real** - Genera y visualiza contenido complejo
- **Memoria a largo plazo** - Recuerda conversaciones anteriores
- **Búsqueda web inteligente** (opcional con internet)
- **Terminal integrada** para ejecutar comandos sugeridos por la IA
- **Editor de código** con resaltado de sintaxis
- **Sistema de perfiles múltiples** para diferentes usos

## 🚀 **Instalación Rápida**

### **Requisitos del Sistema**
| Componente | Mínimo | Recomendado |
|------------|---------|-------------|
| **Sistema Operativo** | Windows 10, macOS 11+, Ubuntu 20.04+ | Windows 11, macOS 13+, Ubuntu 22.04+ |
| **Procesador** | Intel i5 / AMD Ryzen 5 (4 núcleos) | Intel i7 / AMD Ryzen 7 (8 núcleos) |
| **Memoria RAM** | 8 GB DDR4 | 16 GB DDR4 o superior |
| **Almacenamiento** | 10 GB SSD | 20 GB NVMe SSD |
| **GPU** | Integrada (2GB VRAM) | Dedicada (NVIDIA RTX 3060 / AMD RX 6700) |
| **Python** | 3.10+ | 3.11+ |
| **Ollama** | Última versión | Última versión |

### **Instalación en Windows (Automática)**
```powershell
# 1. Descargar instalador (próximamente)
# o clonar repositorio:
git clone https://github.com/Dragoland/drago-hub.git
cd drago-hub

# 2. Ejecutar script de instalación
.\install.bat

# 3. El script hará:
# - Crear entorno virtual
# - Instalar dependencias
# - Configurar accesos directos
# - Iniciar Ollama automáticamente

# 4. Iniciar Drago-Hub desde el menú Inicio o:
python main.py
```

### **Instalación en Linux/macOS**
```bash
# 1. Clonar repositorio
git clone https://github.com/Dragoland/drago-hub.git
cd drago-hub

# 2. Dar permisos al script de instalación
chmod +x install.sh

# 3. Ejecutar instalación
./install.sh

# 4. El script hará:
# - Instalar dependencias del sistema
# - Configurar entorno Python
# - Instalar Ollama si no está presente
# - Descargar modelos básicos
# - Crear lanzadores de escritorio

# 5. Iniciar desde el lanzador o:
python main.py
```

### **Instalación Manual para Desarrolladores**
```bash
# 1. Clonar y entrar al directorio
git clone https://github.com/Dragoland/drago-hub.git
cd drago-hub

# 2. Crear y activar entorno virtual
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# 3. Instalar dependencias
pip install -r requirements.txt
pip install -r requirements-dev.txt  # Para desarrollo

# 4. Instalar Ollama (si no lo tienes)
# Visita: https://ollama.ai/download

# 5. Descargar modelos básicos
ollama pull llama3.2:3b
ollama pull llava:7b
ollama pull nomic-embed-text

# 6. Configurar entorno
cp config/.env.example config/.env
# Editar config/.env con tus preferencias

# 7. Ejecutar en modo desarrollo
python main.py --dev
```

## 🎯 **Primeros Pasos - Guía Rápida**

### **1. Configuración Inicial (Primer Inicio)**
```
✅ Drago-Hub detectará automáticamente:
- Servidor Ollama (se iniciará si no está corriendo)
- Modelos disponibles
- Configuración óptima para tu hardware
- Perfil de voz recomendado
```

### **2. Tu Primer Chat**
```markdown
1. **Escribe** en la barra de entrada inferior
2. **Presiona** Ctrl+Enter para enviar
3. **Observa** la respuesta en tiempo real
4. **Usa** Ctrl+Shift+V para activar voz
5. **Arrastra** archivos para analizarlos

💡 **Consejo**: Prueba con:
- "¿Puedes explicarme cómo funciona esto?"
- Genera un código Python para ordenar una lista
- Analiza esta imagen [arrastra una imagen]
```

### **3. Explorar Funcionalidades**
```
🔹 **Sidebar Izquierda**:
  - Historial de conversaciones
  - Modelos disponibles
  - Búsqueda rápida

🔹 **Panel Derecho** (pestañas):
  📁 Archivos - Administra tus documentos
  🔌 Plugins - Extiende funcionalidades
  💻 Terminal - Ejecuta comandos
  🧠 Conocimiento - Base de conocimiento
  🌐 Navegador - Búsqueda web
  ✏️ Editor - Edita código
  ⚡ Acciones - Comandos rápidos

🔹 **Docks Flotantes**:
  🎤 Voz - Control por voz
  👁️ Visión - Análisis de imágenes
  🤔 Razonamiento - Cadena de pensamiento
  🌿 Ramas - Conversaciones paralelas
  🎨 Artefactos - Contenido generado
```

### **4. Atajos de Teclado Esenciales**
| Atajo | Acción |
|-------|--------|
| `Ctrl+N` | Nueva conversación |
| `Ctrl+Enter` | Enviar mensaje |
| `Ctrl+Shift+V` | Activar/desactivar voz |
| `Ctrl+Shift+C` | Activar/desactivar visión |
| `Ctrl+K` | Búsqueda web |
| `Ctrl+P` | Paleta de comandos |
| `Ctrl+B` | Mostrar/ocultar sidebar |
| `Ctrl+T` | Mostrar/ocultar herramientas |
| `F11` | Pantalla completa |
| `Ctrl+Shift+S` | Capturar pantalla |
| `Ctrl+Shift+T` | Mostrar razonamiento |

## 🔧 **Configuración Avanzada**

### **Perfiles Personalizados**
```json
// config/profiles/developer.json
{
  "name": "Desarrollador",
  "default_model": "codellama:7b",
  "temperature": 0.3,
  "context_length": 8192,
  "plugins": ["github", "terminal", "code_analysis"],
  "voice": {
    "enabled": true,
    "language": "es-ES",
    "speed": 1.2
  },
  "tools": {
    "web_search": false,
    "code_execution": true,
    "file_analysis": true
  }
}
```

### **Integración MCP Avanzada**
```python
# plugins/advanced_plugin.py
from core.mcp import MCPServer, Tool

class AdvancedPlugin(MCPServer):
    def __init__(self):
        super().__init__("advanced-plugin")
        self.register_tool(Tool(
            name="data_analysis",
            description="Analiza datos desde una API",
            parameters={
                "dataset": {"type": "string", "required": True},
                "analysis_type": {"type": "string", "enum": ["stats", "visualize", "predict"]}
            }
        ))
    
    async def execute_tool(self, tool_name: str, **kwargs):
        if tool_name == "data_analysis":
            return await self.analyze_data(**kwargs)
```

### **API REST Integrada**
```bash
# Drago-Hub incluye API REST para integraciones
# Iniciar con API habilitada:
python main.py --api --port 8080

# Endpoints disponibles:
GET  /api/health           # Estado del sistema
POST /api/chat             # Enviar mensaje
GET  /api/models           # Listar modelos
POST /api/execute          # Ejecutar herramienta
WS   /api/ws/chat         # WebSocket para chat en tiempo real
```

### **Configuración Docker (Opcional)**
```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Instalar Ollama
RUN curl -fsSL https://ollama.ai/install.sh | sh

# Copiar código
COPY . .

# Instalar dependencias Python
RUN pip install --no-cache-dir -r requirements.txt

# Exponer puertos
EXPOSE 11434  # Ollama
EXPOSE 8080   # API REST

# Comando de inicio
CMD ["sh", "-c", "ollama serve & python main.py --api --host 0.0.0.0"]
```

## 📚 **Documentación Completa**

### **Guías Disponibles**
- 📖 **[Guía de Usuario](docs/user_guide.md)** - Tutorial completo paso a paso
- 🔧 **[Guía de Configuración](docs/configuration.md)** - Ajustes avanzados
- 🧩 **[Guía de Plugins](docs/plugins.md)** - Crear y usar plugins
- 💻 **[API para Desarrolladores](docs/api.md)** - Integrar con Drago-Hub
- 🐛 **[Solución de Problemas](docs/troubleshooting.md)** - FAQ y problemas comunes
- 🔒 **[Seguridad y Privacidad](docs/security.md)** - Cómo protegemos tus datos

### **Ejemplos de Uso**
```python
# Ejemplo: Integración programática
from drago_hub import Drago-HubClient

client = Drago-HubClient(api_url="http://localhost:8080")

# Enviar mensaje
response = client.chat("Explica la teoría de la relatividad")
print(response)

# Subir y analizar archivo
with open("documento.pdf", "rb") as f:
    analysis = client.analyze_document(f)
    
# Usar herramientas
result = client.execute_tool("web_search", query="noticias IA 2024")
```

## 🤝 **Contribuir al Proyecto**

¡Drago-Hub es de código abierto y tu contribución es valiosa!

### **Primeros Pasos para Contribuir**
1. **Reportar Bugs** - [Abre un issue](https://github.com/Dragoland/drago-hub/issues)
2. **Sugerir Características** - Usa la plantilla "Feature Request"
3. **Contribuir Código** - Sigue la guía de desarrollo
4. **Mejorar Documentación** - Ayuda a otros usuarios
5. **Traducir** - Añade soporte para tu idioma

### **Guía de Desarrollo**
```bash
# 1. Fork y clonar
git clone https://github.com/TU_USUARIO/drago-hub.git
cd drago-hub

# 2. Configurar entorno de desarrollo
pip install -r requirements-dev.txt
pre-commit install

# 3. Crear rama para tu feature
git checkout -b feature/nueva-funcionalidad

# 4. Hacer cambios y pruebas
# Asegúrate de seguir:
# - PEP8 para estilo de código
# - Type hints para tipos
# - Docstrings para documentación
# - Tests para nuevas funcionalidades

# 5. Ejecutar pruebas
pytest tests/ --cov=.

# 6. Commit siguiendo convenciones
git commit -m "feat: añadir nueva funcionalidad X"
git commit -m "fix: corregir bug en Y"
git commit -m "docs: actualizar documentación de Z"

# 7. Push y crear Pull Request
git push origin feature/nueva-funcionalidad
```

### **Estructura del Proyecto**
```
drago-hub/
├── src/                    # Código fuente principal
│   ├── core/              # Núcleo de la aplicación
│   ├── ui/                # Interfaz de usuario
│   ├── utils/             # Utilidades y helpers
│   └── plugins/           # Sistema de plugins
├── assets/                # Recursos (iconos, imágenes)
├── config/                # Archivos de configuración
├── docs/                  # Documentación
├── tests/                 # Pruebas unitarias e integrales
├── scripts/               # Scripts de utilidad
└── examples/              # Ejemplos de uso
```

### **Código de Conducta**
Este proyecto sigue el [Código de Conducta Contributor Covenant](CODE_OF_CONDUCT.md). Al participar, se espera que lo respetes.

## 📄 **Licencia**

Drago-Hub está licenciado bajo la **Licencia MIT** - ver el archivo [LICENSE](LICENSE) para más detalles.

```text
MIT License

Copyright (c) 2025 Dragoland

Por la presente se concede permiso, libre de cargos, a cualquier persona que obtenga una copia
de este software y de los archivos de documentación asociados (el "Software"), a utilizar
el Software sin restricción, incluyendo sin limitación los derechos a usar, copiar, modificar,
fusionar, publicar, distribuir, sublicenciar, y/o vender copias del Software, y a permitir
a las personas a las que se les proporcione el Software a hacer lo mismo, sujeto a las
siguientes condiciones:

El aviso de copyright anterior y este aviso de permiso se incluirán en todas las copias
o partes sustanciales del Software.

EL SOFTWARE SE PROPORCIONA "TAL CUAL", SIN GARANTÍA DE NINGÚN TIPO, EXPRESA O IMPLÍCITA,
INCLUYENDO PERO NO LIMITADO A GARANTÍAS DE COMERCIALIZACIÓN, IDONEIDAD PARA UN PROPÓSITO
PARTICULAR Y NO INFRACCIÓN. EN NINGÚN CASO LOS AUTORES O TITULARES DEL COPYRIGHT SERÁN
RESPONSABLES DE NINGUNA RECLAMACIÓN, DAÑOS U OTRAS RESPONSABILIDADES, YA SEA EN UNA ACCIÓN
DE CONTRATO, AGRAVIO O CUALQUIER OTRO MOTIVO, QUE SURJA DE O EN CONEXIÓN CON EL SOFTWARE
O EL USO U OTRO TIPO DE ACCIONES EN EL SOFTWARE.
```

## 🌟 **Roadmap y Futuro**

### **Próximas Versiones**
- **v1.1.0** - Sincronización multi-dispositivo
- **v1.2.0** - Marketplace de plugins integrado
- **v1.3.0** - Modo colaborativo (varias personas)
- **v1.4.0** - Análisis de video en tiempo real
- **v2.0.0** - Arquitectura distribuida y clustering

### **En Desarrollo**
- [x] Sistema de plugins MCP
- [x] Interfaz táctil optimizada
- [x] Base de conocimiento personal
- [ ] API REST completa
- [ ] Aplicación móvil complementaria
- [ ] Integración con servicios en la nube (opcional)

## 📞 **Soporte y Comunidad**

### **Canales de Ayuda**
- **GitHub Issues**: [Reportar problemas](https://github.com/Dragoland/drago-hub/issues)
- **Documentación**: [docs.drago-hub.io](https://docs.drago-hub.io) (próximamente)
- **Discord**: [Comunidad en Discord](https://discord.gg/drago-hub) (próximamente)
- **Email**: support@drago-hub.io (próximamente)

### **¿Cómo Reportar un Bug?**
1. Verifica que no esté ya reportado
2. Usa la plantilla de bug report
3. Incluye:
   - Pasos para reproducir
   - Comportamiento esperado vs actual
   - Logs de error
   - Versión de Drago-Hub y sistema

### **¿Cómo Solicitar una Característica?**
1. Verifica que no esté ya planeada
2. Describe claramente la funcionalidad
3. Explica el caso de uso
4. Propón una implementación si es posible

## 🏆 **Reconocimientos**

Drago-Hub es posible gracias a:

- **Equipo de Ollama** - Por su increíble trabajo en modelos locales
- **Comunidad de Python** - Por todas las bibliotecas utilizadas
- **Qt/PySide** - Por el framework de interfaz gráfica
- **Contribuidores** - Por hacer este proyecto mejor cada día

## 🤝 **Patrocinadores**

¿Te gusta Drago-Hub? ¡Considera patrocinar el proyecto!

- **GitHub Sponsors**: [Sponsor en GitHub](https://github.com/sponsors/Dragoland)
- **Patreon**: [Apóyanos en Patreon](https://patreon.com/drago_hub) (próximamente)
- **Contacto**: [Contactenme para otros metodos](norland.chavez333@gmail.com)

Los fondos se utilizan para:
- Servidores para pruebas y builds
- Hardware para desarrollo y testing
- Recompensas para contribuidores
- Mantenimiento de la infraestructura

---

**Drago-Hub** - Tu asistente de IA local, 100% privado y potente. 🐉

*"El poder de la IA global, la privacidad de tu computadora personal."*

---
*© 2025 Dragoland. Drago-Hub es software de código abierto bajo licencia MIT.*
*Universidad de Ciencias Informáticas (UCI), La Habana, Cuba.*