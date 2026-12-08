# 👗 FitCheck — Tu armario, tu estilo

Aplicación web desarrollada con **Python + Streamlit** que funciona como un
armario digital y un recomendador de outfits para jóvenes y estudiantes.
Interfaz visual inspirada en apps de moda tipo Pinterest.

## ✨ Funcionalidades

1. **Armario digital**
   - Sube fotos de tus prendas o tómalas con la cámara.
   - Organiza por categoría (playeras, blusas, pantalones, faldas, vestidos,
     zapatos, chamarras y accesorios), color, estilo y temporada.
   - Edita y elimina prendas; las fotos se guardan localmente.
   - Galería visual con tarjetas y filtros.
2. **Creador de outfits**
   - Selecciona prendas y visualízalas en una combinación.
   - Validación de combinaciones incompletas o incompatibles (por ejemplo,
     vestido + pantalón, falta de calzado, categorías duplicadas).
   - Guarda outfits, marca favoritos y genera un outfit aleatorio válido.
3. **Recomendador inteligente**
   - Considera ocasión, estilo, temperatura y colores preferidos.
   - Usa únicamente prendas registradas por el usuario.
   - Muestra hasta 3 propuestas con su porcentaje de afinidad.
4. **Recrea tu inspiración**
   - Sube una imagen de referencia de Pinterest (o pega el enlace como
     referencia, sin descarga automática).
   - Analiza la **paleta de colores** de la imagen localmente con Pillow.
   - Confirma qué tipos de prenda aparecen y busca coincidencias por color
     dentro del armario.
   - Propone una combinación e indica qué prendas tienes y cuáles te faltan.
5. **Estadísticas de estilo**
   - Colores usados, categorías y estilos más frecuentes.
   - Outfits guardados por ocasión, favoritos.
   - Prendas más usadas y prendas que casi no se usan.
   - Gráficas con Plotly y procesamiento con Pandas.

## 🧱 Estructura del proyecto

```
Pr_proyectof/
├── app.py                  # Punto de entrada + navegación (st.navigation)
├── core/
│   ├── constants.py        # Categorías, estilos, colores y reglas de afinidad
│   ├── db.py               # SQLite: CRUD y consultas de estadísticas
│   ├── images.py           # Pillow: validación, guardado, paletas y base64
│   ├── outfits.py          # Validación, outfit aleatorio y recomendador
│   └── ui.py               # CSS y componentes visuales reutilizables
├── views/
│   ├── home.py             # Página de inicio
│   ├── wardrobe.py         # Armario digital
│   ├── builder.py          # Creador de outfits
│   ├── recommender.py      # Recomendador inteligente
│   ├── inspiration.py      # «Recrea tu inspiración»
│   └── stats.py            # Estadísticas de estilo
├── assets/style.css        # Diseño juvenil (tipografías, tarjetas, hero)
├── .streamlit/config.toml  # Tema de Streamlit
├── data/fitcheck.db        # Base de datos (se crea automáticamente)
├── uploads/                # Fotos de prendas (se crea automáticamente)
├── requirements.txt
└── README.md
```

## 🚀 Instalación y ejecución

Requiere **Python 3.10 o superior**.

```bash
# 1. (Opcional pero recomendado) Crear un entorno virtual
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Ejecutar la aplicación
streamlit run app.py
```

Streamlit abrirá la app en `http://localhost:8501`.

## 💾 Persistencia de datos

- Las prendas, outfits y favoritos se guardan en **SQLite**
  (`data/fitcheck.db`).
- Las fotos se guardan en **`uploads/`** con nombres únicos.
- La información se conserva al cerrar la aplicación.
- Para reiniciar la app desde cero, elimina `data/fitcheck.db` y los archivos
  de `uploads/`.

## 🧠 Notas honestas sobre funciones «inteligentes»

- **Detección de prendas en una imagen:** no se usa un modelo de visión por
  computadora. El análisis de la referencia es **local y de color** (Pillow);
  los tipos de prenda los confirma el usuario. Esto mantiene la app funcional
  sin depender de APIs externas.
- **Pinterest:** no se descarga contenido de Pinterest automáticamente porque
  sus términos no lo permiten. Se acepta el enlace como referencia textual y
  se pide subir una captura de pantalla.
- **Si se quisiera detección automática de prendas**, se podría integrar una
  API de visión (por ejemplo, Claude con visión) enviando la imagen y pidiendo
  categoría, estilo y colores; requeriría una clave de API y conexión a
  internet. **Esa integración no está implementada en esta versión.**
- El recomendador es un sistema de puntuación por reglas (estilo, ocasión,
  clima, color y armonía), no un modelo de machine learning.

## 🛠️ Tecnologías

- Python 3
- Streamlit
- SQLite
- Pandas
- Plotly
- Pillow

## 👩‍💻 Uso rápido

1. Entra a **Mi armario** y registra tus prendas (foto + datos).
2. Ve a **Crea tu outfit**, selecciona prendas y guarda tu primer look.
3. Prueba el **Recomendador** con una ocasión y temperatura.
4. Sube una referencia en **Recrea tu inspiración**.
5. Revisa tus **Estadísticas** para conocer tu estilo.
