#!/usr/bin/env python3
"""
AnimationManager - Gestor de animaciones para la interfaz
"""

from typing import Dict, List, Optional, Any, Callable, Union
from enum import Enum
from dataclasses import dataclass
import math

from PySide6.QtCore import (
    QPropertyAnimation, QParallelAnimationGroup, QSequentialAnimationGroup,
    QVariantAnimation, QEasingCurve, QTimer, QPoint, QSize, QRect,
    Qt, QObject, Signal, Slot, Property, QEvent
)
from PySide6.QtWidgets import QWidget, QGraphicsOpacityEffect
from PySide6.QtGui import QPainter, QColor, QLinearGradient, QRadialGradient

class AnimationType(Enum):
    """Tipos de animaciones disponibles"""
    FADE_IN = "fade_in"
    FADE_OUT = "fade_out"
    SLIDE_IN = "slide_in"
    SLIDE_OUT = "slide_out"
    SLIDE_UP = "slide_up"
    SLIDE_DOWN = "slide_down"
    ZOOM_IN = "zoom_in"
    ZOOM_OUT = "zoom_out"
    SHAKE = "shake"
    PULSE = "pulse"
    BOUNCE = "bounce"
    ROTATE = "rotate"
    FLIP = "flip"
    GLOW = "glow"
    HIGHLIGHT = "highlight"

class EasingPreset(Enum):
    """Presets de easing curves"""
    LINEAR = "linear"
    EASE_IN = "ease_in"
    EASE_OUT = "ease_out"
    EASE_IN_OUT = "ease_in_out"
    ELASTIC = "elastic"
    BOUNCE = "bounce"
    SPRING = "spring"

@dataclass
class AnimationConfig:
    """Configuración de animación"""
    duration: int = 300  # ms
    easing: EasingPreset = EasingPreset.EASE_IN_OUT
    delay: int = 0  # ms
    loops: int = 1
    reverse: bool = False
    opacity_start: float = 0.0
    opacity_end: float = 1.0
    scale_start: float = 1.0
    scale_end: float = 1.0
    rotation_start: float = 0.0
    rotation_end: float = 0.0
    offset_start: QPoint = None
    offset_end: QPoint = None
    color_start: QColor = None
    color_end: QColor = None

class AnimationManager(QObject):
    """Gestor de animaciones para widgets Qt"""
    
    animation_started = Signal(str)  # animation_id
    animation_finished = Signal(str)  # animation_id
    animation_progress = Signal(str, float)  # animation_id, progress
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.animations: Dict[str, QPropertyAnimation] = {}
        self.animation_groups: Dict[str, Union[QParallelAnimationGroup, QSequentialAnimationGroup]] = {}
        self.effects: Dict[QWidget, QGraphicsOpacityEffect] = {}
        self.configs: Dict[str, AnimationConfig] = {}
        self.callbacks: Dict[str, Dict[str, Callable]] = {}
        
    def create_animation(self, widget: QWidget, animation_type: AnimationType, 
                        config: Optional[AnimationConfig] = None, 
                        animation_id: Optional[str] = None) -> str:
        """
        Crear una animación
        
        Args:
            widget: Widget a animar
            animation_type: Tipo de animación
            config: Configuración de la animación
            animation_id: ID único (generado si es None)
            
        Returns:
            ID de la animación
        """
        if animation_id is None:
            animation_id = f"{animation_type.value}_{id(widget)}_{len(self.animations)}"
            
        if config is None:
            config = self.get_default_config(animation_type)
            
        # Guardar configuración
        self.configs[animation_id] = config
        
        # Crear animación según tipo
        if animation_type in [AnimationType.FADE_IN, AnimationType.FADE_OUT]:
            animation = self.create_fade_animation(widget, animation_type, config)
        elif animation_type in [AnimationType.SLIDE_IN, AnimationType.SLIDE_OUT,
                              AnimationType.SLIDE_UP, AnimationType.SLIDE_DOWN]:
            animation = self.create_slide_animation(widget, animation_type, config)
        elif animation_type in [AnimationType.ZOOM_IN, AnimationType.ZOOM_OUT]:
            animation = self.create_zoom_animation(widget, animation_type, config)
        elif animation_type == AnimationType.SHAKE:
            animation = self.create_shake_animation(widget, config)
        elif animation_type == AnimationType.PULSE:
            animation = self.create_pulse_animation(widget, config)
        elif animation_type == AnimationType.BOUNCE:
            animation = self.create_bounce_animation(widget, config)
        elif animation_type == AnimationType.ROTATE:
            animation = self.create_rotate_animation(widget, config)
        elif animation_type == AnimationType.GLOW:
            animation = self.create_glow_animation(widget, config)
        elif animation_type == AnimationType.HIGHLIGHT:
            animation = self.create_highlight_animation(widget, config)
        else:
            raise ValueError(f"Tipo de animación no soportado: {animation_type}")
            
        # Configurar animación
        animation.setDuration(config.duration)
        animation.setEasingCurve(self.get_easing_curve(config.easing))
        
        if config.delay > 0:
            animation.setStartDelay(config.delay)
            
        if config.loops != 1:
            animation.setLoopCount(config.loops)
            
        # Conectar señales
        animation.finished.connect(
            lambda: self._on_animation_finished(animation_id)
        )
        
        # Guardar animación
        self.animations[animation_id] = animation
        
        return animation_id
        
    def get_default_config(self, animation_type: AnimationType) -> AnimationConfig:
        """Obtener configuración por defecto para tipo de animación"""
        config = AnimationConfig()
        
        if animation_type == AnimationType.FADE_IN:
            config.opacity_start = 0.0
            config.opacity_end = 1.0
            config.duration = 300
        elif animation_type == AnimationType.FADE_OUT:
            config.opacity_start = 1.0
            config.opacity_end = 0.0
            config.duration = 300
        elif animation_type == AnimationType.SLIDE_IN:
            config.offset_start = QPoint(100, 0)
            config.offset_end = QPoint(0, 0)
            config.duration = 400
        elif animation_type == AnimationType.SLIDE_OUT:
            config.offset_start = QPoint(0, 0)
            config.offset_end = QPoint(-100, 0)
            config.duration = 400
        elif animation_type == AnimationType.SLIDE_UP:
            config.offset_start = QPoint(0, 100)
            config.offset_end = QPoint(0, 0)
            config.duration = 400
        elif animation_type == AnimationType.SLIDE_DOWN:
            config.offset_start = QPoint(0, 0)
            config.offset_end = QPoint(0, 100)
            config.duration = 400
        elif animation_type == AnimationType.ZOOM_IN:
            config.scale_start = 0.5
            config.scale_end = 1.0
            config.duration = 400
        elif animation_type == AnimationType.ZOOM_OUT:
            config.scale_start = 1.0
            config.scale_end = 0.5
            config.duration = 400
        elif animation_type == AnimationType.SHAKE:
            config.duration = 500
            config.easing = EasingPreset.ELASTIC
        elif animation_type == AnimationType.PULSE:
            config.scale_start = 1.0
            config.scale_end = 1.1
            config.duration = 800
            config.loops = -1  # Infinito
            config.reverse = True
        elif animation_type == AnimationType.BOUNCE:
            config.duration = 1000
            config.easing = EasingPreset.BOUNCE
        elif animation_type == AnimationType.ROTATE:
            config.rotation_start = 0
            config.rotation_end = 360
            config.duration = 1000
        elif animation_type == AnimationType.GLOW:
            config.duration = 1500
            config.loops = -1
        elif animation_type == AnimationType.HIGHLIGHT:
            config.color_start = QColor(255, 255, 150, 50)
            config.color_end = QColor(255, 255, 150, 0)
            config.duration = 1000
            
        return config
        
    def get_easing_curve(self, preset: EasingPreset) -> QEasingCurve:
        """Obtener easing curve desde preset"""
        curve = QEasingCurve()
        
        if preset == EasingPreset.LINEAR:
            curve.setType(QEasingCurve.Linear)
        elif preset == EasingPreset.EASE_IN:
            curve.setType(QEasingCurve.InQuad)
        elif preset == EasingPreset.EASE_OUT:
            curve.setType(QEasingCurve.OutQuad)
        elif preset == EasingPreset.EASE_IN_OUT:
            curve.setType(QEasingCurve.InOutQuad)
        elif preset == EasingPreset.ELASTIC:
            curve.setType(QEasingCurve.InElastic)
            curve.setAmplitude(1.0)
            curve.setPeriod(0.3)
        elif preset == EasingPreset.BOUNCE:
            curve.setType(QEasingCurve.OutBounce)
        elif preset == EasingPreset.SPRING:
            curve.setType(QEasingCurve.InOutBack)
            curve.setOvershoot(1.70158)  # Valor estándar para animaciones spring
            
        return curve
        
    def create_fade_animation(self, widget: QWidget, animation_type: AnimationType,
                             config: AnimationConfig) -> QPropertyAnimation:
        """Crear animación de fade (opacidad)"""
        # Asegurar que el widget tenga efecto de opacidad
        if widget not in self.effects:
            effect = QGraphicsOpacityEffect(widget)
            widget.setGraphicsEffect(effect)
            self.effects[widget] = effect
        else:
            effect = self.effects[widget]
            
        # Crear animación de opacidad
        animation = QPropertyAnimation(effect, b"opacity")
        
        # Establecer valores iniciales y finales
        animation.setStartValue(config.opacity_start)
        animation.setEndValue(config.opacity_end)
        
        return animation
        
    def create_slide_animation(self, widget: QWidget, animation_type: AnimationType,
                              config: AnimationConfig) -> QPropertyAnimation:
        """Crear animación de deslizamiento"""
        # Obtener posición actual
        pos = widget.pos()
        
        # Calcular posiciones
        if config.offset_start:
            start_pos = QPoint(pos.x() + config.offset_start.x(),
                             pos.y() + config.offset_start.y())
        else:
            start_pos = pos
            
        if config.offset_end:
            end_pos = QPoint(pos.x() + config.offset_end.x(),
                           pos.y() + config.offset_end.y())
        else:
            end_pos = pos
            
        # Para animaciones de entrada, comenzar desde fuera
        if animation_type in [AnimationType.SLIDE_IN, AnimationType.SLIDE_UP]:
            widget.move(start_pos)
            
        # Crear animación de posición
        animation = QPropertyAnimation(widget, b"pos")
        animation.setStartValue(start_pos)
        animation.setEndValue(end_pos)
        
        return animation
        
    def create_zoom_animation(self, widget: QWidget, animation_type: AnimationType,
                             config: AnimationConfig) -> QPropertyAnimation:
        """Crear animación de zoom (escala)"""
        # Necesitamos crear una propiedad personalizada para escala
        # Usaremos un proxy object
        
        class ScaleProxy(QObject):
            def __init__(self, widget):
                super().__init__()
                self.widget = widget
                self._scale = 1.0
                
            @Property(float)
            def scale(self):
                return self._scale
                
            @scale.setter
            def scale(self, value):
                self._scale = value
                # Aplicar transformación de escala
                transform = self.widget.transform()
                transform.reset()
                transform.scale(value, value)
                self.widget.setTransform(transform)
                
        proxy = ScaleProxy(widget)
        animation = QPropertyAnimation(proxy, b"scale")
        animation.setStartValue(config.scale_start)
        animation.setEndValue(config.scale_end)
        
        # Guardar referencia
        widget.scale_proxy = proxy
        
        return animation
        
    def create_shake_animation(self, widget: QWidget, config: AnimationConfig) -> QPropertyAnimation:
        """Crear animación de sacudida"""
        # Usar animación de propiedad personalizada para posición
        animation = QPropertyAnimation(widget, b"pos")
        
        # Crear ruta de sacudida
        start_pos = widget.pos()
        positions = [
            QPoint(start_pos.x() + 10, start_pos.y()),
            QPoint(start_pos.x() - 8, start_pos.y()),
            QPoint(start_pos.x() + 6, start_pos.y()),
            QPoint(start_pos.x() - 4, start_pos.y()),
            QPoint(start_pos.x() + 2, start_pos.y()),
            start_pos
        ]
        
        # Crear animación keyframe
        animation.setKeyValues([
            (0.0, positions[0]),
            (0.2, positions[1]),
            (0.4, positions[2]),
            (0.6, positions[3]),
            (0.8, positions[4]),
            (1.0, positions[5])
        ])
        
        return animation
        
    def create_pulse_animation(self, widget: QWidget, config: AnimationConfig) -> QPropertyAnimation:
        """Crear animación de pulso"""
        # Similar a zoom pero con reverse
        return self.create_zoom_animation(widget, AnimationType.ZOOM_IN, config)
        
    def create_bounce_animation(self, widget: QWidget, config: AnimationConfig) -> QPropertyAnimation:
        """Crear animación de rebote"""
        animation = QPropertyAnimation(widget, b"pos")
        
        start_pos = widget.pos()
        positions = [
            start_pos,
            QPoint(start_pos.x(), start_pos.y() - 50),
            start_pos,
            QPoint(start_pos.x(), start_pos.y() - 30),
            start_pos,
            QPoint(start_pos.x(), start_pos.y() - 10),
            start_pos
        ]
        
        animation.setKeyValues([
            (0.0, positions[0]),
            (0.2, positions[1]),
            (0.4, positions[2]),
            (0.6, positions[3]),
            (0.8, positions[4]),
            (0.9, positions[5]),
            (1.0, positions[6])
        ])
        
        return animation
        
    def create_rotate_animation(self, widget: QWidget, config: AnimationConfig) -> QPropertyAnimation:
        """Crear animación de rotación"""
        class RotationProxy(QObject):
            def __init__(self, widget):
                super().__init__()
                self.widget = widget
                self._rotation = 0.0
                
            @Property(float)
            def rotation(self):
                return self._rotation
                
            @rotation.setter
            def rotation(self, value):
                self._rotation = value
                # Aplicar transformación de rotación
                transform = self.widget.transform()
                transform.reset()
                transform.translate(self.widget.width() / 2, self.widget.height() / 2)
                transform.rotate(value)
                transform.translate(-self.widget.width() / 2, -self.widget.height() / 2)
                self.widget.setTransform(transform)
                
        proxy = RotationProxy(widget)
        animation = QPropertyAnimation(proxy, b"rotation")
        animation.setStartValue(config.rotation_start)
        animation.setEndValue(config.rotation_end)
        
        # Guardar referencia
        widget.rotation_proxy = proxy
        
        return animation
        
    def create_glow_animation(self, widget: QWidget, config: AnimationConfig) -> QPropertyAnimation:
        """Crear animación de resplandor"""
        # Esta es una animación compleja que requeriría shaders
        # Por simplicidad, usaremos un efecto de sombra dinámico
        
        from PySide6.QtWidgets import QGraphicsDropShadowEffect
        
        effect = QGraphicsDropShadowEffect(widget)
        effect.setBlurRadius(0)
        effect.setColor(QColor(100, 150, 255, 150))
        effect.setOffset(0, 0)
        widget.setGraphicsEffect(effect)
        
        animation = QPropertyAnimation(effect, b"blurRadius")
        animation.setStartValue(0)
        animation.setEndValue(20)
        animation.setDuration(config.duration)
        
        # Para loop infinito, necesitamos un grupo secuencial
        group = QSequentialAnimationGroup()
        group.addAnimation(animation)
        
        reverse_animation = QPropertyAnimation(effect, b"blurRadius")
        reverse_animation.setStartValue(20)
        reverse_animation.setEndValue(0)
        reverse_animation.setDuration(config.duration)
        group.addAnimation(reverse_animation)
        
        if config.loops == -1:
            group.setLoopCount(-1)
            
        return group
        
    def create_highlight_animation(self, widget: QWidget, config: AnimationConfig) -> QPropertyAnimation:
        """Crear animación de resaltado"""
        # Sobrescribir el evento paint para animar el color de fondo
        original_paint = widget.paintEvent
        
        def custom_paint(event):
            painter = QPainter(widget)
            
            # Dibujar fondo original
            original_paint(event)
            
            # Superponer color de resaltado
            if hasattr(widget, 'highlight_color'):
                painter.fillRect(widget.rect(), widget.highlight_color)
                
            painter.end()
            
        widget.paintEvent = custom_paint
        
        # Animación de color
        animation = QVariantAnimation()
        animation.setStartValue(config.color_start)
        animation.setEndValue(config.color_end)
        animation.setDuration(config.duration)
        
        def update_color(color):
            widget.highlight_color = color
            widget.update()
            
        animation.valueChanged.connect(update_color)
        
        return animation
        
    def start_animation(self, animation_id: str):
        """Iniciar animación"""
        if animation_id in self.animations:
            animation = self.animations[animation_id]
            animation.start()
            self.animation_started.emit(animation_id)
            
    def stop_animation(self, animation_id: str):
        """Detener animación"""
        if animation_id in self.animations:
            animation = self.animations[animation_id]
            animation.stop()
            
    def pause_animation(self, animation_id: str):
        """Pausar animación"""
        if animation_id in self.animations:
            animation = self.animations[animation_id]
            animation.pause()
            
    def resume_animation(self, animation_id: str):
        """Reanudar animación"""
        if animation_id in self.animations:
            animation = self.animations[animation_id]
            animation.resume()
            
    def set_animation_callback(self, animation_id: str, event: str, callback: Callable):
        """Establecer callback para animación"""
        if animation_id not in self.callbacks:
            self.callbacks[animation_id] = {}
            
        self.callbacks[animation_id][event] = callback
        
    def _on_animation_finished(self, animation_id: str):
        """Manejador cuando una animación termina"""
        self.animation_finished.emit(animation_id)
        
        # Ejecutar callback si existe
        if animation_id in self.callbacks:
            callbacks = self.callbacks[animation_id]
            if 'finished' in callbacks:
                try:
                    callbacks['finished']()
                except Exception as e:
                    print(f"Error en callback de animación: {e}")
                    
    def fade_widget(self, widget: QWidget, duration: int = 300):
        """Fade in rápido para widget"""
        animation_id = self.create_animation(
            widget, 
            AnimationType.FADE_IN,
            AnimationConfig(duration=duration)
        )
        self.start_animation(animation_id)
        return animation_id
        
    def pulse_widget(self, widget: QWidget, duration: int = 800):
        """Pulso rápido para widget"""
        config = AnimationConfig(
            duration=duration,
            scale_start=1.0,
            scale_end=1.1,
            loops=2,
            reverse=True
        )
        
        animation_id = self.create_animation(
            widget,
            AnimationType.PULSE,
            config
        )
        self.start_animation(animation_id)
        return animation_id
        
    def highlight_widget(self, widget: QWidget, duration: int = 1000):
        """Resaltar widget"""
        config = AnimationConfig(
            duration=duration,
            color_start=QColor(255, 255, 150, 100),
            color_end=QColor(255, 255, 150, 0)
        )
        
        animation_id = self.create_animation(
            widget,
            AnimationType.HIGHLIGHT,
            config
        )
        self.start_animation(animation_id)
        return animation_id
        
    def shake_widget(self, widget: QWidget, duration: int = 500):
        """Sacudir widget"""
        config = AnimationConfig(duration=duration)
        
        animation_id = self.create_animation(
            widget,
            AnimationType.SHAKE,
            config
        )
        self.start_animation(animation_id)
        return animation_id
        
    def create_sequence(self, animations: List[str], sequence_id: Optional[str] = None) -> str:
        """Crear secuencia de animaciones"""
        if sequence_id is None:
            sequence_id = f"sequence_{len(self.animation_groups)}"
            
        group = QSequentialAnimationGroup()
        
        for anim_id in animations:
            if anim_id in self.animations:
                group.addAnimation(self.animations[anim_id])
                
        self.animation_groups[sequence_id] = group
        return sequence_id
        
    def create_parallel(self, animations: List[str], group_id: Optional[str] = None) -> str:
        """Crear grupo de animaciones paralelas"""
        if group_id is None:
            group_id = f"parallel_{len(self.animation_groups)}"
            
        group = QParallelAnimationGroup()
        
        for anim_id in animations:
            if anim_id in self.animations:
                group.addAnimation(self.animations[anim_id])
                
        self.animation_groups[group_id] = group
        return group_id
        
    def start_group(self, group_id: str):
        """Iniciar grupo de animaciones"""
        if group_id in self.animation_groups:
            self.animation_groups[group_id].start()
            
    def stop_all_animations(self):
        """Detener todas las animaciones"""
        for animation in self.animations.values():
            animation.stop()
            
        for group in self.animation_groups.values():
            group.stop()
            
    def cleanup_widget(self, widget: QWidget):
        """Limpiar animaciones de un widget"""
        # Encontrar y detener animaciones de este widget
        to_remove = []
        
        for anim_id, animation in self.animations.items():
            if hasattr(animation, 'targetObject') and animation.targetObject() == widget:
                animation.stop()
                to_remove.append(anim_id)
                
        # Remover del diccionario
        for anim_id in to_remove:
            if anim_id in self.animations:
                del self.animations[anim_id]
                
        # Remover efectos
        if widget in self.effects:
            del self.effects[widget]
            
    def get_animation_progress(self, animation_id: str) -> float:
        """Obtener progreso de animación (0-1)"""
        if animation_id in self.animations:
            animation = self.animations[animation_id]
            return animation.currentTime() / animation.duration()
        return 0.0
        
    def is_animation_running(self, animation_id: str) -> bool:
        """Verificar si animación está en ejecución"""
        if animation_id in self.animations:
            animation = self.animations[animation_id]
            return animation.state() == QPropertyAnimation.Running
        return False
        
    def get_animation_state(self, animation_id: str) -> str:
        """Obtener estado de animación"""
        if animation_id in self.animations:
            animation = self.animations[animation_id]
            state = animation.state()
            
            if state == QPropertyAnimation.Stopped:
                return "stopped"
            elif state == QPropertyAnimation.Running:
                return "running"
            elif state == QPropertyAnimation.Paused:
                return "paused"
                
        return "unknown"
        
    def set_animation_speed(self, animation_id: str, speed: float):
        """Establecer velocidad de animación (1.0 = normal)"""
        if animation_id in self.animations:
            animation = self.animations[animation_id]
            
            # Para cambiar velocidad, necesitamos ajustar la duración
            config = self.configs.get(animation_id)
            if config:
                original_duration = config.duration
                new_duration = int(original_duration / speed)
                animation.setDuration(new_duration)
                
    def create_page_transition(self, old_widget: QWidget, new_widget: QWidget,
                              direction: str = "right") -> str:
        """Crear transición de página entre widgets"""
        animations = []
        
        # Configurar posiciones iniciales
        if direction == "right":
            # Old slides left, new slides from right
            old_config = AnimationConfig(
                offset_start=QPoint(0, 0),
                offset_end=QPoint(-old_widget.width(), 0),
                duration=400
            )
            new_config = AnimationConfig(
                offset_start=QPoint(new_widget.width(), 0),
                offset_end=QPoint(0, 0),
                duration=400
            )
        elif direction == "left":
            # Old slides right, new slides from left
            old_config = AnimationConfig(
                offset_start=QPoint(0, 0),
                offset_end=QPoint(old_widget.width(), 0),
                duration=400
            )
            new_config = AnimationConfig(
                offset_start=QPoint(-new_widget.width(), 0),
                offset_end=QPoint(0, 0),
                duration=400
            )
        elif direction == "up":
            # Old slides down, new slides from up
            old_config = AnimationConfig(
                offset_start=QPoint(0, 0),
                offset_end=QPoint(0, old_widget.height()),
                duration=400
            )
            new_config = AnimationConfig(
                offset_start=QPoint(0, -new_widget.height()),
                offset_end=QPoint(0, 0),
                duration=400
            )
        else:  # down
            # Old slides up, new slides from down
            old_config = AnimationConfig(
                offset_start=QPoint(0, 0),
                offset_end=QPoint(0, -old_widget.height()),
                duration=400
            )
            new_config = AnimationConfig(
                offset_start=QPoint(0, new_widget.height()),
                offset_end=QPoint(0, 0),
                duration=400
            )
            
        # Crear animaciones
        old_anim_id = self.create_animation(old_widget, AnimationType.SLIDE_OUT, old_config)
        new_anim_id = self.create_animation(new_widget, AnimationType.SLIDE_IN, new_config)
        
        # Crear grupo paralelo
        group_id = self.create_parallel([old_anim_id, new_anim_id], f"page_transition_{direction}")
        
        return group_id
        
    def create_notification_animation(self, widget: QWidget, 
                                     slide_from: str = "top") -> str:
        """Crear animación para notificación"""
        config = AnimationConfig(
            duration=300,
            easing=EasingPreset.EASE_OUT
        )
        
        # Posición inicial según dirección
        if slide_from == "top":
            config.offset_start = QPoint(0, -widget.height())
            config.offset_end = QPoint(0, 0)
            anim_type = AnimationType.SLIDE_DOWN
        elif slide_from == "bottom":
            config.offset_start = QPoint(0, widget.height())
            config.offset_end = QPoint(0, 0)
            anim_type = AnimationType.SLIDE_UP
        elif slide_from == "left":
            config.offset_start = QPoint(-widget.width(), 0)
            config.offset_end = QPoint(0, 0)
            anim_type = AnimationType.SLIDE_IN
        else:  # right
            config.offset_start = QPoint(widget.width(), 0)
            config.offset_end = QPoint(0, 0)
            anim_type = AnimationType.SLIDE_IN
            
        animation_id = self.create_animation(widget, anim_type, config)
        return animation_id
        
    def create_loading_animation(self, widget: QWidget) -> str:
        """Crear animación de carga (spinner)"""
        config = AnimationConfig(
            duration=1000,
            rotation_start=0,
            rotation_end=360,
            loops=-1  # Infinito
        )
        
        animation_id = self.create_animation(widget, AnimationType.ROTATE, config)
        return animation_id