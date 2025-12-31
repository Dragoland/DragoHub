#!/bin/bash

# Drago-Hub Installer Script
# Compatible con Linux y macOS

set -e

echo "🐉 Instalador de Drago-Hub"
echo "=========================="

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Funciones de utilidad
print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

check_requirements() {
    echo "Verificando requisitos..."
    
    # Verificar Python
    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
        if [[ "$PYTHON_VERSION" > "3.10" ]]; then
            print_success "Python $PYTHON_VERSION detectado"
        else
            print_error "Python 3.10+ requerido. Encontrado: $PYTHON_VERSION"
            exit 1
        fi
    else
        print_error "Python 3 no encontrado"
        exit 1
    fi
    
    # Verificar pip
    if command -v pip3 &> /dev/null; then
        print_success "pip detectado"
    else
        print_warning "pip no encontrado, instalando..."
        python3 -m ensurepip --upgrade
    fi
    
    # Verificar Ollama
    if command -v ollama &> /dev/null; then
        print_success "Ollama detectado"
    else
        print_warning "Ollama no encontrado"
        read -p "¿Instalar Ollama? (s/n): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Ss]$ ]]; then
            install_ollama
        fi
    fi
}

install_ollama() {
    echo "Instalando Ollama..."
    
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        # Linux
        curl -fsSL https://ollama.com/install.sh | sh
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        /bin/bash -c "$(curl -fsSL https://ollama.com/install.sh)"
    else
        print_error "Sistema operativo no soportado"
        exit 1
    fi
    
    # Iniciar Ollama en background
    ollama serve &
    OLLAMA_PID=$!
    print_success "Ollama iniciado (PID: $OLLAMA_PID)"
}

setup_venv() {
    echo "Configurando entorno virtual..."
    
    if [ ! -d "venv" ]; then
        python3 -m venv venv
        print_success "Entorno virtual creado"
    else
        print_warning "Entorno virtual ya existe"
    fi
    
    # Activar entorno virtual
    if [[ "$OSTYPE" == "linux-gnu"* ]] || [[ "$OSTYPE" == "darwin"* ]]; then
        source venv/bin/activate
    elif [[ "$OSTYPE" == "msys" ]] || [[ "$OSTYPE" == "win32" ]]; then
        source venv/Scripts/activate
    fi
    
    print_success "Entorno virtual activado"
}

install_dependencies() {
    echo "Instalando dependencias..."
    
    # Actualizar pip
    pip install --upgrade pip
    
    # Instalar dependencias base
    pip install -r requirements.txt
    
    # Instalar dependencias opcionales
    read -p "¿Instalar soporte de voz completo? (s/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Ss]$ ]]; then
        pip install TTS whisper
    fi
    
    read -p "¿Instalar soporte MCP? (s/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Ss]$ ]]; then
        pip install mcp
    fi
    
    print_success "Dependencias instaladas"
}

download_models() {
    echo "Descargando modelos de IA..."
    
    # Modelos básicos recomendados
    MODELS=(
        "llama3.2:3b"
        "mistral:7b"
        "llava:7b"
    )
    
    for model in "${MODELS[@]}"; do
        print_warning "Descargando $model..."
        ollama pull "$model" || print_warning "Error descargando $model"
    done
    
    print_success "Modelos descargados"
}

setup_config() {
    echo "Configurando Drago-Hub..."
    
    # Crear directorios necesarios
    mkdir -p config/profiles database cache plugins assets/voices assets/icons exports
    
    # Copiar configuración por defecto
    if [ ! -f "config/settings.json" ]; then
        cp .env.example .env
        print_success "Configuración creada"
    fi
    
    # Crear base de datos
    python -c "
from database.db_manager import DatabaseManager
db = DatabaseManager()
db.init_db()
print('Base de datos inicializada')
"
    
    print_success "Configuración completada"
}

create_desktop_entry() {
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        echo "Creando acceso directo..."
        
        DESKTOP_FILE="$HOME/.local/share/applications/drago-hub.desktop"
        
        cat > "$DESKTOP_FILE" << EOF
[Desktop Entry]
Type=Application
Name=Drago-Hub
Comment=Asistente de IA Local Multimodal
Exec=$(pwd)/run.sh
Icon=$(pwd)/assets/icons/logo.png
Terminal=false
Categories=Utility;AI;
Keywords=AI;Assistant;Local;Privacy;
EOF
        
        chmod +x "$DESKTOP_FILE"
        print_success "Acceso directo creado"
    fi
}

create_run_script() {
    echo "Creando script de ejecución..."
    
    cat > run.sh << 'EOF'
#!/bin/bash

# Script para ejecutar Drago-Hub
cd "$(dirname "$0")"

# Verificar si Ollama está corriendo
if ! pgrep -x "ollama" > /dev/null; then
    echo "Iniciando Ollama..."
    ollama serve &
    OLLAMA_PID=$!
    sleep 3
fi

# Activar entorno virtual
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Ejecutar Drago-Hub
python main.py

# Limpiar al salir
if [ ! -z "$OLLAMA_PID" ]; then
    kill $OLLAMA_PID 2>/dev/null
fi
EOF
    
    chmod +x run.sh
    print_success "Script de ejecución creado"
}

main() {
    echo "🐉 Iniciando instalación de Drago-Hub"
    echo "===================================="
    
    # Verificar requisitos
    check_requirements
    
    # Configurar entorno
    setup_venv
    
    # Instalar dependencias
    install_dependencies
    
    # Descargar modelos (opcional)
    read -p "¿Descargar modelos de IA recomendados? (s/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Ss]$ ]]; then
        download_models
    fi
    
    # Configurar aplicación
    setup_config
    
    # Crear scripts
    create_run_script
    
    # Crear acceso directo (Linux)
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        create_desktop_entry
    fi
    
    echo ""
    echo "===================================="
    print_success "¡Instalación completada exitosamente!"
    echo ""
    echo "Para iniciar Drago-Hub:"
    echo "  ./run.sh"
    echo ""
    echo "O directamente:"
    echo "  python main.py"
    echo ""
    echo "Documentación: https://github.com/Dragoland/drago-hub/docs"
    echo "Soporte: https://github.com/Dragoland/drago-hub/issues"
    echo ""
}

# Ejecutar instalación
main "$@"