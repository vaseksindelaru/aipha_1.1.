# Instrucciones para LLM: Validación de Mejora con Componente Oracle

## 🎯 Objetivo: Validar que la Mejora de Triple Barrera Dinámica con ATR Realmente Funcionó

Según el Build_Aipha_1.1, después de que se implementa una mejora automática (como la triple barrera dinámica con ATR), el sistema debe ejecutar el componente Oracle para comparar los resultados de predicción y verificar si realmente hubo mejora en el rendimiento.

## 🔄 Flujo de Validación Post-Implementación

### **1. Preparación de Datos para Validación**

```python
# Instrucciones para el LLM - Preparar datos de validación
"""
INSTRUCCIONES PARA LLM:

Después de que se implemente la mejora de triple barrera dinámica con ATR, 
necesitas preparar datos para validar si la mejora realmente funcionó.

PASOS:
1. Cargar datos históricos recientes (últimos 3 meses)
2. Aplicar tanto la versión ANTIGUA (barreras fijas) como la NUEVA (barreras dinámicas)
3. Preparar features para el modelo Oracle
4. Generar predicciones con ambas versiones
5. Comparar resultados estadísticamente

CÓDIGO REQUERIDO:
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sqlite3
from pathlib import Path

def preparar_datos_validacion():
    """Prepara datos para validar la mejora de triple barrera dinámica"""
    
    # 1. Cargar datos históricos recientes
    end_date = datetime.now()
    start_date = end_date - timedelta(days=90)  # Últimos 3 meses
    
    # Conectar a base de datos
    conn = sqlite3.connect('/home/vaclav/Aipha_1.1/context_sentinel/knowledge_base.db')
    
    # Cargar datos de validación
    query = """
    SELECT timestamp, open, high, low, close, volume 
    FROM market_data 
    WHERE timestamp >= ? AND timestamp <= ?
    ORDER BY timestamp
    """
    
    validation_data = pd.read_sql_query(query, conn, params=[start_date, end_date])
    conn.close()
    
    return validation_data

def generar_features_oracle(data):
    """Genera features para el modelo Oracle"""
    features = pd.DataFrame(index=data.index)
    
    # Features técnicas
    features['returns_1d'] = data['close'].pct_change()
    features['returns_5d'] = data['close'].pct_change(5)
    features['volatility_10d'] = data['close'].rolling(10).std()
    features['rsi_14'] = ta.rsi(data['close'], length=14)
    features['atr_14'] = ta.atr(data['high'], data['low'], data['close'], length=14)
    
    # Features de volumen
    features['volume_ratio'] = data['volume'] / data['volume'].rolling(20).mean()
    
    # Features de tendencia
    features['sma_20'] = data['close'].rolling(20).mean()
    features['price_vs_sma20'] = (data['close'] - features['sma_20']) / features['sma_20']
    
    return features.dropna()
```

### **2. Ejecución de Ambas Versiones para Comparación**

```python
# Instrucciones para ejecutar ambas versiones
"""
INSTRUCCIONES PARA LLM:

Debes ejecutar AMBAS versiones del PotentialCaptureEngine:
1. Versión ANTIGUA con barreras fijas (como referencia)
2. Versión NUEVA con barreras dinámicas ATR (la mejora implementada)

CÓDIGO REQUERIDO:
"""

def ejecutar_version_antigua(data, t_events):
    """Ejecuta la versión antigua con barreras fijas"""
    from aipha.trading_flow.labelers.potential_capture_engine import PotentialCaptureEngine
    
    engine_antiguo = PotentialCaptureEngine(
        tp_fixed=5.0,
        sl_fixed=3.0,
        time_limit=20
    )
    
    return engine_antiguo.label_events(data, t_events)

def ejecutar_version_nueva_atr(data, t_events):
    """Ejecuta la versión nueva con barreras dinámicas ATR"""
    from aipha.trading_flow.labelers.potential_capture_engine import PotentialCaptureEngine
    
    engine_nuevo = PotentialCaptureEngine(
        use_dynamic_barrers=True,
        atr_period=14,
        atr_tp_multiplier=2.0,
        atr_sl_multiplier=1.5,
        time_limit=20
    )
    
    return engine_nuevo.label_events(data, t_events)
```

### **3. Generación de Features para Oracle**

```python
# Features específicas para el modelo Oracle
"""
INSTRUCCIONES PARA LLM:

Genera features que capturen la diferencia entre ambas versiones:
- Diferencia en volatilidad percibida
- Ratio de éxito entre versiones
- Features que indiquen qué versión funcionaría mejor
"""

def generar_features_comparativas(data, labels_antiguos, labels_nuevos):
    """Genera features comparativas entre versiones"""
    features = pd.DataFrame(index=data.index)
    
    # Métricas de rendimiento comparativas
    features['success_rate_antiguo'] = (labels_antiguos == 1).rolling(20).mean()
    features['success_rate_nuevo'] = (labels_nuevos == 1).rolling(20).mean()
    features['success_ratio'] = features['success_rate_nuevo'] / features['success_rate_antiguo']
    
    # Volatilidad relativa
    features['atr_current'] = ta.atr(data['high'], data['low'], data['close'], length=14)
    features['volatility_regime'] = pd.cut(features['atr_current'], 
                                          bins=[0, 1, 3, np.inf], 
                                          labels=['low', 'medium', 'high'])
    
    # Features que indican qué versión sería mejor
    features['recommend_dynamic'] = (features['atr_current'] < 1.0) | (features['atr_current'] > 3.0)
    features['recommend_fixed'] = (features['atr_current'] >= 1.0) & (features['atr_current'] <= 3.0)
    
    return features.dropna()
```

### **4. Predicción con Componente Oracle**

```python
# Instrucciones para el modelo Oracle
"""
INSTRUCCIONES PARA LLM:

El Oracle debe predecir:
1. Qué versión funcionará mejor en cada situación
2. El nivel de confianza en la predicción
3. Las razones por las que una versión es mejor que la otra

MODELO SUGERIDO:
- Usar LightGBM o RandomForest para clasificación
- Incluir interpretabilidad con SHAP o similar
- Validar con cross-validation temporal
"""

class OracleValidationEngine:
    def __init__(self):
        self.model = self._crear_modelo_oracle()
        self.feature_importance = None
        
    def _crear_modelo_oracle(self):
        """Crea el modelo Oracle para validación"""
        from lightgbm import LGBMClassifier
        from sklearn.ensemble import RandomForestClassifier
        
        # Modelo que predice qué versión es mejor
        return LGBMClassifier(
            n_estimators=100,
            max_depth=6,
            learning_rate=0.1,
            objective='binary',
            verbose=-1
        )
    
    def entrenar_oracle(self, X_train, y_train):
        """Entrena el modelo Oracle con datos históricos"""
        self.model.fit(X_train, y_train)
        
        # Calcular importancia de features
        self.feature_importance = pd.DataFrame({
            'feature': X_train.columns,
            'importance': self.model.feature_importances_
        }).sort_values('importance', ascending=False)
        
        return self
    
    def predecir_mejor_version(self, features):
        """Predice qué versión funcionará mejor"""
        prediction = self.model.predict(features)
        probability = self.model.predict_proba(features)[:, 1]
        
        return {
            'prediccion': prediction,
            'confianza': probability,
            'version_recomendada': ['antiguo', 'nuevo'][int(prediction[0])],
            'razones': self._explicar_prediccion(features)
        }
    
    def _explicar_prediccion(self, features):
        """Explica las razones de la predicción"""
        # Implementar interpretabilidad con SHAP o similar
        top_features = self.feature_importance.head(5)
        return {
            'features_clave': top_features['feature'].tolist(),
            'importancia': top_features['importance'].tolist(),
            'interpretacion': self._generar_interpretacion(features, top_features)
        }
    
    def _generar_interpretacion(self, features, top_features):
        """Genera interpretación en lenguaje natural"""
        interpretacion = []
        
        for idx, row in top_features.iterrows():
            feature_name = row['feature']
            importance = row['importance']
            value = features[feature_name].iloc[0]
            
            if 'atr_current' in feature_name:
                if value < 1.0:
                    interpretacion.append(f"Baja volatilidad detectada (ATR={value:.2f})")
                elif value > 3.0:
                    interpretacion.append(f"Alta volatilidad detectada (ATR={value:.2f})")
                else:
                    interpretacion.append(f"Volatilidad media detectada (ATR={value:.2f})")
            
            elif 'success_ratio' in feature_name:
                if value > 1.2:
                    interpretacion.append(f"La versión nueva muestra {((value-1)*100):.1f}% mejor desempeño")
                elif value < 0.8:
                    interpretacion.append(f"La versión antigua muestra {((1-value)*100):.1f}% mejor desempeño")
        
        return interpretacion
```

### **5. Validación Estadística**

```python
# Validación estadística de la mejora
"""
INSTRUCCIONES PARA LLM:

Realiza pruebas estadísticas rigurosas para validar si la mejora es significativa.
"""
def validar_mejora_estadisticamente(resultados_antiguos, resultados_nuevos):
    """Valida estadísticamente si la mejora es significativa"""
    from scipy import stats
    from scipy.stats import ttest_ind, mannwhitneyu
    
    # T-test para comparar medias
    t_stat, p_value = ttest_ind(resultados_nuevos, resultados_antiguos)
    
    # Test de Mann-Whitney para distribuciones no normales
    u_stat, p_value_mw = mannwhitneyu(resultados_nuevos, resultados_antiguos, alternative='two-sided')
    
    # Cálculo de efecto Cohen's d
    pooled_std = np.sqrt(((len(resultados_nuevos) - 1) * np.var(resultados_nuevos, ddof=1) + 
                         (len(resultados_antiguos) - 1) * np.var(resultados_antiguos, ddof=1)) / 
                        (len(resultados_nuevos) + len(resultados_antiguos) - 2))
    
    cohens_d = (np.mean(resultados_nuevos) - np.mean(resultados_antiguos)) / pooled_std
    
    return {
        't_statistic': t_stat,
        'p_value_ttest': p_value,
        'p_value_mannwhitney': p_value_mw,
        'cohens_d': cohens_d,
        'significativo': p_value < 0.05,
        'effect_size': 'pequeño' if abs(cohens_d) < 0.5 else 'mediano' if abs(cohens_d) < 0.8 else 'grande'
    }
```

### **6. Generación de Reporte de Validación**

```python
# Generación del reporte final
"""
INSTRUCCIONES PARA LLM:

Genera un reporte completo con:
1. Resumen de la mejora implementada
2. Resultados estadísticos de la validación
3. Recomendaciones basadas en los resultados
4. Próximos pasos sugeridos
"""
def generar_reporte_validacion(resultados_comparacion, validacion_stats, predicciones_oracle):
    """Genera el reporte completo de validación"""
    
    reporte = {
        'timestamp': datetime.now().isoformat(),
        'mejora_implementada': 'triple_barrera_dinamica_atr',
        'periodo_validacion': 'ultimos_90_dias',
        
        'resultados_comparativos': {
            'precision_antigua': np.mean(resultados_comparacion['antiguo']),
            'precision_nueva': np.mean(resultados_comparacion['nuevo']),
            'mejora_porcentaje': ((np.mean(resultados_comparacion['nuevo']) - np.mean(resultados_comparacion['antiguo'])) / np.mean(resultados_comparacion['antiguo'])) * 100,
            'regimenes_analizados': ['baja_volatilidad', 'alta_volatilidad', 'media_volatilidad']
        },
        
        'validacion_estadistica': validacion_stats,
        
        'predicciones_oracle': {
            'precision_oracle': np.mean(predicciones_oracle['confianza']),
            'recomendacion_principal': predicciones_oracle['version_recomendada'],
            'razones': predicciones_oracle['razones']
        },
        
        'recomendaciones': [
            "Continuar con la implementación si la mejora es estadísticamente significativa",
            "Ajustar parámetros ATR si la mejora es marginal",
            "Investigar otros factores si no hay mejora significativa",
            "Implementar monitoreo continuo del rendimiento"
        ],
        
        'proximos_pasos': [
            "Implementar monitoreo en tiempo real",
            "Ajustar parámetros basados en feedback",
            "Preparar para Aipha_1.2 (clustering avanzado)",
            "Documentar lecciones aprendidas"
        ]
    }
    
    return reporte
```

## 🎯 **Ejemplo de Ejecución Completa**

```python
# Ejemplo completo de validación
def ejecutar_validacion_completa():
    """Ejecuta la validación completa post-implementación"""
    
    logger.info("=== INICIANDO VALIDACIÓN POST-IMPLEMENTACIÓN DE TRIPLE BARRERA DINÁMICA ATR ===")
    
    # 1. Preparar datos
    validation_data = preparar_datos_validacion()
    features = generar_features_oracle(validation_data)
    
    # 2. Ejecutar ambas versiones
    t_events = generar_eventos_prueba(validation_data)
    labels_antiguos = ejecutar_version_antigua(validation_data, t_events)
    labels_nuevos = ejecutar_version_nueva_atr(validation_data, t_events)
    
    # 3. Generar features comparativas
    features_comparativas = generar_features_comparativas(validation_data, labels_antiguos, labels_nuevos)
    
    # 4. Entrenar y ejecutar Oracle
    oracle = OracleValidationEngine()
    oracle.entrenar_oracle(features_comparativas, labels_nuevos)
    
    predicciones = oracle.predecir_mejor_version(features_comparativas)
    
    # 5. Validación estadística
    validacion_stats = validar_mejora_estadisticamente(labels_antiguos, labels_nuevos)
    
    # 6. Generar reporte
    reporte = generar_reporte_validacion(
        {'antiguo': labels_antiguos, 'nuevo': labels_nuevos},
        validacion_stats,
        predicciones
    )
    
    logger.info("=== VALIDACIÓN COMPLETADA ===")
    return reporte

# Ejecutar la validación
if __name__ == "__main__":
    reporte_final = ejecutar_validacion_completa()
    print(json.dumps(reporte_final, indent=2, default=str))
```

## 📊 Métricas de Éxito Esperadas

### **Métricas de Rendimiento:**
- **Precisión del Oracle:** > 85% en predicción de mejor versión
- **Mejora estadística:** p-value < 0.05 y effect size > 0.5
- **Consistencia:** Resultados reproducibles en múltiples períodos

### **Métricas de Calidad:**
- **Interpretabilidad:** Razones claras para cada predicción
- **Robustez:** Funciona en diferentes condiciones de mercado
- **Eficiencia:** Tiempo de procesamiento < 5 minutos

## 🚀 Próximos Pasos Post-Validación

1. **Si la mejora es significativa:** Implementar en producción con monitoreo
2. **Si es marginal:** Ajustar parámetros y revalidar
3. **Si no hay mejora:** Investigar otros enfoques y preparar para Aipha_1.2
4. **Siempre:** Documentar lecciones aprendidas para futuras mejoras

## 📋 Checklist de Validación

- [ ] Datos de validación preparados y limpios
- [ ] Ambas versiones ejecutadas correctamente
- [ ] Features comparativas generadas
- [ ] Modelo Oracle entrenado y validado
- [ ] Pruebas estadísticas realizadas
- [ ] Reporte de validación generado
- [ ] Recomendaciones documentadas
- [ ] Próximos pasos definidos

Este proceso garantiza que cada mejora implementada por Aipha_1.1 sea validada científicamente antes de ser considerada un éxito y antes de proceder a la siguiente fase de evolución del sistema.