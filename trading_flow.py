#!/usr/bin/env python3
"""
Trading Flow Component for Aipha_1.1
Implementa la capa 3: detección de señales y triple barrera
Inspirado en Aipha_0.3.1 con mejoras para validación Oracle
"""

import pandas as pd
import numpy as np
import json
from datetime import datetime, timedelta
from pathlib import Path
import logging
import sqlite3
from typing import Dict, Any, List, Optional, Tuple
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
class TradingSignal:
    """Representa una señal de trading detectada"""
    timestamp: datetime
    symbol: str
    signal_type: str
    strength: float
    confidence: float
    features: Dict[str, Any]
    metadata: Dict[str, Any]


@dataclass
class TripleBarrierResult:
    """Resultado de la evaluación triple barrera"""
    timestamp: datetime
    entry_price: float
    tp_price: float
    sl_price: float
    timeout_price: Optional[float]
    outcome: int  # 1=TP, -1=SL, 0=Timeout
    time_to_outcome: Optional[int]
    barrier_type: str  # 'fixed' o 'dynamic'
    atr_used: Optional[float]
    features: Dict[str, Any]


class SignalDetectorInterface(ABC):
    """Interfaz base para detectores de señales"""

    @abstractmethod
    def detect_signals(self, data: pd.DataFrame, **kwargs) -> List[TradingSignal]:
        """Detecta señales de trading en los datos"""
        pass

    @abstractmethod
    def validate_signal(self, signal: TradingSignal, data: pd.DataFrame) -> bool:
        """Valida la calidad de una señal"""
        pass


class KeyCandleDetector(SignalDetectorInterface):
    """Detector de velas clave basado en percentiles de tamaño"""

    def __init__(self, percentile_threshold: float = 0.95, min_body_ratio: float = 0.6):
        self.percentile_threshold = percentile_threshold
        self.min_body_ratio = min_body_ratio

    def detect_signals(self, data: pd.DataFrame, **kwargs) -> List[TradingSignal]:
        """Detecta velas clave basadas en percentiles de tamaño del cuerpo"""

        logger.info("Detectando velas clave...")

        # Calcular tamaño del cuerpo de las velas
        data_copy = data.copy()
        data_copy['body_size'] = abs(data_copy['close'] - data_copy['open'])
        data_copy['range_size'] = data_copy['high'] - data_copy['low']
        data_copy['body_ratio'] = data_copy['body_size'] / data_copy['range_size']

        # Calcular percentiles móviles
        window = kwargs.get('window', 20)
        data_copy['body_percentile'] = data_copy['body_size'].rolling(window=window, min_periods=1).quantile(self.percentile_threshold)

        # Identificar velas clave
        key_candles = data_copy[
            (data_copy['body_size'] >= data_copy['body_percentile']) &
            (data_copy['body_ratio'] >= self.min_body_ratio)
        ]

        signals = []
        for idx, row in key_candles.iterrows():
            # Evitar división por cero
            range_size = row['range_size'] if row['range_size'] > 0 else 0.0001
            strength = row['body_size'] / range_size if range_size > 0 else 0

            signal = TradingSignal(
                timestamp=pd.to_datetime(row['timestamp']),
                symbol=kwargs.get('symbol', 'UNKNOWN'),
                signal_type='key_candle',
                strength=strength,
                confidence=min(1.0, row['body_size'] / data_copy['body_size'].max()) if data_copy['body_size'].max() > 0 else 0,
                features={
                    'body_size': row['body_size'],
                    'range_size': range_size,
                    'body_ratio': row['body_ratio'],
                    'direction': 1 if row['close'] > row['open'] else -1,
                    'percentile_threshold': self.percentile_threshold
                },
                metadata={
                    'detector': 'KeyCandleDetector',
                    'window': window,
                    'min_body_ratio': self.min_body_ratio
                }
            )
            signals.append(signal)

        logger.info(f"Detectadas {len(signals)} velas clave")
        return signals

    def validate_signal(self, signal: TradingSignal, data: pd.DataFrame) -> bool:
        """Valida que la señal cumple con los criterios de calidad"""

        if signal.signal_type != 'key_candle':
            return False

        # Verificar que el cuerpo es significativo
        body_size = signal.features.get('body_size', 0)
        range_size = signal.features.get('range_size', 1)
        body_ratio = signal.features.get('body_ratio', 0)

        return (
            body_size > 0 and
            range_size > 0 and
            body_ratio >= self.min_body_ratio and
            body_ratio <= 1.0
        )


class AccumulationZoneDetector(SignalDetectorInterface):
    """Detector de zonas de acumulación basado en volumen y precio"""

    def __init__(self, volume_multiplier: float = 1.5, price_tightness: float = 0.02):
        self.volume_multiplier = volume_multiplier
        self.price_tightness = price_tightness

    def detect_signals(self, data: pd.DataFrame, **kwargs) -> List[TradingSignal]:
        """Detecta zonas de acumulación basadas en volumen y compresión de precio"""

        logger.info("Detectando zonas de acumulación...")

        data_copy = data.copy()

        # Calcular métricas de volumen
        volume_window = kwargs.get('volume_window', 20)
        data_copy['volume_ma'] = data_copy['volume'].rolling(window=volume_window, min_periods=1).mean()
        data_copy['volume_ratio'] = data_copy['volume'] / data_copy['volume_ma']

        # Calcular compresión de precio (range relativo)
        price_window = kwargs.get('price_window', 10)
        data_copy['price_range'] = data_copy['high'].rolling(price_window).max() - data_copy['low'].rolling(price_window).min()
        data_copy['avg_price'] = (data_copy['high'] + data_copy['low']) / 2
        data_copy['price_compression'] = data_copy['price_range'] / data_copy['avg_price']

        # Identificar zonas de acumulación
        accumulation_zones = data_copy[
            (data_copy['volume_ratio'] >= self.volume_multiplier) &
            (data_copy['price_compression'] <= self.price_tightness)
        ]

        signals = []
        for idx, row in accumulation_zones.iterrows():
            signal = TradingSignal(
                timestamp=pd.to_datetime(row['timestamp']),
                symbol=kwargs.get('symbol', 'UNKNOWN'),
                signal_type='accumulation_zone',
                strength=row['volume_ratio'] * (1 - row['price_compression']),
                confidence=min(1.0, row['volume_ratio'] / 3.0),
                features={
                    'volume_ratio': row['volume_ratio'],
                    'price_compression': row['price_compression'],
                    'volume_ma': row['volume_ma'],
                    'price_range': row['price_range'],
                    'avg_price': row['avg_price']
                },
                metadata={
                    'detector': 'AccumulationZoneDetector',
                    'volume_multiplier': self.volume_multiplier,
                    'price_tightness': self.price_tightness,
                    'volume_window': volume_window,
                    'price_window': price_window
                }
            )
            signals.append(signal)

        logger.info(f"Detectadas {len(signals)} zonas de acumulación")
        return signals

    def validate_signal(self, signal: TradingSignal, data: pd.DataFrame) -> bool:
        """Valida que la zona de acumulación es significativa"""

        if signal.signal_type != 'accumulation_zone':
            return False

        volume_ratio = signal.features.get('volume_ratio', 0)
        price_compression = signal.features.get('price_compression', 1)

        return (
            volume_ratio >= self.volume_multiplier and
            price_compression <= self.price_tightness and
            volume_ratio > 1.0
        )


class PotentialCaptureEngine:
    """Motor de triple barrera para evaluación de eventos históricos"""

    def __init__(self, **kwargs):
        self.cfg = {
            'tp_fixed': kwargs.get('tp_fixed', 5.0),  # TP fijo en unidades de precio
            'sl_fixed': kwargs.get('sl_fixed', 3.0),  # SL fijo en unidades de precio
            'time_limit': kwargs.get('time_limit', 20),  # Límite de tiempo en períodos
            'atr_period': kwargs.get('atr_period', 14),  # Período ATR
            'tp_atr_multiplier': kwargs.get('tp_atr_multiplier', 2.0),  # Multiplicador TP ATR
            'sl_atr_multiplier': kwargs.get('sl_atr_multiplier', 1.5),  # Multiplicador SL ATR
            'use_dynamic_barriers': kwargs.get('use_dynamic_barriers', True)  # Usar barreras dinámicas
        }

    def label_events(self, prices: pd.DataFrame, t_events: pd.Series,
                    use_dynamic: Optional[bool] = None) -> pd.Series:
        """
        Etiqueta eventos históricos usando triple barrera

        Args:
            prices: DataFrame con precios OHLC
            t_events: Series con timestamps de eventos
            use_dynamic: Si usar barreras dinámicas (None = usar configuración)

        Returns:
            Series con etiquetas (1=TP, -1=SL, 0=Timeout)
        """

        use_dynamic = use_dynamic if use_dynamic is not None else self.cfg['use_dynamic_barriers']

        logger.info(f"Etiquetando eventos con triple barrera (dynamic={use_dynamic})")

        # Preparar datos
        df = prices.copy()
        valid_events = t_events.dropna().unique()
        valid_events = pd.Series(valid_events)[pd.Series(valid_events).isin(df.index)]
        labels = pd.Series(0, index=valid_events, dtype=int)

        results = []

        for t0 in valid_events:
            entry_price = df.loc[t0, 'close']

            if use_dynamic:
                # Calcular ATR dinámico
                atr_current = self._calculate_atr(df, t0, self.cfg['atr_period'])

                # Barreras dinámicas basadas en ATR
                tp_dynamic = atr_current * self.cfg['tp_atr_multiplier']
                sl_dynamic = atr_current * self.cfg['sl_atr_multiplier']

                tp_price = entry_price + tp_dynamic
                sl_price = entry_price - sl_dynamic

                barrier_type = 'dynamic'
                atr_used = atr_current

            else:
                # Barreras fijas
                tp_price = entry_price + self.cfg['tp_fixed']
                sl_price = entry_price - self.cfg['sl_fixed']

                barrier_type = 'fixed'
                atr_used = None

            # Evaluar el path de precios
            end_loc = min(df.index.get_loc(t0) + self.cfg['time_limit'] + 1, len(df))
            path = df.iloc[df.index.get_loc(t0) + 1 : end_loc]

            outcome = 0
            time_to_outcome = None

            for i, (t1, row) in enumerate(path.iterrows()):
                if row['high'] >= tp_price:
                    outcome = 1  # Take Profit
                    time_to_outcome = i + 1
                    break
                elif row['low'] <= sl_price:
                    outcome = -1  # Stop Loss
                    time_to_outcome = i + 1
                    break

            # Si no se alcanzó ninguna barrera, es timeout (outcome = 0)
            labels[t0] = outcome

            # Guardar resultado detallado
            result = TripleBarrierResult(
                timestamp=pd.to_datetime(t0),
                entry_price=entry_price,
                tp_price=tp_price,
                sl_price=sl_price,
                timeout_price=None,
                outcome=outcome,
                time_to_outcome=time_to_outcome,
                barrier_type=barrier_type,
                atr_used=atr_used,
                features={
                    'path_length': len(path),
                    'max_high': path['high'].max() if len(path) > 0 else entry_price,
                    'min_low': path['low'].min() if len(path) > 0 else entry_price,
                    'avg_volume': path['volume'].mean() if len(path) > 0 else 0
                }
            )
            results.append(result)

        logger.info(f"Eventos etiquetados: {len(labels)} total, "
                   f"TP: {(labels == 1).sum()}, SL: {(labels == -1).sum()}, "
                   f"Timeout: {(labels == 0).sum()}")

        # Log detallado de resultados para análisis
        self._log_detailed_results(results)

        return labels

    def _calculate_atr(self, data: pd.DataFrame, event_date: pd.Timestamp, period: int) -> float:
        """Calcula ATR para una fecha específica"""

        idx = data.index.get_loc(event_date)
        start_idx = max(0, idx - period)

        if start_idx < idx:
            window_data = data.iloc[start_idx:idx+1]

            # Calcular True Range
            high_low = window_data['high'] - window_data['low']
            high_close = np.abs(window_data['high'] - window_data['close'].shift(1))
            low_close = np.abs(window_data['low'] - window_data['close'].shift(1))

            tr = np.maximum(high_low, np.maximum(high_close, low_close))
            atr = tr.rolling(window=period, min_periods=1).mean().iloc[-1]

            return atr if not pd.isna(atr) else 1.0

        return 1.0

    def _log_detailed_results(self, results: List[TripleBarrierResult]):
        """Registra resultados detallados para análisis"""

        if not results:
            return

        # Estadísticas por tipo de barrera
        dynamic_results = [r for r in results if r.barrier_type == 'dynamic']
        fixed_results = [r for r in results if r.barrier_type == 'fixed']

        logger.info("=== RESULTADOS DETALLADOS TRIPLE BARRERA ===")

        for barrier_type, res_list in [("Dinámicas", dynamic_results), ("Fijas", fixed_results)]:
            if res_list:
                tp_count = sum(1 for r in res_list if r.outcome == 1)
                sl_count = sum(1 for r in res_list if r.outcome == -1)
                timeout_count = sum(1 for r in res_list if r.outcome == 0)

                total = len(res_list)
                tp_rate = tp_count / total if total > 0 else 0
                sl_rate = sl_count / total if total > 0 else 0
                timeout_rate = timeout_count / total if total > 0 else 0

                avg_time = np.mean([r.time_to_outcome for r in res_list if r.time_to_outcome]) if any(r.time_to_outcome for r in res_list) else 0

                logger.info(f"{barrier_type} ({total} eventos):")
                logger.info(".2f")
                logger.info(".2f")
                logger.info(".2f")
                logger.info(".1f")

                if barrier_type == "Dinámicas":
                    avg_atr = np.mean([r.atr_used for r in res_list if r.atr_used])
                    logger.info(".2f")

    def compare_barrier_types(self, prices: pd.DataFrame, t_events: pd.Series) -> Dict[str, Any]:
        """Compara rendimiento entre barreras fijas y dinámicas"""

        logger.info("Comparando rendimiento entre tipos de barreras...")

        # Evaluar con barreras fijas
        labels_fixed = self.label_events(prices, t_events, use_dynamic=False)

        # Evaluar con barreras dinámicas
        labels_dynamic = self.label_events(prices, t_events, use_dynamic=True)

        # Calcular métricas de comparación
        fixed_tp_rate = (labels_fixed == 1).mean()
        dynamic_tp_rate = (labels_dynamic == 1).mean()

        fixed_win_rate = ((labels_fixed == 1).sum() / ((labels_fixed == 1) | (labels_fixed == -1)).sum()) if ((labels_fixed == 1) | (labels_fixed == -1)).sum() > 0 else 0
        dynamic_win_rate = ((labels_dynamic == 1).sum() / ((labels_dynamic == 1) | (labels_dynamic == -1)).sum()) if ((labels_dynamic == 1) | (labels_dynamic == -1)).sum() > 0 else 0

        return {
            'fixed_barriers': {
                'tp_rate': fixed_tp_rate,
                'win_rate': fixed_win_rate,
                'total_trades': len(labels_fixed),
                'tp_count': (labels_fixed == 1).sum(),
                'sl_count': (labels_fixed == -1).sum(),
                'timeout_count': (labels_fixed == 0).sum()
            },
            'dynamic_barriers': {
                'tp_rate': dynamic_tp_rate,
                'win_rate': dynamic_win_rate,
                'total_trades': len(labels_dynamic),
                'tp_count': (labels_dynamic == 1).sum(),
                'sl_count': (labels_dynamic == -1).sum(),
                'timeout_count': (labels_dynamic == 0).sum()
            },
            'improvement': {
                'tp_rate_improvement': dynamic_tp_rate - fixed_tp_rate,
                'win_rate_improvement': dynamic_win_rate - fixed_win_rate,
                'dynamic_better': dynamic_tp_rate > fixed_tp_rate
            }
        }


class TradingFlowOrchestrator:
    """Orquestador principal del flujo de trading (Capa 3)"""

    def __init__(self):
        self.key_candle_detector = KeyCandleDetector()
        self.accumulation_detector = AccumulationZoneDetector()
        self.triple_barrier_engine = PotentialCaptureEngine()

    def execute_trading_flow(self, market_data: pd.DataFrame, symbol: str = "BTCUSDT") -> Dict[str, Any]:
        """Ejecuta el flujo completo de trading"""

        logger.info("=== EJECUTANDO FLUJO DE TRADING COMPLETO ===")

        results = {
            'symbol': symbol,
            'timestamp': datetime.now().isoformat(),
            'signals_detected': {},
            'triple_barrier_results': {},
            'performance_metrics': {},
            'recommendations': []
        }

        # 1. Detectar señales
        logger.info("1. Detectando señales de trading...")

        key_signals = self.key_candle_detector.detect_signals(market_data, symbol=symbol)
        accumulation_signals = self.accumulation_detector.detect_signals(market_data, symbol=symbol)

        results['signals_detected'] = {
            'key_candles': len(key_signals),
            'accumulation_zones': len(accumulation_signals),
            'total_signals': len(key_signals) + len(accumulation_signals)
        }

        # 2. Generar eventos para evaluación
        logger.info("2. Generando eventos para evaluación triple barrera...")

        # Combinar timestamps de señales como eventos
        all_timestamps = set()
        for signal in key_signals + accumulation_signals:
            # Convertir timestamp a string para coincidir con el índice del DataFrame
            timestamp_str = signal.timestamp.strftime('%Y-%m-%dT%H:%M:%SZ')
            if timestamp_str in market_data['timestamp'].values:
                all_timestamps.add(timestamp_str)

        # Crear Series con los timestamps válidos
        if all_timestamps:
            t_events = pd.Series(list(all_timestamps), index=list(all_timestamps))
        else:
            # Si no hay señales válidas, crear eventos sintéticos para demostración
            sample_indices = market_data.sample(min(5, len(market_data)), random_state=42).index
            t_events = pd.Series(market_data.loc[sample_indices, 'timestamp'].values,
                               index=market_data.loc[sample_indices, 'timestamp'].values)

        # 3. Evaluar con triple barrera
        logger.info("3. Evaluando con triple barrera...")

        barrier_comparison = self.triple_barrier_engine.compare_barrier_types(market_data, t_events)

        results['triple_barrier_results'] = barrier_comparison

        # 4. Calcular métricas de rendimiento
        logger.info("4. Calculando métricas de rendimiento...")

        results['performance_metrics'] = self._calculate_performance_metrics(barrier_comparison)

        # 5. Generar recomendaciones
        logger.info("5. Generando recomendaciones...")

        results['recommendations'] = self._generate_recommendations(barrier_comparison)

        logger.info("=== FLUJO DE TRADING COMPLETADO ===")

        return results

    def _calculate_performance_metrics(self, barrier_comparison: Dict[str, Any]) -> Dict[str, Any]:
        """Calcula métricas de rendimiento del sistema"""

        fixed = barrier_comparison['fixed_barriers']
        dynamic = barrier_comparison['dynamic_barriers']

        return {
            'overall_performance': {
                'best_barrier_type': 'dynamic' if dynamic['tp_rate'] > fixed['tp_rate'] else 'fixed',
                'tp_rate_difference': dynamic['tp_rate'] - fixed['tp_rate'],
                'win_rate_difference': dynamic['win_rate'] - fixed['win_rate']
            },
            'signal_quality': {
                'signals_per_trade': (fixed['total_trades'] + dynamic['total_trades']) / 2,
                'avg_resolution_time': 'calculated_in_detailed_analysis',
                'signal_effectiveness': dynamic['tp_rate'] / fixed['tp_rate'] if fixed['tp_rate'] > 0 else float('inf')
            },
            'risk_metrics': {
                'sl_to_tp_ratio_fixed': fixed['sl_count'] / fixed['tp_count'] if fixed['tp_count'] > 0 else 0,
                'sl_to_tp_ratio_dynamic': dynamic['sl_count'] / dynamic['tp_count'] if dynamic['tp_count'] > 0 else 0,
                'timeout_rate_fixed': fixed['timeout_count'] / fixed['total_trades'] if fixed['total_trades'] > 0 else 0,
                'timeout_rate_dynamic': dynamic['timeout_count'] / dynamic['total_trades'] if dynamic['total_trades'] > 0 else 0
            }
        }

    def _generate_recommendations(self, barrier_comparison: Dict[str, Any]) -> List[str]:
        """Genera recomendaciones basadas en los resultados"""

        recommendations = []
        improvement = barrier_comparison['improvement']

        if improvement['dynamic_better']:
            recommendations.append("✅ Implementar barreras dinámicas ATR - muestran mejor rendimiento")
            recommendations.append(".1f")
        else:
            recommendations.append("⚠️ Barreras fijas muestran mejor rendimiento - revisar configuración ATR")
            recommendations.append(".1f")

        # Recomendaciones adicionales
        dynamic = barrier_comparison['dynamic_barriers']
        if dynamic['timeout_count'] > dynamic['total_trades'] * 0.3:
            recommendations.append("⚠️ Alto porcentaje de timeouts - considerar ajustar multiplicadores ATR")

        if dynamic['sl_count'] > dynamic['tp_count']:
            recommendations.append("⚠️ Más SL que TP - revisar lógica de barreras dinámicas")

        recommendations.append("📊 Recomendado: Monitoreo continuo y ajuste fino de parámetros")
        recommendations.append("🔬 Próximo: Implementar clustering para regímenes de mercado (Aipha_1.2)")

        return recommendations


# Función de prueba
def ejecutar_prueba_trading_flow():
    """Ejecuta prueba del flujo de trading"""

    print("=== PRUEBA DEL FLUJO DE TRADING ===")

    # Crear datos de prueba
    dates = pd.date_range(start='2024-01-01', end='2024-01-31', freq='D')
    n_days = len(dates)

    # Datos sintéticos realistas
    data = pd.DataFrame({
        'timestamp': dates,
        'open': 100 + np.random.randn(n_days).cumsum() * 2,
        'high': 100 + np.random.randn(n_days).cumsum() * 2 + np.abs(np.random.randn(n_days)) * 1.5,
        'low': 100 + np.random.randn(n_days).cumsum() * 2 - np.abs(np.random.randn(n_days)) * 1.5,
        'close': 100 + np.random.randn(n_days).cumsum() * 2,
        'volume': np.random.randint(1000000, 10000000, n_days)
    })

    # Asegurar consistencia
    data['high'] = np.maximum(data['high'], data['close'])
    data['low'] = np.minimum(data['low'], data['close'])
    data['timestamp'] = data['timestamp'].dt.strftime('%Y-%m-%dT%H:%M:%SZ')

    print(f"Datos preparados: {len(data)} registros")

    # Ejecutar flujo de trading
    orchestrator = TradingFlowOrchestrator()
    results = orchestrator.execute_trading_flow(data, symbol="BTCUSDT")

    print("\n=== RESULTADOS DEL FLUJO DE TRADING ===")
    print(json.dumps(results, indent=2, default=str))

    return results


if __name__ == "__main__":
    ejecutar_prueba_trading_flow()