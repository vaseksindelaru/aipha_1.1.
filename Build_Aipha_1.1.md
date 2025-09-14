# Build_Aipha_1.1 Guide - La Auto-Construcción Iterativa

## CRITICAL MEMORY RULES – PERMANENT STORAGE & ATOMIC UPDATE PROTOCOL

**Store forever:** the complete Build_Aipha_1.1 guide, every developer-approved delta, the live project state with locked dependencies, and the exact directory/file tree.

**Update cycle:** propose a surgically scoped diff, await explicit "yes," then patch only that slice; emit the changed lines plus a ripple-effect note.

**Never rewrite the whole doc without a fresh, written "go."**

**Continuous guard:** cross-check each diff against the frozen architecture, enforce backward/forward compatibility, auto-log version + UTC timestamp on every commit.

---

## 1. OBJETIVO PRINCIPAL DE ESTE CHAT
Perfeccionar La Guia para LLM: Build_Aipha_1.1. para construir programa de La Auto-Construcción Iterativa: Aipha_1.1

## 2. HERRAMIENTAS DISPONIBLES
Programa básico: Aipha_1.0.0. (Capas 2 y 3 simples)
URL: # Aipha_1.0
Estructura relevante: aipha/,tests/

Programa para comparar y modificar (fuente de inspiración para capa 4):
URL: https://github.com/vaseksindelaru/aipha_0.2.1.git
# Aipha_0.2.
Estructura relevante: aipha/oracles ,tests/

Programa para comparar y modificar (fuente de inspiración para simulación de mejora del trading_flow):
URL: https://github.com/vaseksindelaru/aipha_0.3.1.git
Aipha_0.3.1
Estructura relevante: aipha/data_system/aipha/trading_flow/,tests/

## 3. METODOLOGÍA DE CREACIÓN
Diálogo iterativo y colaborativo: Preguntas constantes directas del LLM al desarrollador (yo) para refinar detalles y evitar alucinaciones.
Validación explícita: Cualquier propuesta de modificacion en el contenido de Build_Aipha_1.1. debe ser claramente definida y consultada con migo. El cambio en su contenido se aplicara solo tras mi consentimiento.
Confirmacion del cambio: Despues de mi confirmacion y guardado de del cambio se mostrara solo para mi revision temporalmente: la parte corregida claramente distinguida dentro del capitulo corespondiente con explicacion detallada aparte sobre como este cambio afecta o podria en el futuro afectar otros elementos de la guia. No se mostrara guia completa corregida, a menos que se lo pida.

---

## Build_Aipha_1.1 - Main Content

### 1. OBJETIVO PRINCIPAL:
Construir el bucle de automejora de Aipha_1.1. (La Auto-Construcción Iterativa) para su propia creación y refinamiento continuo creando Repositorio de Contexto de Aipha_1.1. (Biblioteca Interna) para contextSentinel: Para agentes que necesitan una comprensión clara de sus tareas. Preparando el terreno para Aipha_1.2.: version orientada a la insercion de la capa 5.1 y Aipha_1.3.: version orientada a la implementación de la capa 5.2.

### 2. HERRAMIENTAS DISPONIBLES PARA LOGRAR OBJETIVO:
Frameworks de Diseño:
Herramientas diseñadas y refinadas en LangGraph y Claude Code (Preliminar, puede cambiar).
Capa1.1.: redesignHelper (heramienta de bucle de automejora por ahora semi-automatica)
Capa 1.2.: Archon (Documentacion tecnica)
Manejo de Errores y Logging: Se utiliza logging para el seguimiento del progreso, advertencias y errores críticos, con interrupción del ciclo en caso de fallos.

### 3. TECNOLOGIA Y DEPENDENCIAS:
La implementación utiliza un stack tecnológico moderno y robusto:

- Python 3.9+: Lenguaje base con type hints completos
- pandas 2.0+: Manipulación eficiente de datos de mercado
- numpy: Operaciones numéricas vectorizadas
- requests: Cliente HTTP con reintentos automáticos
- DuckDB: Base de datos analítica para datos históricos
- Redis: Cache y gestión de estado temporal
- Poetry: Gestión de dependencias y entornos virtuales
- Docker Compose: Orquestación de servicios

### 4. DISENO DE CAPAS DE Aipha_1.1:
Aipha_1.1. se estructura en 5 capas principales:

#### aipha/core/
**1.1. redesignHelper (Orquestador de Agentes):**
aipha/core/redesignHelper.py

**Propósito General:**
Es el orquestador central del bucle de automejora de Aipha_1.1. Su función principal es coordinar la identificación, evaluación, implementación y consolidación de mejoras a través de una serie de agentes especializados. Actúa como el motor que impulsa la "Auto-Construcción Iterativa" del sistema. No ejecuta, solo delega tareas.

**Componentes Claves (Agentes Especializados):**
aipha/core/tools/
- aipha/core/tools/changeProposer.py
- aipha/core/tools/proposalEvaluator.py
- aipha/core/tools/codecraftSage.py
- aipha/core/tools/metaImprover.py

**Descripcion de tareas de estos Agentes:**

**1.1.1. changeProposer**
ChangeProposer (aipha/core/tools/changeProposer.py): Identifica y formula propuestas de mejora de alto nivel en un formato estructurado (YAML).

**1.1.2. proposalEvaluator**
ProposalEvaluator(aipha/core/tools/proposalEvaluator.py):
Función: Evalúa y clasifica las propuestas (calidad, dificultad) y decide si proceder. También selecciona el LLM (modelo y tokens) más adecuado para la tarea basándose en la complejidad y un registro de desempeño histórico.
Mecanismos: Consulta Criterios_Evaluacion_Propuestas.yaml de Archon, análisis de propuesta, estimación de dificultad, selección de LLM, registro de desempeño, escalada/paralelización.
Salida: Una evaluación detallada de la propuesta, una decisión de aprobación/rechazo, y la recomendación del LLM para el codeCraftSage.

**1.1.3. codeCraftSage**
CodecraftSage (aipha/core/tools/codeCraftSage.py): Transforma las propuestas aprobadas en código ejecutable, generando/adaptando código y tests, y ejecutando un bucle correct_code -> execute_test -> evaluate utilizando el LLM recomendado.

**1.1.4. metaImprover**
MetaImprover (aipha/core/tools/metaImprover.py): Gestiona la integración final de los cambios (Git commits, Pull Requests) y actualiza el GlobalAgentState.

**3. action_history**
Registra cada acción y decisión en un historial cronológico (action_history), proporcionando a ContextSentinel un "diario" completo del proceso de razonamiento. Este historial es clave para que Aipha aprenda de sus propios procesos y perfeccione sus metodologías en el futuro.

[Content continues with detailed technical specifications...]