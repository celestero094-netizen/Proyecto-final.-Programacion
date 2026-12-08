"""Vista de estadísticas de estilo con Pandas y Plotly."""

import pandas as pd
import plotly.express as px
import streamlit as st

from core import db, ui
from core.constants import COLOR_SWATCHES, PLOTLY_COLORS


def _style_figure(fig, height: int = 320, show_legend: bool = False):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color="#2B2140", size=13),
        margin=dict(l=10, r=10, t=16, b=10),
        height=height,
        showlegend=show_legend,
        colorway=PLOTLY_COLORS,
    )
    fig.update_xaxes(showgrid=False, linecolor="rgba(124,92,255,.18)")
    fig.update_yaxes(gridcolor="rgba(124,92,255,.10)", zeroline=False)
    return fig


def render() -> None:
    ui.show_flash()
    ui.page_header(
        "📊",
        "Estadísticas de estilo",
        "Tu clóset en datos: colores, categorías y prendas favoritas.",
    )

    garments = db.list_garments()
    if not garments:
        st.markdown(
            ui.empty_state(
                "📊",
                "Aún no hay datos que mostrar",
                "Registra prendas y guarda outfits para descubrir tus estadísticas.",
            ),
            unsafe_allow_html=True,
        )
        st.markdown(
            '<a class="fc-cta solid" href="/armario" target="_self">👚 Ir a mi armario</a>',
            unsafe_allow_html=True,
        )
        return

    summary = db.counts_summary()
    usage_df = pd.DataFrame(db.stats_garment_usage())
    tiles = [
        ("👕", summary["garments"], "prendas"),
        ("💫", summary["outfits"], "outfits guardados"),
        ("💖", summary["favorites"], "favoritos"),
        ("🔁", int(usage_df["uses"].sum()), "usos en outfits"),
    ]
    columns = st.columns(4, gap="medium")
    for column, (emoji, value, label) in zip(columns, tiles):
        with column:
            st.markdown(ui.stat_card(emoji, value, label), unsafe_allow_html=True)

    usage_color_rows = db.stats_outfit_color_counts()
    color_df = pd.DataFrame(
        usage_color_rows if usage_color_rows else db.stats_color_counts()
    )
    category_df = pd.DataFrame(db.stats_category_counts())
    style_df = pd.DataFrame(db.stats_style_counts())
    occasion_df = pd.DataFrame(db.stats_occasion_counts())

    col1, col2 = st.columns(2, gap="large")
    with col1:
        ui.section("🎨 Tus colores", "Los tonos que más aparecen en tus looks.")
        color_map = {
            name: COLOR_SWATCHES.get(name, "#FF4D8D") for name in color_df["color"]
        }
        fig = px.bar(
            color_df,
            x="color",
            y="count",
            text="count",
            color="color",
            color_discrete_map=color_map,
        )
        fig.update_traces(textposition="outside", cliponaxis=False)
        st.plotly_chart(_style_figure(fig), width="stretch", theme=None)
        st.caption(
            "Colores de las prendas en tus outfits guardados."
            if usage_color_rows
            else "Colores de las prendas en tu armario (aún no hay outfits guardados)."
        )
    with col2:
        ui.section("👗 Tus categorías", "Qué tipo de prendas dominan tu clóset.")
        fig = px.pie(
            category_df,
            names="category",
            values="count",
            hole=0.55,
            color="category",
            color_discrete_sequence=PLOTLY_COLORS,
        )
        fig.update_traces(
            textinfo="percent",
            hovertemplate="%{label}: %{value}<extra></extra>",
        )
        fig.update_layout(legend=dict(orientation="h", y=-0.12))
        st.plotly_chart(_style_figure(fig, 340, show_legend=True), width="stretch", theme=None)

    col3, col4 = st.columns(2, gap="large")
    with col3:
        ui.section("✨ Tus estilos", "El aesthetic que más repites.")
        fig = px.bar(
            style_df,
            x="style",
            y="count",
            text="count",
            color="style",
            color_discrete_sequence=PLOTLY_COLORS,
        )
        fig.update_traces(textposition="outside", cliponaxis=False)
        st.plotly_chart(_style_figure(fig), width="stretch", theme=None)
    with col4:
        ui.section("🗓️ Outfits por ocasión", "Para qué momentos creas más looks.")
        if occasion_df.empty:
            st.info("Guarda outfits para ver tus ocasiones más frecuentes.")
        else:
            fig = px.bar(
                occasion_df,
                x="occasion",
                y="count",
                text="count",
                color="occasion",
                color_discrete_sequence=PLOTLY_COLORS,
            )
            fig.update_traces(textposition="outside", cliponaxis=False)
            st.plotly_chart(_style_figure(fig), width="stretch", theme=None)

    st.markdown("<hr class='fc-hr'>", unsafe_allow_html=True)
    ui.section(
        "🔁 Prendas más usadas",
        "Se cuentan las veces que cada prenda aparece en un outfit guardado.",
    )
    top_used = usage_df.sort_values(
        ["uses", "name"], ascending=[False, True]
    ).head(8)
    if int(top_used["uses"].sum()) == 0:
        st.info(
            "Aún no hay usos registrados. Cuando guardes outfits, aquí verás "
            "tus prendas más utilizadas."
        )
    else:
        fig = px.bar(
            top_used,
            x="uses",
            y="name",
            orientation="h",
            text="uses",
            color="uses",
            color_continuous_scale=["#FFE3EF", "#FF4D8D", "#7C5CFF"],
        )
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_layout(yaxis=dict(autorange="reversed"), coloraxis_showscale=False)
        st.plotly_chart(_style_figure(fig, 360), width="stretch", theme=None)

    col5, col6 = st.columns(2, gap="large")
    with col5:
        ui.section("🫥 Prendas que casi no usas", "Una pista de lo que podrías reaprovechar.")
        least_used = usage_df.sort_values(
            ["uses", "name"], ascending=[True, True]
        ).head(8)
        table = least_used[["name", "category", "color", "uses"]].rename(
            columns={
                "name": "Prenda",
                "category": "Categoría",
                "color": "Color",
                "uses": "Outfits",
            }
        )
        st.dataframe(table, hide_index=True, width="stretch")
    with col6:
        ui.section("💖 Tus outfits favoritos", "Los looks que más te gustan.")
        favorite_outfits = db.list_outfits(favorites_only=True)
        if not favorite_outfits:
            st.info("Marca outfits como favoritos en el creador para verlos aquí.")
        else:
            favorite_table = pd.DataFrame(favorite_outfits)[
                ["name", "occasion", "style", "item_count"]
            ].rename(
                columns={
                    "name": "Outfit",
                    "occasion": "Ocasión",
                    "style": "Estilo",
                    "item_count": "Piezas",
                }
            )
            st.dataframe(favorite_table, hide_index=True, width="stretch")
