#!/usr/bin/env python3
"""
WeatherTool - Herramienta MCP para obtener información del clima
"""

import asyncio
import aiohttp
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
import json

from mcp.types import Tool, TextContent

@dataclass
class WeatherData:
    """Datos del clima"""
    temperature: float
    feels_like: float
    humidity: int
    pressure: int
    wind_speed: float
    wind_direction: int
    description: str
    icon: str
    visibility: int
    clouds: int
    precipitation: float
    timestamp: datetime
    sunrise: Optional[datetime] = None
    sunset: Optional[datetime] = None
    
@dataclass
class ForecastData:
    """Datos de pronóstico"""
    date: datetime
    temperature_min: float
    temperature_max: float
    description: str
    icon: str
    precipitation: float
    humidity: int

class WeatherTool:
    """Herramienta para obtener información del clima"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.base_url = "http://api.openweathermap.org/data/2.5"
        self.cache: Dict[str, Dict] = {}
        self.cache_duration = timedelta(minutes=10)
        
    def get_tools(self) -> List[Tool]:
        """Obtener herramientas disponibles"""
        return [
            Tool(
                name="get_current_weather",
                description="Obtener clima actual por ciudad o coordenadas",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "city": {
                            "type": "string",
                            "description": "Nombre de la ciudad (ej: 'Lima,PE')"
                        },
                        "lat": {
                            "type": "number",
                            "description": "Latitud"
                        },
                        "lon": {
                            "type": "number",
                            "description": "Longitud"
                        },
                        "units": {
                            "type": "string",
                            "description": "Unidades de temperatura",
                            "enum": ["metric", "imperial", "standard"],
                            "default": "metric"
                        },
                        "lang": {
                            "type": "string",
                            "description": "Idioma para descripciones",
                            "default": "es"
                        }
                    }
                }
            ),
            Tool(
                name="get_weather_forecast",
                description="Obtener pronóstico del clima",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "city": {
                            "type": "string",
                            "description": "Nombre de la ciudad"
                        },
                        "lat": {
                            "type": "number",
                            "description": "Latitud"
                        },
                        "lon": {
                            "type": "number",
                            "description": "Longitud"
                        },
                        "days": {
                            "type": "integer",
                            "description": "Número de días de pronóstico (1-5)",
                            "minimum": 1,
                            "maximum": 5,
                            "default": 3
                        },
                        "units": {
                            "type": "string",
                            "description": "Unidades de temperatura",
                            "enum": ["metric", "imperial", "standard"],
                            "default": "metric"
                        },
                        "lang": {
                            "type": "string",
                            "description": "Idioma para descripciones",
                            "default": "es"
                        }
                    }
                }
            ),
            Tool(
                name="get_weather_alerts",
                description="Obtener alertas meteorológicas",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "country": {
                            "type": "string",
                            "description": "Código de país (ej: 'PE')"
                        },
                        "region": {
                            "type": "string",
                            "description": "Región o estado"
                        }
                    }
                }
            ),
            Tool(
                name="get_air_quality",
                description="Obtener calidad del aire",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "city": {
                            "type": "string",
                            "description": "Nombre de la ciudad"
                        },
                        "lat": {
                            "type": "number",
                            "description": "Latitud"
                        },
                        "lon": {
                            "type": "number",
                            "description": "Longitud"
                        }
                    }
                }
            ),
            Tool(
                name="convert_units",
                description="Convertir unidades meteorológicas",
                inputSchema={
                    "type": "object",
                    "required": ["value", "from_unit", "to_unit"],
                    "properties": {
                        "value": {
                            "type": "number",
                            "description": "Valor a convertir"
                        },
                        "from_unit": {
                            "type": "string",
                            "description": "Unidad de origen",
                            "enum": ["celsius", "fahrenheit", "kelvin", "kmh", "mph", "mps", "hpa", "inhg"]
                        },
                        "to_unit": {
                            "type": "string",
                            "description": "Unidad de destino",
                            "enum": ["celsius", "fahrenheit", "kelvin", "kmh", "mph", "mps", "hpa", "inhg"]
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
            
        return await handler(arguments)
        
    async def handle_get_current_weather(self, args: Dict) -> List[Any]:
        """Obtener clima actual"""
        # Verificar API key
        if not self.api_key:
            return [TextContent(
                type="text", 
                text="Error: API key de OpenWeatherMap no configurada"
            )]
            
        # Determinar parámetros de ubicación
        params = {
            "appid": self.api_key,
            "units": args.get("units", "metric"),
            "lang": args.get("lang", "es")
        }
        
        if "city" in args:
            params["q"] = args["city"]
            cache_key = f"weather_{args['city']}_{params['units']}_{params['lang']}"
        elif "lat" in args and "lon" in args:
            params["lat"] = args["lat"]
            params["lon"] = args["lon"]
            cache_key = f"weather_{args['lat']}_{args['lon']}_{params['units']}_{params['lang']}"
        else:
            return [TextContent(
                type="text", 
                text="Error: Debe proporcionar ciudad o coordenadas"
            )]
            
        # Verificar cache
        if cache_key in self.cache:
            cached_data = self.cache[cache_key]
            cache_time = datetime.fromisoformat(cached_data['timestamp'])
            if datetime.now() - cache_time < self.cache_duration:
                return self._format_weather_response(cached_data['data'])
                
        # Hacer request a API
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.base_url}/weather",
                    params=params,
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    
                    if response.status != 200:
                        error_text = await response.text()
                        return [TextContent(
                            type="text", 
                            text=f"Error de API: {response.status} - {error_text}"
                        )]
                        
                    data = await response.json()
                    
                    # Guardar en cache
                    self.cache[cache_key] = {
                        'data': data,
                        'timestamp': datetime.now().isoformat()
                    }
                    
                    return self._format_weather_response(data)
                    
        except asyncio.TimeoutError:
            return [TextContent(
                type="text", 
                text="Error: Timeout al conectar con el servicio del clima"
            )]
        except Exception as e:
            return [TextContent(
                type="text", 
                text=f"Error obteniendo clima: {str(e)}"
            )]
            
    async def handle_get_weather_forecast(self, args: Dict) -> List[Any]:
        """Obtener pronóstico del clima"""
        if not self.api_key:
            return [TextContent(
                type="text", 
                text="Error: API key de OpenWeatherMap no configurada"
            )]
            
        params = {
            "appid": self.api_key,
            "units": args.get("units", "metric"),
            "lang": args.get("lang", "es"),
            "cnt": args.get("days", 3) * 8  # 8 pronósticos por día
        }
        
        if "city" in args:
            params["q"] = args["city"]
            cache_key = f"forecast_{args['city']}_{params['units']}_{params['lang']}_{params['cnt']}"
        elif "lat" in args and "lon" in args:
            params["lat"] = args["lat"]
            params["lon"] = args["lon"]
            cache_key = f"forecast_{args['lat']}_{args['lon']}_{params['units']}_{params['lang']}_{params['cnt']}"
        else:
            return [TextContent(
                type="text", 
                text="Error: Debe proporcionar ciudad o coordenadas"
            )]
            
        # Verificar cache
        if cache_key in self.cache:
            cached_data = self.cache[cache_key]
            cache_time = datetime.fromisoformat(cached_data['timestamp'])
            if datetime.now() - cache_time < self.cache_duration:
                return self._format_forecast_response(cached_data['data'], args.get("days", 3))
                
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.base_url}/forecast",
                    params=params,
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    
                    if response.status != 200:
                        error_text = await response.text()
                        return [TextContent(
                            type="text", 
                            text=f"Error de API: {response.status} - {error_text}"
                        )]
                        
                    data = await response.json()
                    
                    # Guardar en cache
                    self.cache[cache_key] = {
                        'data': data,
                        'timestamp': datetime.now().isoformat()
                    }
                    
                    return self._format_forecast_response(data, args.get("days", 3))
                    
        except asyncio.TimeoutError:
            return [TextContent(
                type="text", 
                text="Error: Timeout al conectar con el servicio del clima"
            )]
        except Exception as e:
            return [TextContent(
                type="text", 
                text=f"Error obteniendo pronóstico: {str(e)}"
            )]
            
    async def handle_get_weather_alerts(self, args: Dict) -> List[Any]:
        """Obtener alertas meteorológicas"""
        # OpenWeatherMap no tiene API gratuita para alertas
        # Podríamos usar otras fuentes o simular
        
        country = args.get("country", "US")
        region = args.get("region", "")
        
        # Simulación de alertas (en producción, usar API real)
        simulated_alerts = [
            {
                "event": "Tormenta eléctrica",
                "area": f"{region if region else country}",
                "severity": "Moderada",
                "description": "Tormentas eléctricas esperadas esta tarde",
                "effective": datetime.now().isoformat(),
                "expires": (datetime.now() + timedelta(hours=6)).isoformat()
            }
        ]
        
        return self._format_alerts_response(simulated_alerts)
        
    async def handle_get_air_quality(self, args: Dict) -> List[Any]:
        """Obtener calidad del aire"""
        if not self.api_key:
            return [TextContent(
                type="text", 
                text="Error: API key de OpenWeatherMap no configurada"
            )]
            
        params = {
            "appid": self.api_key
        }
        
        if "city" in args:
            # Primero obtener coordenadas de la ciudad
            geocode_params = {
                "q": args["city"],
                "appid": self.api_key,
                "limit": 1
            }
            
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(
                        "http://api.openweathermap.org/geo/1.0/direct",
                        params=geocode_params,
                        timeout=aiohttp.ClientTimeout(total=10)
                    ) as response:
                        
                        if response.status != 200:
                            return [TextContent(
                                type="text", 
                                text=f"Error obteniendo coordenadas: {response.status}"
                            )]
                            
                        geodata = await response.json()
                        if not geodata:
                            return [TextContent(
                                type="text", 
                                text=f"Ciudad no encontrada: {args['city']}"
                            )]
                            
                        params["lat"] = geodata[0]["lat"]
                        params["lon"] = geodata[0]["lon"]
                        
            except Exception as e:
                return [TextContent(
                    type="text", 
                    text=f"Error obteniendo coordenadas: {str(e)}"
                )]
                
        elif "lat" in args and "lon" in args:
            params["lat"] = args["lat"]
            params["lon"] = args["lon"]
        else:
            return [TextContent(
                type="text", 
                text="Error: Debe proporcionar ciudad o coordenadas"
            )]
            
        cache_key = f"airquality_{params.get('lat')}_{params.get('lon')}"
        
        # Verificar cache
        if cache_key in self.cache:
            cached_data = self.cache[cache_key]
            cache_time = datetime.fromisoformat(cached_data['timestamp'])
            if datetime.now() - cache_time < self.cache_duration:
                return self._format_air_quality_response(cached_data['data'])
                
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.base_url}/air_pollution",
                    params=params,
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as response:
                    
                    if response.status != 200:
                        error_text = await response.text()
                        return [TextContent(
                            type="text", 
                            text=f"Error de API: {response.status} - {error_text}"
                        )]
                        
                    data = await response.json()
                    
                    # Guardar en cache
                    self.cache[cache_key] = {
                        'data': data,
                        'timestamp': datetime.now().isoformat()
                    }
                    
                    return self._format_air_quality_response(data)
                    
        except asyncio.TimeoutError:
            return [TextContent(
                type="text", 
                text="Error: Timeout al conectar con el servicio"
            )]
        except Exception as e:
            return [TextContent(
                type="text", 
                text=f"Error obteniendo calidad del aire: {str(e)}"
            )]
            
    async def handle_convert_units(self, args: Dict) -> List[Any]:
        """Convertir unidades meteorológicas"""
        value = args["value"]
        from_unit = args["from_unit"]
        to_unit = args["to_unit"]
        
        try:
            converted = self._convert_unit(value, from_unit, to_unit)
            
            return [TextContent(
                type="text",
                text=f"{value} {from_unit} = {converted:.2f} {to_unit}"
            )]
            
        except ValueError as e:
            return [TextContent(
                type="text",
                text=f"Error de conversión: {str(e)}"
            )]
            
    def _format_weather_response(self, data: Dict) -> List[TextContent]:
        """Formatear respuesta de clima actual"""
        # Extraer datos
        main = data.get("main", {})
        weather = data.get("weather", [{}])[0]
        wind = data.get("wind", {})
        sys = data.get("sys", {})
        
        # Temperaturas
        temp = main.get("temp", 0)
        feels_like = main.get("feels_like", temp)
        temp_min = main.get("temp_min", temp)
        temp_max = main.get("temp_max", temp)
        
        # Descripción
        description = weather.get("description", "Desconocido").capitalize()
        icon = weather.get("icon", "")
        
        # Otros datos
        humidity = main.get("humidity", 0)
        pressure = main.get("pressure", 0)
        wind_speed = wind.get("speed", 0)
        wind_deg = wind.get("deg", 0)
        visibility = data.get("visibility", 0) / 1000 if data.get("visibility") else 0  # m a km
        clouds = data.get("clouds", {}).get("all", 0)
        
        # Ciudad y país
        city = data.get("name", "Desconocido")
        country = sys.get("country", "")
        
        # Fechas
        dt = datetime.fromtimestamp(data.get("dt", 0))
        sunrise = datetime.fromtimestamp(sys.get("sunrise", 0)) if sys.get("sunrise") else None
        sunset = datetime.fromtimestamp(sys.get("sunset", 0)) if sys.get("sunset") else None
        
        # Formatear respuesta
        response = f"🌤️ **Clima en {city}, {country}**\n\n"
        response += f"**Temperatura:** {temp}°C (Sensación: {feels_like}°C)\n"
        response += f"**Mín/Máx:** {temp_min}°C / {temp_max}°C\n"
        response += f"**Condición:** {description}\n"
        response += f"**Humedad:** {humidity}%\n"
        response += f"**Presión:** {pressure} hPa\n"
        response += f"**Viento:** {wind_speed} m/s, {self._wind_direction(wind_deg)}\n"
        response += f"**Visibilidad:** {visibility:.1f} km\n"
        response += f"**Nubosidad:** {clouds}%\n"
        
        if sunrise and sunset:
            response += f"**Amanecer:** {sunrise.strftime('%H:%M')}\n"
            response += f"**Atardecer:** {sunset.strftime('%H:%M')}\n"
            
        response += f"\n*Actualizado: {dt.strftime('%Y-%m-%d %H:%M')}*"
        
        return [TextContent(type="text", text=response)]
        
    def _format_forecast_response(self, data: Dict, days: int) -> List[TextContent]:
        """Formatear respuesta de pronóstico"""
        forecast_list = data.get("list", [])
        city = data.get("city", {}).get("name", "Desconocido")
        
        if not forecast_list:
            return [TextContent(type="text", text="No hay datos de pronóstico disponibles")]
            
        # Agrupar por día
        daily_forecasts = {}
        for forecast in forecast_list:
            dt = datetime.fromtimestamp(forecast.get("dt", 0))
            day_key = dt.strftime("%Y-%m-%d")
            
            if day_key not in daily_forecasts:
                daily_forecasts[day_key] = {
                    "date": dt,
                    "temps": [],
                    "descriptions": [],
                    "icons": [],
                    "humidity": [],
                    "precipitation": 0
                }
                
            # Temperatura
            main = forecast.get("main", {})
            daily_forecasts[day_key]["temps"].append(main.get("temp", 0))
            
            # Descripción
            weather = forecast.get("weather", [{}])[0]
            daily_forecasts[day_key]["descriptions"].append(
                weather.get("description", "").capitalize()
            )
            daily_forecasts[day_key]["icons"].append(weather.get("icon", ""))
            
            # Humedad
            daily_forecasts[day_key]["humidity"].append(main.get("humidity", 0))
            
            # Precipitación
            rain = forecast.get("rain", {}).get("3h", 0)
            daily_forecasts[day_key]["precipitation"] += rain
            
        # Formatear respuesta
        response = f"📅 **Pronóstico para {city} ({days} días)**\n\n"
        
        for i, (day_key, day_data) in enumerate(daily_forecasts.items()):
            if i >= days:
                break
                
            date_str = day_data["date"].strftime("%A %d")
            temp_min = min(day_data["temps"])
            temp_max = max(day_data["temps"])
            avg_humidity = sum(day_data["humidity"]) // len(day_data["humidity"])
            
            # Descripción más común
            from collections import Counter
            most_common_desc = Counter(day_data["descriptions"]).most_common(1)
            description = most_common_desc[0][0] if most_common_desc else "Variable"
            
            response += f"**{date_str}:**\n"
            response += f"  {description}\n"
            response += f"  Temp: {temp_min:.1f}°C - {temp_max:.1f}°C\n"
            response += f"  Humedad: {avg_humidity}%\n"
            
            if day_data["precipitation"] > 0:
                response += f"  Precipitación: {day_data['precipitation']:.1f} mm\n"
                
            response += "\n"
            
        return [TextContent(type="text", text=response)]
        
    def _format_alerts_response(self, alerts: List[Dict]) -> List[TextContent]:
        """Formatear respuesta de alertas"""
        if not alerts:
            return [TextContent(type="text", text="No hay alertas meteorológicas activas")]
            
        response = "⚠️ **Alertas Meteorológicas**\n\n"
        
        for alert in alerts:
            response += f"**{alert['event']}** - {alert['severity']}\n"
            response += f"Área: {alert['area']}\n"
            response += f"Descripción: {alert['description']}\n"
            response += f"Válido: {alert['effective']} hasta {alert['expires']}\n\n"
            
        return [TextContent(type="text", text=response)]
        
    def _format_air_quality_response(self, data: Dict) -> List[TextContent]:
        """Formatear respuesta de calidad del aire"""
        aqi_data = data.get("list", [{}])[0]
        components = aqi_data.get("components", {})
        aqi = aqi_data.get("main", {}).get("aqi", 1)
        
        # Índice de calidad del aire (1-5)
        aqi_levels = {
            1: "Buena",
            2: "Moderada",
            3: "Regular para grupos sensibles",
            4: "Mala",
            5: "Muy mala"
        }
        
        aqi_description = aqi_levels.get(aqi, "Desconocida")
        
        response = f"🌫️ **Calidad del Aire**\n\n"
        response += f"**Índice AQI:** {aqi} ({aqi_description})\n\n"
        response += "**Contaminantes:**\n"
        
        pollutants = {
            "co": ("Monóxido de carbono", "μg/m³"),
            "no": ("Óxido nítrico", "μg/m³"),
            "no2": ("Dióxido de nitrógeno", "μg/m³"),
            "o3": ("Ozono", "μg/m³"),
            "so2": ("Dióxido de azufre", "μg/m³"),
            "pm2_5": ("Partículas finas", "μg/m³"),
            "pm10": ("Partículas inhalables", "μg/m³"),
            "nh3": ("Amoníaco", "μg/m³")
        }
        
        for key, (name, unit) in pollutants.items():
            value = components.get(key)
            if value is not None:
                response += f"  {name}: {value} {unit}\n"
                
        return [TextContent(type="text", text=response)]
        
    def _convert_unit(self, value: float, from_unit: str, to_unit: str) -> float:
        """Convertir unidades meteorológicas"""
        # Temperatura
        if from_unit == "celsius" and to_unit == "fahrenheit":
            return (value * 9/5) + 32
        elif from_unit == "celsius" and to_unit == "kelvin":
            return value + 273.15
        elif from_unit == "fahrenheit" and to_unit == "celsius":
            return (value - 32) * 5/9
        elif from_unit == "fahrenheit" and to_unit == "kelvin":
            return (value - 32) * 5/9 + 273.15
        elif from_unit == "kelvin" and to_unit == "celsius":
            return value - 273.15
        elif from_unit == "kelvin" and to_unit == "fahrenheit":
            return (value - 273.15) * 9/5 + 32
            
        # Velocidad del viento
        elif from_unit == "kmh" and to_unit == "mph":
            return value * 0.621371
        elif from_unit == "kmh" and to_unit == "mps":
            return value * 0.277778
        elif from_unit == "mph" and to_unit == "kmh":
            return value * 1.60934
        elif from_unit == "mph" and to_unit == "mps":
            return value * 0.44704
        elif from_unit == "mps" and to_unit == "kmh":
            return value * 3.6
        elif from_unit == "mps" and to_unit == "mph":
            return value * 2.23694
            
        # Presión
        elif from_unit == "hpa" and to_unit == "inhg":
            return value * 0.02953
        elif from_unit == "inhg" and to_unit == "hpa":
            return value / 0.02953
            
        # Misma unidad
        elif from_unit == to_unit:
            return value
            
        else:
            raise ValueError(f"Conversión no soportada: {from_unit} -> {to_unit}")
            
    def _wind_direction(self, degrees: float) -> str:
        """Convertir grados a dirección del viento"""
        if degrees is None:
            return "Desconocida"
            
        directions = [
            "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
            "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"
        ]
        
        index = round(degrees / 22.5) % 16
        return directions[index]
        
    def set_api_key(self, api_key: str):
        """Establecer API key"""
        self.api_key = api_key
        
    def clear_cache(self):
        """Limpiar cache"""
        self.cache.clear()