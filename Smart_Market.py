import pandas as pd
import os
from datetime import date
import streamlit as st
import io
import plotly.graph_objects as go
import plotly.express as px
from google.cloud import storage
from datetime import datetime
import pytz

# -------------------------------------------------------
# 1️⃣ Conexión al bucket y detección de archivos Parquet
# -------------------------------------------------------
client = storage.Client.from_service_account_info(st.secrets["gcp_service_account"])
bucket_name = "bk_smart_market_analytics"
bucket = client.bucket(bucket_name)

blobs = list(bucket.list_blobs())
archivos_parquet = [b for b in blobs if b.name.endswith(".parquet")]

if not archivos_parquet:
    st.error("No se encontró ningún archivo Parquet en el bucket.")
    st.stop()

# -------------------------------------------------------
# UNION PARQUETS
# -------------------------------------------------------
tablas = []

for b in archivos_parquet:
    data = b.download_as_bytes()
    df_temp = pd.read_parquet(io.BytesIO(data))
    tablas.append(df_temp)

tab = pd.concat(tablas, ignore_index=True)

st.success(f"✅ Se cargaron y unificaron {len(archivos_parquet)} archivos Parquet. "
           f"Total registros combinados: {len(tab)}")

# -------------------------------------------------------
# 2️⃣ Fechas de proceso 
# -------------------------------------------------------
ultimo_blob = max(archivos_parquet, key=lambda x: x.updated)
zona_local = pytz.timezone("America/La_Paz")

fecha_utc = ultimo_blob.updated  # esto viene en UTC
fecha_local = fecha_utc.replace(tzinfo=pytz.utc).astimezone(zona_local)

st.info(f"📌 Último archivo actualizado: {ultimo_blob.name} ({fecha_local.strftime('%Y-%m-%d %H:%M:%S')})")

# ──────────────────────────────
# 3️⃣ Eliminar columnas
# ──────────────────────────────
columnas_obsoletas = ["X", "DUI", "DOCUMENTO", "P_BRUTO"]
tab.drop(columns=[c for c in columnas_obsoletas if c in tab.columns], inplace=True)

# ──────────────────────────────
# 4️⃣ Formatos
# ──────────────────────────────
formatos = {
    "FECHA": "datetime",
    "AÑO_MODELO": "int",
    "CILINDRADA": "int",
    "NRO_PUERTAS": "int",
    "FY": "int"
}

for col, tipo in formatos.items():
    if col in tab.columns:
        if tipo == "datetime":
            tab[col] = pd.to_datetime(tab[col], errors="coerce")
        elif tipo == "int":
            tab[col] = pd.to_numeric(tab[col], errors="coerce")
        else:
            tab[col] = tab[col].astype(str)

# ──────────────────────────────
# AÑO_MODELO y FY
# ──────────────────────────────
for col in ["AÑO_MODELO", "FY"]:
    if col in tab.columns:
        tab[col] = tab[col].fillna(0).astype(int)

# ──────────────────────────────
# 5️⃣ Columnas a mostrar
# ──────────────────────────────
columnas_a_mostrar = [
    "FECHA","CHASIS","AÑO_MODELO","CLASE","VERSION","CILINDRADA","NRO_PUERTAS",
    "TRACCION","COMBUSTIBLE","FOB","FY","Year","importador_agrupado","proveedor_agrupado",
    "MERCADO","MARCA_MODELO_CORREGIDO","MARCA_IMPUTADA","MODELO_IMPUTADO","PAIS_CORREGIDO"]

tab = tab[[c for c in columnas_a_mostrar if c in tab.columns]]

# ──────────────────────────────
# 6️⃣ Estética
# ──────────────────────────────
st.set_page_config(
    page_title="SMART MARKET VN ANALYTICS",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
body, .stApp {
    background-color: #121212;  
    color: #FFFFFF;             
    font-family: 'Arial', sans-serif;
}
.main-title {
    font-size: 48px;
    font-weight: bold;
    text-align: center;
    color: #FF0000;  
    text-shadow: 2px 2px 8px #FFFFFF;
    margin-bottom: 20px;
}
.sub-title {
    font-size: 16px;
    font-weight: normal;
    color: #FFFFFF;
    background-color: #333333; 
    border-left: 6px solid #FF0000;
    padding: 12px 20px;
    border-radius: 10px;
    margin-bottom: 20px;
    line-height: 1.5;
}
div.stSelectbox, div.stMultiSelect, div.stDateInput {
    background-color: #1E1E1E; 
    color: #FFFFFF;
    border-radius: 8px;
    max-width: 100%;
    width: 100%;
}
div.stSelectbox div, div.stMultiSelect div, div.stDateInput div {
    color: #FFFFFF;
}
label[for^="marcas"], label[for^="modelos"], label[for^="mercado"],
label[for^="f_inicio"], label[for^="f_fin"], label[for^="años"], 
label[for^="clase"], label[for^="fy"] {
    font-weight: bold;
    color: #FF5555;
    text-transform: uppercase;
    font-size: 13px;
}
div.stButton > button:first-child {
    background: linear-gradient(90deg, #FF0000, #FF5555);
    color: #FFFFFF;
    font-weight: bold;
    border-radius: 10px;
    padding: 12px 24px;
    font-size: 16px;
    box-shadow: 2px 2px 6px #000000;
    transition: all 0.3s ease;
}
div.stButton > button:hover {
    background: linear-gradient(90deg, #FF5555, #FF0000);
    color: #FFFF00;
    cursor: pointer;
    transform: scale(1.05);
}
div.stDownloadButton > button:first-child {
    background: linear-gradient(90deg, #FF0000, #FF5555);
    color: #FFFFFF;
    font-weight: bold;
    border-radius: 10px;
    padding: 10px 20px;
    font-size: 15px;
    box-shadow: 2px 2px 6px #000000;
    transition: all 0.3s ease;
}
div.stDownloadButton > button:hover {
    background: linear-gradient(90deg, #FF5555, #FF0000);
    color: #FFFF00;
    cursor: pointer;
    transform: scale(1.05);
}
.stDataFrame table {
    background-color: #1E1E1E;
    color: #FFFFFF;
    border: 1px solid #FF0000;
    border-radius: 10px;
}
.stDataFrame th {
    background-color: #FF0000;
    color: #FFFFFF;
    text-align: center;
}
.stDataFrame td {
    border-bottom: 1px solid #444444;
    text-align: center;
}
</style>
""", unsafe_allow_html=True)

# ──────────────────────────────
# 7️⃣ Título
# ──────────────────────────────
st.markdown('<h1 class="main-title">🚗 SMART MARKET ANALYTICS</h1>', unsafe_allow_html=True)

# ──────────────────────────────
# 8️⃣ Subtítulo
# ──────────────────────────────
st.markdown(
    '<div class="sub-title">Seleccione cuidadosamente las opciones de <b>Marcas, Modelos, Mercado, Año, Clase y FY</b> para un análisis preciso. Presione <b>EJECUTAR</b> para aplicar los filtros y visualizar los resultados.</div>',
    unsafe_allow_html=True
)

# =========================================================
# 9️⃣ FORMULARIO REDISEÑADO
# =========================================================
col1, col2, col3 = st.columns([1, 4, 1]) 

with col2:
    with st.form("filtros_form"):

        # valores únicos
        marcas_unicas = sorted(tab['MARCA_IMPUTADA'].dropna().unique())
        modelos_unicos = sorted(tab['MODELO_IMPUTADO'].dropna().unique())
        mercados_unicos = sorted(tab['MERCADO'].dropna().unique())
        años_unicos = sorted(tab['AÑO_MODELO'].dropna().unique())
        clases_unicas = sorted(tab['CLASE'].dropna().unique())
        fys_unicos = sorted(tab['FY'].dropna().unique())

        # Fila 1
        r1c1, r1c2, r1c3, r1c4 = st.columns(4)
        with r1c1:
            selected_marcas = st.multiselect("MARCAS:", marcas_unicas, key="marcas")
        with r1c2:
            selected_modelos = st.multiselect("MODELOS:", modelos_unicos, key="modelos")
        with r1c3:
            mercado_input = st.selectbox("MERCADO:", ["TODO"] + mercados_unicos, key="mercado")
        with r1c4:
            selected_años = st.multiselect("AÑO MODELO:", años_unicos, key="años")

        # Fila 2
        r2c1, r2c2, r2c3, r2c4 = st.columns(4)
        with r2c1:
            fecha_inicio_default = tab['FECHA'].min().date()
            fecha_inicio = st.date_input("FECHA INICIO:", fecha_inicio_default, key="f_inicio")
        with r2c2:
            fecha_fin_default = date.today()
            fecha_fin = st.date_input("FECHA FIN:", fecha_fin_default, key="f_fin")
        with r2c3:
            selected_clase = st.multiselect("CLASE:", clases_unicas, key="clase")
        with r2c4:
            selected_fy = st.multiselect("FY:", fys_unicos, key="fy")

        submitted = st.form_submit_button("EJECUTAR")

# =========================================================
# 10️⃣ Aplicar filtros
# =========================================================
if submitted:
    df = tab.copy()

    if selected_marcas:
        df = df[df['MARCA_IMPUTADA'].isin(selected_marcas)]
    if selected_modelos:
        df = df[df['MODELO_IMPUTADO'].isin(selected_modelos)]
    if mercado_input != "TODO":
        df = df[df['MERCADO'] == mercado_input]
    if selected_años:
        df = df[df['AÑO_MODELO'].isin(selected_años)]
    if selected_clase:
        df = df[df['CLASE'].isin(selected_clase)]
    if selected_fy:
        df = df[df['FY'].isin(selected_fy)]

    df = df[
        (df['FECHA'] >= pd.to_datetime(fecha_inicio)) &
        (df['FECHA'] <= pd.to_datetime(fecha_fin))
    ]

    st.subheader(f"RESULTADOS FILTRADOS: {len(df)} REGISTROS")
    st.dataframe(df)

    # =========================================================
    # 1️⃣ FILA 1: KPI - UNIDADES IMPORTADAS
    # =========================================================
    st.markdown(
    "<h2 style='text-align:center; color:#D3D3D3; padding-top:20px;'>🏢 VOLUMEN DEL MERCADO</h2>",
    unsafe_allow_html=True
    )
    unidades = df.shape[0]
    fig_kpi_unidades = go.Figure(go.Indicator(
        mode="number",
        value=unidades,
        title={"text": "<b>UNIDADES IMPORTADAS</b>", "align": "center"},
        number={"font": {"size": 85, "color": "#E60000"}, "valueformat": ","},
        domain={"x": [0, 1], "y": [0, 1]}
    ))
    fig_kpi_unidades.update_layout(
        height=260,
        margin=dict(l=20, r=20, t=40, b=20),
        paper_bgcolor="#0e0e0e",
        plot_bgcolor="#0e0e0e",
        shapes=[dict(type="rect", x0=0, y0=0, x1=1, y1=1,
                    line=dict(color="#E60000", width=3),
                    fillcolor="#151515", opacity=1, layer="below")]
    )
    st.plotly_chart(fig_kpi_unidades, use_container_width=True)

    # =========================================================
    # 2️⃣ FILA 2: FOB – PROMEDIO, MEDIANA, DESVIACIÓN
    # =========================================================
    st.markdown(
    "<h2 style='text-align:center; color:#D3D3D3; padding-top:35px;'>🧮 RESUMEN ESTADÍSTICO DEL VALOR FOB</h2>",
    unsafe_allow_html=True)

    fob_prom = df["FOB"].astype(float).mean()
    fob_mediana = df["FOB"].astype(float).median()
    fob_sd = df["FOB"].astype(float).std()

    cols_fob_top = st.columns(3)
    fobs_top = [
        ("PRECIO FOB PROMEDIO", fob_prom, "#00E6A0"),
        ("MEDIANA FOB", fob_mediana, "#FFD700"),
        ("DESVIACIÓN ESTÁNDAR", fob_sd, "#FFA500")
    ]

    for col, (title, value, color) in zip(cols_fob_top, fobs_top):
        fig = go.Figure(go.Indicator(
            mode="number",
            value=value,
            title={"text": f"<b>{title}</b>", "align": "center"},
            number={"font": {"size": 60, "color": color}, "valueformat": ",.0f"},
            domain={"x": [0, 1], "y": [0, 1]}
        ))
        fig.update_layout(
            height=200,
            margin=dict(l=10, r=10, t=20, b=10),
            paper_bgcolor="#0e0e0e",
            plot_bgcolor="#0e0e0e",
            shapes=[dict(type="rect", x0=0, y0=0, x1=1, y1=1,
                         line=dict(color=color, width=2),
                         fillcolor="#151515", opacity=1, layer="below")]
        )
        col.plotly_chart(fig, use_container_width=True)

    # =========================================================
    # 3️⃣ FILA 3: FOB – Min, P25, P75, Max
    # =========================================================
    p25 = df["FOB"].astype(float).quantile(0.25)
    p75 = df["FOB"].astype(float).quantile(0.75)
    fob_min = df["FOB"].astype(float).min()
    fob_max = df["FOB"].astype(float).max()

    cols_fob_bottom = st.columns(4)
    fobs_bottom = [
        ("FOB MÍNIMO", fob_min, "#00BFFF"),
        ("PERCENTIL 25", p25, "#1E90FF"),
        ("PERCENTIL 75", p75, "#FF69B4"),
        ("FOB MÁXIMO", fob_max, "#FF4500")
    ]

    for col, (title, value, color) in zip(cols_fob_bottom, fobs_bottom):
        fig = go.Figure(go.Indicator(
            mode="number",
            value=value,
            title={"text": f"<b>{title}</b>", "align": "center"},
            number={"font": {"size": 52, "color": color}, "valueformat": ",.0f"},
            domain={"x": [0, 1], "y": [0, 1]}
        ))
        fig.update_layout(
            height=180,
            margin=dict(l=10, r=10, t=20, b=10),
            paper_bgcolor="#0e0e0e",
            plot_bgcolor="#0e0e0e",
            shapes=[dict(type="rect", x0=0, y0=0, x1=1, y1=1,
                         line=dict(color=color, width=2),
                         fillcolor="#151515", opacity=1, layer="below")]
        )
        col.plotly_chart(fig, use_container_width=True)

    # =========================================================
    # 4️⃣ FILA 4: Tendencia Mensual
    # =========================================================
    st.markdown(
    "<h2 style='text-align:center; color:#D3D3D3; padding-top:35px;'>⏳ EVOLUCIÓN HISTÓRICA DEL VOLUMEN IMPORTADO</h2>",
    unsafe_allow_html=True)

    df['FECHA'] = pd.to_datetime(df['FECHA'])
    tendencia_mensual = df.groupby(df['FECHA'].dt.to_period("M")).size().reset_index(name='Unidades')
    tendencia_mensual['Mes'] = tendencia_mensual['FECHA'].dt.to_timestamp()

    fig_tendencia = px.line(
        tendencia_mensual,
        x='Mes',
        y='Unidades',
        markers=True,
        title="<b>TENDENCIA MENSUAL DE IMPORTACIONES</b>"
    )
    fig_tendencia.update_layout(
        plot_bgcolor="#0e0e0e",
        paper_bgcolor="#0e0e0e",
        font_color="#FFFFFF",
        height=350,
        margin=dict(l=20, r=20, t=60, b=20)
    )
    st.plotly_chart(fig_tendencia, use_container_width=True)

    # =========================================================
    # 5️⃣ FILA 5: País Dominante + Distribución
    # =========================================================
    st.markdown(
    "<h2 style='text-align:center; color:#D3D3D3; padding-top:35px;'>🌍 DISTRIBUCIÓN POR PAÍS DE ORIGEN</h2>",
    unsafe_allow_html=True)

    pais_origen_counts = df['PAIS_CORREGIDO'].value_counts()
    pais_dominante = pais_origen_counts.idxmax()
    unidades_pais = pais_origen_counts.max()

    col1, col2 = st.columns([1, 2])

    # KPI País Dominante
    fig_pais = go.Figure(go.Indicator(
        mode="number",
        value=unidades_pais,
        title={"text": f"<b>PAÍS DOMINANTE</b><br>{pais_dominante}", "align": "center"},
        number={"font": {"size": 60, "color": "#00CED1"}, "valueformat": ",.0f"},
        domain={"x": [0, 1], "y": [0, 1]}
    ))
    fig_pais.update_layout(
        height=250,
        margin=dict(l=10, r=10, t=40, b=20),
        paper_bgcolor="#0e0e0e",
        plot_bgcolor="#0e0e0e",
        shapes=[dict(type="rect", x0=0, y0=0, x1=1, y1=1,
                    line=dict(color="#00CED1", width=2),
                    fillcolor="#151515", opacity=1, layer="below")]
    )
    col1.plotly_chart(fig_pais, use_container_width=True)

    # Distribución País
    pais_df = pais_origen_counts.reset_index()
    pais_df.columns = ['Pais', 'Unidades']
    fig_pais_bar = px.bar(
        pais_df.sort_values('Unidades', ascending=False),
        x='Unidades',
        y='Pais',
        orientation='h',
        title="<b>DISTRIBUCIÓN POR PAÍS DE ORIGEN</b>"
    )
    fig_pais_bar.update_layout(
        plot_bgcolor="#0e0e0e",
        paper_bgcolor="#0e0e0e",
        font_color="#FFFFFF",
        height=250,
        margin=dict(l=20, r=20, t=40, b=20)
    )
    col2.plotly_chart(fig_pais_bar, use_container_width=True)

    # =========================================================
    # 6️⃣ FILA 6: TOP 3 Proveedores / Importadores
    # =========================================================
    st.markdown(
    "<h2 style='text-align:center; color:#D3D3D3; padding-top:35px;'>🏆 TOP PROVEEDORES E IMPORTADORES</h2>",
    unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    proveedores_top3 = df['proveedor_agrupado'].value_counts().head(3)
    importadores_top3 = df['importador_agrupado'].value_counts().head(3)

    col1.markdown("<b>PROVEEDORES PRINCIPALES (TOP 3)</b>", unsafe_allow_html=True)
    for i, (prov, val) in enumerate(proveedores_top3.items(), 1):
        col1.markdown(f"{i}. {prov}: <b>{val:,}</b> unidades", unsafe_allow_html=True)

    col2.markdown("<b>IMPORTADORES PRINCIPALES (TOP 3)</b>", unsafe_allow_html=True)
    for i, (imp, val) in enumerate(importadores_top3.items(), 1):
        col2.markdown(f"{i}. {imp}: <b>{val:,}</b> unidades", unsafe_allow_html=True)

    # =========================================================
    # 7️⃣ FILA 7: Distribución por Mercado (Anillo)
    # =========================================================
    st.markdown(
    "<h2 style='text-align:center; color:#D3D3D3; padding-top:35px;'>🎯 DISTRIBUCIÓN POR MERCADO</h2>",
    unsafe_allow_html=True)

    mercado_counts = df['MERCADO'].value_counts()
    mercado_df = mercado_counts.reset_index()
    mercado_df.columns = ['Mercado', 'Unidades']

    fig_mercado = px.pie(
        mercado_df,
        names='Mercado',
        values='Unidades',
        hole=0.4,
        title="<b>DISTRIBUCIÓN POR MERCADO</b>"
    )
    fig_mercado.update_traces(
        textinfo='percent+label',
        textfont_size=14,
        marker=dict(line=dict(color='#0e0e0e', width=2))
    )
    fig_mercado.update_layout(
        paper_bgcolor="#0e0e0e",
        plot_bgcolor="#0e0e0e",
        font_color="#FFFFFF",
        height=400,
        margin=dict(l=20, r=20, t=60, b=20)
    )
    st.plotly_chart(fig_mercado, use_container_width=True)

    # -------------------
    # Botón de descarga Excel solo si registros < 60,000
    # -------------------
    if len(df) < 60000:
        buffer = io.BytesIO()
        df.to_excel(buffer, index=False)
        buffer.seek(0)
        st.download_button(
            label="📥 DESCARGAR EXCEL",
            data=buffer,
            file_name="Smart_Report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    else:
        st.warning("⚠️ No se puede descargar el archivo Excel porque el número de registros supera los 60,000 datos.")

