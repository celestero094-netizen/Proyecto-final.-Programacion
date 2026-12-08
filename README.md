# MyFinance — Tus finanzas, tus reglas

# Resumen

El proyecto consiste en el desarrollo de una aplicación web para la administración de finanzas personales, que permite a los usuarios registrar y organizar sus ingresos, gastos, presupuestos, ahorros y deudas.

La aplicación busca facilitar el control del dinero mediante herramientas visuales que permitan conocer la situación financiera del usuario, identificar sus principales gastos y establecer metas de ahorro.

Además, incorpora opciones de personalización para que cada usuario pueda elegir los colores, temas y apariencia de su espacio financiero, ofreciendo una experiencia interactiva y adaptada a sus preferencias.

# Introducción

# MYFINANCE: APLICACIÓN WEB PARA LA ADMINISTRACIÓN Y CONTROL DE FINANZAS PERSONALES.

Proyecto final.

# Integrantes: 
Celeste López Rodríguez 
María Magdalena Sánchez Nicasio

# Lenguaje:

Python.

# Interfaz:

Streamlit.

Se utilizaron diferentes bibliotecas para el procesamiento de información financiera, almacenamiento de datos, cálculos matemáticos y visualización de resultados.

Se implementó una interfaz mediante Streamlit para facilitar el registro de movimientos financieros y la consulta de información mediante gráficas, indicadores y herramientas interactivas.

# Planteamiento del problema:

La administración del dinero es una actividad importante en la vida cotidiana, especialmente para jóvenes y estudiantes que comienzan a manejar sus propios ingresos y gastos.

Sin embargo, muchas personas no llevan un registro organizado de sus movimientos financieros, lo que dificulta identificar en qué utilizan su dinero, cuánto pueden ahorrar y si sus gastos se encuentran dentro de sus posibilidades.

Aunque existen aplicaciones financieras, algunas pueden resultar complicadas de utilizar o no permiten adaptar su apariencia y herramientas a las preferencias de cada persona.

Por esta razón, se propone desarrollar MyFinance, una aplicación que permita llevar un control de las finanzas personales desde un solo lugar, facilitando el registro de ingresos y gastos, la organización de presupuestos y el seguimiento de metas financieras.

# Objetivo General:

Desarrollar una aplicación web mediante Python y Streamlit que permita administrar las finanzas personales a través del registro de ingresos, gastos, presupuestos, ahorros y deudas, incorporando herramientas de análisis y opciones de personalización.

# Objetivos específicos:

1. Desarrollar un sistema para registrar y organizar ingresos y gastos personales.

2. Implementar un apartado para administrar diferentes cuentas financieras.

3. Crear herramientas para establecer presupuestos y controlar los gastos por categoría.

4. Incorporar un módulo para establecer y dar seguimiento a metas de ahorro.

5. Desarrollar un apartado para registrar y administrar deudas.

6. Implementar un calendario para organizar fechas de pagos y compromisos financieros.

7. Generar estadísticas sobre los hábitos de consumo mediante gráficas interactivas.

8. Incorporar recomendaciones financieras basadas en los movimientos registrados.

9. Permitir la personalización de colores, temas y apariencia de la aplicación.

10. Utilizar SQLite para almacenar y conservar la información financiera.

11. Implementar opciones para exportar registros y reportes financieros.

12. Utilizar GitHub como herramienta de almacenamiento y control de versiones.

# Solución:

El funcionamiento comienza cuando el usuario registra sus cuentas y movimientos financieros, indicando si corresponden a ingresos o gastos, así como su cantidad, categoría, descripción y fecha.

Posteriormente, la aplicación almacena la información en una base de datos SQLite, permitiendo consultar y actualizar los registros cuando sea necesario.

A partir de estos datos, el sistema calcula automáticamente el saldo disponible, los ingresos y gastos del periodo, así como los avances de los presupuestos y metas de ahorro.

También permite administrar deudas, organizar fechas de pago y consultar estadísticas que muestran cómo se distribuye el dinero.

Finalmente, la aplicación incorpora recomendaciones basadas en los registros financieros y herramientas de personalización para adaptar la apariencia de la plataforma a las preferencias del usuario.

# Características principales:

1. Dashboard financiero:

Presenta un resumen de la situación financiera mediante indicadores de saldo disponible, ingresos, gastos, ahorro y deudas. También permite visualizar gráficas y consultar las últimas transacciones.

2. Registro de ingresos y gastos:

Permite agregar, editar, eliminar y consultar movimientos financieros, organizándolos por categorías, fechas y métodos de pago.

3. Presupuestos:

Permite establecer límites de gasto por categoría y consultar el dinero utilizado y disponible mediante indicadores visuales y barras de progreso.

4. Metas de ahorro:

Permite establecer objetivos financieros, registrar cantidades ahorradas y visualizar el porcentaje de avance para alcanzar cada meta.

5. Control de deudas:

Permite registrar deudas, realizar abonos, consultar saldos pendientes y dar seguimiento a las fechas de vencimiento.

6. Calendario financiero:

Permite organizar pagos, ingresos programados, servicios, suscripciones y otros compromisos financieros.

7. Estadísticas financieras:

Presenta gráficas sobre ingresos, gastos, categorías de consumo, evolución del ahorro y comportamiento financiero.

8. Consejos financieros:

Genera recomendaciones a partir de los movimientos registrados para identificar gastos elevados y oportunidades de ahorro.

9. Personalización:

Permite modificar los colores, temas y apariencia de la aplicación mediante selectores de color y paletas predeterminadas.

10. Exportación de información:

Permite descargar registros financieros y reportes para consultar la información fuera de la aplicación.

# Metodología:

La aplicación utiliza un sistema de registro, organización y procesamiento de movimientos financieros para calcular diferentes indicadores relacionados con la administración del dinero.

Se consideran principalmente las siguientes operaciones:

Balance mensual:

Permite conocer la diferencia entre los ingresos y los gastos registrados durante un periodo.

Balance = Ingresos - Gastos.

Porcentaje de ahorro:

Permite identificar qué proporción de los ingresos se destina al ahorro.

Porcentaje de ahorro = (Ahorro / Ingresos) × 100.

Control de presupuestos:

Calcula el porcentaje utilizado de cada presupuesto y el dinero que permanece disponible.

Seguimiento de metas:

Calcula el porcentaje de avance de cada objetivo de ahorro de acuerdo con la cantidad acumulada y la cantidad que se desea alcanzar.

Análisis de gastos:

Agrupa los movimientos por categorías para identificar dónde se utiliza una mayor cantidad de dinero.

Los cálculos se realizan mediante funciones programadas en Python, mientras que Pandas permite organizar y procesar la información antes de representarla gráficamente.

Las recomendaciones financieras se generan mediante reglas establecidas en el programa, utilizando los datos registrados por el usuario.

# Herramientas utilizadas:

Python: Lenguaje principal de programación.

Streamlit: Desarrollo de la interfaz web interactiva.

Pandas: Organización, procesamiento y análisis de información financiera.

SQLite: Almacenamiento de los registros financieros.

Plotly: Elaboración de gráficas interactivas.

Pillow: Procesamiento de imágenes.

CSS: Personalización del diseño y apariencia de la aplicación.

Visual Studio Code: Edición y ejecución del código.

Git y GitHub: Control de versiones y almacenamiento del proyecto.

# Organización del código:

- El proyecto está dividido en diferentes archivos y módulos que cumplen funciones específicas:

- app.py: Contiene la interfaz principal desarrollada en Streamlit y permite la navegación entre las diferentes secciones de MyFinance.

- database/database.py: Administra la conexión con SQLite y las operaciones para guardar, consultar, actualizar y eliminar información.

- modules/dashboard.py: Presenta el resumen financiero del usuario mediante indicadores y gráficas.

- modules/transacciones.py: Permite registrar, editar, eliminar y consultar ingresos y gastos.

- modules/cuentas.py: Administra las diferentes cuentas financieras del usuario.

- modules/presupuestos.py: Contiene las funciones para establecer límites de gasto y consultar el avance de los presupuestos.

- modules/ahorros.py: Permite crear metas financieras y dar seguimiento a las cantidades ahorradas.

- modules/deudas.py: Administra las deudas, abonos y saldos pendientes.

- modules/calendario.py: Organiza los compromisos financieros y las fechas de pago.

- modules/estadisticas.py: Procesa la información financiera y genera las gráficas.

- modules/consejos.py: Genera recomendaciones financieras a partir de los movimientos registrados.

- modules/personalizacion.py: Administra las preferencias de colores, temas y apariencia.

- utils/calculos.py: Contiene las operaciones matemáticas utilizadas para calcular balances e indicadores financieros.

- utils/validaciones.py: Comprueba los datos ingresados para evitar registros incorrectos.

- utils/exportaciones.py: Permite generar archivos descargables con la información financiera.

- assets/styles.css: Contiene los estilos visuales personalizados de la aplicación.

- assets/images/: Almacena los recursos gráficos utilizados en la interfaz.

- requirements.txt: Registra las bibliotecas necesarias para ejecutar el proyecto.

- README.md: Contiene la descripción técnica del proyecto e instrucciones de instalación y ejecución.

# Elaboración
El código de la app lo realizó claude por medio de una api que le proporcionamos nosotras 
El README fue realizado por nosotras (Celeste y Magdalena)

# Resultados:

- La aplicación permite realizar las siguientes actividades:
- Registro y consulta de ingresos y gastos.
- Visualización del saldo disponible.
- Administración de diferentes cuentas.
- Creación y seguimiento de presupuestos.
- Registro de metas de ahorro.
- Control y seguimiento de deudas.
- Organización de fechas de pagos mediante un calendario.
- Análisis de ingresos y gastos mediante gráficas.
- Generación de recomendaciones financieras.
- Personalización de colores y apariencia.
- Exportación de información financiera.

# Conexión entre archivos:

app.py funciona como el archivo principal y conecta los diferentes módulos de la aplicación.

El módulo database/database.py administra la información almacenada en SQLite. A partir de esta conexión, transacciones.py permite registrar los movimientos financieros y cuentas.py administra las cuentas del usuario.

Por otra parte, presupuestos.py, ahorros.py y deudas.py utilizan la información registrada para llevar el control de los compromisos financieros.

El módulo estadisticas.py procesa los datos mediante Pandas y genera las representaciones gráficas utilizando Plotly. Mientras tanto, consejos.py analiza los movimientos para proporcionar recomendaciones y personalizacion.py administra las preferencias visuales.

Finalmente, los módulos de utilidades realizan los cálculos, validaciones y exportaciones necesarias para el funcionamiento general de la aplicación.

# Conclusiones:

El desarrollo de este proyecto permite aplicar conocimientos de programación, bases de datos y análisis de información para atender una necesidad relacionada con la administración del dinero.

La utilización de Python y Streamlit facilita la creación de una aplicación interactiva, mientras que SQLite permite conservar los registros financieros y Pandas y Plotly ayudan a procesar y visualizar la información.

Además, MyFinance busca fomentar una mejor organización financiera, permitiendo que los usuarios conozcan sus hábitos de consumo, establezcan metas de ahorro y tengan un mayor control sobre sus recursos económicos.

# Conclusiones particulares:

Se utilizó Streamlit para desarrollar la interfaz de la aplicación debido a que permite integrar diferentes herramientas interactivas mediante Python. Se implementó SQLite para conservar la información de los usuarios y sus movimientos financieros, evitando que los registros se pierdan al cerrar la aplicación.

Pandas permite organizar y procesar los datos para calcular indicadores financieros, mientras que Plotly facilita la representación gráfica de los ingresos, gastos y ahorros. También se incorporó CSS personalizado para mejorar la presentación visual y permitir que el usuario adapte los colores y temas de la aplicación.

Estas herramientas permiten integrar el registro de información, los cálculos financieros y la visualización de resultados en una sola plataforma, buscando que la administración de las finanzas personales sea más sencilla y accesible.

# Cómo ejecutarlo:

Requisitos:

Para ejecutar el proyecto se necesita:

Python 3.10 o superior.

Las bibliotecas indicadas en requirements.txt.

Visual Studio Code o una terminal de comandos.

Una computadora con acceso a internet para instalar las dependencias.

# Instalación:

Primero se debe descargar o clonar el repositorio desde GitHub.

Posteriormente, se debe abrir la carpeta principal del proyecto en Visual Studio Code o en una terminal.

Se recomienda crear un entorno virtual mediante el siguiente comando:

python -m venv venv

Para activar el entorno virtual en Windows:

venv\Scripts\activate

Para instalar las bibliotecas necesarias se utiliza el siguiente comando:

python -m pip install -r requirements.txt

# Ejecución:

Para iniciar la aplicación se utiliza el siguiente comando:

python -m streamlit run app.py

Una vez iniciado Streamlit, la aplicación puede abrirse desde la dirección local que aparecerá en la terminal.

# Referencias:

Python Software Foundation. Documentación de Python. https://docs.python.org/3/

Streamlit. Documentación oficial. https://docs.streamlit.io/

Pandas. Documentación oficial. https://pandas.pydata.org/docs/

Plotly. Documentación oficial. https://plotly.com/python/

SQLite. Documentación oficial. https://www.sqlite.org/docs.html

Pillow. Documentación oficial. https://pillow.readthedocs.io/

GitHub. Documentación oficial. https://docs.github.com/
