import ctypes
import ctypes.wintypes
import io
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
import urllib.request
import warnings
from datetime import datetime


def ejecutando_en_streamlit():
    if os.environ.get("APP_MAESTRA_WORKER") == "1":
        return True
    try:
        from streamlit.runtime import exists

        return exists()
    except Exception:
        return False


def iniciar_interfaz_streamlit():
    import contextily as cx
    import geopandas as gpd
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd
    import rasterio
    import streamlit as st
    from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap, ListedColormap
    from matplotlib.patches import Patch, Polygon, Rectangle
    from matplotlib.ticker import FuncFormatter, MaxNLocator
    from pyproj import Geod, Transformer
    from rasterio.mask import mask
    from shapely.ops import unary_union

    warnings.filterwarnings("ignore", category=RuntimeWarning)

    try:
        st._config.set_option("theme.base", "dark")
        st._config.set_option("theme.primaryColor", "#0078D4")
        st._config.set_option("theme.backgroundColor", "#1E1E1E")
        st._config.set_option("theme.secondaryBackgroundColor", "#252526")
        st._config.set_option("theme.textColor", "#F0F0F0")
        st._config.set_option("client.showErrorDetails", "none")
    except Exception:
        pass

    st.set_page_config(
        page_title="SIMAGEO-AC — Sistema Integral de Modelación y Análisis Geoespacial Ambiental y Climático",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    def inyectar_css(css_bruto):
        css_compacto = re.sub(r"\s+", " ", css_bruto).strip()
        st.markdown(f"<style>{css_compacto}</style>", unsafe_allow_html=True)

    estilo_escritorio_oscuro = """
        :root,
        html,
        body,
        .stApp,
        [data-testid="stAppViewContainer"] {
            color-scheme: dark !important;
            font-family: "Segoe UI", Tahoma, Geneva, Verdana, sans-serif !important;
        }
        #MainMenu,
        footer,
        .stAppDeployButton,
        .stDeployButton,
        [data-testid="stMainMenu"],
        [data-testid="stStatusWidget"],
        .stStatusWidget,
        [data-testid="stToolbarActions"],
        [data-testid="stHeaderActionElements"],
        [data-testid="stDecoration"],
        [data-testid="stSkipLink"],
        [data-testid="stSkipLink"]:focus,
        [data-testid="stSkipLink"]:focus-visible,
        .stSkipLink,
        .stSkipLink:focus,
        .stSkipLink:focus-visible,
        a[href="#main-content"],
        a[href="#main-content"]:focus,
        a[href="#main-content"]:focus-visible {
            display: none !important;
            visibility: hidden !important;
            opacity: 0 !important;
            pointer-events: none !important;
            position: fixed !important;
            left: -9999px !important;
        }
        header[data-testid="stHeader"],
        [data-testid="stToolbar"] {
            background: transparent !important;
            pointer-events: none !important;
        }
        [data-testid="stExpandSidebarButton"],
        [data-testid="collapsedControl"],
        [data-testid="stSidebarCollapseButton"] {
            display: flex !important;
            visibility: visible !important;
            opacity: 1 !important;
            pointer-events: auto !important;
        }
        .block-container {
            padding-top: 2.85rem !important;
            padding-bottom: 1.2rem !important;
            padding-left: 1.4rem !important;
            padding-right: 1.4rem !important;
            max-width: 100% !important;
        }
        .win-titlebar {
            background: linear-gradient(180deg, #2D2D30 0%, #252526 100%);
            border: 1px solid #3E3E42;
            border-radius: 4px;
            padding: 8px 14px;
            margin-bottom: 12px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
        }
        .win-titlebar-left {
            display: flex;
            flex-direction: column;
            gap: 2px;
            min-width: 0;
        }
        .win-titlebar-main {
            font-size: 14px;
            font-weight: 700;
            color: #F0F0F0;
            letter-spacing: 0.02em;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .win-titlebar-sub {
            font-size: 11.5px;
            font-weight: 400;
            color: #BDBDBD;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .win-titlebar-right {
            font-size: 12px;
            font-weight: 600;
            color: #E0E0E0;
            background-color: #333337;
            border: 1px solid #4A4A4A;
            padding: 4px 10px;
            border-radius: 3px;
            white-space: nowrap;
            flex-shrink: 0;
        }
        section[data-testid="stSidebar"] {
            background-color: #252526 !important;
            border-right: 1px solid #3C3C3C !important;
        }
        section[data-testid="stSidebar"][aria-expanded="true"] {
            width: 335px !important;
        }
        section[data-testid="stSidebar"][aria-expanded="false"] {
            width: 0px !important;
            min-width: 0px !important;
            border-right: none !important;
        }
        section[data-testid="stSidebar"] > div:first-child {
            padding-top: 0.55rem !important;
            padding-left: 0.85rem !important;
            padding-right: 0.85rem !important;
        }
        section[data-testid="stSidebar"] h1 {
            font-size: 13px !important;
            font-weight: 700 !important;
            text-transform: uppercase;
            letter-spacing: 0.03em;
            color: #F0F0F0 !important;
            border-bottom: 1px solid #3E3E42;
            padding-bottom: 4px;
            margin-top: 0.55rem !important;
            margin-bottom: 0.45rem !important;
        }
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3 {
            font-size: 12.5px !important;
            font-weight: 600 !important;
            color: #E2E2E2 !important;
            margin-top: 0.45rem !important;
            margin-bottom: 0.25rem !important;
        }
        [data-testid="stFileUploaderDropzoneInstructions"] small {
            display: none !important;
        }
        [data-testid="stFileUploader"] section {
            padding: 0.45rem 0.6rem !important;
            min-height: 38px !important;
        }
        .win-panel {
            background-color: #252526;
            border: 1px solid #3E3E42;
            border-radius: 4px;
            padding: 10px 12px;
            margin-bottom: 10px;
        }
        .win-panel-header {
            font-size: 12px;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.03em;
            color: #F0F0F0;
            border-bottom: 1px solid #3E3E42;
            padding-bottom: 5px;
            margin-bottom: 8px;
        }
        .win-welcome-card {
            background-color: #252526;
            border: 1px solid #3E3E42;
            border-radius: 4px;
            padding: 26px 24px;
            margin-top: 6px;
        }
        .win-welcome-title {
            font-size: 20px;
            font-weight: 700;
            color: #F0F0F0;
            letter-spacing: 0.03em;
            margin-bottom: 4px;
        }
        .win-welcome-sub {
            font-size: 13.5px;
            color: #CCCCCC;
            margin-bottom: 12px;
        }
        .win-welcome-hint {
            font-size: 12.5px;
            color: #B0B0B0;
            border-top: 1px solid #3E3E42;
            padding-top: 10px;
        }
        .win-stat-row {
            display: flex;
            justify-content: space-between;
            gap: 10px;
            padding: 4px 0;
            border-bottom: 1px solid #333337;
            font-size: 12.5px;
        }
        .win-stat-row:last-child {
            border-bottom: none;
        }
        .win-stat-label {
            color: #B0B0B0;
            flex-shrink: 0;
        }
        .win-stat-val {
            font-weight: 600;
            color: #F0F0F0;
            font-variant-numeric: tabular-nums;
            text-align: right;
        }
        .win-statusbar {
            background-color: #252526;
            border: 1px solid #3E3E42;
            border-radius: 3px;
            padding: 5px 12px;
            margin-top: 12px;
            font-size: 11.5px;
            color: #CCCCCC;
            display: flex;
            justify-content: space-between;
        }
        .win-loading-overlay {
            position: fixed;
            inset: 0;
            width: 100vw;
            height: 100vh;
            background-color: rgba(20, 20, 22, 0.80);
            backdrop-filter: blur(2px);
            z-index: 999999;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: 14px;
        }
        .win-loading-circle {
            width: 46px;
            height: 46px;
            border: 4px solid #3E3E42;
            border-top: 4px solid #0078D4;
            border-radius: 50%;
            animation: winSpin 0.85s linear infinite;
        }
        .win-loading-text {
            font-family: "Segoe UI", sans-serif;
            font-size: 13px;
            font-weight: 600;
            color: #F0F0F0;
            background-color: #2D2D30;
            border: 1px solid #4A4A4A;
            padding: 6px 14px;
            border-radius: 4px;
        }
        @keyframes winSpin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
    """
    inyectar_css(estilo_escritorio_oscuro)

    idioma_sel = st.sidebar.selectbox(
        "Language / Idioma",
        ["Español", "English"],
        index=0,
    )
    lang = "en" if idioma_sel == "English" else "es"

    TEXTOS = {
        "en": {
            "app_short": "SIMAGEO-AC",
            "app_full": "Integrated Geospatial Modeling System for Environmental and Climate Analysis",
            "generic_error": "Error",
            "base_files": "1. Input Layers",
            "urban_boundary": "Study Area Boundary (Shapefile)",
            "shp_uploader": "Shapefile files (.shp, .shx, .dbf, .prj)",
            "shp_active_select": "Active Shapefile:",
            "shp_mapping": "Shapefile File Assignment",
            "shp_role_label": "File type",
            "shp_opt_ignore": "Optional / Ignore",
            "shp_help": (
                "**Required Shapefile Components (1 per type):**\n\n"
                "- **.shp (Geometry):** Stores the vector polygon shapes and coordinates of the study area.\n"
                "- **.shx (Shape Index):** Links geometry records with attributes for spatial indexing.\n"
                "- **.dbf (Attribute Table):** Stores tabular attributes associated with each polygon.\n"
                "- **.prj (Projection / CRS):** Defines the coordinate reference system required to align the boundary with satellite imagery.\n"
                "- **.cpg (Optional):** Specifies character encoding for text attributes."
            ),
            "shp_loaded": "Boundary polygon loaded.",
            "shp_missing_parts": "Pending required files",
            "stations_header": "Meteorological Stations (Optional)",
            "stations_uploader": "Station table (.xlsx, .xls, .csv)",
            "col_mapping_title": "Station Column Mapping",
            "col_id": "Station ID",
            "col_lon": "Longitude (X)",
            "col_lat": "Latitude (Y)",
            "col_temp": "Temperature",
            "col_prec": "Precipitation (Optional)",
            "select_placeholder": "— Select —",
            "auto_id_prefix": "Station",
            "stations_ready": "Stations loaded",
            "stations_missing_cols": "Select Longitude, Latitude, and Temperature columns.",
            "control_panel": "2. Processing Parameters",
            "select_workspace": "Analysis Module:",
            "mode_sat": "Satellite Processing (Surface)",
            "mode_air": "IDW Interpolation (Air)",
            "generate_btn": "Generate Map",
            "click_to_generate": "Configure your input layers and parameters in the left panel, then click Generate Map.",
            "outdated_notice": "Parameters changed. Click **Generate Map** to update the map.",
            "air_missing_files": "Load the complete Shapefile and configure the meteorological stations table in section 1.",
            "met_settings": "Interpolation Settings",
            "var_interpolate": "Variable:",
            "var_temp": "Air Temperature (Ta)",
            "var_prec": "Precipitation (Pp)",
            "edit_values": "Edit Station Values",
            "idw_power": "IDW Power",
            "apply_changes": "Apply & Generate Map",
            "map_design": "Map Display",
            "base_map": "Basemap:",
            "bm_streets": "Esri Topographic",
            "bm_sat": "Esri Satellite",
            "bm_canvas": "Esri Light Gray",
            "bm_none": "None",
            "show_grid": "Coordinate grid",
            "transparency": "Layer opacity",
            "interpolating": "Computing spatial interpolation...",
            "title_idw_temp": "Air Temperature (Ta)",
            "title_idw_prec": "Precipitation (Pp)",
            "upload_bands": "Satellite Imagery (.TIF)",
            "sat_missing_files": "Load the complete Shapefile and satellite .TIF files in section 1 to begin.",
            "band_date_mapping": "Band and Date Assignment",
            "band_label": "Band",
            "month_label": "Month",
            "year_label": "Year",
            "band_b10": "Thermal",
            "band_b4": "Red",
            "band_b5": "NIR",
            "band_help": (
                "**Spectral Band Reference (1 per band per period):**\n\n"
                "- **Red:** Visible red light absorbed by vegetation and reflected by urban surfaces (used for NDVI).\n"
                "  - *Landsat 8/9:* Band 4 | *Landsat 4/5/7:* Band 3 | *Sentinel-2:* Band 4\n"
                "- **NIR (Near-Infrared):** Radiation strongly reflected by healthy vegetation (used for NDVI).\n"
                "  - *Landsat 8/9:* Band 5 | *Landsat 4/5/7:* Band 4 | *Sentinel-2:* Band 8\n"
                "- **Thermal:** Thermal infrared radiation emitted by the ground to compute Land Surface Temperature (LST).\n"
                "  - *Landsat 8/9:* Band 10 | *Landsat 4/5/7:* Band 6"
            ),
            "pending_tifs": "file(s) without assigned band or date.",
            "period": "Time Period",
            "months_process": "Periods to include:",
            "no_complete_periods": "Assign band, month, and year to at least one .TIF file in section 1 to continue.",
            "map_lst": "LST - Land Surface Temperature",
            "map_std": "STD - Surface-Air Temperature Difference",
            "map_utfvi": "UTFVI - Urban Thermal Field Variance Index",
            "map_ndvi": "NDVI - Normalized Difference Vegetation Index",
            "map_utei": "UTEI - Urban Thermal Exposure Index",
            "title_lst": "Land Surface Temperature (LST)",
            "title_std": "Surface-Air Temperature Difference (STD)",
            "title_utfvi": "Urban Thermal Field Variance Index (UTFVI)",
            "title_ndvi": "Normalized Difference Vegetation Index (NDVI)",
            "title_utei": "Urban Thermal Exposure Index (UTEI)",
            "missing_bands_err": "Missing required bands. Assign the Thermal band (for LST) or Red + NIR bands (for NDVI).",
            "map_config": "Output Product",
            "choose_analysis": "Index / Layer:",
            "std_hint": "Load and map the meteorological stations table in section 1 to enable STD.",
            "utei_thresholds": "UTEI Classification Thresholds",
            "use_fixed_thresh": "Use fixed thresholds",
            "lst_breaks": "LST (°C) thresholds (classes 1 to 4):",
            "ndvi_breaks": "NDVI thresholds (classes 1 to 4):",
            "auto_intervals": "Using 4 automatic equal intervals.",
            "contextily_layer": "Basemap:",
            "raster_transparency": "Raster opacity",
            "processing_matrices": "Processing satellite bands...",
            "updating_zoom": "Updating map framing...",
            "preparing_export": "Generating high-resolution file...",
            "unit_index": "Index",
            "unit_category": "Category (1-4)",
            "extent_mismatch": "The Shapefile boundary does not overlap with the uploaded satellite rasters.",
            "export_btn": "Export Image",
            "export_panel": "Export Map Image",
            "choose_path_save": "Choose Folder & Save...",
            "save_dialog_title": "Save Map Image As",
            "saved_ok_prefix": "File saved to:",
            "export_format": "Format",
            "export_size": "Resolution",
            "zoom_panel_header": "Map Zoom",
            "zoom_out_help": "Zoom out (-25%)",
            "zoom_in_help": "Zoom in (+25%)",
            "zoom_reset_help": "Reset framing to 100%",
            "panel_summary": "Layer Summary & Statistics",
            "stat_layer": "Layer",
            "stat_boundary": "Boundary",
            "stat_period": "Effective Period",
            "stat_period_lst": "LST Period",
            "stat_period_ndvi": "NDVI Period",
            "stat_unit": "Unit",
            "stat_min": "Minimum",
            "stat_mean": "Mean",
            "stat_max": "Maximum",
            "stat_std": "Std. Dev.",
            "status_ready": "Status: Ready",
            "status_no_map": "No map generated",
            "utei_labels": [
                "1 - Very Low",
                "2 - Low",
                "3 - High",
                "4 - Very High",
            ],
            "utei_legend_title": "UTEI [Area %]",
            "months": {
                1: "January",
                2: "February",
                3: "March",
                4: "April",
                5: "May",
                6: "June",
                7: "July",
                8: "August",
                9: "September",
                10: "October",
                11: "November",
                12: "December",
            },
        },
        "es": {
            "app_short": "SIMAGEO-AC",
            "app_full": "Sistema Integral de Modelación y Análisis Geoespacial Ambiental y Climático",
            "generic_error": "Error",
            "base_files": "1. Capas de entrada",
            "urban_boundary": "Polígono del área de estudio (Shapefile)",
            "shp_uploader": "Archivos Shapefile (.shp, .shx, .dbf, .prj)",
            "shp_active_select": "Polígono activo:",
            "shp_mapping": "Asignación de archivos Shapefile",
            "shp_role_label": "Tipo de archivo",
            "shp_opt_ignore": "Opcional / Ignorar",
            "shp_help": (
                "**Componentes requeridos del Shapefile (1 por tipo):**\n\n"
                "- **.shp (Geometría):** Almacena la forma vectorial y coordenadas del polígono del área de estudio.\n"
                "- **.shx (Índice espacial):** Vincula cada geometría con su registro de atributos para lectura rápida.\n"
                "- **.dbf (Tabla de atributos):** Contiene los datos descriptivos asociados a cada polígono.\n"
                "- **.prj (Proyección / CRS):** Define el sistema de coordenadas necesario para alinear el polígono con las imágenes satelitales.\n"
                "- **.cpg (Opcional):** Indica la codificación de caracteres de los textos."
            ),
            "shp_loaded": "Polígono delimitador cargado.",
            "shp_missing_parts": "Archivos pendientes",
            "stations_header": "Estaciones meteorológicas (Opcional)",
            "stations_uploader": "Tabla de estaciones (.xlsx, .xls, .csv)",
            "col_mapping_title": "Asignación de columnas",
            "col_id": "ID de estación",
            "col_lon": "Longitud (X)",
            "col_lat": "Latitud (Y)",
            "col_temp": "Temperatura",
            "col_prec": "Precipitación (Opcional)",
            "select_placeholder": "— Seleccionar —",
            "auto_id_prefix": "Estación",
            "stations_ready": "Estaciones cargadas",
            "stations_missing_cols": "Selecciona Longitud, Latitud y Temperatura.",
            "control_panel": "2. Parámetros de procesamiento",
            "select_workspace": "Módulo de análisis:",
            "mode_sat": "Procesamiento satelital (Superficie)",
            "mode_air": "Interpolación IDW (Aire)",
            "generate_btn": "Generar mapa",
            "click_to_generate": "Configura tus capas de entrada y parámetros en el panel izquierdo y presiona Generar mapa.",
            "outdated_notice": "Los parámetros cambiaron. Presiona **Generar mapa** para actualizar el mapa.",
            "air_missing_files": "Carga los 4 archivos del Shapefile y configura la tabla de estaciones en la sección 1.",
            "met_settings": "Parámetros de interpolación",
            "var_interpolate": "Variable:",
            "var_temp": "Temperatura del aire (Ta)",
            "var_prec": "Precipitación (Pp)",
            "edit_values": "Editar valores de estaciones",
            "idw_power": "Potencia IDW",
            "apply_changes": "Aplicar y generar mapa",
            "map_design": "Visualización del mapa",
            "base_map": "Mapa base:",
            "bm_streets": "Esri Topográfico",
            "bm_sat": "Esri Satelital",
            "bm_canvas": "Esri Gris Claro",
            "bm_none": "Ninguno",
            "show_grid": "Cuadrícula de coordenadas",
            "transparency": "Opacidad de capa",
            "interpolating": "Ejecutando interpolación espacial...",
            "title_idw_temp": "Temperatura del aire (Ta)",
            "title_idw_prec": "Precipitación (Pp)",
            "upload_bands": "Imágenes satelitales (.TIF)",
            "sat_missing_files": "Carga los 4 archivos del Shapefile y los archivos .TIF satelitales en la sección 1.",
            "band_date_mapping": "Asignación de banda y fecha",
            "band_label": "Banda",
            "month_label": "Mes",
            "year_label": "Año",
            "band_b10": "Térmica",
            "band_b4": "Rojo",
            "band_b5": "Infrarrojo (NIR)",
            "band_help": (
                "**Equivalencia de bandas por satélite (1 por banda y período):**\n\n"
                "- **Rojo:** Luz roja visible absorbida por la vegetación y reflejada por superficies urbanas (usada para NDVI).\n"
                "  - *Landsat 8/9:* Banda 4 | *Landsat 4/5/7:* Banda 3 | *Sentinel-2:* Banda 4\n"
                "- **Infrarrojo (NIR):** Radiación infrarroja cercana reflejada intensamente por la vegetación sana (usada para NDVI).\n"
                "  - *Landsat 8/9:* Banda 5 | *Landsat 4/5/7:* Banda 4 | *Sentinel-2:* Banda 8\n"
                "- **Térmica:** Radiación infrarroja térmica emitida por la superficie para calcular temperatura superficial (LST).\n"
                "  - *Landsat 8/9:* Banda 10 | *Landsat 4/5/7:* Banda 6"
            ),
            "pending_tifs": "archivo(s) sin banda o fecha asignada.",
            "period": "Período",
            "months_process": "Períodos a procesar:",
            "no_complete_periods": "Asigna banda, mes y año a por lo menos un archivo .TIF en la sección 1 para continuar.",
            "map_lst": "LST - Temperatura de la superficie del suelo",
            "map_std": "STD - Diferencia de temperatura superficie-aire",
            "map_utfvi": "UTFVI - Índice de varianza del campo térmico urbano",
            "map_ndvi": "NDVI - Índice de vegetación de diferencia normalizada",
            "map_utei": "UTEI - Índice de exposición térmica urbana",
            "title_lst": "Temperatura de la superficie del suelo (LST)",
            "title_std": "Diferencia de temperatura superficie-aire (STD)",
            "title_utfvi": "Índice de varianza del campo térmico urbano (UTFVI)",
            "title_ndvi": "Índice de vegetación de diferencia normalizada (NDVI)",
            "title_utei": "Índice de exposición térmica urbana (UTEI)",
            "missing_bands_err": "Faltan bandas requeridas. Asigna la banda Térmica (para LST) o las bandas Rojo e Infrarrojo NIR (para NDVI).",
            "map_config": "Producto de salida",
            "choose_analysis": "Índice / Capa:",
            "std_hint": "Carga y asigna las columnas de estaciones en la sección 1 para habilitar STD.",
            "utei_thresholds": "Umbrales de clasificación UTEI",
            "use_fixed_thresh": "Usar umbrales fijos",
            "lst_breaks": "Cortes LST (°C) para clases 1 a 4:",
            "ndvi_breaks": "Cortes NDVI para clases 1 a 4:",
            "auto_intervals": "Usando 4 intervalos iguales automáticos.",
            "contextily_layer": "Mapa base:",
            "raster_transparency": "Opacidad del raster",
            "processing_matrices": "Procesando bandas satelitales...",
            "updating_zoom": "Ajustando encuadre del mapa...",
            "preparing_export": "Generando archivo de exportación...",
            "unit_index": "Índice",
            "unit_category": "Categoría (1-4)",
            "extent_mismatch": "El polígono del Shapefile no coincide con la extensión de las imágenes satelitales.",
            "export_btn": "Exportar imagen",
            "export_panel": "Exportar imagen del mapa",
            "choose_path_save": "Seleccionar ruta y guardar...",
            "save_dialog_title": "Guardar imagen del mapa como",
            "saved_ok_prefix": "Archivo guardado en:",
            "export_format": "Formato",
            "export_size": "Resolución",
            "zoom_panel_header": "Zoom del mapa",
            "zoom_out_help": "Alejar mapa (-25%)",
            "zoom_in_help": "Acercar mapa (+25%)",
            "zoom_reset_help": "Restablecer encuadre al 100%",
            "panel_summary": "Resumen y estadísticas",
            "stat_layer": "Capa",
            "stat_boundary": "Polígono",
            "stat_period": "Período efectivo",
            "stat_period_lst": "Período LST",
            "stat_period_ndvi": "Período NDVI",
            "stat_unit": "Unidad",
            "stat_min": "Mínimo",
            "stat_mean": "Media",
            "stat_max": "Máximo",
            "stat_std": "Desv. estándar",
            "status_ready": "Estado: Listo",
            "status_no_map": "Sin mapa generado",
            "utei_labels": [
                "1 - Muy bajo",
                "2 - Bajo",
                "3 - Alto",
                "4 - Muy alto",
            ],
            "utei_legend_title": "UTEI [Área %]",
            "months": {
                1: "Enero",
                2: "Febrero",
                3: "Marzo",
                4: "Abril",
                5: "Mayo",
                6: "Junio",
                7: "Julio",
                8: "Agosto",
                9: "Septiembre",
                10: "Octubre",
                11: "Noviembre",
                12: "Diciembre",
            },
        },
    }

    t = TEXTOS[lang]

    def mostrar_pantalla_carga(mensaje):
        overlay = st.empty()
        overlay.markdown(
            f'<div class="win-loading-overlay">'
            f'<div class="win-loading-circle"></div>'
            f'<div class="win-loading-text">{mensaje}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )
        return overlay

    def mostrar_tarjeta_inicio(mensaje_guia):
        st.markdown(
            f'<div class="win-welcome-card">'
            f'<div class="win-welcome-title">{t["app_short"]}</div>'
            f'<div class="win-welcome-sub">{t["app_full"]}</div>'
            f'<div class="win-welcome-hint">{mensaje_guia}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )

    def deg_to_dms(val, is_lat=True):
        hemi = ("N" if val >= 0 else "S") if is_lat else ("E" if val >= 0 else "W")
        v = abs(float(val))
        d = int(v)
        m = int((v - d) * 60)
        s = int(round((v - d - m / 60) * 3600))
        if s == 60:
            m += 1
            s = 0
        if m == 60:
            d += 1
            m = 0
        return f"{d}°{m:02d}'{s:02d}\"{hemi}"

    def calcular_limites_zoom(gdf_capa, crs_mapa, zoom_factor=1.0):
        bminx, bminy, bmaxx, bmaxy = gdf_capa.total_bounds
        cx = 0.5 * (bminx + bmaxx)
        cy = 0.5 * (bminy + bmaxy)
        w_data = max(bmaxx - bminx, 1e-6)
        h_data = max(bmaxy - bminy, 1e-6)

        es_geografico = "4326" in str(crs_mapa)
        cos_lat = max(float(np.cos(np.radians(cy))), 0.15) if es_geografico else 1.0
        aspecto = (1.0 / cos_lat) if es_geografico else 1.0

        pad_base = 0.085
        w_vis = w_data * cos_lat
        span_base_y = max(w_vis, h_data) * (1.0 + 2.0 * pad_base)

        zf = max(0.50, min(3.00, float(zoom_factor)))
        span_y = span_base_y / zf
        span_x = span_y / cos_lat

        xlim = (cx - 0.5 * span_x, cx + 0.5 * span_x)
        ylim = (cy - 0.5 * span_y, cy + 0.5 * span_y)
        return xlim, ylim, aspecto

    def agregar_flecha_norte(ax):
        cx_n = 0.944
        y_top = 0.935
        y_bot = 0.875
        y_notch = 0.892
        w_half = 0.017

        izq_norte = Polygon(
            [[cx_n, y_top], [cx_n - w_half, y_bot], [cx_n, y_notch]],
            closed=True,
            facecolor="#111111",
            edgecolor="#111111",
            linewidth=0.8,
            transform=ax.transAxes,
            zorder=15,
            clip_on=False,
        )
        der_norte = Polygon(
            [[cx_n, y_top], [cx_n + w_half, y_bot], [cx_n, y_notch]],
            closed=True,
            facecolor="#FFFFFF",
            edgecolor="#111111",
            linewidth=0.8,
            transform=ax.transAxes,
            zorder=15,
            clip_on=False,
        )
        ax.add_patch(izq_norte)
        ax.add_patch(der_norte)
        ax.text(
            cx_n,
            y_top + 0.008,
            "N",
            transform=ax.transAxes,
            ha="center",
            va="bottom",
            fontsize=11,
            fontweight="bold",
            color="#111111",
            bbox=dict(
                boxstyle="round,pad=0.1",
                facecolor="white",
                edgecolor="none",
                alpha=0.75,
            ),
            zorder=16,
            clip_on=False,
        )

    def agregar_escala_grafica_km(fig, ax, crs_mapa):
        xlim = ax.get_xlim()
        ylim = ax.get_ylim()
        x_span = xlim[1] - xlim[0]
        y_span = ylim[1] - ylim[0]
        if x_span <= 0 or y_span <= 0:
            return

        x_mid = 0.5 * (xlim[0] + xlim[1])
        y_mid = 0.5 * (ylim[0] + ylim[1])
        dx_sample = x_span * 0.1

        try:
            if "4326" in str(crs_mapa):
                lon1, lat1 = x_mid, y_mid
                lon2, lat2 = x_mid + dx_sample, y_mid
            else:
                transf = Transformer.from_crs(crs_mapa, "EPSG:4326", always_xy=True)
                lon1, lat1 = transf.transform(x_mid, y_mid)
                lon2, lat2 = transf.transform(x_mid + dx_sample, y_mid)
            geod = Geod(ellps="WGS84")
            _, _, dist_m = geod.inv(lon1, lat1, lon2, lat2)
            metros_por_unidad = dist_m / dx_sample
        except Exception:
            metros_por_unidad = 1.0

        if metros_por_unidad <= 0:
            return

        ancho_total_km = (x_span * metros_por_unidad) / 1000.0
        objetivo_km = ancho_total_km * 0.25

        catalogo_escalas = [
            (0.1, "5u"),
            (0.2, "2u"),
            (0.3, "3u"),
            (0.4, "2u"),
            (0.5, "5u"),
            (0.6, "3u"),
            (0.8, "2u"),
            (1.0, "2u"),
            (2.0, "2u"),
            (2.5, "5u"),
            (3.0, "3u"),
            (4.0, "2u"),
            (5.0, "5u"),
            (6.0, "3u"),
            (8.0, "2u"),
            (10.0, "2u"),
            (15.0, "3u"),
            (20.0, "2u"),
            (25.0, "5u"),
            (30.0, "3u"),
            (40.0, "2u"),
            (50.0, "5u"),
            (60.0, "3u"),
            (80.0, "2u"),
            (100.0, "2u"),
        ]
        escala_km, esquema = min(
            catalogo_escalas, key=lambda item: abs(item[0] - objetivo_km)
        )

        if esquema == "3u":
            cortes_frac = [0.0, 1.0 / 6.0, 2.0 / 6.0, 4.0 / 6.0, 1.0]
        elif esquema == "5u":
            cortes_frac = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
        else:
            cortes_frac = [0.0, 0.25, 0.5, 1.0]

        def fmt_num_escala(val):
            if abs(val - round(val)) < 1e-6:
                return f"{int(round(val))}"
            return f"{val:.2f}".rstrip("0").rstrip(".")

        etiqueta_final = f"{fmt_num_escala(escala_km)} km"
        bar_frac_w = ((escala_km * 1000.0) / metros_por_unidad) / x_span
        bar_frac_h = 0.011

        try:
            fig.canvas.draw()
            renderer = fig.canvas.get_renderer()
            t_probe = ax.text(
                0.5,
                0.5,
                etiqueta_final,
                transform=ax.transAxes,
                fontsize=7.5,
                fontweight="semibold",
            )
            bb_axes = t_probe.get_window_extent(renderer=renderer).transformed(
                ax.transAxes.inverted()
            )
            txt_w_axes = float(bb_axes.width)
            t_probe.remove()
        except Exception:
            txt_w_axes = 0.011 * len(etiqueta_final)

        bg_right = 0.975
        pad_interno_x = 0.014
        gap_barra_texto = 0.007

        bar_right = bg_right - pad_interno_x - txt_w_axes - gap_barra_texto
        bar_left = max(0.05, bar_right - bar_frac_w)
        bar_w_real = bar_right - bar_left
        bar_bottom = 0.036

        bg_left = bar_left - pad_interno_x
        bg_bottom = bar_bottom - 0.014
        bg_height = bar_frac_h + 0.044

        fondo_escala = Rectangle(
            (bg_left, bg_bottom),
            bg_right - bg_left,
            bg_height,
            transform=ax.transAxes,
            facecolor="white",
            edgecolor="none",
            alpha=0.82,
            zorder=14,
            clip_on=True,
        )
        ax.add_patch(fondo_escala)

        for idx_seg in range(len(cortes_frac) - 1):
            f0 = cortes_frac[idx_seg]
            f1 = cortes_frac[idx_seg + 1]
            color_seg = "#111111" if idx_seg % 2 == 0 else "#FFFFFF"
            rect = Rectangle(
                (bar_left + f0 * bar_w_real, bar_bottom),
                (f1 - f0) * bar_w_real,
                bar_frac_h,
                transform=ax.transAxes,
                facecolor=color_seg,
                edgecolor="#111111",
                linewidth=0.85,
                zorder=15,
                clip_on=True,
            )
            ax.add_patch(rect)

        y_texto = bar_bottom + bar_frac_h + 0.006
        for idx_tick, frac in enumerate(cortes_frac):
            x_tick = bar_left + frac * bar_w_real
            if idx_tick == len(cortes_frac) - 1:
                texto_m = etiqueta_final
                alineacion = "left"
                x_tick += gap_barra_texto
            else:
                texto_m = fmt_num_escala(escala_km * frac)
                alineacion = "center"
            ax.text(
                x_tick,
                y_texto,
                texto_m,
                transform=ax.transAxes,
                ha=alineacion,
                va="bottom",
                fontsize=7.5,
                fontweight="semibold",
                color="#111111",
                zorder=16,
                clip_on=True,
            )

    def construir_figura_desde_datos(datos, zoom_factor=1.0):
        gdf_capa = datos["gdf_capa"]
        crs_mapa = datos["crs_mapa"]
        xlim_m, ylim_m, aspecto_m = calcular_limites_zoom(
            gdf_capa, crs_mapa, zoom_factor
        )

        fig, ax = plt.subplots(figsize=(10, 10))
        ax.set_xlim(xlim_m)
        ax.set_ylim(ylim_m)
        ax.set_aspect(aspecto_m)

        if datos["tipo"] == "AIR":
            im = ax.imshow(
                datos["raster_idw"],
                extent=datos["extent_raster"],
                origin="lower",
                cmap=datos["cmap"],
                alpha=datos["alpha"],
                zorder=2,
            )
            gdf_capa.boundary.plot(ax=ax, color="black", linewidth=0.5, zorder=3)
            ax.scatter(
                datos["lons"],
                datos["lats"],
                color="white",
                edgecolor="black",
                zorder=4,
            )
            for i, txt in enumerate(datos["ids_estaciones"]):
                ax.annotate(
                    f"{txt}\n{datos['vals'][i]:.1f}",
                    (datos["lons"][i], datos["lats"][i]),
                    xytext=(0, 5),
                    textcoords="offset points",
                    ha="center",
                    fontsize=7,
                    bbox=dict(boxstyle="round", fc="white", alpha=0.85),
                    zorder=5,
                )

            if datos["mapa_base"] != datos["bm_none"]:
                if datos["mapa_base"] == datos["bm_streets"]:
                    fuente_mapa = cx.providers.Esri.WorldTopoMap
                elif datos["mapa_base"] == datos["bm_sat"]:
                    fuente_mapa = cx.providers.Esri.WorldImagery
                else:
                    fuente_mapa = cx.providers.Esri.WorldGrayCanvas
                try:
                    cx.add_basemap(
                        ax,
                        crs=crs_mapa,
                        source=fuente_mapa,
                        attribution=False,
                        zorder=1,
                    )
                except Exception:
                    pass

            ax.set_xlim(xlim_m)
            ax.set_ylim(ylim_m)
            ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
            ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
            ax.xaxis.set_major_formatter(
                FuncFormatter(lambda val, pos: deg_to_dms(val, is_lat=False))
            )
            ax.yaxis.set_major_formatter(
                FuncFormatter(lambda val, pos: deg_to_dms(val, is_lat=True))
            )

            cbar = plt.colorbar(im, ax=ax, fraction=0.036, pad=0.04)
            cbar.ax.set_title(
                datos["etiqueta_cbar"],
                fontsize=9.5,
                fontweight="bold",
                pad=8,
                loc="center",
            )
            ax.set_title(
                datos["titulo_mapa"],
                fontweight="bold",
                fontsize=12,
                pad=12,
            )

        else:
            if datos["codigo_mapa"] == "UTEI":
                colores_utei = [
                    "#FFFF8C",
                    "#E3AC34",
                    "#B86518",
                    "#630000",
                ]
                cmap_utei = ListedColormap(colores_utei)
                cmap_utei.set_bad("none")
                norm_utei = BoundaryNorm([0.5, 1.5, 2.5, 3.5, 4.5], cmap_utei.N)

                ax.imshow(
                    datos["matriz_final"],
                    cmap=cmap_utei,
                    norm=norm_utei,
                    extent=datos["extent_raster"],
                    interpolation="nearest",
                    alpha=datos["alpha"],
                    zorder=2,
                )

                parches = [
                    Patch(
                        facecolor=color_cat,
                        edgecolor="black",
                        label=f"{etq_cat} [{pct_str}]",
                    )
                    for color_cat, (etq_cat, pct_str) in zip(
                        colores_utei, datos["utei_pcts"]
                    )
                ]
                ax.legend(
                    handles=parches,
                    loc="lower left",
                    title=datos["utei_legend_title"],
                    frameon=True,
                    facecolor="white",
                    framealpha=0.92,
                    fontsize=8.5,
                )
            else:
                cmap_in = datos["cmap"]
                cmap_plt = (
                    plt.get_cmap(cmap_in).copy()
                    if isinstance(cmap_in, str)
                    else cmap_in.copy()
                )
                cmap_plt.set_bad("none")

                im = ax.imshow(
                    datos["matriz_final"],
                    cmap=cmap_plt,
                    extent=datos["extent_raster"],
                    vmin=datos["vmin"],
                    vmax=datos["vmax"],
                    alpha=datos["alpha"],
                    zorder=2,
                )
                cbar = plt.colorbar(im, ax=ax, fraction=0.036, pad=0.04)
                cbar.ax.set_title(
                    datos["etiqueta_cbar"],
                    fontsize=9.5,
                    fontweight="bold",
                    pad=8,
                    loc="center",
                )

            gdf_capa.boundary.plot(ax=ax, color="black", linewidth=0.5, zorder=3)

            if datos["mapa_base"] != datos["bm_none"]:
                prov = (
                    cx.providers.Esri.WorldTopoMap
                    if datos["mapa_base"] == datos["bm_streets"]
                    else cx.providers.Esri.WorldImagery
                )
                try:
                    cx.add_basemap(
                        ax,
                        crs=crs_mapa,
                        source=prov,
                        attribution=False,
                        zorder=1,
                    )
                except Exception:
                    pass

            ax.set_xlim(xlim_m)
            ax.set_ylim(ylim_m)

            transf_a_geo = Transformer.from_crs(
                crs_mapa, "EPSG:4326", always_xy=True
            )
            x_centro = 0.5 * (xlim_m[0] + xlim_m[1])
            y_centro = 0.5 * (ylim_m[0] + ylim_m[1])

            def formatear_x_sat(val, pos):
                lon, _ = transf_a_geo.transform(val, y_centro)
                return deg_to_dms(lon, is_lat=False)

            def formatear_y_sat(val, pos):
                _, lat = transf_a_geo.transform(x_centro, val)
                return deg_to_dms(lat, is_lat=True)

            ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
            ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
            ax.xaxis.set_major_formatter(FuncFormatter(formatear_x_sat))
            ax.yaxis.set_major_formatter(FuncFormatter(formatear_y_sat))

            ax.set_title(
                f"{datos['titulo_completo_mapa']}\n{datos['etiqueta_periodo']}",
                fontsize=12,
                fontweight="bold",
                pad=12,
            )

        ax.set_xlabel("")
        ax.set_ylabel("")
        ax.tick_params(axis="both", which="major", labelsize=8)
        plt.setp(ax.get_yticklabels(), rotation=90, va="center")

        if datos["mostrar_grid"]:
            ax.grid(
                True,
                which="major",
                linestyle="--",
                linewidth=0.5,
                color="#4A4A4A",
                alpha=0.45,
                zorder=3,
            )

        agregar_flecha_norte(ax)
        agregar_escala_grafica_km(fig, ax, crs_mapa)
        return fig

    @st.cache_data(show_spinner=False)
    def leer_shapefile_cache(shp_bytes, shx_bytes, dbf_bytes, prj_bytes):
        temp_dir = tempfile.mkdtemp()
        base_name = "capa_usuario"
        for ext, data in (
            ("shp", shp_bytes),
            ("shx", shx_bytes),
            ("dbf", dbf_bytes),
            ("prj", prj_bytes),
        ):
            with open(os.path.join(temp_dir, f"{base_name}.{ext}"), "wb") as f:
                f.write(data)
        gdf_temp = gpd.read_file(os.path.join(temp_dir, f"{base_name}.shp"))
        if gdf_temp.empty or gdf_temp.crs is None:
            raise ValueError("Invalid CRS")
        crs_orig = gdf_temp.crs
        if gdf_temp.crs.to_epsg() != 4326:
            gdf_temp = gdf_temp.to_crs(epsg=4326)
        return gdf_temp, crs_orig

    def normalizar_texto(texto):
        s = str(texto).strip().lower()
        s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
        s = re.sub(r"[^a-z0-9_]+", "_", s).strip("_")
        return s

    def detectar_columnas_estaciones(df, gdf_ref=None):
        cols = list(df.columns)
        norm_map = {c: normalizar_texto(c) for c in cols}

        num_cols = []
        for c in cols:
            serie = pd.to_numeric(df[c], errors="coerce")
            if serie.notna().sum() >= max(1, int(len(df) * 0.5)):
                num_cols.append(c)

        det = {"id": "", "lon": "", "lat": "", "temp": "", "prec": ""}
        usadas = set()

        patrones_lon = {
            "lon",
            "long",
            "longitud",
            "longitude",
            "x",
            "este",
            "easting",
            "coordx",
            "coord_x",
        }
        for c in num_cols:
            if norm_map[c] in patrones_lon or any(
                k in norm_map[c].split("_")
                for k in ("lon", "long", "longitud", "longitude", "easting")
            ):
                det["lon"] = c
                usadas.add(c)
                break

        patrones_lat = {
            "lat",
            "latitud",
            "latitude",
            "y",
            "norte",
            "northing",
            "coordy",
            "coord_y",
        }
        for c in num_cols:
            if c in usadas:
                continue
            if norm_map[c] in patrones_lat or any(
                k in norm_map[c].split("_")
                for k in ("lat", "latitud", "latitude", "northing")
            ):
                det["lat"] = c
                usadas.add(c)
                break

        if not det["lon"] or not det["lat"]:
            cand_geo_x, cand_geo_y = [], []
            for c in num_cols:
                if c in usadas:
                    continue
                vals = pd.to_numeric(df[c], errors="coerce").dropna()
                if vals.empty:
                    continue
                vmin, vmax = float(vals.min()), float(vals.max())
                if -180.0 <= vmin <= 180.0 and -180.0 <= vmax <= 180.0:
                    cand_geo_x.append((c, vmin, vmax))
                if -90.0 <= vmin <= 90.0 and -90.0 <= vmax <= 90.0:
                    cand_geo_y.append((c, vmin, vmax))

            if gdf_ref is not None and cand_geo_x and cand_geo_y:
                b_minx, b_miny, b_maxx, b_maxy = gdf_ref.total_bounds
                cx_ref = 0.5 * (b_minx + b_maxx)
                cy_ref = 0.5 * (b_miny + b_maxy)
                mejor_par = None
                mejor_dist = float("inf")
                for cx_col, xmin_c, xmax_c in cand_geo_x:
                    for cy_col, ymin_c, ymax_c in cand_geo_y:
                        if cx_col == cy_col:
                            continue
                        d = abs(0.5 * (xmin_c + xmax_c) - cx_ref) + abs(
                            0.5 * (ymin_c + ymax_c) - cy_ref
                        )
                        if d < mejor_dist:
                            mejor_dist = d
                            mejor_par = (cx_col, cy_col)
                if mejor_par is not None and mejor_dist < 15.0:
                    if not det["lon"]:
                        det["lon"] = mejor_par[0]
                        usadas.add(mejor_par[0])
                    if not det["lat"]:
                        det["lat"] = mejor_par[1]
                        usadas.add(mejor_par[1])

        for c in num_cols:
            if c in usadas:
                continue
            n = norm_map[c]
            if any(
                k in n
                for k in ("temp", "ta", "tair", "tmed", "tmax", "tmin", "celsius")
            ):
                det["temp"] = c
                usadas.add(c)
                break

        for c in num_cols:
            if c in usadas:
                continue
            n = norm_map[c]
            if any(k in n for k in ("prec", "lluvia", "rain", "pp")):
                det["prec"] = c
                usadas.add(c)
                break

        for c in cols:
            if c in usadas:
                continue
            n = norm_map[c]
            if any(
                k in n
                for k in (
                    "id",
                    "clave",
                    "codigo",
                    "code",
                    "estacion",
                    "station",
                    "nombre",
                    "name",
                    "sitio",
                )
            ):
                det["id"] = c
                usadas.add(c)
                break

        if not det["id"]:
            for c in cols:
                if c not in usadas and c not in num_cols:
                    det["id"] = c
                    usadas.add(c)
                    break

        return det

    def detectar_metadatos_tif(uploaded_tif):
        banda_det = ""
        mes_det = ""
        anio_det = ""

        nombre_archivo = uploaded_tif.name
        es_landsat_8_9 = bool(re.search(r"LC0[89]", nombre_archivo, re.IGNORECASE))

        if re.search(
            r"(?:^|[_\-\s\.])(?:ST_|SR_|BAND[_\-\s]?)?(?:B?10|LST|THERMAL|TERMICA)(?:[_\-\s\.]|$)",
            nombre_archivo,
            re.IGNORECASE,
        ):
            banda_det = "B10"
        elif re.search(
            r"(?:^|[_\-\s\.])(?:ST_|SR_|BAND[_\-\s]?)?(?:B?0?4|RED|ROJO)(?:[_\-\s\.]|$)",
            nombre_archivo,
            re.IGNORECASE,
        ):
            banda_det = "B4"
        elif re.search(
            r"(?:^|[_\-\s\.])(?:ST_|SR_|BAND[_\-\s]?)?(?:B?0?5|NIR|INFRARROJO)(?:[_\-\s\.]|$)",
            nombre_archivo,
            re.IGNORECASE,
        ):
            banda_det = "B5"
        elif not es_landsat_8_9 and re.search(
            r"(?:^|[_\-\s\.])(?:BAND[_\-\s]?)?B?0?8(?:[_\-\s\.]|$)",
            nombre_archivo,
            re.IGNORECASE,
        ):
            banda_det = "B5"

        fuentes_fecha = [nombre_archivo]
        try:
            with rasterio.io.MemoryFile(uploaded_tif.getvalue()) as memfile:
                with memfile.open() as src:
                    tags = src.tags() or {}
                    for k, v in tags.items():
                        if any(
                            tk in k.lower()
                            for tk in ("date", "time", "acquired", "datetime")
                        ):
                            fuentes_fecha.append(str(v))
        except Exception:
            pass

        texto_fecha = " | ".join(fuentes_fecha)
        m_ymd = re.search(
            r"(20\d{2})[-_]?(0[1-9]|1[0-2])[-_]?(0[1-9]|[12]\d|3[01])",
            texto_fecha,
        )
        if m_ymd:
            anio_det = int(m_ymd.group(1))
            mes_det = int(m_ymd.group(2))
        else:
            m_ym = re.search(r"(20\d{2})[-_](0[1-9]|1[0-2])", texto_fecha)
            if m_ym:
                anio_det = int(m_ym.group(1))
                mes_det = int(m_ym.group(2))

        if not anio_det or not mes_det:
            meses_alias = {
                "jan": 1,
                "ene": 1,
                "feb": 2,
                "mar": 3,
                "apr": 4,
                "abr": 4,
                "may": 5,
                "jun": 6,
                "jul": 7,
                "aug": 8,
                "ago": 8,
                "sep": 9,
                "oct": 10,
                "nov": 11,
                "dec": 12,
                "dic": 12,
            }
            norm_name = normalizar_texto(nombre_archivo)
            m_yr = re.search(r"(20\d{2})", norm_name)
            if m_yr:
                for abrev, num_m in meses_alias.items():
                    if re.search(rf"(?:^|_){abrev}[a-z]*", norm_name):
                        anio_det = int(m_yr.group(1))
                        mes_det = num_m
                        break

        return banda_det, mes_det, anio_det

    def calibrar_reflectancia(arr):
        validos = arr[np.isfinite(arr)]
        if validos.size == 0:
            return arr
        vmax = float(np.nanmax(validos))
        if vmax > 1000.0:
            return arr * 0.0000275 - 0.2
        if vmax > 1.5:
            return arr / 10000.0
        return arr

    def calibrar_temperatura_c(arr):
        validos = arr[np.isfinite(arr)]
        if validos.size == 0:
            return arr
        vmed = float(np.nanmedian(validos))
        if vmed > 1000.0:
            return (arr * 0.00341802) + (149.0 - 273.15)
        if vmed > 150.0:
            return arr - 273.15
        return arr

    def formatear_lista_periodos(lista_periodos, orden_dict):
        unicos = sorted(
            set(lista_periodos),
            key=lambda x: orden_dict.get(x, datetime(1900, 1, 1)),
        )
        return ", ".join(unicos) if unicos else "—"

    def generar_bytes_figura(fig, formato, dpi_val):
        specs = {
            "PNG": ("png", ".png", "image/png"),
            "JPG": ("jpeg", ".jpg", "image/jpeg"),
            "TIFF": ("tiff", ".tif", "image/tiff"),
            "PDF": ("pdf", ".pdf", "application/pdf"),
            "SVG": ("svg", ".svg", "image/svg+xml"),
        }
        mpl_fmt, ext, mime = specs[formato]
        buf = io.BytesIO()
        fig.savefig(
            buf,
            format=mpl_fmt,
            dpi=dpi_val,
            bbox_inches="tight",
            facecolor="white",
        )
        buf.seek(0)
        return buf.getvalue(), ext, mime

    def abrir_dialogo_guardar_windows(nombre_sugerido, ext_sin_punto, titulo_dialogo, dir_inicial=""):
        if os.name != "nt":
            return None

        class OPENFILENAMEW(ctypes.Structure):
            _fields_ = [
                ("lStructSize", ctypes.wintypes.DWORD),
                ("hwndOwner", ctypes.wintypes.HWND),
                ("hInstance", ctypes.wintypes.HINSTANCE),
                ("lpstrFilter", ctypes.wintypes.LPCWSTR),
                ("lpstrCustomFilter", ctypes.wintypes.LPWSTR),
                ("nMaxCustFilter", ctypes.wintypes.DWORD),
                ("nFilterIndex", ctypes.wintypes.DWORD),
                ("lpstrFile", ctypes.wintypes.LPWSTR),
                ("nMaxFile", ctypes.wintypes.DWORD),
                ("lpstrFileTitle", ctypes.wintypes.LPWSTR),
                ("nMaxFileTitle", ctypes.wintypes.DWORD),
                ("lpstrInitialDir", ctypes.wintypes.LPCWSTR),
                ("lpstrTitle", ctypes.wintypes.LPCWSTR),
                ("Flags", ctypes.wintypes.DWORD),
                ("nFileOffset", ctypes.wintypes.WORD),
                ("nFileExtension", ctypes.wintypes.WORD),
                ("lpstrDefExt", ctypes.wintypes.LPCWSTR),
                ("lCustData", ctypes.wintypes.LPARAM),
                ("lpfnHook", ctypes.c_void_p),
                ("lpTemplateName", ctypes.wintypes.LPCWSTR),
                ("pvReserved", ctypes.c_void_p),
                ("dwReserved", ctypes.wintypes.DWORD),
                ("FlagsEx", ctypes.wintypes.DWORD),
            ]

        ext_clean = ext_sin_punto.lstrip(".").lower()
        filtro = (
            f"{ext_clean.upper()} (*.{ext_clean})\0*.{ext_clean}\0"
            "All Files (*.*)\0*.*\0\0"
        )
        buffer_archivo = ctypes.create_unicode_buffer(nombre_sugerido, 1024)

        hwnd_owner = None
        try:
            hwnd_owner = ctypes.windll.user32.FindWindowW(
                None,
                "SIMAGEO-AC - Sistema Integral de Modelación y Análisis Geoespacial Ambiental y Climático",
            )
        except Exception:
            hwnd_owner = None

        ofn = OPENFILENAMEW()
        ofn.lStructSize = ctypes.sizeof(OPENFILENAMEW)
        ofn.hwndOwner = hwnd_owner
        ofn.lpstrFilter = filtro
        ofn.nFilterIndex = 1
        ofn.lpstrFile = ctypes.cast(buffer_archivo, ctypes.wintypes.LPWSTR)
        ofn.nMaxFile = 1024
        ofn.lpstrInitialDir = dir_inicial if dir_inicial and os.path.isdir(dir_inicial) else None
        ofn.lpstrTitle = titulo_dialogo
        ofn.Flags = 0x00000002 | 0x00000008 | 0x00000800
        ofn.lpstrDefExt = ext_clean

        ok = ctypes.windll.comdlg32.GetSaveFileNameW(ctypes.byref(ofn))
        if ok:
            ruta = buffer_archivo.value
            if ruta and not os.path.splitext(ruta)[1]:
                ruta = f"{ruta}.{ext_clean}"
            return ruta
        return ""

    def contenido_exportacion_modal():
        res = st.session_state.get("resultado_mapa")
        if res is None:
            return

        opciones_dpi = {
            "150 DPI (1500 × 1500 px)": 150,
            "300 DPI (3000 × 3000 px)": 300,
            "600 DPI (6000 × 6000 px)": 600,
        }

        key_prefix = res["key_prefix"]
        c_exp1, c_exp2 = st.columns([1.0, 1.4])
        fmt_sel = c_exp1.selectbox(
            t["export_format"],
            ["PNG", "JPG", "TIFF", "PDF", "SVG"],
            index=0,
            key=f"modal_fmt_{key_prefix}",
        )
        dpi_label = c_exp2.selectbox(
            t["export_size"],
            list(opciones_dpi.keys()),
            index=1,
            key=f"modal_dpi_{key_prefix}",
        )
        dpi_val = opciones_dpi[dpi_label]

        ext_por_fmt = {
            "PNG": ".png",
            "JPG": ".jpg",
            "TIFF": ".tif",
            "PDF": ".pdf",
            "SVG": ".svg",
        }
        ext_archivo = ext_por_fmt[fmt_sel]
        nombre_sugerido = f"{res['nombre_base']}_{dpi_val}dpi{ext_archivo}"

        if os.name == "nt":
            if st.button(
                f"{t['choose_path_save']} ({fmt_sel} · {dpi_val} DPI)",
                type="primary",
                key=f"modal_save_path_{key_prefix}",
                use_container_width=True,
            ):
                dir_prev = st.session_state.get("ultimo_dir_export", "")
                ruta_elegida = abrir_dialogo_guardar_windows(
                    nombre_sugerido,
                    ext_archivo,
                    t["save_dialog_title"],
                    dir_prev,
                )
                if ruta_elegida:
                    try:
                        zoom_actual = res.get("zoom_factor", 1.0)
                        cache_exp = res.setdefault("exports_cache", {})
                        clave_exp = (fmt_sel, dpi_val, zoom_actual)
                        if clave_exp not in cache_exp:
                            with st.spinner(t["preparing_export"]):
                                cache_exp[clave_exp] = generar_bytes_figura(
                                    res["fig"], fmt_sel, dpi_val
                                )
                        datos_export, _, _ = cache_exp[clave_exp]
                        with open(ruta_elegida, "wb") as f_out:
                            f_out.write(datos_export)
                        st.session_state["ultimo_dir_export"] = os.path.dirname(
                            ruta_elegida
                        )
                        st.session_state[f"ultima_ruta_guardada_{key_prefix}"] = (
                            ruta_elegida
                        )
                    except Exception:
                        st.error(t["generic_error"])

            ruta_guardada = st.session_state.get(
                f"ultima_ruta_guardada_{key_prefix}"
            )
            if ruta_guardada:
                st.success(f"{t['saved_ok_prefix']} `{ruta_guardada}`")
        else:
            zoom_actual = res.get("zoom_factor", 1.0)
            cache_exp = res.setdefault("exports_cache", {})
            clave_exp = (fmt_sel, dpi_val, zoom_actual)
            if clave_exp not in cache_exp:
                with st.spinner(t["preparing_export"]):
                    cache_exp[clave_exp] = generar_bytes_figura(
                        res["fig"], fmt_sel, dpi_val
                    )
            datos_export, ext_archivo, mime_archivo = cache_exp[clave_exp]
            st.download_button(
                label=f"{t['choose_path_save']} ({fmt_sel} · {dpi_val} DPI)",
                data=datos_export,
                file_name=nombre_sugerido,
                mime=mime_archivo,
                type="primary",
                key=f"modal_dl_{key_prefix}",
                use_container_width=True,
            )

    dialog_decorator = getattr(st, "dialog", getattr(st, "experimental_dialog", None))
    if dialog_decorator is not None:

        @dialog_decorator(t["export_panel"])
        def abrir_modal_exportacion():
            contenido_exportacion_modal()

    else:
        abrir_modal_exportacion = None

    def aplicar_cambio_zoom(resultado, nuevo_zoom):
        pantalla_zoom = mostrar_pantalla_carga(t["updating_zoom"])
        try:
            fig_anterior = resultado.get("fig")
            nueva_fig = construir_figura_desde_datos(
                resultado["datos_render"], nuevo_zoom
            )
            nuevo_preview, _, _ = generar_bytes_figura(nueva_fig, "PNG", 140)
            if fig_anterior is not None:
                plt.close(fig_anterior)
            resultado["zoom_factor"] = nuevo_zoom
            resultado["fig"] = nueva_fig
            resultado["preview_png"] = nuevo_preview
            resultado["exports_cache"] = {}
        finally:
            pantalla_zoom.empty()
        st.rerun()

    def renderizar_resultado_guardado(resultado):
        col_mapa, col_prop = st.columns([2.55, 1.05], gap="medium")
        niveles_zoom = [0.50, 0.75, 1.00, 1.25, 1.50, 1.75, 2.00, 2.50, 3.00]
        zoom_actual = float(resultado.get("zoom_factor", 1.0))
        idx_zoom = min(
            range(len(niveles_zoom)),
            key=lambda i: abs(niveles_zoom[i] - zoom_actual),
        )
        pct_zoom = int(round(niveles_zoom[idx_zoom] * 100))

        with col_mapa:
            st.image(resultado["preview_png"], use_container_width=True)

        with col_prop:
            if abrir_modal_exportacion is not None:
                if st.button(
                    t["export_btn"],
                    type="primary",
                    key=f"open_export_{resultado['key_prefix']}",
                    use_container_width=True,
                ):
                    st.session_state.pop(
                        f"ultima_ruta_guardada_{resultado['key_prefix']}", None
                    )
                    abrir_modal_exportacion()
            else:
                with st.expander(t["export_panel"], expanded=False):
                    contenido_exportacion_modal()

            st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)

            filas_html = "".join(
                f'<div class="win-stat-row"><span class="win-stat-label">{k}</span>'
                f'<span class="win-stat-val">{v}</span></div>'
                for k, v in resultado["filas_stats"]
            )
            st.markdown(
                f'<div class="win-panel">'
                f'<div class="win-panel-header">{t["panel_summary"]}</div>'
                f"{filas_html}"
                f"</div>",
                unsafe_allow_html=True,
            )

            st.markdown(
                f'<div class="win-panel" style="margin-bottom: 6px; padding-bottom: 6px;">'
                f'<div class="win-panel-header" style="margin-bottom: 2px;">{t["zoom_panel_header"]}</div>'
                f"</div>",
                unsafe_allow_html=True,
            )
            cz_out, cz_rst, cz_in = st.columns([1.0, 1.25, 1.0], gap="small")
            if cz_out.button(
                "−",
                key=f"z_out_{resultado['key_prefix']}",
                help=t["zoom_out_help"],
                use_container_width=True,
                disabled=(idx_zoom <= 0),
            ):
                aplicar_cambio_zoom(resultado, niveles_zoom[idx_zoom - 1])

            if cz_rst.button(
                f"{pct_zoom}%",
                key=f"z_rst_{resultado['key_prefix']}",
                help=t["zoom_reset_help"],
                use_container_width=True,
            ):
                if abs(niveles_zoom[idx_zoom] - 1.0) > 1e-4:
                    aplicar_cambio_zoom(resultado, 1.0)

            if cz_in.button(
                "+",
                key=f"z_in_{resultado['key_prefix']}",
                help=t["zoom_in_help"],
                use_container_width=True,
                disabled=(idx_zoom >= len(niveles_zoom) - 1),
            ):
                aplicar_cambio_zoom(resultado, niveles_zoom[idx_zoom + 1])

    st.sidebar.title(t["base_files"])

    st.sidebar.subheader(t["urban_boundary"])
    archivos_shp_subidos = st.sidebar.file_uploader(
        t["shp_uploader"],
        type=["shp", "shx", "dbf", "prj", "cpg"],
        accept_multiple_files=True,
        help=t["shp_help"],
        key="up_shapefile_multi",
    )

    gdf_mascara = None
    crs_original_shp = None
    nombre_shp_seleccionado = ""

    if archivos_shp_subidos:
        roles_shp = {}
        roles_exclusivos_shp = ("shp", "shx", "dbf", "prj")
        opciones_rol_shp = ["", "shp", "shx", "dbf", "prj", "ignore"]
        etiquetas_rol_shp = {
            "": t["select_placeholder"],
            "shp": ".shp",
            "shx": ".shx",
            "dbf": ".dbf",
            "prj": ".prj",
            "ignore": t["shp_opt_ignore"],
        }

        stems_info = {}
        items_shp = []
        for idx_s, f_shp in enumerate(archivos_shp_subidos):
            stem_f, ext_raw = os.path.splitext(f_shp.name)
            ext_clean = ext_raw.lower().lstrip(".")
            sig_s = f"{f_shp.name}_{f_shp.size}_{idx_s}"
            w_key = f"shp_role_{sig_s}"
            items_shp.append((f_shp, stem_f, ext_clean, w_key))
            if stem_f not in stems_info:
                stems_info[stem_f] = set()
            if ext_clean in roles_exclusivos_shp:
                stems_info[stem_f].add(ext_clean)

        stems_ordenados = sorted(
            stems_info.keys(),
            key=lambda s: (-len(stems_info[s]), s),
        )

        if len(stems_ordenados) > 1:
            stem_activo = st.sidebar.selectbox(
                t["shp_active_select"],
                stems_ordenados,
                index=0,
                key="shp_active_stem_sel",
            )
        else:
            stem_activo = stems_ordenados[0]

        firma_lista_shp = (
            tuple((f.name, f.size) for f in archivos_shp_subidos),
            stem_activo,
        )
        if st.session_state.get("ultima_firma_shp") != firma_lista_shp:
            roles_ya_usados = set()
            for f_shp, stem_f, ext_clean, w_key in items_shp:
                if (
                    stem_f == stem_activo
                    and ext_clean in roles_exclusivos_shp
                    and ext_clean not in roles_ya_usados
                ):
                    st.session_state[w_key] = ext_clean
                    roles_ya_usados.add(ext_clean)
                elif ext_clean in ("shp", "shx", "dbf", "prj", "cpg"):
                    st.session_state[w_key] = "ignore"
                else:
                    st.session_state[w_key] = ""
            st.session_state["ultima_firma_shp"] = firma_lista_shp

        vistos_shp = set()
        for _, _, _, w_key in items_shp:
            val_actual = st.session_state.get(w_key, "")
            if val_actual in roles_exclusivos_shp:
                if val_actual in vistos_shp:
                    st.session_state[w_key] = "ignore"
                else:
                    vistos_shp.add(val_actual)

        faltan_roles = len(vistos_shp) < 4

        with st.sidebar.expander(t["shp_mapping"], expanded=faltan_roles):
            for f_shp, stem_f, ext_clean, w_key in items_shp:
                usados_otros = {
                    st.session_state.get(otro_key, "")
                    for _, _, _, otro_key in items_shp
                    if otro_key != w_key
                    and st.session_state.get(otro_key, "") in roles_exclusivos_shp
                }
                opciones_disp = [
                    opt for opt in opciones_rol_shp if opt not in usados_otros
                ]
                if st.session_state.get(w_key, "") not in opciones_disp:
                    st.session_state[w_key] = ""

                cs1, cs2 = st.columns([1.45, 1.0])
                cs1.caption(f"**{f_shp.name}**")
                rol_sel = cs2.selectbox(
                    t["shp_role_label"],
                    opciones_disp,
                    format_func=lambda x: etiquetas_rol_shp[x],
                    help=t["shp_help"],
                    label_visibility="collapsed",
                    key=w_key,
                )
                if rol_sel in roles_exclusivos_shp:
                    roles_shp[rol_sel] = f_shp

        faltantes_shp = [f".{r}" for r in roles_exclusivos_shp if r not in roles_shp]

        if faltantes_shp:
            st.sidebar.caption(
                f"{t['shp_missing_parts']}: {', '.join(faltantes_shp)}"
            )
        else:
            try:
                nombre_shp_seleccionado = os.path.splitext(roles_shp["shp"].name)[0]
                gdf_mascara, crs_original_shp = leer_shapefile_cache(
                    roles_shp["shp"].getvalue(),
                    roles_shp["shx"].getvalue(),
                    roles_shp["dbf"].getvalue(),
                    roles_shp["prj"].getvalue(),
                )
                st.sidebar.success(t["shp_loaded"])
            except Exception:
                gdf_mascara = None
                crs_original_shp = None
                nombre_shp_seleccionado = ""
                st.sidebar.error(t["generic_error"])

    st.sidebar.subheader(t["upload_bands"])
    archivos_tif = st.sidebar.file_uploader(
        "Landsat / Satellite (.tif)",
        type=["tif", "TIF"],
        accept_multiple_files=True,
        key="up_landsat_tifs",
    )

    coleccion_temporal = {}
    orden_fechas = {}
    archivos_incompletos = 0

    if archivos_tif:
        if "cache_meta_tif" not in st.session_state:
            st.session_state["cache_meta_tif"] = {}

        meses_nombres = t["months"]
        opciones_banda = ["", "B4", "B5", "B10"]
        etiquetas_banda = {
            "": t["select_placeholder"],
            "B4": t["band_b4"],
            "B5": t["band_b5"],
            "B10": t["band_b10"],
        }
        opciones_mes = [""] + list(range(1, 13))
        opciones_anio = [""] + list(range(2000, 2031))

        metas_actuales = []
        bandas_usadas_init = {}
        for idx_f, archivo in enumerate(archivos_tif):
            sig_tif = f"{archivo.name}_{archivo.size}_{idx_f}"
            if sig_tif not in st.session_state["cache_meta_tif"]:
                b_det, m_det, a_det = detectar_metadatos_tif(archivo)
                periodo_k = (m_det, a_det)
                if periodo_k not in bandas_usadas_init:
                    bandas_usadas_init[periodo_k] = set()
                if b_det in ("B4", "B5", "B10"):
                    if b_det in bandas_usadas_init[periodo_k]:
                        b_det = ""
                    else:
                        bandas_usadas_init[periodo_k].add(b_det)
                st.session_state["cache_meta_tif"][sig_tif] = (b_det, m_det, a_det)

            b_init, m_init, a_init = st.session_state["cache_meta_tif"][sig_tif]
            k_band = f"tif_band_{sig_tif}"
            k_month = f"tif_month_{sig_tif}"
            k_year = f"tif_year_{sig_tif}"

            if k_band not in st.session_state:
                st.session_state[k_band] = b_init if b_init in opciones_banda else ""
            if k_month not in st.session_state:
                st.session_state[k_month] = m_init if m_init in opciones_mes else ""
            if k_year not in st.session_state:
                st.session_state[k_year] = a_init if a_init in opciones_anio else ""

            metas_actuales.append((archivo, sig_tif, k_band, k_month, k_year))

        bandas_por_periodo = {}
        for _, _, k_band, k_month, k_year in metas_actuales:
            per_actual = (
                st.session_state.get(k_month, ""),
                st.session_state.get(k_year, ""),
            )
            b_actual = st.session_state.get(k_band, "")
            if per_actual not in bandas_por_periodo:
                bandas_por_periodo[per_actual] = set()
            if b_actual in ("B4", "B5", "B10"):
                if b_actual in bandas_por_periodo[per_actual]:
                    st.session_state[k_band] = ""
                else:
                    bandas_por_periodo[per_actual].add(b_actual)

        hay_pendientes_init = any(
            (
                not st.session_state.get(kb)
                or st.session_state.get(km) == ""
                or st.session_state.get(ky) == ""
            )
            for _, _, kb, km, ky in metas_actuales
        )

        with st.sidebar.expander(
            t["band_date_mapping"], expanded=hay_pendientes_init
        ):
            for archivo, sig_tif, k_band, k_month, k_year in metas_actuales:
                st.caption(f"**{archivo.name}**")
                cb1, cb2, cb3 = st.columns([1.35, 1.25, 1.0])

                per_este = (
                    st.session_state.get(k_month, ""),
                    st.session_state.get(k_year, ""),
                )
                usadas_en_periodo = {
                    st.session_state.get(otro_kb, "")
                    for _, _, otro_kb, otro_km, otro_ky in metas_actuales
                    if otro_kb != k_band
                    and (
                        st.session_state.get(otro_km, ""),
                        st.session_state.get(otro_ky, ""),
                    )
                    == per_este
                    and st.session_state.get(otro_kb, "") in ("B4", "B5", "B10")
                }
                opciones_banda_disp = [
                    b for b in opciones_banda if b not in usadas_en_periodo
                ]
                if st.session_state.get(k_band, "") not in opciones_banda_disp:
                    st.session_state[k_band] = ""

                banda_sel = cb1.selectbox(
                    t["band_label"],
                    opciones_banda_disp,
                    format_func=lambda x: etiquetas_banda[x],
                    help=t["band_help"],
                    key=k_band,
                )
                mes_sel = cb2.selectbox(
                    t["month_label"],
                    opciones_mes,
                    format_func=lambda x: t["select_placeholder"]
                    if x == ""
                    else meses_nombres[x],
                    key=k_month,
                )
                anio_sel = cb3.selectbox(
                    t["year_label"],
                    opciones_anio,
                    format_func=lambda x: t["select_placeholder"] if x == "" else str(x),
                    key=k_year,
                )

                if banda_sel and mes_sel != "" and anio_sel != "":
                    label_mes = f"{meses_nombres[mes_sel]} {anio_sel}"
                    if label_mes not in coleccion_temporal:
                        coleccion_temporal[label_mes] = {
                            "B10": [],
                            "B4": [],
                            "B5": [],
                        }
                        orden_fechas[label_mes] = datetime(
                            int(anio_sel), int(mes_sel), 1
                        )
                    coleccion_temporal[label_mes][banda_sel].append(archivo)
                else:
                    archivos_incompletos += 1

        if archivos_incompletos > 0:
            st.sidebar.caption(f"{archivos_incompletos} {t['pending_tifs']}")

    st.sidebar.subheader(t["stations_header"])
    archivo_excel = st.sidebar.file_uploader(
        t["stations_uploader"],
        type=["xlsx", "xls", "csv"],
        key="up_stations_table",
    )

    df_estaciones = None
    firma_columnas_est = None
    if archivo_excel:
        try:
            if archivo_excel.name.endswith(".csv"):
                df_raw = pd.read_csv(archivo_excel)
            else:
                df_raw = pd.read_excel(archivo_excel)
            df_raw.columns = [str(c).strip() for c in df_raw.columns]

            det_cols = detectar_columnas_estaciones(df_raw, gdf_mascara)
            opciones_cols = [""] + list(df_raw.columns)
            fmt_col = lambda x: t["select_placeholder"] if x == "" else x

            file_sig = f"{archivo_excel.name}_{archivo_excel.size}"

            with st.sidebar.expander(t["col_mapping_title"], expanded=True):
                sel_id = st.selectbox(
                    t["col_id"],
                    opciones_cols,
                    index=opciones_cols.index(det_cols["id"])
                    if det_cols["id"] in opciones_cols
                    else 0,
                    format_func=fmt_col,
                    key=f"map_id_{file_sig}",
                )
                c_xy1, c_xy2 = st.columns(2)
                sel_lon = c_xy1.selectbox(
                    t["col_lon"],
                    opciones_cols,
                    index=opciones_cols.index(det_cols["lon"])
                    if det_cols["lon"] in opciones_cols
                    else 0,
                    format_func=fmt_col,
                    key=f"map_lon_{file_sig}",
                )
                sel_lat = c_xy2.selectbox(
                    t["col_lat"],
                    opciones_cols,
                    index=opciones_cols.index(det_cols["lat"])
                    if det_cols["lat"] in opciones_cols
                    else 0,
                    format_func=fmt_col,
                    key=f"map_lat_{file_sig}",
                )
                c_tp1, c_tp2 = st.columns(2)
                sel_temp = c_tp1.selectbox(
                    t["col_temp"],
                    opciones_cols,
                    index=opciones_cols.index(det_cols["temp"])
                    if det_cols["temp"] in opciones_cols
                    else 0,
                    format_func=fmt_col,
                    key=f"map_temp_{file_sig}",
                )
                sel_prec = c_tp2.selectbox(
                    t["col_prec"],
                    opciones_cols,
                    index=opciones_cols.index(det_cols["prec"])
                    if det_cols["prec"] in opciones_cols
                    else 0,
                    format_func=fmt_col,
                    key=f"map_prec_{file_sig}",
                )

            if sel_lon and sel_lat and sel_temp:
                df_est = pd.DataFrame()
                if sel_id:
                    df_est["ID Estación"] = df_raw[sel_id].astype(str).str.strip()
                else:
                    df_est["ID Estación"] = [
                        f"{t['auto_id_prefix']} {i + 1}" for i in range(len(df_raw))
                    ]

                df_est["Longitud"] = pd.to_numeric(df_raw[sel_lon], errors="coerce")
                df_est["Latitud"] = pd.to_numeric(df_raw[sel_lat], errors="coerce")
                df_est["Temperatura"] = pd.to_numeric(
                    df_raw[sel_temp], errors="coerce"
                )
                if sel_prec:
                    df_est["Precipitación"] = pd.to_numeric(
                        df_raw[sel_prec], errors="coerce"
                    ).fillna(0.0)
                else:
                    df_est["Precipitación"] = 0.0

                df_est = df_est.dropna(
                    subset=["Longitud", "Latitud", "Temperatura"]
                ).reset_index(drop=True)

                if not df_est.empty and (
                    df_est["Longitud"].abs().max() > 180.0
                    or df_est["Latitud"].abs().max() > 90.0
                ):
                    crs_origen = crs_original_shp
                    if crs_origen is None or crs_origen.to_epsg() == 4326:
                        if gdf_mascara is not None:
                            crs_origen = gdf_mascara.estimate_utm_crs()
                    if crs_origen is not None:
                        transf_utm = Transformer.from_crs(
                            crs_origen, "EPSG:4326", always_xy=True
                        )
                        lon_deg, lat_deg = transf_utm.transform(
                            df_est["Longitud"].to_numpy(),
                            df_est["Latitud"].to_numpy(),
                        )
                        df_est["Longitud"] = lon_deg
                        df_est["Latitud"] = lat_deg

                df_estaciones = df_est
                firma_columnas_est = (
                    file_sig,
                    sel_id,
                    sel_lon,
                    sel_lat,
                    sel_temp,
                    sel_prec,
                    len(df_estaciones),
                )
                st.sidebar.success(
                    f"{t['stations_ready']} ({len(df_estaciones)})."
                )
            else:
                st.sidebar.info(t["stations_missing_cols"])
        except Exception:
            df_estaciones = None
            st.sidebar.error(t["generic_error"])

    def inicializar_estado_meteorologico(df, firma):
        temp_default = df["Temperatura"].astype(float).tolist()
        prec_default = df["Precipitación"].astype(float).tolist()

        if (
            "valores_aplicados" not in st.session_state
            or st.session_state.get("firma_estaciones") != firma
        ):
            st.session_state["valores_aplicados"] = {
                "temp": temp_default,
                "prec": prec_default,
            }
            st.session_state["firma_estaciones"] = firma

        if "potencia_idw" not in st.session_state:
            st.session_state["potencia_idw"] = 2.0

    if df_estaciones is not None and not df_estaciones.empty:
        inicializar_estado_meteorologico(df_estaciones, firma_columnas_est)

    st.sidebar.title(t["control_panel"])
    modo_app = st.sidebar.radio(
        t["select_workspace"],
        [t["mode_sat"], t["mode_air"]],
        key="workspace_mode_radio",
    )

    res_guardado_actual = st.session_state.get("resultado_mapa")
    etiqueta_badge_superior = (
        res_guardado_actual["shapefile_activo"]
        if res_guardado_actual and res_guardado_actual.get("shapefile_activo")
        else t["status_no_map"]
    )

    st.markdown(
        f'<div class="win-titlebar">'
        f'<div class="win-titlebar-left">'
        f'<span class="win-titlebar-main">{t["app_short"]}</span>'
        f'<span class="win-titlebar-sub">{t["app_full"]}</span>'
        f"</div>"
        f'<span class="win-titlebar-right">{etiqueta_badge_superior}</span>'
        f"</div>",
        unsafe_allow_html=True,
    )

    if modo_app == t["mode_air"]:
        if df_estaciones is None or df_estaciones.empty or gdf_mascara is None:
            mostrar_tarjeta_inicio(t["air_missing_files"])
        else:
            st.sidebar.subheader(t["met_settings"])
            variable_sel = st.sidebar.selectbox(
                t["var_interpolate"], [t["var_temp"], t["var_prec"]]
            )
            clave_var = "temp" if variable_sel == t["var_temp"] else "prec"

            aplicar_desde_form = False
            with st.sidebar.expander(t["edit_values"], expanded=False):
                with st.form(key="form_estaciones"):
                    valores_dinamicos = []
                    valores_base = st.session_state["valores_aplicados"][clave_var]
                    for idx, row in df_estaciones.iterrows():
                        step_val = 0.1 if clave_var == "temp" else 1.0
                        val = st.number_input(
                            f"{row['ID Estación']}:",
                            value=float(valores_base[idx]),
                            step=step_val,
                        )
                        valores_dinamicos.append(val)
                    pot_form = st.slider(
                        t["idw_power"],
                        1.0,
                        5.0,
                        float(st.session_state["potencia_idw"]),
                        0.5,
                    )
                    if st.form_submit_button(t["apply_changes"]):
                        st.session_state["valores_aplicados"][clave_var] = (
                            valores_dinamicos
                        )
                        st.session_state["potencia_idw"] = pot_form
                        aplicar_desde_form = True

            st.sidebar.subheader(t["map_design"])
            mapa_base_idw = st.sidebar.selectbox(
                t["base_map"],
                [
                    t["bm_streets"],
                    t["bm_sat"],
                    t["bm_canvas"],
                    t["bm_none"],
                ],
            )
            mostrar_grid_idw = st.sidebar.checkbox(t["show_grid"], value=True)
            alpha_idw = st.sidebar.slider(t["transparency"], 0.1, 1.0, 0.85)

            clic_generar_air = st.sidebar.button(
                t["generate_btn"],
                type="primary",
                key="btn_gen_air",
                use_container_width=True,
            )

            firma_actual_air = (
                "AIR",
                lang,
                nombre_shp_seleccionado,
                firma_columnas_est,
                clave_var,
                tuple(st.session_state["valores_aplicados"][clave_var]),
                float(st.session_state["potencia_idw"]),
                mapa_base_idw,
                mostrar_grid_idw,
                alpha_idw,
            )

            if clic_generar_air or aplicar_desde_form:
                pantalla_carga = mostrar_pantalla_carga(t["interpolating"])
                try:
                    lons = df_estaciones["Longitud"].to_numpy(dtype=float)
                    lats = df_estaciones["Latitud"].to_numpy(dtype=float)
                    vals = np.asarray(
                        st.session_state["valores_aplicados"][clave_var], dtype=float
                    )

                    bminx, bminy, bmaxx, bmaxy = gdf_mascara.total_bounds
                    pad_r = max(bmaxx - bminx, bmaxy - bminy) * 0.02
                    r_minx, r_maxx = bminx - pad_r, bmaxx + pad_r
                    r_miny, r_maxy = bminy - pad_r, bmaxy + pad_r

                    grid_res = 350
                    gx, gy = np.meshgrid(
                        np.linspace(r_minx, r_maxx, grid_res),
                        np.linspace(r_miny, r_maxy, grid_res),
                    )

                    dist = np.sqrt(
                        (gx[..., np.newaxis] - lons) ** 2
                        + (gy[..., np.newaxis] - lats) ** 2
                    )
                    dist[dist == 0] = 1e-10
                    pesos = 1.0 / (dist ** st.session_state["potencia_idw"])
                    raster_idw = np.sum(pesos * vals, axis=-1) / np.sum(
                        pesos, axis=-1
                    )

                    try:
                        from shapely import contains_xy

                        mask_geom = contains_xy(
                            unary_union(gdf_mascara.geometry), gx, gy
                        )
                    except Exception:
                        from shapely.vectorized import contains

                        mask_geom = contains(
                            unary_union(gdf_mascara.geometry), gx, gy
                        )

                    raster_idw[~mask_geom] = np.nan

                    colores_idw = (
                        [
                            "#228B22",
                            "#7CFC00",
                            "#FFFF00",
                            "#FFA500",
                            "#FF4500",
                            "#B22222",
                            "#800000",
                        ]
                        if clave_var == "temp"
                        else ["#f7fbff", "#9ecae1", "#2171b5", "#08306b"]
                    )
                    cmap_idw = LinearSegmentedColormap.from_list(
                        "custom", colores_idw
                    )

                    titulo_idw_mapa = (
                        t["title_idw_temp"]
                        if clave_var == "temp"
                        else t["title_idw_prec"]
                    )
                    etiqueta_cbar_idw = (
                        "Ta (°C)" if clave_var == "temp" else "Pp (mm)"
                    )

                    datos_render_air = {
                        "tipo": "AIR",
                        "gdf_capa": gdf_mascara,
                        "crs_mapa": gdf_mascara.crs,
                        "raster_idw": raster_idw,
                        "extent_raster": (r_minx, r_maxx, r_miny, r_maxy),
                        "cmap": cmap_idw,
                        "alpha": alpha_idw,
                        "lons": lons,
                        "lats": lats,
                        "vals": vals,
                        "ids_estaciones": df_estaciones["ID Estación"].tolist(),
                        "mapa_base": mapa_base_idw,
                        "bm_none": t["bm_none"],
                        "bm_streets": t["bm_streets"],
                        "bm_sat": t["bm_sat"],
                        "mostrar_grid": mostrar_grid_idw,
                        "titulo_mapa": titulo_idw_mapa,
                        "etiqueta_cbar": etiqueta_cbar_idw,
                    }

                    zoom_inicial = 1.0
                    fig = construir_figura_desde_datos(
                        datos_render_air, zoom_inicial
                    )

                    unidad_idw = "°C" if clave_var == "temp" else "mm"
                    filas_stats = [
                        (t["stat_layer"], variable_sel),
                        (t["stat_boundary"], nombre_shp_seleccionado),
                        (t["stat_min"], f"{np.nanmin(raster_idw):.3f} {unidad_idw}"),
                        (t["stat_mean"], f"{np.nanmean(raster_idw):.3f} {unidad_idw}"),
                        (t["stat_max"], f"{np.nanmax(raster_idw):.3f} {unidad_idw}"),
                        (t["stat_std"], f"{np.nanstd(raster_idw):.3f} {unidad_idw}"),
                    ]
                    nombre_base = (
                        "IDW_Air_Temperature_Ta"
                        if clave_var == "temp"
                        else "IDW_Precipitation_Pp"
                    )

                    preview_png, _, _ = generar_bytes_figura(fig, "PNG", 140)
                    anterior = st.session_state.get("resultado_mapa")
                    if anterior is not None and anterior.get("fig") is not None:
                        plt.close(anterior["fig"])

                    st.session_state["resultado_mapa"] = {
                        "modo": "AIR",
                        "firma": firma_actual_air,
                        "shapefile_activo": nombre_shp_seleccionado,
                        "zoom_factor": zoom_inicial,
                        "datos_render": datos_render_air,
                        "fig": fig,
                        "preview_png": preview_png,
                        "filas_stats": filas_stats,
                        "nombre_base": nombre_base,
                        "key_prefix": f"idw_{clave_var}",
                        "exports_cache": {},
                    }
                    st.rerun()
                except Exception:
                    st.error(t["generic_error"])
                finally:
                    pantalla_carga.empty()

            res_air = st.session_state.get("resultado_mapa")
            if res_air is None or res_air.get("modo") != "AIR":
                mostrar_tarjeta_inicio(t["click_to_generate"])
            else:
                if res_air.get("firma") != firma_actual_air:
                    st.caption(t["outdated_notice"])
                renderizar_resultado_guardado(res_air)

    elif modo_app == t["mode_sat"]:
        if not archivos_tif or gdf_mascara is None:
            mostrar_tarjeta_inicio(t["sat_missing_files"])
        else:
            if not coleccion_temporal:
                mostrar_tarjeta_inicio(t["no_complete_periods"])
            else:
                meses_disponibles = sorted(
                    coleccion_temporal.keys(),
                    key=lambda x: orden_fechas.get(x, datetime(1900, 1, 1)),
                )

                st.sidebar.subheader(t["period"])
                meses_seleccionados = st.sidebar.multiselect(
                    t["months_process"], meses_disponibles, default=meses_disponibles
                )

                periodos_b10 = [
                    m
                    for m in meses_seleccionados
                    if len(coleccion_temporal[m]["B10"]) > 0
                ]
                periodos_b4 = [
                    m
                    for m in meses_seleccionados
                    if len(coleccion_temporal[m]["B4"]) > 0
                ]
                periodos_b5 = [
                    m
                    for m in meses_seleccionados
                    if len(coleccion_temporal[m]["B5"]) > 0
                ]
                periodos_ndvi = sorted(
                    set(periodos_b4) | set(periodos_b5),
                    key=lambda x: orden_fechas.get(x, datetime(1900, 1, 1)),
                )

                tiene_b10 = len(periodos_b10) > 0
                tiene_b4 = len(periodos_b4) > 0
                tiene_b5 = len(periodos_b5) > 0

                mapas_disponibles = []
                if tiene_b10:
                    mapas_disponibles.append(t["map_lst"])
                    if df_estaciones is not None and not df_estaciones.empty:
                        mapas_disponibles.append(t["map_std"])
                    mapas_disponibles.append(t["map_utfvi"])
                if tiene_b4 and tiene_b5:
                    mapas_disponibles.append(t["map_ndvi"])
                if tiene_b10 and tiene_b4 and tiene_b5:
                    mapas_disponibles.append(t["map_utei"])

                if not mapas_disponibles:
                    st.error(t["missing_bands_err"])
                else:
                    st.sidebar.subheader(t["map_config"])
                    mapa_seleccionado = st.sidebar.selectbox(
                        t["choose_analysis"], mapas_disponibles
                    )

                    if tiene_b10 and (
                        df_estaciones is None or df_estaciones.empty
                    ):
                        st.sidebar.caption(t["std_hint"])

                    usar_umbrales_fijos = False
                    cortes_lst_fijos = [28.0, 33.0, 38.0]
                    cortes_ndvi_fijos = [0.10, 0.25, 0.45]

                    if mapa_seleccionado.startswith("UTEI"):
                        with st.sidebar.expander(
                            t["utei_thresholds"], expanded=False
                        ):
                            usar_umbrales_fijos = st.checkbox(
                                t["use_fixed_thresh"], value=False
                            )
                            if usar_umbrales_fijos:
                                st.caption(t["lst_breaks"])
                                c1, c2, c3 = st.columns(3)
                                t1 = c1.number_input("T1", value=28.0, step=0.5)
                                t2 = c2.number_input("T2", value=33.0, step=0.5)
                                t3 = c3.number_input("T3", value=38.0, step=0.5)
                                cortes_lst_fijos = sorted([t1, t2, t3])

                                st.caption(t["ndvi_breaks"])
                                n1, n2, n3 = st.columns(3)
                                v1 = n1.number_input("N1", value=0.10, step=0.05)
                                v2 = n2.number_input("N2", value=0.25, step=0.05)
                                v3 = n3.number_input("N3", value=0.45, step=0.05)
                                cortes_ndvi_fijos = sorted([v1, v2, v3])
                            else:
                                st.caption(t["auto_intervals"])

                    mapa_base_sat = st.sidebar.selectbox(
                        t["contextily_layer"],
                        [t["bm_none"], t["bm_streets"], t["bm_sat"]],
                    )
                    mostrar_grid_sat = st.sidebar.checkbox(
                        t["show_grid"], value=True
                    )
                    alpha_sat = st.sidebar.slider(
                        t["raster_transparency"], 0.1, 1.0, 0.85
                    )

                    clic_generar_sat = st.sidebar.button(
                        t["generate_btn"],
                        type="primary",
                        key="btn_gen_sat",
                        use_container_width=True,
                    )

                    def extraer_mascara(uploaded_tif, gdf):
                        with rasterio.io.MemoryFile(
                            uploaded_tif.getvalue()
                        ) as memfile:
                            with memfile.open() as src:
                                crs_str = (
                                    src.crs.to_string() if src.crs else "EPSG:32612"
                                )
                                gdf_align = (
                                    gdf.to_crs(crs_str)
                                    if str(gdf.crs) != crs_str
                                    else gdf
                                )
                                nd_val = src.nodata if src.nodata is not None else 0
                                out_img, out_trans = mask(
                                    src,
                                    gdf_align.geometry.values,
                                    crop=True,
                                    nodata=nd_val,
                                )
                                bnds = rasterio.transform.array_bounds(
                                    out_img.shape[1], out_img.shape[2], out_trans
                                )
                                nodata_orig = src.nodata
                        arr = out_img[0].astype(np.float64)
                        if nodata_orig is not None and not np.isnan(nodata_orig):
                            arr[arr == nodata_orig] = np.nan
                        elif np.nanmax(arr) > 1000.0:
                            arr[arr == 0] = np.nan
                        return arr, bnds, crs_str

                    firma_archivos_sat = tuple(
                        (
                            m,
                            tuple(f.name for f in coleccion_temporal[m]["B10"]),
                            tuple(f.name for f in coleccion_temporal[m]["B4"]),
                            tuple(f.name for f in coleccion_temporal[m]["B5"]),
                        )
                        for m in meses_seleccionados
                    )
                    firma_actual_sat = (
                        "SAT",
                        lang,
                        nombre_shp_seleccionado,
                        firma_archivos_sat,
                        mapa_seleccionado,
                        usar_umbrales_fijos,
                        tuple(cortes_lst_fijos),
                        tuple(cortes_ndvi_fijos),
                        mapa_base_sat,
                        mostrar_grid_sat,
                        alpha_sat,
                        firma_columnas_est
                        if mapa_seleccionado.startswith("STD")
                        else None,
                    )

                    if clic_generar_sat:
                        pantalla_carga = mostrar_pantalla_carga(
                            t["processing_matrices"]
                        )
                        try:
                            codigo_mapa = mapa_seleccionado.split(" - ")[0]
                            necesita_lst = codigo_mapa in (
                                "LST",
                                "STD",
                                "UTFVI",
                                "UTEI",
                            )
                            necesita_ndvi = codigo_mapa in ("NDVI", "UTEI")

                            archivos_b10 = (
                                [
                                    f
                                    for m in periodos_b10
                                    for f in coleccion_temporal[m]["B10"]
                                ]
                                if necesita_lst
                                else []
                            )
                            archivos_b4 = (
                                [
                                    f
                                    for m in periodos_b4
                                    for f in coleccion_temporal[m]["B4"]
                                ]
                                if necesita_ndvi
                                else []
                            )
                            archivos_b5 = (
                                [
                                    f
                                    for m in periodos_b5
                                    for f in coleccion_temporal[m]["B5"]
                                ]
                                if necesita_ndvi
                                else []
                            )

                            bounds, crs_actual = None, None
                            lst_c, ndvi = None, None

                            if archivos_b10:
                                lst_arrays = []
                                for f in archivos_b10:
                                    arr, bnds, crs = extraer_mascara(f, gdf_mascara)
                                    lst_arrays.append(calibrar_temperatura_c(arr))
                                    bounds, crs_actual = bnds, crs
                                lst_c = np.nanmean(lst_arrays, axis=0)

                            if archivos_b4 and archivos_b5:
                                b4_arrays, b5_arrays = [], []
                                for f in archivos_b4:
                                    arr, bnds, crs = extraer_mascara(f, gdf_mascara)
                                    b4_arrays.append(calibrar_reflectancia(arr))
                                    if bounds is None:
                                        bounds, crs_actual = bnds, crs
                                for f in archivos_b5:
                                    arr, _, _ = extraer_mascara(f, gdf_mascara)
                                    b5_arrays.append(calibrar_reflectancia(arr))

                                b4_arr = np.nanmean(b4_arrays, axis=0)
                                b5_arr = np.nanmean(b5_arrays, axis=0)
                                ndvi = np.clip(
                                    np.where(
                                        (b5_arr + b4_arr) != 0,
                                        (b5_arr - b4_arr) / (b5_arr + b4_arr),
                                        np.nan,
                                    ),
                                    -1.0,
                                    1.0,
                                )

                            cmap_lst_custom = LinearSegmentedColormap.from_list(
                                "lst_arcmap",
                                [
                                    (0.00, "#C5F4E8"),
                                    (0.18, "#52A855"),
                                    (0.38, "#DED431"),
                                    (0.56, "#9C2603"),
                                    (0.74, "#591000"),
                                    (0.88, "#9C8A8F"),
                                    (1.00, "#EBEBEB"),
                                ],
                            )

                            cmap_std_custom = LinearSegmentedColormap.from_list(
                                "std_arcmap",
                                [
                                    "#2446AB",
                                    "#45A5E6",
                                    "#54C229",
                                    "#DBD631",
                                    "#D47622",
                                    "#B8211A",
                                ],
                            )

                            cmap_ndvi_custom = LinearSegmentedColormap.from_list(
                                "ndvi_arcmap",
                                [
                                    "#5E2308",
                                    "#9E6E2B",
                                    "#DBD672",
                                    "#698C2E",
                                    "#1F4D10",
                                ],
                            )

                            periodos_usados_mapa = []
                            filas_periodo_extra = []
                            cmap = None

                            if codigo_mapa == "LST":
                                matriz_final, cmap, unidad = (
                                    lst_c,
                                    cmap_lst_custom,
                                    "°C",
                                )
                                etiqueta_cbar = "LST (°C)"
                                titulo_completo_mapa = t["title_lst"]
                                periodos_usados_mapa = periodos_b10

                            elif codigo_mapa == "STD":
                                temps = np.asarray(
                                    st.session_state["valores_aplicados"]["temp"],
                                    dtype=float,
                                )
                                lons = df_estaciones["Longitud"].to_numpy(dtype=float)
                                lats = df_estaciones["Latitud"].to_numpy(dtype=float)

                                transf = Transformer.from_crs(
                                    "EPSG:4326", crs_actual, always_xy=True
                                )
                                x_est, y_est = transf.transform(lons, lats)

                                filas, columnas = lst_c.shape
                                x_grid = np.linspace(bounds[0], bounds[2], columnas)
                                y_grid = np.linspace(bounds[3], bounds[1], filas)
                                X, Y = np.meshgrid(x_grid, y_grid)

                                X_flat, Y_flat = X.flatten(), Y.flatten()
                                dx = x_est[:, np.newaxis] - X_flat[np.newaxis, :]
                                dy = y_est[:, np.newaxis] - Y_flat[np.newaxis, :]
                                dist = np.sqrt(dx**2 + dy**2)
                                dist[dist == 0] = 1e-10

                                pesos = 1.0 / (
                                    dist ** st.session_state["potencia_idw"]
                                )
                                Ta_flat = np.sum(
                                    pesos * temps[:, np.newaxis], axis=0
                                ) / np.sum(pesos, axis=0)
                                Ta_interpolada = Ta_flat.reshape(filas, columnas)

                                matriz_final = lst_c - Ta_interpolada
                                cmap, unidad = cmap_std_custom, "Δ°C"
                                etiqueta_cbar = "STD (Δ°C)"
                                titulo_completo_mapa = t["title_std"]
                                periodos_usados_mapa = periodos_b10

                            elif codigo_mapa == "UTFVI":
                                lst_mean = np.nanmean(lst_c)
                                matriz_final, cmap, unidad = (
                                    (lst_c - lst_mean) / lst_mean,
                                    "RdYlBu_r",
                                    t["unit_index"],
                                )
                                etiqueta_cbar = "UTFVI"
                                titulo_completo_mapa = t["title_utfvi"]
                                periodos_usados_mapa = periodos_b10

                            elif codigo_mapa == "NDVI":
                                matriz_final, cmap, unidad = (
                                    ndvi,
                                    cmap_ndvi_custom,
                                    "NDVI",
                                )
                                etiqueta_cbar = "NDVI"
                                titulo_completo_mapa = t["title_ndvi"]
                                periodos_usados_mapa = periodos_ndvi

                            elif codigo_mapa == "UTEI":
                                if usar_umbrales_fijos:
                                    cortes_lst = cortes_lst_fijos
                                    cortes_ndvi = cortes_ndvi_fijos
                                else:
                                    cortes_lst = np.linspace(
                                        np.nanmin(lst_c), np.nanmax(lst_c), 5
                                    )[1:-1]
                                    cortes_ndvi = np.linspace(
                                        np.nanmin(ndvi), np.nanmax(ndvi), 5
                                    )[1:-1]

                                lst_r = np.where(
                                    np.isnan(lst_c),
                                    np.nan,
                                    np.digitize(lst_c, cortes_lst) + 1,
                                )
                                ndvi_clase = np.digitize(ndvi, cortes_ndvi) + 1
                                ndvi_r = np.where(
                                    np.isnan(ndvi), np.nan, 5.0 - ndvi_clase
                                )

                                suma_utei = lst_r + ndvi_r

                                utei_final = np.full(suma_utei.shape, np.nan)
                                utei_final[suma_utei <= 3] = 1
                                utei_final[suma_utei == 4] = 2
                                utei_final[(suma_utei >= 5) & (suma_utei <= 6)] = 3
                                utei_final[suma_utei >= 7] = 4

                                matriz_final = utei_final
                                unidad = t["unit_category"]
                                etiqueta_cbar = "UTEI"
                                titulo_completo_mapa = t["title_utei"]
                                periodos_usados_mapa = sorted(
                                    set(periodos_b10) | set(periodos_ndvi),
                                    key=lambda x: orden_fechas.get(
                                        x, datetime(1900, 1, 1)
                                    ),
                                )
                                if set(periodos_b10) != set(periodos_ndvi):
                                    filas_periodo_extra = [
                                        (
                                            t["stat_period_lst"],
                                            formatear_lista_periodos(
                                                periodos_b10, orden_fechas
                                            ),
                                        ),
                                        (
                                            t["stat_period_ndvi"],
                                            formatear_lista_periodos(
                                                periodos_ndvi, orden_fechas
                                            ),
                                        ),
                                    ]

                            if np.all(np.isnan(matriz_final)):
                                st.warning(t["extent_mismatch"])
                            else:
                                gdf_align = gdf_mascara.to_crs(crs_actual)
                                extent = [bounds[0], bounds[2], bounds[1], bounds[3]]
                                etiqueta_periodo = formatear_lista_periodos(
                                    periodos_usados_mapa, orden_fechas
                                )

                                utei_pcts = []
                                vmin_sat, vmax_sat = None, None
                                if codigo_mapa == "UTEI":
                                    total_validos = np.sum(~np.isnan(matriz_final))
                                    for idx_cat, etq_cat in enumerate(
                                        t["utei_labels"], start=1
                                    ):
                                        conteo = np.sum(matriz_final == idx_cat)
                                        pct = (
                                            (conteo / total_validos * 100)
                                            if total_validos > 0
                                            else 0.0
                                        )
                                        utei_pcts.append((etq_cat, f"{pct:.1f}%"))
                                else:
                                    vmin_sat = float(np.nanmin(matriz_final))
                                    vmax_sat = float(np.nanmax(matriz_final))

                                datos_render_sat = {
                                    "tipo": "SAT",
                                    "codigo_mapa": codigo_mapa,
                                    "gdf_capa": gdf_align,
                                    "crs_mapa": crs_actual,
                                    "matriz_final": matriz_final,
                                    "extent_raster": extent,
                                    "cmap": cmap,
                                    "vmin": vmin_sat,
                                    "vmax": vmax_sat,
                                    "alpha": alpha_sat,
                                    "utei_pcts": utei_pcts,
                                    "utei_legend_title": t["utei_legend_title"],
                                    "etiqueta_cbar": etiqueta_cbar,
                                    "titulo_completo_mapa": titulo_completo_mapa,
                                    "etiqueta_periodo": etiqueta_periodo,
                                    "mapa_base": mapa_base_sat,
                                    "bm_none": t["bm_none"],
                                    "bm_streets": t["bm_streets"],
                                    "mostrar_grid": mostrar_grid_sat,
                                }

                                zoom_inicial = 1.0
                                fig = construir_figura_desde_datos(
                                    datos_render_sat, zoom_inicial
                                )

                                if codigo_mapa == "UTEI":
                                    filas_stats = (
                                        [
                                            (t["stat_layer"], codigo_mapa),
                                            (
                                                t["stat_boundary"],
                                                nombre_shp_seleccionado,
                                            ),
                                            (t["stat_period"], etiqueta_periodo),
                                        ]
                                        + filas_periodo_extra
                                        + utei_pcts
                                    )
                                else:
                                    filas_stats = [
                                        (t["stat_layer"], codigo_mapa),
                                        (
                                            t["stat_boundary"],
                                            nombre_shp_seleccionado,
                                        ),
                                        (t["stat_period"], etiqueta_periodo),
                                        (t["stat_unit"], unidad),
                                        (
                                            t["stat_min"],
                                            f"{np.nanmin(matriz_final):.3f}",
                                        ),
                                        (
                                            t["stat_mean"],
                                            f"{np.nanmean(matriz_final):.3f}",
                                        ),
                                        (
                                            t["stat_max"],
                                            f"{np.nanmax(matriz_final):.3f}",
                                        ),
                                        (
                                            t["stat_std"],
                                            f"{np.nanstd(matriz_final):.3f}",
                                        ),
                                    ]

                                sufijo_periodo = (
                                    periodos_usados_mapa[0].replace(" ", "_")
                                    if len(periodos_usados_mapa) == 1
                                    else "MultiPeriod"
                                )
                                nombre_base = f"{codigo_mapa}_{sufijo_periodo}"

                                preview_png, _, _ = generar_bytes_figura(
                                    fig, "PNG", 140
                                )
                                anterior = st.session_state.get("resultado_mapa")
                                if (
                                    anterior is not None
                                    and anterior.get("fig") is not None
                                ):
                                    plt.close(anterior["fig"])

                                st.session_state["resultado_mapa"] = {
                                    "modo": "SAT",
                                    "firma": firma_actual_sat,
                                    "shapefile_activo": nombre_shp_seleccionado,
                                    "zoom_factor": zoom_inicial,
                                    "datos_render": datos_render_sat,
                                    "fig": fig,
                                    "preview_png": preview_png,
                                    "filas_stats": filas_stats,
                                    "nombre_base": nombre_base,
                                    "key_prefix": f"sat_{codigo_mapa}",
                                    "exports_cache": {},
                                }
                                st.rerun()
                        except Exception:
                            st.error(t["generic_error"])
                        finally:
                            pantalla_carga.empty()

                    res_sat = st.session_state.get("resultado_mapa")
                    if res_sat is None or res_sat.get("modo") != "SAT":
                        mostrar_tarjeta_inicio(t["click_to_generate"])
                    else:
                        if res_sat.get("firma") != firma_actual_sat:
                            st.caption(t["outdated_notice"])
                        renderizar_resultado_guardado(res_sat)

    st.markdown(
        f'<div class="win-statusbar">'
        f"<span>{t['status_ready']} &nbsp;|&nbsp; {modo_app}</span>"
        f"<span>CRS: WGS 84 (EPSG:4326) &nbsp;|&nbsp; {etiqueta_badge_superior}</span>"
        f"</div>",
        unsafe_allow_html=True,
    )


def iniciar_aplicacion_escritorio():
    PUERTO_CONTROL = 47291
    TITULO_VENTANA = (
        "SIMAGEO-AC - Sistema Integral de Modelación y Análisis Geoespacial Ambiental y Climático"
    )

    socket_control = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        socket_control.bind(("127.0.0.1", PUERTO_CONTROL))
        socket_control.listen(5)
    except OSError:
        try:
            with socket.create_connection(("127.0.0.1", PUERTO_CONTROL), timeout=2) as s:
                s.sendall(b"SHOW")
        except Exception:
            pass
        sys.exit(0)

    try:
        import pystray
        import webview
        from PIL import Image, ImageDraw
    except ImportError:
        socket_control.close()
        sys.exit(1)

    salir_app = False
    ventana = None
    icono_bandeja = None
    ventana_mostrada = False

    def obtener_puerto_libre(puerto_base=8501):
        for puerto in range(puerto_base, puerto_base + 50):
            if puerto == PUERTO_CONTROL:
                continue
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                if s.connect_ex(("127.0.0.1", puerto)) != 0:
                    return puerto
        return puerto_base

    def crear_icono():
        if getattr(sys, "frozen", False):
            carpeta = os.path.dirname(sys.executable)
        else:
            carpeta = os.path.dirname(os.path.abspath(__file__))
        ruta_ico = os.path.join(carpeta, "icono.ico")
        if os.path.exists(ruta_ico):
            return Image.open(ruta_ico)

        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.ellipse((4, 4, 60, 60), fill="#0078D4", outline="#ffffff", width=3)
        draw.ellipse((18, 18, 46, 46), fill="#2ca02c")
        return img

    def esperar_servidor(url, timeout=45):
        inicio = time.time()
        while time.time() - inicio < timeout:
            try:
                urllib.request.urlopen(url)
                return True
            except Exception:
                time.sleep(0.35)
        return False

    def mostrar_y_maximizar_ventana(icon=None, item=None):
        nonlocal ventana_mostrada
        ventana_mostrada = True
        if ventana is not None:
            try:
                ventana.show()
                ventana.restore()
                ventana.maximize()
            except Exception:
                pass

        if os.name == "nt":
            try:
                user32 = ctypes.windll.user32
                kernel32 = ctypes.windll.kernel32
                hwnd = user32.FindWindowW(None, TITULO_VENTANA)
                if hwnd:
                    fg_hwnd = user32.GetForegroundWindow()
                    fg_tid = user32.GetWindowThreadProcessId(fg_hwnd, None)
                    cur_tid = kernel32.GetCurrentThreadId()
                    if fg_tid != cur_tid:
                        user32.AttachThreadInput(fg_tid, cur_tid, True)
                    user32.ShowWindow(hwnd, 9)
                    user32.ShowWindow(hwnd, 3)
                    user32.BringWindowToTop(hwnd)
                    user32.SetForegroundWindow(hwnd)
                    if fg_tid != cur_tid:
                        user32.AttachThreadInput(fg_tid, cur_tid, False)
            except Exception:
                pass

    def escuchar_nuevas_instancias():
        while not salir_app:
            try:
                conn, _ = socket_control.accept()
                with conn:
                    datos = conn.recv(64)
                    if b"SHOW" in datos:
                        mostrar_y_maximizar_ventana()
            except OSError:
                break
            except Exception:
                pass

    def salir_completamente(icon=None, item=None):
        nonlocal salir_app
        salir_app = True
        try:
            socket_control.close()
        except Exception:
            pass
        if icono_bandeja is not None:
            icono_bandeja.stop()
        if ventana is not None:
            ventana.destroy()

    def al_cerrar_ventana():
        if not salir_app:
            ventana.hide()
            return False
        return True

    def iniciar_bandeja():
        nonlocal icono_bandeja
        menu = pystray.Menu(
            pystray.MenuItem("Salir", salir_completamente),
        )
        icono_bandeja = pystray.Icon(
            "SIMAGEO-AC",
            crear_icono(),
            "SIMAGEO-AC",
            menu,
        )
        icono_bandeja.run()

    ruta_actual = os.path.abspath(__file__)
    puerto = str(obtener_puerto_libre(8501))
    url = f"http://127.0.0.1:{puerto}"

    env = os.environ.copy()
    env["APP_MAESTRA_WORKER"] = "1"
    env["APP_MAESTRA_PORT"] = puerto

    streamlit_args = [
        "--server.port",
        puerto,
        "--server.address",
        "127.0.0.1",
        "--server.headless",
        "true",
        "--browser.gatherUsageStats",
        "false",
        "--client.toolbarMode",
        "minimal",
        "--client.showErrorDetails",
        "none",
        "--theme.base",
        "dark",
        "--theme.primaryColor",
        "#0078D4",
        "--theme.backgroundColor",
        "#1E1E1E",
        "--theme.secondaryBackgroundColor",
        "#252526",
        "--theme.textColor",
        "#F0F0F0",
    ]

    if getattr(sys, "frozen", False):
        comando = [sys.executable] + streamlit_args
    else:
        comando = [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            ruta_actual,
        ] + streamlit_args

    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    proceso = subprocess.Popen(comando, env=env, creationflags=flags)

    js_limpiar_streamlit = """
    (function() {
        const selectores = [
            '#MainMenu',
            'footer',
            '.stAppDeployButton',
            '.stDeployButton',
            '[data-testid="stMainMenu"]',
            '[data-testid="stStatusWidget"]',
            '.stStatusWidget',
            '[data-testid="stToolbarActions"]',
            '[data-testid="stHeaderActionElements"]',
            '[data-testid="stDecoration"]',
            '[data-testid="stSkipLink"]',
            '.stSkipLink',
            'a[href="#main-content"]'
        ];
        function limpiar() {
            selectores.forEach(sel => {
                document.querySelectorAll(sel).forEach(el => el.remove());
            });
            document.querySelectorAll('a, button').forEach(el => {
                if (el.textContent && el.textContent.trim() === 'Skip to main content') {
                    el.remove();
                }
            });
        }
        limpiar();
        if (!window._simageoObserver) {
            window._simageoObserver = new MutationObserver(limpiar);
            window._simageoObserver.observe(document.body, { childList: true, subtree: true });
        }
        return Boolean(
            document.querySelector('[data-testid="stSidebar"]') &&
            document.querySelector('.win-titlebar') &&
            document.querySelector('.win-statusbar')
        );
    })();
    """

    def cargar_aplicacion_lista():
        if esperar_servidor(url):
            hilo_control = threading.Thread(
                target=escuchar_nuevas_instancias, daemon=True
            )
            hilo_control.start()

            hilo_bandeja = threading.Thread(target=iniciar_bandeja, daemon=True)
            hilo_bandeja.start()

            if ventana is not None:
                ventana.load_url(url)
                inicio_dom = time.time()
                while time.time() - inicio_dom < 25:
                    try:
                        listo = ventana.evaluate_js(js_limpiar_streamlit)
                        if listo:
                            time.sleep(0.55)
                            ventana.evaluate_js(js_limpiar_streamlit)
                            break
                    except Exception:
                        pass
                    time.sleep(0.25)

                if not ventana_mostrada:
                    mostrar_y_maximizar_ventana()

    try:
        ventana = webview.create_window(
            TITULO_VENTANA,
            url="about:blank",
            width=1360,
            height=840,
            hidden=True,
            background_color="#1E1E1E",
        )
        ventana.events.closing += al_cerrar_ventana
        webview.start(cargar_aplicacion_lista)
    finally:
        try:
            socket_control.close()
        except Exception:
            pass
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proceso.pid)],
                creationflags=flags,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            proceso.terminate()
            proceso.wait()


if __name__ == "__main__":
    if ejecutando_en_streamlit():
        if getattr(sys, "frozen", False) and "--server.port" in sys.argv:
            from streamlit.web import cli as stcli

            ruta_worker = os.path.abspath(__file__)
            if not os.path.exists(ruta_worker) and hasattr(sys, "_MEIPASS"):
                ruta_worker = os.path.join(
                    sys._MEIPASS, os.path.basename(ruta_worker)
                )
            sys.argv = ["streamlit", "run", ruta_worker] + sys.argv[1:]
            sys.exit(stcli.main())
        iniciar_interfaz_streamlit()
    else:
        iniciar_aplicacion_escritorio()