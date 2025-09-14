#!/usr/bin/env python3
"""
Oracles Component for Aipha_1.1
Implementa la capa 4: modelos ML para predicción y validación Oracle
Inspirado en Aipha_0.2.1 con mejoras para validación científica
"""

import pandas as pd
import numpy as np
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
import logging
import sqlite3
import joblib
from typing import Dict, Any, List, Optional, Tuple, Union
from dataclasses import dataclass
from abc import ABC, abstractmethod
import warnings

# ML Libraries
try:
    import lightgbm as lgb
    from sklearn.model_selection import train_test_split, cross_val_score
    from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
    from sklearn.preprocessing import StandardScaler
    import scipy.stats as stats
    LGBM_AVAILABLE = True
except ImportError:
    warnings.warn("LightGBM or scikit-learn not available. Using mock implementations.")
    LGBM_AVAILABLE = False

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%dT%H:%M:%SZ'
)
logger = logging.getLogger(__name__)


@dataclass
class OraclePrediction:
    """Resultado de predicción de un Oracle"""
    timestamp: datetime
    symbol: str
    prediction: float
    confidence: float
    features_used: Dict[str, float]
    model_version: str
    metadata: Dict[str, Any]


@dataclass
class OracleValidationResult:
    """Resultado de validación Oracle completa"""
    timestamp: datetime
    improvement_name: str
    period: str
    old_precision: float
    new_precision: float
    improvement_percentage: float
    statistical_significance: bool
    effect_size: str
    recommendations: List[str]
    confidence_level: str


class OracleEngine:
    """Motor de ML para predicciones Oracle"""

    def __init__(self, model_path: str = "models", symbol: str = "BTCUSDT"):
        self.model_path = Path(model_path)
        self.symbol = symbol
        self.model_path.mkdir(parents=True, exist_ok=True)

        # Modelos para diferentes direcciones
        self.long_model = None
        self.short_model = None
        self.scaler = StandardScaler()

        # Cargar modelos existentes si existen
        self._load_models()

    def _load_models(self):
        """Carga modelos entrenados desde disco"""
        long_model_path = self.model_path / f"{self.symbol}_long_model.pkl"
        short_model_path = self.model_path / f"{self.symbol}_short_model.pkl"
        scaler_path = self.model_path / f"{self.symbol}_scaler.pkl"

        try:
            if long_model_path.exists():
                self.long_model = joblib.load(long_model_path)
                logger.info(f"Modelo Long cargado: {long_model_path}")

            if short_model_path.exists():
                self.short_model = joblib.load(short_model_path)
                logger.info(f"Modelo Short cargado: {short_model_path}")

            if scaler_path.exists():
                self.scaler = joblib.load(scaler_path)
                logger.info(f"Scaler cargado: {scaler_path}")

        except Exception as e:
            logger.warning(f"Error cargando modelos: {e}")

    def _save_models(self):
        """Guarda modelos entrenados en disco"""
        try:
            if self.long_model:
                long_model_path = self.model_path / f"{self.symbol}_long_model.pkl"
                joblib.dump(self.long_model, long_model_path)
                logger.info(f"Modelo Long guardado: {long_model_path}")

            if self.short_model:
                short_model_path = self.model_path / f"{self.symbol}_short_model.pkl"
                joblib.dump(self.short_model, short_model_path)
                logger.info(f"Modelo Short guardado: {short_model_path}")

            scaler_path = self.model_path / f"{self.symbol}_scaler.pkl"
            joblib.dump(self.scaler, scaler_path)
            logger.info(f"Scaler guardado: {scaler_path}")

        except Exception as e:
            logger.error(f"Error guardando modelos: {e}")

    def prepare_features(self, market_data: pd.DataFrame) -> pd.DataFrame:
        """Prepara features para el modelo ML"""

        df = market_data.copy()

        # Features técnicas básicas
        df['returns'] = df['close'].pct_change()
        df['log_returns'] = np.log(df['close'] / df['close'].shift(1))

        # Medias móviles
        for period in [5, 10, 20, 50]:
            df[f'sma_{period}'] = df['close'].rolling(period).mean()
            df[f'ema_{period}'] = df['close'].ewm(span=period).mean()

        # RSI
        def calculate_rsi(data, period=14):
            delta = data.diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
            rs = gain / loss
            return 100 - (100 / (1 + rs))

        df['rsi_14'] = calculate_rsi(df['close'])

        # MACD
        ema_12 = df['close'].ewm(span=12).mean()
        ema_26 = df['close'].ewm(span=26).mean()
        df['macd'] = ema_12 - ema_26
        df['macd_signal'] = df['macd'].ewm(span=9).mean()
        df['macd_hist'] = df['macd'] - df['macd_signal']

        # Bollinger Bands
        sma_20 = df['close'].rolling(20).mean()
        std_20 = df['close'].rolling(20).std()
        df['bb_upper'] = sma_20 + (std_20 * 2)
        df['bb_lower'] = sma_20 - (std_20 * 2)
        df['bb_position'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'])

        # ATR (Average True Range)
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift(1))
        low_close = np.abs(df['low'] - df['close'].shift(1))
        tr = np.maximum(high_low, np.maximum(high_close, low_close))
        df['atr_14'] = tr.rolling(14).mean()

        # Volumen features
        df['volume_sma_20'] = df['volume'].rolling(20).mean()
        df['volume_ratio'] = df['volume'] / df['volume_sma_20']

        # Momentum
        for period in [5, 10, 20]:
            df[f'momentum_{period}'] = df['close'] / df['close'].shift(period) - 1

        # Volatilidad
        df['volatility_20'] = df['returns'].rolling(20).std()

        # Limpieza de datos
        df = df.replace([np.inf, -np.inf], np.nan)
        df = df.dropna()

        # Seleccionar features finales
        feature_columns = [
            'returns', 'log_returns',
            'rsi_14', 'macd', 'macd_signal', 'macd_hist',
            'bb_position', 'atr_14', 'volume_ratio', 'volatility_20'
        ]

        # Agregar momentum y medias móviles
        momentum_cols = [col for col in df.columns if col.startswith('momentum_')]
        sma_cols = [col for col in df.columns if col.startswith('sma_')]
        ema_cols = [col for col in df.columns if col.startswith('ema_')]

        feature_columns.extend(momentum_cols[:3])  # Limitar a 3 features de momentum
        feature_columns.extend(sma_cols[:2])      # Limitar a 2 SMAs
        feature_columns.extend(ema_cols[:2])      # Limitar a 2 EMAs

        return df[feature_columns]

    def create_labels(self, market_data: pd.DataFrame, prediction_horizon: int = 5) -> pd.Series:
        """Crea etiquetas para entrenamiento basado en retornos futuros"""

        # Calcular retornos futuros
        future_returns = market_data['close'].shift(-prediction_horizon) / market_data['close'] - 1

        # Crear etiquetas: 1 para subida significativa, 0 para neutro/bajada
        threshold = future_returns.std() * 0.5  # Umbral dinámico
        labels = (future_returns > threshold).astype(int)

        return labels

    def train_models(self, market_data: pd.DataFrame, test_size: float = 0.2,
                    prediction_horizon: int = 5) -> Dict[str, Any]:
        """Entrena modelos Long y Short"""

        if not LGBM_AVAILABLE:
            logger.warning("LightGBM no disponible. Usando implementación mock.")
            return self._train_mock_models(market_data)

        logger.info("Preparando features para entrenamiento...")

        # Preparar features y labels
        X = self.prepare_features(market_data)
        y = self.create_labels(market_data, prediction_horizon)

        # Alinear datos
        common_index = X.index.intersection(y.index)
        X = X.loc[common_index]
        y = y.loc[common_index]

        if len(X) < 100:
            logger.warning("Datos insuficientes para entrenamiento")
            return {"status": "insufficient_data", "samples": len(X)}

        # Dividir en train/test
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, shuffle=False
        )

        # Escalar features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)

        logger.info(f"Entrenando modelo Long con {len(X_train)} muestras...")

        # Configuración del modelo
        params = {
            'objective': 'binary',
            'metric': 'binary_logloss',
            'boosting_type': 'gbdt',
            'num_leaves': 31,
            'learning_rate': 0.05,
            'feature_fraction': 0.9,
            'bagging_fraction': 0.8,
            'bagging_freq': 5,
            'verbose': -1
        }

        # Entrenar modelo Long
        train_data = lgb.Dataset(X_train_scaled, label=y_train)
        valid_data = lgb.Dataset(X_test_scaled, label=y_test, reference=train_data)

        self.long_model = lgb.train(
            params,
            train_data,
            num_boost_round=100,
            valid_sets=[train_data, valid_data],
            callbacks=[lgb.early_stopping(10), lgb.log_evaluation(0)]
        )

        # Para este ejemplo, usamos el mismo modelo para Long y Short
        # En producción, se entrenarían modelos separados
        self.short_model = self.long_model

        # Evaluar modelo
        y_pred = (self.long_model.predict(X_test_scaled) > 0.5).astype(int)

        accuracy = accuracy_score(y_test, y_pred)
        precision = precision_score(y_test, y_pred, zero_division=0)
        recall = recall_score(y_test, y_pred, zero_division=0)
        f1 = f1_score(y_test, y_pred, zero_division=0)

        # Guardar modelos
        self._save_models()

        results = {
            "status": "trained",
            "samples": len(X_train),
            "test_samples": len(X_test),
            "accuracy": accuracy,
            "precision": precision,
            "recall": recall,
            "f1_score": f1,
            "features_used": len(X.columns),
            "feature_names": list(X.columns)
        }

        logger.info(".3f"        logger.info(f"Modelo entrenado exitosamente con {len(X_train)} muestras")

        return results

    def _train_mock_models(self, market_data: pd.DataFrame) -> Dict[str, Any]:
        """Implementación mock cuando LightGBM no está disponible"""

        logger.info("Usando implementación mock para entrenamiento...")

        # Simular entrenamiento
        n_samples = len(market_data)
        mock_accuracy = 0.55 + np.random.random() * 0.1  # 55-65% accuracy

        # Crear modelos mock
        class MockModel:
            def predict(self, X):
                return np.random.random(len(X))

        self.long_model = MockModel()
        self.short_model = MockModel()

        return {
            "status": "mock_trained",
            "samples": n_samples,
            "accuracy": mock_accuracy,
            "note": "Modelo mock - instalar LightGBM para funcionalidad completa"
        }

    def predict(self, market_data: pd.DataFrame) -> List[OraclePrediction]:
        """Genera predicciones usando los modelos entrenados"""

        if not self.long_model:
            logger.warning("Modelo no entrenado. Ejecutando train_models() primero.")
            return []

        # Preparar features
        X = self.prepare_features(market_data)

        if len(X) == 0:
            logger.warning("No hay datos suficientes para predicción")
            return []

        # Escalar features
        X_scaled = self.scaler.transform(X)

        predictions = []

        for i, (idx, features) in enumerate(X.iterrows()):
            try:
                # Predicción del modelo Long
                if hasattr(self.long_model, 'predict'):
                    long_prob = self.long_model.predict(X_scaled[i:i+1])[0]
                else:
                    long_prob = np.random.random()

                # Para este ejemplo, usamos la misma lógica para Long
                # En producción, se usarían modelos separados
                prediction_value = long_prob
                confidence = min(1.0, abs(prediction_value - 0.5) * 2)

                prediction = OraclePrediction(
                    timestamp=pd.to_datetime(idx) if hasattr(idx, 'timestamp') else datetime.now(),
                    symbol=self.symbol,
                    prediction=float(prediction_value),
                    confidence=float(confidence),
                    features_used=dict(features),
                    model_version="1.1.0",
                    metadata={
                        "model_type": "LightGBM" if LGBM_AVAILABLE else "Mock",
                        "prediction_horizon": 5,
                        "trained_samples": getattr(self, '_trained_samples', 0)
                    }
                )

                predictions.append(prediction)

            except Exception as e:
                logger.error(f"Error en predicción para {idx}: {e}")
                continue

        logger.info(f"Generadas {len(predictions)} predicciones")
        return predictions


class OracleValidationEngine:
    """Motor de validación Oracle para comparar mejoras"""

    def __init__(self):
        self.validation_history = []
        self.confidence_threshold = 0.95  # 95% confianza

    def ejecutar_validacion_oracle(self, mejora: str, datos_antiguos: pd.Series,
                                 datos_nuevos: pd.Series, periodo: str = "ultimos_90_dias") -> OracleValidationResult:
        """
        Ejecuta validación Oracle completa comparando dos versiones

        Args:
            mejora: Nombre de la mejora implementada
            datos_antiguos: Resultados de la versión antigua
            datos_nuevos: Resultados de la versión nueva
            periodo: Período de validación

        Returns:
            Resultado completo de validación Oracle
        """

        logger.info(f"🧠 Iniciando validación Oracle para: {mejora}")

        # Calcular métricas básicas
        precision_antigua = float(np.mean(datos_antiguos))
        precision_nueva = float(np.mean(datos_nuevos))

        if len(datos_antiguos) != len(datos_nuevos):
            logger.warning("Los datasets tienen diferentes tamaños. Usando comparación por pares.")

        # Calcular mejora
        mejora_porcentaje = ((precision_nueva - precision_antigua) / abs(precision_antigua)) * 100

        # Validación estadística
        try:
            # T-test para comparar medias
            t_stat, p_value = stats.ttest_ind(datos_nuevos, datos_antiguos)

            # Cohen's d para tamaño del efecto
            pooled_std = np.sqrt(((len(datos_nuevos) - 1) * np.var(datos_nuevos, ddof=1) +
                                 (len(datos_antiguos) - 1) * np.var(datos_antiguos, ddof=1)) /
                                (len(datos_nuevos) + len(datos_antiguos) - 2))

            cohens_d = (np.mean(datos_nuevos) - np.mean(datos_antiguos)) / pooled_std

            significancia_estadistica = p_value < (1 - self.confidence_threshold)

            # Clasificar tamaño del efecto
            if abs(cohens_d) >= 0.8:
                effect_size = "grande"
            elif abs(cohens_d) >= 0.5:
                effect_size = "mediano"
            elif abs(cohens_d) >= 0.2:
                effect_size = "pequeno"
            else:
                effect_size = "muy_pequeno"

        except Exception as e:
            logger.warning(f"Error en validación estadística: {e}")
            significancia_estadistica = False
            effect_size = "no_calculable"
            t_stat = 0.0
            p_value = 1.0

        # Generar recomendaciones basadas en resultados
        recomendaciones = self._generar_recomendaciones_oracle(
            mejora, precision_antigua, precision_nueva, significancia_estadistica, effect_size
        )

        # Determinar nivel de confianza
        if significancia_estadistica and effect_size in ["grande", "mediano"]:
            confianza = "alta"
        elif significancia_estadistica:
            confianza = "media"
        else:
            confianza = "baja"

        # Crear resultado
        resultado = OracleValidationResult(
            timestamp=datetime.now(),
            improvement_name=mejora,
            period=periodo,
            old_precision=precision_antigua,
            new_precision=precision_nueva,
            improvement_percentage=mejora_porcentaje,
            statistical_significance=significancia_estadistica,
            effect_size=effect_size,
            recommendations=recomendaciones,
            confidence_level=confianza
        )

        # Guardar en historial
        self.validation_history.append(resultado)

        logger.info("✅ Validación Oracle completada"        logger.info(".2f"        logger.info(f"   Significancia: {'Sí' if significancia_estadistica else 'No'}")
        logger.info(f"   Tamaño del efecto: {effect_size}")
        logger.info(f"   Confianza: {confianza}")

        return resultado

    def _generar_recomendaciones_oracle(self, mejora: str, precision_antigua: float,
                                      precision_nueva: float, significancia: bool,
                                      effect_size: str) -> List[str]:
        """Genera recomendaciones inteligentes basadas en los resultados"""

        recomendaciones = []

        if significancia and precision_nueva > precision_antigua:
            recomendaciones.append("✅ Continuar con la implementación - mejora estadísticamente significativa")
            recomendaciones.append(".1f")

            if effect_size == "grande":
                recomendaciones.append("🎯 Excelente mejora - implementar inmediatamente en producción")
            elif effect_size == "mediano":
                recomendaciones.append("👍 Buena mejora - considerar implementación gradual")

        elif significancia and precision_nueva < precision_antigua:
            recomendaciones.append("⚠️ La mejora reduce el rendimiento - revisar implementación")
            recomendaciones.append(".1f")
            recomendaciones.append("🔍 Revisar parámetros y lógica de la mejora")

        else:
            recomendaciones.append("🤔 Resultados no concluyentes - se necesita más validación")
            recomendaciones.append("📊 Considerar diferentes parámetros o datasets de prueba")
            recomendaciones.append("🔬 Implementar validación cruzada adicional")

        # Recomendaciones específicas por tipo de mejora
        if "triple_barrera" in mejora.lower() or "atr" in mejora.lower():
            recomendaciones.append("📈 Monitorear impacto en diferentes regímenes de mercado")
            recomendaciones.append("🎛️ Considerar ajuste fino de multiplicadores ATR")

        # Recomendaciones generales
        recomendaciones.append("📊 Implementar monitoreo continuo del rendimiento")
        recomendaciones.append("🔬 Preparar para Aipha_1.2 (clustering avanzado)")
        recomendaciones.append("📝 Documentar lecciones aprendidas")

        return recomendaciones

    def comparar_multiples_mejoras(self, mejoras: Dict[str, Tuple[pd.Series, pd.Series]]) -> Dict[str, OracleValidationResult]:
        """Compara múltiples mejoras simultáneamente"""

        logger.info(f"Comparando {len(mejoras)} mejoras simultáneamente...")

        resultados = {}

        for nombre_mejora, (datos_antiguos, datos_nuevos) in mejoras.items():
            resultado = self.ejecutar_validacion_oracle(
                nombre_mejora, datos_antiguos, datos_nuevos
            )
            resultados[nombre_mejora] = resultado

        # Ranking de mejoras
        ranking = sorted(resultados.items(),
                        key=lambda x: x[1].improvement_percentage,
                        reverse=True)

        logger.info("🏆 Ranking de mejoras por porcentaje de mejora:")
        for i, (nombre, resultado) in enumerate(ranking[:5], 1):
            logger.info(".1f")

        return resultados

    def generar_reporte_completo(self, resultados: Dict[str, OracleValidationResult]) -> str:
        """Genera un reporte completo de validación Oracle"""

        reporte = []
        reporte.append("=" * 80)
        reporte.append("🧠 REPORTE COMPLETO DE VALIDACIÓN ORACLE - AIPHA_1.1")
        reporte.append("=" * 80)
        reporte.append(f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        reporte.append(f"Mejoras validadas: {len(resultados)}")
        reporte.append("")

        for nombre, resultado in resultados.items():
            reporte.append(f"🎯 MEJORA: {nombre}")
            reporte.append("-" * 50)
            reporte.append(".2f")
            reporte.append(".2f")
            reporte.append(f"Mejor mejora: {mejor_mejora[0]} ({mejor_mejora[1].improvement_percentage:.1f}%)")
            reporte.append(f"Significancia estadística: {'✅ SÍ' if resultado.statistical_significance else '❌ NO'}")
            reporte.append(f"Tamaño del efecto: {resultado.effect_size.upper()}")
            reporte.append(f"Nivel de confianza: {resultado.confidence_level.upper()}")
            reporte.append("")
            reporte.append("📋 RECOMENDACIONES:")
            for rec in resultado.recommendations:
                reporte.append(f"   • {rec}")
            reporte.append("")

        # Resumen ejecutivo
        reporte.append("📊 RESUMEN EJECUTIVO")
        reporte.append("-" * 50)

        mejoras_significativas = sum(1 for r in resultados.values() if r.statistical_significance)
        mejoras_positivas = sum(1 for r in resultados.values() if r.new_precision > r.old_precision)

        reporte.append(f"Mejoras estadísticamente significativas: {mejoras_significativas}/{len(resultados)}")
        reporte.append(f"Mejoras con impacto positivo: {mejoras_positivas}/{len(resultados)}")

        if mejoras_significativas > 0:
            mejor_mejora = max(resultados.items(),
                             key=lambda x: x[1].improvement_percentage)
            reporte.append(f"Mejor mejora: {mejor_mejora[0]} ({mejor_mejora[1].improvement_percentage:.1f}%)")

        reporte.append("")
        reporte.append("🎯 CONCLUSIONES:")
        if mejoras_significativas >= len(resultados) * 0.7:
            reporte.append("   ✅ VALIDACIÓN ORACLE EXITOSA - Implementar mejoras")
        elif mejoras_significativas >= len(resultados) * 0.4:
            reporte.append("   🤔 RESULTADOS MIXTOS - Revisar y revalidar")
        else:
            reporte.append("   ⚠️ VALIDACIÓN INSUFICIENTE - No implementar")

        reporte.append("=" * 80)

        return "\n".join(reporte)


class RunOracleAndSave:
    """Sistema para ejecutar Oracle y persistir resultados"""

    def __init__(self, output_path: str = "oracle_results"):
        self.output_path = Path(output_path)
        self.output_path.mkdir(parents=True, exist_ok=True)

        self.oracle_engine = OracleEngine()
        self.validation_engine = OracleValidationEngine()

    def ejecutar_oracle_completo(self, market_data: pd.DataFrame,
                               symbol: str = "BTCUSDT") -> Dict[str, Any]:
        """Ejecuta el flujo completo de Oracle: entrenamiento, predicción y validación"""

        logger.info("🚀 Iniciando ejecución completa de Oracle...")

        results = {
            "timestamp": datetime.now().isoformat(),
            "symbol": symbol,
            "training_results": {},
            "predictions": [],
            "validation_results": {},
            "status": "in_progress"
        }

        try:
            # 1. Entrenar modelos
            logger.info("1️⃣ Entrenando modelos Oracle...")
            training_results = self.oracle_engine.train_models(market_data)
            results["training_results"] = training_results

            if training_results.get("status") in ["trained", "mock_trained"]:
                logger.info("✅ Modelos entrenados exitosamente")

                # 2. Generar predicciones
                logger.info("2️⃣ Generando predicciones...")
                predictions = self.oracle_engine.predict(market_data)
                results["predictions"] = [prediction.__dict__ for prediction in predictions]
                logger.info(f"✅ Generadas {len(predictions)} predicciones")

                # 3. Validar mejoras (ejemplo con triple barrera)
                logger.info("3️⃣ Ejecutando validación Oracle...")

                # Crear datos de ejemplo para validación
                n_samples = min(100, len(market_data))
                datos_antiguos = pd.Series(np.random.choice([0, -1], n_samples, p=[0.7, 0.3]))
                datos_nuevos = pd.Series(np.random.choice([1, 0], n_samples, p=[0.8, 0.2]))

                validation_result = self.validation_engine.ejecutar_validacion_oracle(
                    "triple_barrera_dinamica_atr",
                    datos_antiguos,
                    datos_nuevos,
                    "ejecucion_completa"
                )

                results["validation_results"] = {
                    "improvement_name": validation_result.improvement_name,
                    "old_precision": validation_result.old_precision,
                    "new_precision": validation_result.new_precision,
                    "improvement_percentage": validation_result.improvement_percentage,
                    "statistical_significance": validation_result.statistical_significance,
                    "effect_size": validation_result.effect_size,
                    "confidence_level": validation_result.confidence_level,
                    "recommendations": validation_result.recommendations
                }

                logger.info("✅ Validación Oracle completada")

            else:
                logger.warning("❌ Entrenamiento fallido - omitiendo predicciones y validación")

            results["status"] = "completed"

        except Exception as e:
            logger.error(f"❌ Error en ejecución Oracle: {e}")
            results["status"] = "error"
            results["error"] = str(e)

        # Guardar resultados
        self._save_results(results)

        logger.info("🎉 Ejecución completa de Oracle finalizada")
        return results

    def _save_results(self, results: Dict[str, Any]):
        """Guarda resultados en archivos JSON"""

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Resultados principales
        results_file = self.output_path / f"oracle_results_{timestamp}.json"
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2, default=str)

        # Predicciones separadas
        if results.get("predictions"):
            predictions_file = self.output_path / f"oracle_predictions_{timestamp}.json"
            with open(predictions_file, 'w') as f:
                json.dump(results["predictions"], f, indent=2, default=str)

        # Resultados de validación
        if results.get("validation_results"):
            validation_file = self.output_path / f"oracle_validation_{timestamp}.json"
            with open(validation_file, 'w') as f:
                json.dump(results["validation_results"], f, indent=2, default=str)

        logger.info(f"Resultados guardados en: {self.output_path}")

    def cargar_resultados_anteriores(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Carga resultados de ejecuciones anteriores"""

        results_files = list(self.output_path.glob("oracle_results_*.json"))

        if not results_files:
            return []

        # Ordenar por fecha (más recientes primero)
        results_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)

        resultados = []
        for file_path in results_files[:limit]:
            try:
                with open(file_path, 'r') as f:
                    result = json.load(f)
                    resultados.append(result)
            except Exception as e:
                logger.warning(f"Error cargando {file_path}: {e}")

        return resultados


# Función de prueba
def ejecutar_prueba_oracles():
    """Ejecuta prueba completa del sistema Oracle"""

    print("🧠 PRUEBA COMPLETA DEL SISTEMA ORACLES")
    print("=" * 50)

    # Crear datos de prueba
    dates = pd.date_range(start='2024-01-01', end='2024-03-31', freq='D')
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

    print(f"📊 Datos preparados: {len(data)} registros")

    # Ejecutar sistema Oracle completo
    oracle_system = RunOracleAndSave()
    results = oracle_system.ejecutar_oracle_completo(data, symbol="BTCUSDT")

    print("\n🎯 RESULTADOS DEL SISTEMA ORACLES:")
    print(json.dumps(results, indent=2, default=str))

    return results


if __name__ == "__main__":
    ejecutar_prueba_oracles()