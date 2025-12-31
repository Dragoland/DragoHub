FROM python:3.10-slim

WORKDIR /app

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libopus0 \
    ffmpeg \
    portaudio19-dev \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements
COPY requirements.txt .

# Instalar dependencias de Python
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código fuente
COPY . .

# Crear usuario no root
RUN useradd -m -u 1000 drago
USER drago

# Variables de entorno
ENV PYTHONUNBUFFERED=1
ENV QT_QPA_PLATFORM=offscreen

# Puerto para Ollama
EXPOSE 11434

# Comando por defecto
CMD ["python", "main.py"]