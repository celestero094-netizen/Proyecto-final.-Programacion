# 💸 MyFinance — Tus finanzas, tus reglas

Aplicación web de finanzas personales desarrollada con **Python + Streamlit**.
Pensada para jóvenes, estudiantes y cualquier persona que quiera construir
mejores hábitos con su dinero. Interfaz moderna, completamente personalizable y
con datos reales guardados en SQLite.

## ✨ Funcionalidades

### Dashboard
- Tarjetas de saldo disponible, ingresos, gastos, ahorro acumulado y deudas.
- Filtros por semana, mes, año o fechas personalizadas.
- Gráficas de ingresos vs. gastos, distribución de gastos, evolución del saldo
  y progreso de metas de ahorro.
- Últimos movimientos y avisos de presupuestos al límite.
- Estado inicial guiado cuando todavía no hay datos.

### Movimientos
- Registro de ingresos, gastos y transferencias entre cuentas propias.
- Categorías de ingreso y gasto predefinidas con iconos y colores.
- Método de pago, descripción, fecha y cuenta.
- Búsqueda, filtros por tipo, categoría, cuenta y rango de fechas.
- Edición y eliminación con confirmación.
- Exportación CSV del historial filtrado.
- Las transferencias **no** se contabilizan como ingreso ni gasto.

### Cuentas
- Efectivo, cuenta bancaria, tarjeta de débito, tarjeta de crédito y ahorro.
- Saldo calculado automáticamente a partir de los movimientos.
- Edición y eliminación protegida si existen movimientos asociados.

### Presupuestos
- Límites mensuales por categoría.
- Gasto real, disponible y porcentaje utilizado.
- Alertas al 80–100% y avisos de presupuestos excedidos.
- Edición y eliminación de presupuestos.

### Metas de ahorro
- Nombre, objetivo, fecha límite, descripción e imagen de portada.
- Aportes y retiros con historial.
- Progreso visual, porcentaje y cálculo de ahorro semanal/mensual requerido.
- Tarjetas visuales con fotografía o portada degradada.

### Deudas
- Nombre, acreedor, cantidad inicial, tasa de interés, pago mínimo y vencimiento.
- Registro de abonos con historial y saldo pendiente recalculado.
- Progreso de pago, próximos vencimientos y alertas.

### Calendario financiero
- Vista mensual con eventos y vencimientos de deudas.
- Pagos de servicios, tarjetas, colegiaturas, suscripciones, ingresos y
  ahorros programados.
- Próximos pagos de los siguientes 45 días.
- Edición y eliminación de eventos.

### Estadísticas
- Ingresos vs. gastos de los últimos 12 meses.
- Comparación entre el mes seleccionado y el anterior.
- Gastos por categoría, gastos semanales, evolución del saldo y del ahorro.
- Indicadores de balance mensual y tasa de ahorro.

Fórmulas utilizadas:

- **Tasa de ahorro** = (Ahorro / Ingresos) × 100
- **Balance mensual** = Ingresos − Gastos

### Mi bienestar financiero
- Puntaje de salud financiera (0–100) con reglas transparentes.
- Recomendaciones sobre tasa de ahorro, categorías con mayor gasto, gastos
  flexibles, suscripciones, presupuestos, deudas y fondo de emergencia.
- Cálculos estimados de cuánto podrías liberar al mes si reduces ciertos gastos.
- **No es IA**: son reglas programadas en Python, y se indica claramente en la
  interfaz.

### Personalización completa
- 8 paletas predeterminadas: rosa pastel, lila aesthetic, azul minimalista,
  verde financiero, beige elegante, negro y dorado, blanco minimalista y tonos
  pastel.
- Selectores de color para: color principal, secundario, fondo, tarjetas,
  botones y elementos destacados.
- Modo claro y oscuro.
- Vista previa en vivo antes de guardar.
- Los colores se aplican al menú lateral, tarjetas, botones, formularios,
  tablas, calendario y gráficas.
- El contraste del texto se calcula automáticamente.
- Preferencias persistidas en SQLite.

### Exportación
- Historial completo de movimientos en CSV.
- Movimientos del mes y resumen mensual en CSV.
- Presupuestos, metas y deudas en CSV.
- **Reporte mensual en PDF** con resumen, gráfico de barras por categoría,
  tabla de movimientos y avance de metas.

## 🗄️ Base de datos

SQLite (`data/myfinance.db`) con las tablas:

- `users`
- `accounts`
- `categories`
- `transactions`
- `budgets`
- `goals`
- `goal_contributions`
- `debts`
- `debt_payments`
- `financial_events`
- `preferences`

Relaciones con claves foráneas y `ON DELETE CASCADE` donde corresponde. Los
saldos no se guardan manualmente: se calculan con las transacciones para evitar
inconsistencias. La app usa un usuario local por defecto; no se implementó inicio
de sesión, por lo que no se almacenan contraseñas. La columna `password_hash`
está preparada para una futura autenticación.

## 🚀 Instalación y ejecución

Requiere **Python 3.10 o superior**.

```bash
# 1. Crear entorno virtual (recomendado)
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Ejecutar
streamlit run app.py
```

Abre `http://localhost:8501` si el navegador no se abre automáticamente.

## 🧱 Estructura

```
MyFinance/
├── app.py
├── requirements.txt
├── database/
│   └── database.py
├── modules/
│   ├── dashboard.py
│   ├── transacciones.py
│   ├── cuentas.py
│   ├── presupuestos.py
│   ├── ahorros.py
│   ├── deudas.py
│   ├── calendario.py
│   ├── estadisticas.py
│   ├── consejos.py
│   ├── personalizacion.py
│   └── exportar.py
├── utils/
│   ├── calculos.py
│   ├── validaciones.py
│   ├── exportaciones.py
│   ├── images.py
│   ├── theme.py
│   ├── ui.py
│   └── constants.py
├── assets/
│   └── styles.css
├── data/                 # Se crea automáticamente
├── uploads/goals/        # Imágenes de metas (se crea sola)
└── README.md
```

## 💾 Persistencia y respaldo

- La base de datos vive en `data/myfinance.db`.
- Las imágenes de metas se guardan en `uploads/goals/`.
- Todo se conserva al cerrar Streamlit.
- Para empezar de cero, elimina `data/myfinance.db` y los archivos de `uploads/goals/`.

## 🔒 Notas honestas

- **No hay integración con IA**: el recomendador y los consejos usan reglas
  explícitas en Python.
- **No hay login**: la app está diseñada para un usuario local. La tabla de
  usuarios existe para futuras extensiones.
- **No se descargan datos bancarios**: todo se registra manualmente.
- El PDF no incrusta gráficas de Plotly; incluye un gráfico de barras generado
  nativamente con ReportLab para que el archivo funcione sin dependencias
  externas.
- Los montos se muestran en dólares (`$`) como formato base.

## 🛠️ Tecnologías

Python · Streamlit · SQLite · Pandas · Plotly · Pillow · ReportLab · CSS
personalizado.
