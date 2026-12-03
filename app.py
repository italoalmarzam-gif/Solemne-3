"""FIFA 22 Analytics - Solemne 3 de Taller de Programacion II.

Fuente: CSV local. El filtro de posicion usa player_positions, que puede
incluir varias posiciones por jugador (ejemplo: 'RW, ST, CF').
"""

from pathlib import Path
import re

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st


st.set_page_config(
    page_title="Explorador de Jugadores FIFA 22",
    page_icon="⚽",
    layout="wide",
)

COLUMNAS = [
    "sofifa_id", "short_name", "long_name", "player_positions", "overall",
    "potential", "value_eur", "wage_eur", "age", "club_name",
    "nationality_name", "height_cm", "weight_kg",
    "player_face_url", "pace", "shooting", "passing", "dribbling",
    "defending", "physic",
]
VERDE = "#13865b"


@st.cache_data
def cargar_datos():
    """Busca el CSV en la carpeta datos o junto a app.py."""
    carpeta_proyecto = Path(__file__).resolve().parent
    rutas_posibles = [
        carpeta_proyecto / "datos" / "players_22.csv",
        carpeta_proyecto / "players_22.csv",
    ]
    for ruta in rutas_posibles:
        if ruta.is_file():
            return pd.read_csv(ruta, usecols=COLUMNAS, low_memory=False)

    if (carpeta_proyecto / "datos").is_file():
        st.error("En GitHub, 'datos' es un archivo, no una carpeta. "
                 "Coloca players_22.csv junto a app.py o en datos/players_22.csv.")
    else:
        st.error("No se encontró players_22.csv. En GitHub debe estar en "
                 "datos/players_22.csv o junto a app.py.")
    st.stop()


def preparar_datos(datos):
    """Elimina duplicados, convierte tipos y conserva faltantes monetarios."""
    df = datos.copy()
    df = df.drop_duplicates(subset="sofifa_id")
    numericas = [
        "overall", "potential", "age", "value_eur", "wage_eur",
        "height_cm", "weight_kg", "pace", "shooting", "passing",
        "dribbling", "defending", "physic",
    ]
    for columna in numericas:
        df[columna] = pd.to_numeric(df[columna], errors="coerce")

    df = df.dropna(subset=["overall", "potential", "age"])
    for columna in ["short_name", "club_name", "nationality_name", "player_positions"]:
        df[columna] = df[columna].fillna("No informado").astype(str)
    return df


def obtener_posiciones(df):
    """Genera la lista de posiciones individuales, no de combinaciones."""
    posiciones = set()
    for lista in df["player_positions"].dropna():
        posiciones.update(p.strip() for p in lista.split(",") if p.strip())
    return sorted(posiciones - {"No informado"})


def filtrar_datos(datos, busqueda, nacionalidad, posicion, rango_overall, rango_edad, solo_valor):
    """Aplica los filtros, incluyendo todas las posiciones del jugador."""
    df = datos.copy()
    df = df[df["overall"].between(*rango_overall)]
    df = df[df["age"].between(*rango_edad)]

    texto = busqueda.strip()
    if texto:
        codigo = texto.upper()
        if codigo in set(obtener_posiciones(datos)):
            # Coincidencia de posicion completa: RW no coincide con RWB.
            patron_busqueda = rf"(?:^|,\s*){re.escape(codigo)}(?:\s*,|$)"
            df = df[df["player_positions"].str.contains(patron_busqueda, regex=True, na=False)]
        else:
            df = df[df["short_name"].str.contains(texto, case=False, regex=False, na=False)]
    if nacionalidad != "Todas":
        df = df[df["nationality_name"] == nacionalidad]
    if posicion != "Todas":
        patron = rf"(?:^|,\s*){re.escape(posicion)}(?:\s*,|$)"
        df = df[df["player_positions"].str.contains(patron, regex=True, na=False)]
    if solo_valor:
        df = df[df["value_eur"].notna()]
    return df


def crear_ranking(datos, top_n, ordenar_por):
    """Grafico de barras horizontales con los jugadores de mejor puntuacion."""
    df_top = datos.sort_values(
        [ordenar_por, "potential", "short_name"],
        ascending=[False, False, True],
    ).head(top_n).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 5))
    # Posiciones numericas para que jugadores con el mismo nombre no se superpongan.
    posiciones = range(len(df_top))
    ax.barh(posiciones, df_top[ordenar_por], color=VERDE)
    ax.set_yticks(list(posiciones))
    ax.set_yticklabels(df_top["short_name"])
    ax.set_xlabel("Puntuación (0 a 100)")
    ax.set_ylabel("Jugador")
    ax.set_title("Jugadores destacados según " + ("overall" if ordenar_por == "overall" else "potencial"))
    ax.set_xlim(0, 105)
    ax.grid(axis="x", alpha=0.18)
    ax.set_axisbelow(True)
    for i, valor in enumerate(df_top[ordenar_por]):
        ax.text(valor + 0.5, i, str(int(valor)), va="center", fontsize=8)
    fig.tight_layout()
    return fig


def crear_dispersion(datos):
    """Muestra la relacion entre edad y valoracion."""
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.scatter(datos["age"], datos["overall"], s=18, color=VERDE, alpha=0.30)
    ax.set_title("Edad vs. valoración general")
    ax.set_xlabel("Edad (años)")
    ax.set_ylabel("Valoración overall (0 a 100)")
    ax.grid(alpha=0.18)
    fig.tight_layout()
    return fig


def crear_histograma(datos, intervalos):
    """Muestra la distribucion de potenciales."""
    fig, ax = plt.subplots(figsize=(10, 4.4))
    ax.hist(datos["potential"].dropna(), bins=intervalos, color=VERDE, edgecolor="white")
    ax.set_title("Distribución del potencial de los jugadores")
    ax.set_xlabel("Potencial (puntos, escala 0 a 100)")
    ax.set_ylabel("Cantidad de jugadores")
    ax.grid(axis="y", alpha=0.18)
    ax.set_axisbelow(True)
    fig.tight_layout()
    return fig


def mostrar_hallazgos(datos, ordenar_por):
    """Interpreta los tres graficos con los datos de la seleccion activa."""
    st.subheader("Hallazgos del análisis")
    if datos.empty:
        st.info("No hay datos para calcular hallazgos.")
        return

    # max() obtiene el valor mayor; la igualdad permite detectar empates.
    maximo = datos[ordenar_por].max()
    lideres = datos.loc[datos[ordenar_por] == maximo, "short_name"]
    nombres = ", ".join(lideres.head(3).tolist())
    otros = len(lideres) - 3
    if otros > 0:
        nombres += f" y {otros} más"
    etiqueta = "valoración general" if ordenar_por == "overall" else "potencial"
    st.write(f"**Ranking:** {nombres} alcanza(n) la mayor puntuación de {etiqueta}: {maximo:.0f} puntos.")

    edad_promedio = datos["age"].mean()
    st.write(f"**Dispersión:** la edad promedio de la selección es {edad_promedio:.1f} años.")
    # La correlacion no esta definida si una variable es constante o hay un solo registro.
    if len(datos) >= 2 and datos["age"].nunique() > 1 and datos["overall"].nunique() > 1:
        correlacion = datos["age"].corr(datos["overall"])
        if pd.notna(correlacion):
            if correlacion > 0:
                sentido = "positiva"
            elif correlacion < 0:
                sentido = "negativa"
            else:
                sentido = "nula"
            st.write(f"Correlación de Pearson entre edad y overall: {correlacion:.2f} ({sentido}). "
                     "Una correlación no demuestra causalidad.")
        else:
            st.caption("No se pudo calcular la correlación para esta selección.")
    else:
        st.caption("No hay suficiente variación de edad y valoración para calcular la correlación.")

    potencial_promedio = datos["potential"].mean()
    brecha = (datos["potential"] - datos["overall"]).mean()
    mediana = datos["potential"].median()
    st.write(f"**Histograma:** el potencial promedio es {potencial_promedio:.1f} puntos "
             f"y la mediana es {mediana:.1f} puntos.")
    st.write(f"La diferencia promedio entre potencial y overall es de {brecha:.1f} puntos.")
    st.caption("Los hallazgos corresponden a las valoraciones de FIFA 22, no a predicciones comprobadas del rendimiento real.")


def mostrar_calidad_datos(original, limpio):
    """Compara la estructura y calidad antes y despues de la limpieza."""
    cantidad_duplicados = original.duplicated(subset="sofifa_id").sum()
    descartados = len(original) - int(cantidad_duplicados) - len(limpio)
    st.write(f"Registros del CSV: {len(original):,}. Registros tras limpieza: {len(limpio):,}.")
    st.write(f"Columnas seleccionadas: {len(original.columns)}.")
    st.write(f"Duplicados por sofifa_id eliminados: {cantidad_duplicados:,}.")
    st.write(f"Registros adicionales descartados por falta de edad, overall o potencial válidos: {descartados:,}.")
    st.write(f"Valores de mercado no informados tras limpieza: {limpio['value_eur'].isna().sum():,}.")

    # Se comparan las mismas columnas, antes y despues de las transformaciones.
    calidad = pd.DataFrame({
        "Variable": original.columns,
        "Tipo original": original.dtypes.astype(str).values,
        "Tipo final": limpio.dtypes.astype(str).values,
        "Faltantes originales": original.isna().sum().values,
        "Faltantes finales": limpio.isna().sum().values,
    })
    st.dataframe(calidad, hide_index=True, use_container_width=True)
    st.write("Cada fila representa un jugador identificado por sofifa_id. "
             "Se eliminaron duplicados, se convirtieron variables numéricas y se descartaron "
             "registros sin edad, overall o potencial válidos.")
    st.write("Los textos faltantes se etiquetan como 'No informado'. "
             "Los promedios monetarios excluyen valores faltantes; no se reemplazan por cero.")
    st.write("Los atributos técnicos pueden faltar, especialmente en arqueros. "
             "Las valoraciones y los valores de mercado pertenecen al videojuego FIFA 22, "
             "no son mediciones ni precios actuales de jugadores reales.")


# Carga, preparacion y descripcion del proyecto.
df_original = cargar_datos()
df = preparar_datos(df_original)

st.title("⚽ Explorador de Jugadores FIFA 22")
st.write("Compara rendimiento, potencial, edades, nacionalidades y posiciones de los jugadores.")
st.caption(
    "Fuente: FIFA 22 Complete Player Dataset, Stefano Leone (Kaggle). "
    "https://www.kaggle.com/datasets/stefanoleone992/fifa-22-complete-player-dataset"
)
st.caption("Usa los filtros de la barra lateral y las pestañas para explorar los resultados. "
           "Público objetivo: aficionados al fútbol y al videojuego interesados en comparar jugadores.")

# Solo tres fotografias destacadas, guardadas en el repositorio.
FOTOS_DESTACADAS = [
    {"id": 158023, "nombre": "Lionel Messi", "archivo": "messi.webp"},
    {"id": 20801, "nombre": "Cristiano Ronaldo", "archivo": "ronaldo.webp"},
    {"id": 231747, "nombre": "Kylian Mbappé", "archivo": "mbappe.webp"},
]
FOTOS_POR_ID = {foto["id"]: foto for foto in FOTOS_DESTACADAS}


def ruta_imagen_destacada(identificador):
    """Lee las fotos proporcionadas por el equipo desde GitHub."""
    foto = FOTOS_POR_ID.get(int(identificador))
    if foto is None:
        return None
    ruta = Path(__file__).resolve().parent / "imagenes" / foto["archivo"]
    return str(ruta) if ruta.is_file() else None


st.subheader("🌟 Tres jugadores destacados")
columnas_fotos = st.columns(3)
for columna_foto, foto in zip(columnas_fotos, FOTOS_DESTACADAS):
    with columna_foto:
        ruta_foto = ruta_imagen_destacada(foto["id"])
        if ruta_foto:
            st.image(ruta_foto, width=180)
        else:
            st.warning("Imagen no encontrada en imagenes/")
        st.markdown(f"**{foto['nombre']}**")
        registros = df.loc[df["sofifa_id"] == foto["id"]]
        if not registros.empty:
            jugador_destacado = registros.iloc[0]
            st.caption(
                f"Overall: {int(jugador_destacado['overall'])} · "
                f"Potencial: {int(jugador_destacado['potential'])}"
            )

st.caption("Fotografías proporcionadas por el equipo para esta presentación. "
           "Esta sección es fija y no cambia con los filtros.")

if df.empty:
    st.warning("El CSV no contiene registros válidos después de la limpieza.")
    st.stop()

with st.sidebar:
    st.header("🔎 Filtros de exploración")
    busqueda = st.text_input(
        "Buscar jugador o posición",
        placeholder="Ej.: GK, ST, CM o Messi",
        help="Escribe un código de posición o parte del nombre de un jugador."
    )
    minimo_overall, maximo_overall = int(df["overall"].min()), int(df["overall"].max())
    minimo_edad, maximo_edad = int(df["age"].min()), int(df["age"].max())
    rango_overall = st.slider(
        "Rango de valoración general", minimo_overall, maximo_overall,
        (minimo_overall, maximo_overall)
    ) if minimo_overall < maximo_overall else (minimo_overall, maximo_overall)
    rango_edad = st.slider(
        "Rango de edad (años)", minimo_edad, maximo_edad,
        (minimo_edad, maximo_edad)
    ) if minimo_edad < maximo_edad else (minimo_edad, maximo_edad)
    nacionalidades = ["Todas"] + sorted(df["nationality_name"].unique().tolist())
    nacionalidad = st.selectbox("Nacionalidad", nacionalidades)
    posicion = st.selectbox("Posición", ["Todas"] + obtener_posiciones(df))
    solo_valor = st.checkbox("Solo jugadores con valor de mercado informado", value=False)
    st.caption("Escribe GK, ST o CM en el buscador para encontrar a todos los jugadores de "
               "esa posición. Los otros filtros se aplican si los modificas.")

filtrados = filtrar_datos(
    df, busqueda, nacionalidad, posicion, rango_overall, rango_edad, solo_valor
)

tipo_busqueda = (
    f"posición {busqueda.strip().upper()}"
    if busqueda.strip().upper() in set(obtener_posiciones(df))
    else f"nombre '{busqueda.strip()}'" if busqueda.strip() else "sin búsqueda"
)
st.sidebar.success(f"Búsqueda: {tipo_busqueda} | {len(filtrados):,} jugadores")
st.caption(
    f"Búsqueda: **{tipo_busqueda}**. Filtros aplicados: posición **{posicion}**, nacionalidad **{nacionalidad}**, "
    f"overall **{rango_overall[0]}–{rango_overall[1]}**, "
    f"edad **{rango_edad[0]}–{rango_edad[1]}**. "
    f"Jugadores encontrados: **{len(filtrados):,}**."
)

st.subheader("Indicadores principales según selección")
col1, col2, col3, col4 = st.columns(4)
col1.metric("Jugadores filtrados", f"{len(filtrados):,}")
col2.metric("Overall promedio", f"{filtrados['overall'].mean():.1f}" if len(filtrados) else "N/D")
col3.metric("Potencial promedio", f"{filtrados['potential'].mean():.1f}" if len(filtrados) else "N/D")
media_valor = filtrados["value_eur"].mean()
col4.metric("Valor de mercado promedio", f"€{media_valor / 1_000_000:,.2f} M" if pd.notna(media_valor) else "N/D")

if filtrados.empty:
    st.warning("No hay jugadores que cumplan todos los filtros. Amplía los rangos o borra la búsqueda.")
    with st.expander("Metodología y calidad de datos"):
        mostrar_calidad_datos(df_original, df)
    st.stop()

pestana1, pestana2, pestana3 = st.tabs(["📊 Visualizaciones", "👤 Ficha del jugador", "📄 Datos y descarga"])

with pestana1:
    a, b = st.columns(2)
    with a:
        st.subheader("Ranking de jugadores")
        ordenar = st.radio("Ordenar ranking por", ["Overall", "Potencial"], horizontal=True)
        top_n = st.number_input("Cantidad de jugadores en el ranking", min_value=5, max_value=20, value=10, step=1)
        campo = "overall" if ordenar == "Overall" else "potential"
        figura = crear_ranking(filtrados, top_n, campo)
        st.pyplot(figura)
        plt.close(figura)
    with b:
        st.subheader("Relación entre edad y valoración")
        figura = crear_dispersion(filtrados)
        st.pyplot(figura)
        plt.close(figura)

    st.subheader("Distribución del potencial")
    intervalos = st.slider("Número de intervalos del histograma", 5, 30, 15)
    figura = crear_histograma(filtrados, intervalos)
    st.pyplot(figura)
    plt.close(figura)
    st.info("El ranking, la dispersión y el histograma se actualizan al cambiar los filtros de la barra lateral.")
    mostrar_hallazgos(filtrados, campo)

with pestana2:
    ordenados = filtrados.sort_values(["overall", "potential"], ascending=False)
    opciones = ordenados["sofifa_id"].tolist()
    etiquetas = {
        int(fila.sofifa_id): f"{fila.short_name} — {fila.club_name}"
        for fila in ordenados.itertuples(index=False)
    }
    jugador_id = st.selectbox("Selecciona un jugador", opciones, format_func=lambda x: etiquetas[int(x)])
    jugador = filtrados[filtrados["sofifa_id"] == jugador_id].iloc[0]
    foto, info = st.columns([1, 3])
    with foto:
        imagen_ficha = ruta_imagen_destacada(jugador_id)
        if imagen_ficha:
            st.image(imagen_ficha, width=170)
        else:
            st.caption("La ficha no incluye fotografía para este jugador.")
    with info:
        st.markdown(f"### {jugador['short_name']}")
        st.write(f"**Club:** {jugador['club_name']}")
        st.write(f"**Nacionalidad:** {jugador['nationality_name']}")
        st.write(f"**Posiciones:** {jugador['player_positions']}")
        st.write(f"**Edad:** {int(jugador['age'])} años")
        st.write(f"**Overall / Potencial:** {int(jugador['overall'])} / {int(jugador['potential'])}")
        if pd.notna(jugador["value_eur"]):
            st.write(f"**Valor estimado:** €{jugador['value_eur']:,.0f}")
    if st.checkbox("Mostrar atributos técnicos", value=False):
        st.dataframe(
            pd.DataFrame({
                "Atributo": ["Ritmo", "Tiro", "Pase", "Regate", "Defensa", "Físico"],
                "Puntaje": [jugador[c] for c in ["pace", "shooting", "passing", "dribbling", "defending", "physic"]],
            }),
            hide_index=True,
            use_container_width=True,
        )

with pestana3:
    st.subheader("Tabla de jugadores filtrados")
    opciones_columnas = {
        "Nombre": "short_name", "Edad": "age", "Nacionalidad": "nationality_name",
        "Club": "club_name", "Posiciones": "player_positions", "Overall": "overall",
        "Potencial": "potential", "Valor (€)": "value_eur", "Salario (€)": "wage_eur",
    }
    columnas_elegidas = st.multiselect(
        "Columnas para mostrar",
        list(opciones_columnas.keys()),
        default=list(opciones_columnas.keys()),
    )
    if not columnas_elegidas:
        st.info("Selecciona al menos una columna para mostrar la tabla.")
    else:
        tabla = filtrados[[opciones_columnas[n] for n in columnas_elegidas]].copy()
        tabla.columns = columnas_elegidas
        st.dataframe(tabla, use_container_width=True, hide_index=True)

    # Se exporta todo el filtrado, independiente de las columnas visibles.
    csv = filtrados.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "⬇️ Descargar selección en CSV",
        data=csv,
        file_name="fifa22_jugadores_filtrados.csv",
        mime="text/csv",
    )

with st.expander("Metodología y calidad de datos"):
    mostrar_calidad_datos(df_original, df)
