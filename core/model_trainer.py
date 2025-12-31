import torch
from transformers import (
    AutoTokenizer, AutoModelForCausalLM,
    TrainingArguments, Trainer, DataCollatorForLanguageModeling
)
from datasets import Dataset
import json
import yaml
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
import shutil
import sys
import os
from PySide6.QtCore import QObject, Signal

class ModelTrainer(QObject):
    """Gestiona el entrenamiento de modelos personalizados"""
    
    # Señales para comunicación con la UI
    progress_updated = Signal(int, str)  # progreso, mensaje
    training_completed = Signal(str)  # ruta del modelo
    training_failed = Signal(str)  # mensaje de error
    
    def __init__(self):
        super().__init__()
        
        # Configuración por defecto
        self.base_model = "llama3.2:3b"
        self.model_name = f"custom_model_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.training_data = None
        self.output_dir = Path("models/custom")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Hiperparámetros por defecto
        self.hyperparameters = {
            "epochs": 3,
            "batch_size": 4,
            "learning_rate": 2e-5,
            "warmup_steps": 100,
            "logging_steps": 10,
            "save_steps": 100,
            "max_length": 512,
            "gradient_accumulation_steps": 4,
        }
    
    def set_base_model(self, model_name: str):
        """Establece el modelo base para fine-tuning"""
        self.base_model = model_name
    
    def set_training_data(self, data: List[Dict[str, Any]]):
        """Establece los datos de entrenamiento"""
        self.training_data = data
    
    def set_model_name(self, name: str):
        """Establece el nombre del modelo personalizado"""
        self.model_name = name
    
    def set_hyperparameters(self, params: Dict[str, Any]):
        """Establece los hiperparámetros de entrenamiento"""
        self.hyperparameters.update(params)
    
    def prepare_dataset(self):
        """Prepara el dataset para entrenamiento"""
        if not self.training_data:
            raise ValueError("No hay datos de entrenamiento")
        
        # Formatear datos para entrenamiento
        formatted_data = []
        
        for item in self.training_data:
            if isinstance(item, dict):
                # Suponemos formato de conversación
                if "conversations" in item:
                    for conv in item["conversations"]:
                        text = self._format_conversation(conv)
                        formatted_data.append({"text": text})
                elif "text" in item:
                    formatted_data.append({"text": item["text"]})
            elif isinstance(item, str):
                formatted_data.append({"text": item})
        
        # Crear dataset de Hugging Face
        dataset = Dataset.from_list(formatted_data)
        
        # Tokenizar dataset
        tokenizer = AutoTokenizer.from_pretrained(
            self._get_hf_model_name(),
            use_fast=True
        )
        
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token
        
        def tokenize_function(examples):
            return tokenizer(
                examples["text"],
                truncation=True,
                padding="max_length",
                max_length=self.hyperparameters["max_length"]
            )
        
        tokenized_dataset = dataset.map(
            tokenize_function,
            batched=True,
            remove_columns=["text"]
        )
        
        return tokenized_dataset
    
    def _format_conversation(self, conversation: List[Dict]) -> str:
        """Formatea una conversación para entrenamiento"""
        formatted = []
        
        for turn in conversation:
            role = turn.get("role", "")
            content = turn.get("content", "")
            
            if role == "user":
                formatted.append(f"Usuario: {content}")
            elif role == "assistant":
                formatted.append(f"Asistente: {content}")
            elif role == "system":
                formatted.append(f"Sistema: {content}")
        
        return "\n".join(formatted)
    
    def _get_hf_model_name(self) -> str:
        """Convierte nombre de modelo Ollama a formato Hugging Face"""
        model_map = {
            "llama3.2:3b": "meta-llama/Llama-3.2-3B",
            "llama3.2:1b": "meta-llama/Llama-3.2-1B",
            "mistral": "mistralai/Mistral-7B-v0.1",
            "llama2": "meta-llama/Llama-2-7b",
        }
        
        return model_map.get(self.base_model, self.base_model)
    
    def start_training(self):
        """Inicia el proceso de entrenamiento"""
        try:
            self.progress_updated.emit(0, "Preparando dataset...")
            
            # Preparar dataset
            dataset = self.prepare_dataset()
            
            # Cargar modelo y tokenizer
            self.progress_updated.emit(10, "Cargando modelo base...")
            
            model_name = self._get_hf_model_name()
            
            tokenizer = AutoTokenizer.from_pretrained(model_name)
            if tokenizer.pad_token is None:
                tokenizer.pad_token = tokenizer.eos_token
            
            model = AutoModelForCausalLM.from_pretrained(
                model_name,
                torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                device_map="auto" if torch.cuda.is_available() else None
            )
            
            # Configurar argumentos de entrenamiento
            training_args = TrainingArguments(
                output_dir=str(self.output_dir / self.model_name),
                num_train_epochs=self.hyperparameters["epochs"],
                per_device_train_batch_size=self.hyperparameters["batch_size"],
                gradient_accumulation_steps=self.hyperparameters["gradient_accumulation_steps"],
                warmup_steps=self.hyperparameters["warmup_steps"],
                logging_steps=self.hyperparameters["logging_steps"],
                save_steps=self.hyperparameters["save_steps"],
                learning_rate=self.hyperparameters["learning_rate"],
                fp16=torch.cuda.is_available(),
                push_to_hub=False,
                report_to="none",
                save_total_limit=1,
                load_best_model_at_end=True,
                evaluation_strategy="no",
            )
            
            # Data collator
            data_collator = DataCollatorForLanguageModeling(
                tokenizer=tokenizer,
                mlm=False,
            )
            
            # Crear trainer
            trainer = Trainer(
                model=model,
                args=training_args,
                train_dataset=dataset,
                data_collator=data_collator,
            )
            
            # Iniciar entrenamiento
            self.progress_updated.emit(30, "Iniciando entrenamiento...")
            trainer.train()
            
            # Guardar modelo
            self.progress_updated.emit(90, "Guardando modelo...")
            
            model_path = self.output_dir / self.model_name / "final"
            trainer.save_model(str(model_path))
            tokenizer.save_pretrained(str(model_path))
            
            # Crear Modelfile para Ollama
            self._create_modelfile(model_path)
            
            # Convertir a formato Ollama si es posible
            try:
                self._convert_to_ollama_format(model_path)
            except Exception as e:
                print(f"Advertencia: No se pudo convertir a formato Ollama: {e}")
            
            self.progress_updated.emit(100, "Entrenamiento completado")
            self.training_completed.emit(str(model_path))
            
        except Exception as e:
            error_msg = f"Error en entrenamiento: {str(e)}"
            print(f"Error detallado: {error_msg}")
            print(traceback.format_exc())
            self.training_failed.emit(error_msg)
    
    def _create_modelfile(self, model_path: Path):
        """Crea un Modelfile para Ollama"""
        modelfile_content = f"""FROM {model_path}

# Modelo personalizado entrenado con DragoHub
# Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
# Modelo base: {self.base_model}

PARAMETER temperature 0.7
PARAMETER top_p 0.9
PARAMETER top_k 40
PARAMETER repeat_penalty 1.1

SYSTEM \"\"\"
Eres un asistente de IA especializado entrenado con DragoHub.
Responde de manera útil, precisa y amigable.
\"\"\"
"""
        
        modelfile_path = model_path / "Modelfile"
        with open(modelfile_path, "w", encoding="utf-8") as f:
            f.write(modelfile_content)
    
    def _convert_to_ollama_format(self, model_path: Path):
        """Intenta convertir el modelo a formato Ollama"""
        try:
            # Esto requiere tener acceso a ollama python y GGUF
            import ollama
            
            # Crear modelo en Ollama
            ollama.create(
                model=self.model_name,
                modelfile=str(model_path / "Modelfile")
            )
            
            print(f"Modelo {self.model_name} creado en Ollama")
            
        except ImportError:
            print("ollama-python no disponible, omitiendo conversión")
        except Exception as e:
            print(f"No se pudo crear modelo en Ollama: {e}")
    
    def create_training_data_from_conversations(self, conversation_ids: List[int]):
        """Crea datos de entrenamiento a partir de conversaciones"""
        training_data = []
        
        # Aquí se cargarían las conversaciones de la base de datos
        # y se formatearían para entrenamiento
        
        # Formato de ejemplo:
        example_data = [
            {
                "conversations": [
                    {"role": "user", "content": "Hola, ¿cómo estás?"},
                    {"role": "assistant", "content": "¡Hola! Estoy bien, gracias por preguntar. ¿En qué puedo ayudarte hoy?"}
                ]
            }
        ]
        
        return example_data
    
    def create_training_data_from_documents(self, document_paths: List[Path]):
        """Crea datos de entrenamiento a partir de documentos"""
        training_data = []
        
        for doc_path in document_paths:
            try:
                with open(doc_path, "r", encoding="utf-8") as f:
                    content = f.read()
                
                # Formatear como texto para entrenamiento
                training_data.append({
                    "text": f"Documento: {doc_path.name}\n\n{content}"
                })
                
            except Exception as e:
                print(f"Error al procesar documento {doc_path}: {e}")
        
        return training_data