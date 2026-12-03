from pathlib import Path
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt

st.set_page_config(page_title="Explorador de Jugadores FIFA 22", page_icon="⚽", layout="wide")

CARPETA = Path(__file__).resolve().parent
VERDE = "#13865b"
COLUMNAS = [
    "sofifa_id", "short_name", "long_name", "player_positions", "overall",
    "potential", "value_eur", "wage_eur", "age", "club_name",
    "nationality_name", "height_cm", "weight_kg", "player_face_url",
    "pace", "shooting", "passing", "dribbling", "defending", "physic"
]
FOTOS = {158023: "messi.webp", 20801: "ronaldo.webp", 231747: "mbappe.webp"}
NOMBRES = ["Lionel Messi", "Cristiano Ronaldo", "Kylian Mbappé"]


# Carga y limpieza de datos
@st.cache_data
def cargar_datos():
    ruta = CARPETA / "players_22.csv"
    if not ruta.exists():
        ruta = CARPETA / "datos" / "players_22.csv"
    if not ruta.is_file():
        st.error("No se encontró players_22.csv.")
        st.stop()
    return pd.read_csv(ruta, usecols=COLUMNAS, low_memory=False)


def preparar_datos(datos):
    df = datos.drop_duplicates(subset="sofifa_id").copy()
    numericas = ["overall", "potential", "age", "value_eur", "wage_eur",
                 "height_cm", "weight_kg", "pace", "shooting", "passing",
                 "dribbling", "defending", "physic"]
    for columna in numericas:
        df[columna] = pd.to_numeric(df[columna], errors="coerce")
    df = df.dropna(subset=["overall", "potential", "age"]).copy()
    for columna in ["short_name", "club_name", "nationality_name", "player_positions"]:
        df[columna] = df[columna].fillna("No informado").astype(str)
    return df


# Separamos las posiciones por comas para buscar códigos completos.
def obtener_posiciones(df):
    posiciones = df["player_positions"].str.split(",").explode().str.strip()
    return sorted(posiciones[~posiciones.isin(["", "No informado"])].unique())


def buscar_posicion(df, posicion):
    posiciones = df["player_positions"].str.split(",")
    coincide = posiciones.apply(lambda lista: posicion in [p.strip() for p in lista])
    return df[coincide.astype(bool)]


def filtrar_datos(df, busqueda, nacionalidad, posicion, rango_overall, rango_edad, solo_valor):
    posiciones = obtener_posiciones(df)
    df = df[df["overall"].between(*rango_overall)]
    df = df[df["age"].between(*rango_edad)]
    busqueda = busqueda.strip()
    if busqueda.upper() in posiciones:
        df = buscar_posicion(df, busqueda.upper())
    elif busqueda:
        df = df[df["short_name"].str.contains(busqueda, case=False, regex=False)]
    if nacionalidad != "Todas":
        df = df[df["nationality_name"] == nacionalidad]
    if posicion != "Todas":
        df = buscar_posicion(df, posicion)
    if solo_valor:
        df = df[df["value_eur"].notna()]
    return df


# Gráficos
def crear_ranking(df, cantidad, campo):
    top = df.sort_values(campo, ascending=False).head(cantidad)
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(range(len(top)), top[campo], color=VERDE)
    ax.set_yticks(range(len(top)))
    ax.set_yticklabels(top["short_name"])
    ax.invert_yaxis()
    ax.set_title("Ranking por " + campo)
    ax.set_xlabel("Puntuación (0 a 100)")
    ax.set_ylabel("Jugador")
    ax.set_xlim(0, 105)
    for i, valor in enumerate(top[campo]):
        ax.text(valor + 0.5, i, str(int(valor)), va="center", fontsize=8)
    fig.tight_layout()
    return fig


def crear_dispersion(df):
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.scatter(df["age"], df["overall"], color=VERDE, alpha=0.3, s=18)
    ax.set_title("Edad vs. valoración general")
    ax.set_xlabel("Edad (años)")
    ax.set_ylabel("Overall (0 a 100)")
    fig.tight_layout()
    return fig


def crear_histograma(df, intervalos):
    fig, ax = plt.subplots(figsize=(10, 4.4))
    ax.hist(df["potential"], bins=intervalos, color=VERDE, edgecolor="white")
    ax.set_title("Distribución del potencial")
    ax.set_xlabel("Potencial (0 a 100)")
    ax.set_ylabel("Cantidad de jugadores")
    fig.tight_layout()
    return fig


def mostrar_grafico(fig):
    st.pyplot(fig)
    plt.close(fig)


def mostrar_foto(jugador_id):
    if jugador_id in FOTOS:
        ruta = CARPETA / "imagenes" / FOTOS[jugador_id]
        if ruta.is_file():
            st.image(str(ruta), width=180)
        else:
            st.caption("Imagen no encontrada.")
    else:
        st.caption("Sin fotografía.")


# Inicio del dashboard
df_original = cargar_datos()
df = preparar_datos(df_original)

st.title("⚽ Explorador de Jugadores FIFA 22")
st.write("Compara jugadores por posición, edad, valoración y potencial.")
st.caption("Dirigido a aficionados al fútbol y a FIFA. Usa los filtros de la barra lateral.")
st.caption("Fuente: [FIFA 22 Complete Player Dataset - Kaggle](https://www.kaggle.com/datasets/stefanoleone992/fifa-22-complete-player-dataset)")

if df.empty:
    st.warning("No hay jugadores válidos en el CSV.")
    st.stop()

# Fotografías de los tres jugadores destacados
st.subheader("🌟 Tres jugadores destacados")
for columna, jugador_id, nombre in zip(st.columns(3), FOTOS, NOMBRES):
    with columna:
        mostrar_foto(jugador_id)
        st.write(f"**{nombre}**")
        jugador = df[df["sofifa_id"] == jugador_id]
        if not jugador.empty:
            st.caption(f"Overall: {jugador.iloc[0]['overall']:.0f} · Potencial: {jugador.iloc[0]['potential']:.0f}")
st.caption("Fotografías del equipo. Esta sección no cambia con los filtros.")

# Filtros
with st.sidebar:
    st.header("🔎 Filtros de exploración")
    busqueda = st.text_input("Buscar jugador o posición", placeholder="GK, ST, CM o Messi")
    minimo = int(df["overall"].min())
    maximo = int(df["overall"].max())
    rango_overall = (minimo, maximo)
    if minimo < maximo:
        rango_overall = st.slider("Rango de valoración general", minimo, maximo, rango_overall)
    minimo = int(df["age"].min())
    maximo = int(df["age"].max())
    rango_edad = (minimo, maximo)
    if minimo < maximo:
        rango_edad = st.slider("Rango de edad (años)", minimo, maximo, rango_edad)
    nacionalidad = st.selectbox("Nacionalidad", ["Todas"] + sorted(df["nationality_name"].unique()))
    posicion = st.selectbox("Posición", ["Todas"] + obtener_posiciones(df))
    solo_valor = st.checkbox("Solo jugadores con valor de mercado informado")

filtrados = filtrar_datos(df, busqueda, nacionalidad, posicion, rango_overall, rango_edad, solo_valor)
st.sidebar.write(f"Jugadores encontrados: {len(filtrados):,}")

# Indicadores
st.subheader("Indicadores principales según selección")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Jugadores filtrados", len(filtrados))
c2.metric("Overall promedio", f"{filtrados['overall'].mean():.1f}" if not filtrados.empty else "N/D")
c3.metric("Potencial promedio", f"{filtrados['potential'].mean():.1f}" if not filtrados.empty else "N/D")
valor = filtrados["value_eur"].mean()
c4.metric("Valor de mercado promedio", f"€{valor / 1000000:.2f} M" if pd.notna(valor) else "N/D")

if filtrados.empty:
    st.warning("No se encontraron jugadores. Cambia los filtros.")

# Pestañas
else:
    tab1, tab2, tab3 = st.tabs(["📊 Visualizaciones", "👤 Ficha del jugador", "📄 Datos y descarga"])

    with tab1:
        a, b = st.columns(2)
        with a:
            st.subheader("Ranking de jugadores")
            ordenar = st.radio("Ordenar por", ["Overall", "Potencial"], horizontal=True)
            campo = "overall" if ordenar == "Overall" else "potential"
            cantidad = st.number_input("Cantidad de jugadores", 5, 20, 10)
            mostrar_grafico(crear_ranking(filtrados, cantidad, campo))
        with b:
            st.subheader("Edad y valoración")
            mostrar_grafico(crear_dispersion(filtrados))
        st.subheader("Distribución del potencial")
        intervalos = st.slider("Número de intervalos", 5, 30, 15)
        mostrar_grafico(crear_histograma(filtrados, intervalos))

        st.subheader("Resultados del análisis")
        maximo = filtrados[campo].max()
        mejores = filtrados[filtrados[campo] == maximo]
        nombres = ", ".join(mejores["short_name"].head(3))
        st.write(f"Mayor {ordenar.lower()}: {nombres} ({maximo:.0f} puntos).")
        if len(mejores) > 3:
            st.caption(f"Hay {len(mejores)} jugadores empatados en el primer lugar.")
        st.write(f"Potencial promedio: {filtrados['potential'].mean():.1f} puntos.")
        diferencia = (filtrados["potential"] - filtrados["overall"]).mean()
        st.write(f"Diferencia promedio entre potencial y overall: {diferencia:.1f} puntos.")

    with tab2:
        jugadores = filtrados.sort_values("overall", ascending=False).set_index("sofifa_id")
        etiquetas = jugadores["short_name"] + " - " + jugadores["club_name"]
        jugador_id = st.selectbox("Selecciona un jugador", jugadores.index.tolist(), format_func=lambda x: etiquetas.loc[x])
        jugador = jugadores.loc[jugador_id]
        foto, info = st.columns([1, 3])
        with foto:
            mostrar_foto(jugador_id)
        with info:
            st.subheader(jugador["short_name"])
            st.write(f"Club: {jugador['club_name']}")
            st.write(f"Nacionalidad: {jugador['nationality_name']}")
            st.write(f"Posiciones: {jugador['player_positions']}")
            st.write(f"Edad: {jugador['age']:.0f} años")
            st.write(f"Overall: {jugador['overall']:.0f} / Potencial: {jugador['potential']:.0f}")
            if pd.notna(jugador["value_eur"]):
                st.write(f"Valor estimado: €{jugador['value_eur']:,.0f}")
        if st.checkbox("Mostrar atributos técnicos"):
            atributos = ["pace", "shooting", "passing", "dribbling", "defending", "physic"]
            tabla = pd.DataFrame({"Atributo": ["Ritmo", "Tiro", "Pase", "Regate", "Defensa", "Físico"],
                                  "Puntaje": jugador[atributos].values})
            st.dataframe(tabla, hide_index=True)

    with tab3:
        st.subheader("Tabla de jugadores filtrados")
        nombres = {"short_name": "Nombre", "age": "Edad", "nationality_name": "Nacionalidad",
                   "club_name": "Club", "player_positions": "Posiciones", "overall": "Overall",
                   "potential": "Potencial", "value_eur": "Valor (€)", "wage_eur": "Salario (€)"}
        tabla = filtrados[list(nombres)].rename(columns=nombres)
        elegidas = st.multiselect("Columnas para mostrar", tabla.columns.tolist(), default=tabla.columns.tolist())
        if elegidas:
            st.dataframe(tabla[elegidas], hide_index=True)
        else:
            st.info("Selecciona al menos una columna.")
        csv = filtrados.to_csv(index=False).encode("utf-8-sig")
        st.download_button("Descargar CSV", csv, "fifa22_jugadores_filtrados.csv", "text/csv")

# Calidad de datos del CSV completo
with st.expander("Metodología y calidad de datos"):
    duplicados = df_original.duplicated(subset="sofifa_id").sum()
    st.write("Registros originales:", len(df_original))
    st.write("Registros después de la limpieza:", len(df))
    st.write("Duplicados eliminados:", int(duplicados))
    st.write("Otros registros eliminados:", len(df_original) - duplicados - len(df))
    calidad = pd.DataFrame({"Tipo original": df_original.dtypes.astype(str),
                            "Tipo final": df.dtypes.astype(str),
                            "Faltantes antes": df_original.isna().sum(),
                            "Faltantes después": df.isna().sum()})
    st.dataframe(calidad)
    st.write("Se eliminaron duplicados y filas sin edad, overall o potencial válidos. Los textos faltantes se marcaron como 'No informado'. Los valores de mercado faltantes no se reemplazaron por cero.")
    st.caption("Cada fila representa un jugador. Algunos atributos técnicos no están disponibles. Las valoraciones y precios son del videojuego FIFA 22, no datos actuales.")
