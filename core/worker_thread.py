"""
Hilos de trabajo para operaciones asíncronas.
"""

import asyncio
import threading
import time
from typing import Any, Callable, Generator, Optional
from queue import Queue

from PySide6.QtCore import QThread, Signal, Slot, QObject

class WorkerThread(QThread):
    """Hilo de trabajo para operaciones largas."""
    
    finished = Signal(object)
    progress = Signal(str)
    error = Signal(str)
    
    def __init__(self, target: Callable, *args, **kwargs):
        super().__init__()
        self.target = target
        self.args = args
        self.kwargs = kwargs
        self.result = None
        self.exception = None
    
    def run(self):
        """Ejecutar la función objetivo."""
        try:
            if hasattr(self.target, '__call__'):
                result = self.target(*self.args, **self.kwargs)
                
                # Si es un generador, emitir progreso
                if isinstance(result, Generator):
                    for chunk in result:
                        self.progress.emit(str(chunk))
                        self.result = chunk
                    self.finished.emit(self.result)
                else:
                    self.result = result
                    self.finished.emit(self.result)
            else:
                raise ValueError("El target debe ser una función o método")
                
        except Exception as e:
            self.exception = e
            self.error.emit(str(e))

class AsyncWorker(QThread):
    """Hilo para operaciones asíncronas."""
    
    finished = Signal(object)
    error = Signal(str)
    
    def __init__(self, coroutine, *args, **kwargs):
        super().__init__()
        self.coroutine = coroutine
        self.args = args
        self.kwargs = kwargs
    
    def run(self):
        """Ejecutar coroutine."""
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            result = loop.run_until_complete(
                self.coroutine(*self.args, **self.kwargs)
            )
            
            loop.close()
            self.finished.emit(result)
            
        except Exception as e:
            self.error.emit(str(e))

class TaskQueue(QObject):
    """Cola de tareas con hilos."""
    
    task_completed = Signal(str, object)
    task_failed = Signal(str, str)
    all_tasks_completed = Signal()
    
    def __init__(self, max_workers: int = 4):
        super().__init__()
        self.max_workers = max_workers
        self.task_queue = Queue()
        self.workers = []
        self.running = False
        self.tasks = {}
        self.task_id_counter = 0
    
    def add_task(self, task_id: str, func: Callable, *args, **kwargs):
        """Añadir tarea a la cola."""
        self.tasks[task_id] = {
            'func': func,
            'args': args,
            'kwargs': kwargs,
            'status': 'pending'
        }
        self.task_queue.put(task_id)
    
    def start(self):
        """Iniciar procesamiento de tareas."""
        if not self.running:
            self.running = True
            self._start_workers()
    
    def stop(self):
        """Detener procesamiento de tareas."""
        self.running = False
        for worker in self.workers:
            worker.join(timeout=1)
        self.workers.clear()
    
    def _start_workers(self):
        """Iniciar hilos trabajadores."""
        for i in range(self.max_workers):
            worker = threading.Thread(target=self._worker_loop, daemon=True)
            worker.start()
            self.workers.append(worker)
    
    def _worker_loop(self):
        """Bucle del trabajador."""
        while self.running:
            try:
                task_id = self.task_queue.get(timeout=1)
                if task_id is None:
                    break
                
                task = self.tasks[task_id]
                task['status'] = 'running'
                
                try:
                    result = task['func'](*task['args'], **task['kwargs'])
                    task['status'] = 'completed'
                    self.task_completed.emit(task_id, result)
                except Exception as e:
                    task['status'] = 'failed'
                    self.task_failed.emit(task_id, str(e))
                
                self.task_queue.task_done()
                
            except Exception:
                continue
        
        # Verificar si todas las tareas están completas
        if self.task_queue.empty() and all(
            task['status'] in ['completed', 'failed'] 
            for task in self.tasks.values()
        ):
            self.all_tasks_completed.emit()
    
    def get_task_status(self, task_id: str) -> str:
        """Obtener estado de una tarea."""
        if task_id in self.tasks:
            return self.tasks[task_id]['status']
        return 'unknown'

class ProgressWorker(QThread):
    """Hilo con progreso."""
    
    progress = Signal(int, str)  # porcentaje, mensaje
    completed = Signal(object)
    failed = Signal(str)
    
    def __init__(self, func: Callable, *args, **kwargs):
        super().__init__()
        self.func = func
        self.args = args
        self.kwargs = kwargs
        
        # Callbacks de progreso
        self.progress_callback = lambda p, m: self.progress.emit(p, m)
        self.kwargs['progress_callback'] = self.progress_callback
    
    def run(self):
        """Ejecutar función con seguimiento de progreso."""
        try:
            result = self.func(*self.args, **self.kwargs)
            self.completed.emit(result)
        except Exception as e:
            self.failed.emit(str(e))

class BackgroundTask:
    """Tarea en segundo plano."""
    
    def __init__(self, name: str, target: Callable, *args, **kwargs):
        self.name = name
        self.target = target
        self.args = args
        self.kwargs = kwargs
        self.thread = None
        self.result = None
        self.error = None
        self.completed = False
    
    def start(self):
        """Iniciar tarea."""
        self.thread = WorkerThread(self.target, *self.args, **self.kwargs)
        self.thread.finished.connect(self.on_finished)
        self.thread.error.connect(self.on_error)
        self.thread.start()
    
    def on_finished(self, result):
        """Manejador para finalización."""
        self.result = result
        self.completed = True
    
    def on_error(self, error):
        """Manejador para error."""
        self.error = error
        self.completed = True
    
    def wait(self, timeout: Optional[float] = None) -> bool:
        """Esperar a que termine la tarea."""
        if self.thread:
            return self.thread.wait(timeout)
        return True