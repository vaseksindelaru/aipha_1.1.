#!/usr/bin/env python3
"""
Data System Component for Aipha_1.1
Implementación del sistema data_system inspirado en Aipha_0.3.1
Adaptado para el contexto de Aipha_1.1 con mejoras de validación Oracle
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
import logging
import sqlite3
import json
from typing import Dict, Any, List, Optional, Tuple
import requests
from dataclasses import dataclass
from abc import ABC, abstractmethod

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%dT%H:%M:%SZ'
)
logger = logging.getLogger(__name__)


@dataclass
class DataRequest:
    """Solicitud de datos para el sistema"""
    symbol: str
    start_date: datetime
    end_date: datetime
    timeframe: str = '1d'
    source: str = 'binance'
    include_volume: bool = True


@dataclass
class MarketData:
    """Datos de mercado estructurados"""
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    symbol: str


class DataSystemInterface(ABC):
    """Interfaz base para el sistema de datos"""
    
    @abstractmethod
    def fetch_data(self, request: DataRequest) -> pd.DataFrame:
        """Obtiene datos del mercado"""
        pass
    
    @abstractmethod
    def validate_data(self, data: pd.DataFrame) -> bool:
        """Valida la calidad de los datos"""
        pass
    
    @abstractmethod
    def store_data(self, data: pd.DataFrame, metadata: Dict[str, Any]) -> bool:
        """Almacena datos en el sistema"""
        pass


class BinanceDataSystem(DataSystemInterface):
    """Sistema de datos de Binance para Aipha_1.1"""
    
    def __init__(self, storage_path: str = "data_system"):
        self.storage_path = Path(storage_path)
        self.db_file = self.storage_path / "market_data.db"
        self.cache_dir = self.storage_path / "cache"
        
        # Ensure directories exist
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        self._initialize_database()
    
    def _initialize_database(self):
        """Inicializa la base de datos de datos de mercado"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        # Tabla de datos de mercado
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS market_data (
                timestamp TEXT PRIMARY KEY,
                symbol TEXT NOT NULL,
                open REAL NOT NULL,
                high REAL NOT NULL,
                low REAL NOT NULL,
                close REAL NOT NULL,
                volume REAL NOT NULL,
                source TEXT DEFAULT 'binance',
                quality_score REAL DEFAULT 1.0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabla de metadatos de datos
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS data_metadata (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                start_date TEXT NOT NULL,
                end_date TEXT NOT NULL,
                timeframe TEXT NOT NULL,
                source TEXT NOT NULL,
                records_count INTEGER,
                quality_score REAL,
                validation_status TEXT DEFAULT 'pending',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def fetch_data(self, request: DataRequest) -> pd.DataFrame:
        """Obtiene datos del mercado desde Binance"""
        
        logger.info(f"Obteniendo datos de {request.symbol} desde {request.start_date} hasta {request.end_date}")
        
        # Verificar si los datos ya existen en caché
        cached_data = self._check_cache(request)
        if cached_data is not None:
            logger.info("Datos encontrados en caché")
            return cached_data
        
        # Simular obtención de datos (en producción, esto conectaría a la API real)
        data = self._simular_datos_binance(request)
        
        # Validar datos
        if self.validate_data(data):
            # Almacenar en caché
            self._store_cache(data, request)
            return data
        else:
            logger.error("Datos no válidos")
            return pd.DataFrame()
    
    def _simular_datos_binance(self, request: DataRequest) -> pd.DataFrame:
        """Simula datos de Binance para demostración"""
        
        # Generar fechas
        dates = pd.date_range(start=request.start_date, end=request.end_date, freq='D')
        
        # Generar datos sintéticos pero realistas
        n_days = len(dates)
        
        # Precio base con tendencia aleatoria
        base_price = 100
        price_trend = np.random.randn(n_days).cumsum() * 2
        
        # Generar datos OHLCV
        data = pd.DataFrame({
            'timestamp': dates,
            'open': base_price + price_trend,
            'high': base_price + price_trend + np.abs(np.random.randn(n_days)) * 1.5,
            'low': base_price + price_trend - np.abs(np.random.randn(n_days)) * 1.5,
            'close': base_price + price_trend + np.random.randn(n_days) * 0.5,
            'volume': np.random.randint(1000000, 10000000, n_days)
        })
        
        # Asegurar consistencia de precios
        data['high'] = np.maximum(data['high'], data['close'])
        data['low'] = np.minimum(data['low'], data['close'])
        data['open'] = data['close'].shift(1).fillna(data['open'])
        
        # Agregar símbolo y normalizar timestamp
        data['symbol'] = request.symbol
        data['timestamp'] = data['timestamp'].dt.strftime('%Y-%m-%dT%H:%M:%SZ')
        
        return data
    
    def _check_cache(self, request: DataRequest) -> Optional[pd.DataFrame]:
        """Verifica si los datos están en caché"""
        
        cache_file = self.cache_dir / f"{request.symbol}_{request.start_date.date()}_{request.end_date.date()}.parquet"
        
        if cache_file.exists():
            try:
                data = pd.read_parquet(cache_file)
                # Validar que los datos sean completos
                if len(data) > 0 and self.validate_data(data):
                    return data
            except Exception as e:
                logger.error(f"Error al leer caché: {e}")
        
        return None
    
    def _store_cache(self, data: pd.DataFrame, request: DataRequest) -> bool:
        """Almacena datos en caché"""
        
        try:
            cache_file = self.cache_dir / f"{request.symbol}_{request.start_date.date()}_{request.end_date.date()}.parquet"
            data.to_parquet(cache_file, compression='gzip')
            return True
        except Exception as e:
            logger.error(f"Error al guardar caché: {e}")
            return False
    
    def validate_data(self, data: pd.DataFrame) -> bool:
        """Valida la calidad de los datos"""
        
        if data.empty:
            return False
        
        # Verificar columnas requeridas
        required_columns = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
        if not all(col in data.columns for col in required_columns):
            return False
        
        # Verificar consistencia de precios
        if (data['high'] < data['low']).any():
            return False
        
        if (data['close'] > data['high']).any() or (data['close'] < data['low']).any():
            return False
        
        # Verificar valores no negativos
        if (data[['open', 'high', 'low', 'close']] < 0).any().any():
            return False
        
        if (data['volume'] < 0).any():
            return False
        
        # Verificar duplicados
        if data.duplicated(subset=['timestamp']).any():
            return False
        
        return True
    
    def store_data(self, data: pd.DataFrame, metadata: Dict[str, Any]) -> bool:
        """Almacena datos en el sistema"""
        
        logger.info("Almacenando datos en el sistema")
        
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            # Insertar datos de mercado
            for _, row in data.iterrows():
                cursor.execute('''
                    INSERT OR REPLACE INTO market_data 
                    (timestamp, symbol, open, high, low, close, volume, source, quality_score)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    row['timestamp'], metadata['symbol'], row['open'], row['high'], 
                    row['low'], row['close'], row['volume'], 'binance', 0.95
                ))
            
            # Insertar metadatos
            cursor.execute('''
                INSERT INTO data_metadata 
                (symbol, start_date, end_date, timeframe, source, records_count, quality_score, validation_status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                metadata['symbol'], metadata['start_date'], metadata['end_date'],
                metadata['timeframe'], 'binance', len(data), 0.95, 'validated'
            ))
            
            conn.commit()
            conn.close()
            
            logger.info(f"Datos almacenados exitosamente: {len(data)} registros")
            return True
            
        except Exception as e:
            logger.error(f"Error al almacenar datos: {e}")
            return False
    
    def get_data_quality_metrics(self, symbol: str, start_date: str, end_date: str) -> Dict[str, Any]:
        """Obtiene métricas de calidad de los datos"""
        
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT AVG(quality_score), COUNT(*), MIN(timestamp), MAX(timestamp)
            FROM market_data
            WHERE symbol = ? AND timestamp >= ? AND timestamp <= ?
        ''', (symbol, start_date, end_date))
        
        result = cursor.fetchone()
        conn.close()
        
        return {
            'avg_quality_score': result[0] if result[0] is not None else 0,
            'total_records': result[1] if result[1] is not None else 0,
            'date_range': {
                'start': result[2],
                'end': result[3]
            }
        }
    
    def get_data_summary(self, symbol: str, start_date: str, end_date: str) -> Dict[str, Any]:
        """Obtiene resumen de datos para análisis"""
        
        data = self.fetch_data(DataRequest(
            symbol=symbol,
            start_date=datetime.fromisoformat(start_date),
            end_date=datetime.fromisoformat(end_date)
        ))
        
        if data.empty:
            return {}
        
        return {
            'symbol': symbol,
            'period': f"{start_date} to {end_date}",
            'total_records': len(data),
            'price_stats': {
                'min_close': data['close'].min(),
                'max_close': data['close'].max(),
                'avg_close': data['close'].mean(),
                'std_close': data['close'].std()
            },
            'volume_stats': {
                'total_volume': data['volume'].sum(),
                'avg_volume': data['volume'].mean(),
                'max_volume': data['volume'].max()
            },
            'volatility_metrics': {
                'avg_daily_return': data['close'].pct_change().mean(),
                'volatility': data['close'].pct_change().std()
            }
        }


class DataQualityManager:
    """Gestiona la calidad de los datos del sistema"""
    
    def __init__(self, data_system: DataSystemInterface):
        self.data_system = data_system
    
    def ejecutar_validacion_calidad(self, symbol: str, start_date: str, end_date: str) -> Dict[str, Any]:
        """Ejecuta validación completa de calidad de datos"""
        
        logger.info(f"Ejecutando validación de calidad para {symbol}")
        
        # Obtener datos
        data = self.data_system.fetch_data(DataRequest(
            symbol=symbol,
            start_date=datetime.fromisoformat(start_date),
            end_date=datetime.fromisoformat(end_date)
        ))
        
        if data.empty:
            return {'error': 'No hay datos disponibles'}
        
        # Calcular métricas de calidad
        metrics = self.data_system.get_data_quality_metrics(symbol, start_date, end_date)
        
        # Validar integridad de datos
        integrity_checks = {
            'completitud': len(data) / (pd.to_datetime(end_date) - pd.to_datetime(start_date)).days,
            'consistencia_precios': self._validar_consistencia_precios(data),
            'continuidad_temporal': self._validar_continuidad_temporal(data),
            'outliers': self._detectar_outliers(data)
        }
        
        # Calcular puntuación general de calidad
        quality_score = self._calcular_puntuacion_calidad(metrics, integrity_checks)
        
        return {
            'symbol': symbol,
            'period': f"{start_date} to {end_date}",
            'quality_score': quality_score,
            'metrics': metrics,
            'integrity_checks': integrity_checks,
            'status': 'validated' if quality_score > 0.8 else 'needs_review'
        }
    
    def _validar_consistencia_precios(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Valida la consistencia de precios OHLC"""
        
        issues = []
        
        # Verificar que high >= low
        high_low_issues = (data['high'] < data['low']).sum()
        if high_low_issues > 0:
            issues.append(f"{high_low_issues} casos donde high < low")
        
        # Verificar que close está entre high y low
        close_range_issues = ((data['close'] > data['high']) | (data['close'] < data['low'])).sum()
        if close_range_issues > 0:
            issues.append(f"{close_range_issues} casos donde close fuera de rango")
        
        return {
            'total_issues': len(issues),
            'issues': issues,
            'is_valid': len(issues) == 0
        }
    
    def _validar_continuidad_temporal(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Valida la continuidad temporal de los datos"""
        
        # Verificar gaps en el tiempo
        expected_dates = pd.date_range(
            start=data['timestamp'].min(),
            end=data['timestamp'].max(),
            freq='D'
        )
        
        actual_dates = pd.to_datetime(data['timestamp'])
        missing_dates = expected_dates.difference(actual_dates)
        
        return {
            'missing_dates': len(missing_dates),
            'missing_percentage': len(missing_dates) / len(expected_dates) * 100,
            'is_continuous': len(missing_dates) == 0
        }
    
    def _detectar_outliers(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Detecta outliers en los datos"""
        
        outliers = {}
        
        # Outliers en precios usando IQR
        for col in ['open', 'high', 'low', 'close']:
            Q1 = data[col].quantile(0.25)
            Q3 = data[col].quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            
            outliers[col] = ((data[col] < lower_bound) | (data[col] > upper_bound)).sum()
        
        # Outliers en volumen
        vol_Q1 = data['volume'].quantile(0.25)
        vol_Q3 = data['volume'].quantile(0.75)
        vol_IQR = vol_Q3 - vol_Q1
        vol_lower = vol_Q1 - 1.5 * vol_IQR
        vol_upper = vol_Q3 + 1.5 * vol_IQR
        
        outliers['volume'] = ((data['volume'] < vol_lower) | (data['volume'] > vol_upper)).sum()
        
        return {
            'outliers_by_column': outliers,
            'total_outliers': sum(outliers.values()),
            'outlier_percentage': sum(outliers.values()) / len(data) * 100
        }
    
    def _calcular_puntuacion_calidad(self, metrics: Dict[str, Any], integrity_checks: Dict[str, Any]) -> float:
        """Calcula puntuación general de calidad"""
        
        score = 1.0  # Puntuación base
        
        # Penalizar por issues de integridad
        if not integrity_checks['consistencia_precios']['is_valid']:
            score -= 0.2
        
        if not integrity_checks['continuidad_temporal']['is_continuous']:
            score -= 0.1
        
        # Penalizar por outliers
        outlier_pct = integrity_checks['outliers']['outlier_percentage']
        if outlier_pct > 5:
            score -= 0.1
        
        # Penalizar por missing dates
        missing_pct = integrity_checks['continuidad_temporal']['missing_percentage']
        if missing_pct > 2:
            score -= 0.05
        
        return max(0.0, min(1.0, score))


# Función principal para prueba
def ejecutar_prueba_data_system():
    """Ejecuta prueba del sistema de datos"""
    
    print("=== INICIANDO PRUEBA DEL SISTEMA DE DATOS ===")
    
    # Inicializar sistema
    data_system = BinanceDataSystem()
    
    # Ejecutar prueba de obtención de datos
    request = DataRequest(
        symbol='BTCUSDT',
        start_date=datetime(2024, 1, 1),
        end_date=datetime(2024, 1, 31),
        timeframe='1d'
    )
    
    print(f"Obteniendo datos para {request.symbol}...")
    data = data_system.fetch_data(request)
    
    if not data.empty:
        print(f"Datos obtenidos exitosamente: {len(data)} registros")
        
        # Mostrar resumen de datos
        summary = data_system.get_data_summary(
            symbol='BTCUSDT',
            start_date='2024-01-01',
            end_date='2024-01-31'
        )
        
        print("\nResumen de datos:")
        print(json.dumps(summary, indent=2, default=str))
        
        # Ejecutar validación de calidad
        print("\nEjecutando validación de calidad...")
        validation_result = data_system.get_data_quality_manager().ejecutar_validacion_calidad(
            symbol='BTCUSDT',
            start_date='2024-01-01',
            end_date='2024-01-31'
        )
        
        print("\nResultado de validación:")
        print(json.dumps(validation_result, indent=2, default=str))
        
        print("\n=== PRUEBA DEL SISTEMA DE DATOS COMPLETADA ===")
        
        return validation_result
        
    else:
        print("Error al obtener datos")
        return None


if __name__ == "__main__":
    ejecutar_prueba_data_system()