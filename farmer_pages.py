"""Dedicated Farmer Panel pages (Dashboard, ML Modules, Tools, History, Profile, Settings)."""

from datetime import datetime
import html
from typing import Callable, Dict, Any
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import auth
import ml_utils
import translations as tr
import ui_components as ui


def _reset_keys(defaults: Dict[str, Any], clear_state_keys: list) -> None:
    """Callback to reset form fields to defaults and clear displayed prediction state."""
    for k, v in defaults.items():
        st.session_state[k] = v
    for ck in clear_state_keys:
        st.session_state.pop(ck, None)


def _weather_icon(code: Any) -> str:
    """Return a suitable weather emoji icon for a WMO weather code."""
    try:
        c = int(code)
    except (TypeError, ValueError):
        return "🌤️"
    if c == 0:
        return "☀️"
    if c in (1, 2):
        return "⛅"
    if c == 3:
        return "☁️"
    if c in (45, 48):
        return "🌫️"
    if c in (51, 53, 55, 61, 63, 65, 80, 81, 82):
        return "🌧️"
    if c in (71, 73, 75):
        return "❄️"
    if c in (95, 96, 99):
        return "⛈️"
    return "🌤️"


def render_dashboard_page(
    user: Dict[str, Any],
    lang: str,
    on_navigate: Callable[[str], None],
) -> None:
    def T(key: str, **kwargs) -> str:
        return tr.t(key, lang=lang, **kwargs)

    user_name = user["full_name"]
    now_str = datetime.now().strftime("%A, %d %B %Y • %I:%M %p")
    crop_count = ml_utils.get_available_crops_count()
    settings = auth.get_user_settings(user["id"])
    default_city = settings.get("default_city", "Ahmedabad")

    # 1. Hero Welcome Banner
    st.markdown(
        f"""
        <div class="hero-banner">
            <div class="hero-badge">🌿 {html.escape(T('welcome_user', name=user_name))}</div>
            <h1 class="hero-title">{html.escape(T('dash_hero_title'))}</h1>
            <p class="hero-subtitle">{html.escape(T('dash_hero_sub'))}</p>
            <div class="hero-meta">
                <span>📅 {html.escape(T('dash_date_label'))}: {html.escape(now_str)}</span>
                <span>🌱 {html.escape(T('dash_kpi_crops'))}: {crop_count}</span>
                <span>🤖 {html.escape(T('dash_kpi_models'))}: 2</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 2. Modern Live Weather Widget (Full-width balanced card)
    with st.container(border=True):
        w_hdr, w_inp, w_btn = st.columns([1.8, 2.2, 1.0], vertical_alignment="center", gap="small")
        with w_hdr:
            st.markdown(
                f"<div style='font-size:1.1rem; font-weight:800; color:#176B45;'>🌦️ {html.escape(T('dash_weather_overview'))}</div>",
                unsafe_allow_html=True,
            )
        with w_inp:
            dash_city = st.text_input(
                T("dash_weather_city"),
                value=st.session_state.get("dash_city", default_city),
                key="dash_city_input",
                label_visibility="collapsed",
            )
        with w_btn:
            st.markdown('<div class="nav-pill-btn">', unsafe_allow_html=True)
            refresh_w = st.button(f"🔄 {T('dash_weather_btn')}", key="dash_w_btn", type="primary", width="stretch")
            st.markdown("</div>", unsafe_allow_html=True)

        city_changed = dash_city.strip().lower() != st.session_state.get("dash_city", "").strip().lower()
        if refresh_w or city_changed or "dash_weather_cache" not in st.session_state:
            st.session_state["dash_city"] = dash_city.strip()
            with st.spinner("..."):
                st.session_state["dash_weather_cache"] = ml_utils.fetch_live_weather(dash_city)

        w_res = st.session_state.get("dash_weather_cache", {})
        if w_res.get("ok"):
            cond_txt = tr.t_weather_code(w_res.get("weather_code"), lang)
            w_icon = _weather_icon(w_res.get("weather_code"))
            st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)
            wc_city, wc_temp, wc_hum, wc_wind, wc_rain = st.columns(
                [1.5, 1.15, 1.0, 1.05, 1.0], vertical_alignment="center", gap="small"
            )
            with wc_city:
                st.markdown(
                    f"""
                    <div style="display:flex; align-items:center; gap:12px;">
                        <div style="font-size:2.3rem; line-height:1;">{w_icon}</div>
                        <div>
                            <div style="font-size:1.12rem; font-weight:800; color:#162A1F;">{html.escape(w_res['city'])}</div>
                            <div style="font-size:0.85rem; font-weight:600; color:#176B45;">{html.escape(cond_txt)}</div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with wc_temp:
                st.markdown(
                    f"""
                    <div style="background:#F0FAF4; border:1px solid rgba(23,107,69,0.16); border-radius:12px; padding:0.65rem 0.85rem; text-align:center;">
                        <div style="font-size:0.74rem; font-weight:700; color:#52665A; text-transform:uppercase;">{html.escape(T('weather_temp'))}</div>
                        <div style="font-size:1.65rem; font-weight:800; color:#176B45; line-height:1.15;">{w_res['temperature']} °C</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with wc_hum:
                ui.render_kpi_card(f"💧 {T('weather_humidity')}", f"{w_res['humidity']} %")
            with wc_wind:
                ui.render_kpi_card(f"💨 {T('weather_wind')}", f"{w_res['wind_speed']} {T('unit_kmh')}")
            with wc_rain:
                ui.render_kpi_card(f"🌧️ {T('weather_rain')}", f"{w_res.get('rainfall', 0)} {T('unit_mm')}")
        else:
            err_k = w_res.get("error_key", "dash_weather_offline")
            st.warning(T(err_k))

    st.markdown("<div style='height:0.85rem;'></div>", unsafe_allow_html=True)

    # 3. Quick Action Cards (6 Farming Modules)
    st.markdown(f"### {T('dash_modules_heading')}")
    cards = [
        ("🌾", "card_crop_title", "card_crop_desc", "crop"),
        ("🧪", "card_fert_title", "card_fert_desc", "fertilizer"),
        ("🌦️", "card_weather_title", "card_weather_desc", "weather"),
        ("💧", "card_irrig_title", "card_irrig_desc", "irrigation"),
        ("📊", "card_yield_title", "card_yield_desc", "yield"),
        ("💰", "card_cost_title", "card_cost_desc", "cost"),
    ]
    for row_start in range(0, len(cards), 3):
        row_cols = st.columns(3, gap="medium")
        for idx, col in enumerate(row_cols):
            icon, title_k, desc_k, target_page = cards[row_start + idx]
            with col:
                ui.render_feature_card(icon, T(title_k), T(desc_k))
                st.button(
                    f"{T('open_module_btn')} →",
                    key=f"dash_card_btn_{row_start + idx}",
                    type="primary",
                    on_click=on_navigate,
                    args=(target_page,),
                    width="stretch",
                )

    st.markdown("<div style='height:0.9rem;'></div>", unsafe_allow_html=True)

    # 4. Recent Recommendations & Activity Tabs + Useful Farming Information Tabs (2 balanced columns)
    col_hist, col_info = st.columns([1.15, 1], gap="large")

    with col_hist:
        with st.container(border=True):
            t_recs, t_acts = st.tabs([f"🎯 {T('dash_recent_recs')}", f"🕒 {T('dash_recent_activity')}"])
            with t_recs:
                recs = auth.get_recent_activities(user["id"], limit=5, action_types=["act_crop", "act_fert"])
                if not recs:
                    st.info(T("dash_no_recs"))
                else:
                    for rec in recs:
                        st.markdown(
                            f"""
                            <div class="activity-item">
                                <div class="activity-dot"></div>
                                <div>
                                    <div style="font-weight:700; font-size:0.86rem; color:#162A1F;">{html.escape(T(rec['action_type']))}</div>
                                    <div style="font-size:0.81rem; color:#52665A;">{html.escape(rec['details'])} · {html.escape(rec['created_at'])}</div>
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
            with t_acts:
                activities = auth.get_recent_activities(
                    user["id"],
                    limit=5,
                    action_types=["act_weather", "act_irrig", "act_yield", "act_cost"],
                )
                if not activities:
                    st.info(T("dash_no_activity"))
                else:
                    for act in activities:
                        st.markdown(
                            f"""
                            <div class="activity-item">
                                <div class="activity-dot"></div>
                                <div>
                                    <div style="font-weight:700; font-size:0.86rem; color:#162A1F;">{html.escape(T(act['action_type']))}</div>
                                    <div style="font-size:0.81rem; color:#52665A;">{html.escape(act['details'])} · {html.escape(act['created_at'])}</div>
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

            st.button(
                f"📜 {T('nav_history')} →",
                key="dash_goto_hist_btn",
                on_click=on_navigate,
                args=("history",),
                width="stretch",
            )

    with col_info:
        with st.container(border=True):
            t_tips, t_season = st.tabs([f"💡 {T('dash_info_tab2')}", f"🗓️ {T('dash_info_tab1')}"])
            with t_tips:
                for tk in ["tip_1", "tip_2", "tip_3", "tip_4"]:
                    st.markdown(f'<div class="tip-box">{html.escape(T(tk))}</div>', unsafe_allow_html=True)
            with t_season:
                for sk in ["season_kharif", "season_rabi", "season_zaid", "season_perennial"]:
                    st.markdown(f'<div class="tip-box">{html.escape(T(sk))}</div>', unsafe_allow_html=True)


def render_crop_page(user: Dict[str, Any], lang: str) -> None:
    def T(key: str, **kwargs) -> str:
        return tr.t(key, lang=lang, **kwargs)

    ui.render_page_header("🌾", T("crop_page_title"), T("crop_page_sub"))

    model, le = ml_utils.load_crop_model()
    if model is None or le is None:
        st.error(T("err_crop_model_missing"))
        return

    supported_crops = sorted(str(c) for c in le.classes_)
    st.markdown(
        f"""
        <div style="margin-bottom:0.55rem;">
            <span style="background:#E8F5EE; color:#176B45; border:1px solid rgba(23,107,69,0.25); padding:0.35rem 0.9rem; border-radius:999px; font-weight:700; font-size:0.86rem;">
                🌱 {html.escape(T('crop_supported_badge', count=len(supported_crops)))}
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.expander(T("crop_supported_list_title", count=len(supported_crops)), expanded=False):
        chips_html = "".join(
            f'<span style="display:inline-block; background:#F0FAF4; color:#162A1F; border:1px solid rgba(23,107,69,0.18); border-radius:8px; padding:0.32rem 0.7rem; margin:0.22rem; font-size:0.84rem; font-weight:600;">🌿 {html.escape(tr.t_crop(c, lang))}</span>'
            for c in supported_crops
        )
        st.markdown(f"<div style='padding:0.25rem 0;'>{chips_html}</div>", unsafe_allow_html=True)

    defaults = {
        "crop_n": 90.0,
        "crop_p": 42.0,
        "crop_k": 43.0,
        "crop_temp": 22.0,
        "crop_hum": 82.0,
        "crop_ph": 6.5,
        "crop_rain": 210.0,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

    with st.container(border=True):
        st.markdown(f"#### {T('crop_form_title')}")
        with st.form("crop_recommendation_form"):
            c1, c2, c3 = st.columns(3)
            with c1:
                nitrogen = st.number_input(T("lbl_nitrogen"), min_value=0.0, max_value=250.0, step=1.0, key="crop_n")
                temperature = st.number_input(T("lbl_temperature"), min_value=-5.0, max_value=55.0, step=0.5, key="crop_temp")
            with c2:
                phosphorus = st.number_input(T("lbl_phosphorus"), min_value=0.0, max_value=250.0, step=1.0, key="crop_p")
                humidity = st.number_input(T("lbl_humidity"), min_value=0.0, max_value=100.0, step=1.0, key="crop_hum")
            with c3:
                potassium = st.number_input(T("lbl_potassium"), min_value=0.0, max_value=250.0, step=1.0, key="crop_k")
                ph = st.slider(T("lbl_ph"), min_value=3.5, max_value=9.5, step=0.1, key="crop_ph")

            rainfall = st.number_input(T("lbl_rainfall"), min_value=0.0, max_value=500.0, step=1.0, key="crop_rain")

            b1, b2 = st.columns([3, 1], gap="small")
            with b1:
                submitted = st.form_submit_button(T("btn_predict_crop"), type="primary", width="stretch")
            with b2:
                st.form_submit_button(
                    f"↺ {T('btn_reset')}",
                    on_click=_reset_keys,
                    args=(defaults, ["last_crop_result"]),
                    width="stretch",
                )

    if submitted:
        result = ml_utils.predict_crop(nitrogen, phosphorus, potassium, temperature, humidity, ph, rainfall)
        if result is None:
            st.error(T("err_crop_model_missing"))
            return
        result["inputs"] = [nitrogen, phosphorus, potassium, temperature, humidity, ph, rainfall]
        st.session_state["last_crop_result"] = result
        crop_display = tr.t_crop(result["crop"], lang)
        auth.log_activity(user["id"], "act_crop", f"{crop_display} ({result['confidence']:.1f}%)")

    res = st.session_state.get("last_crop_result")
    if res:
        crop_raw = res["crop"]
        crop_display = tr.t_crop(crop_raw, lang)
        confidence = res["confidence"]
        st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)

        res_l, res_r = st.columns([1.2, 1], gap="medium")
        with res_l:
            ui.render_result_card(
                label=T("crop_result_label"),
                value=f"🌱 {crop_display}",
                extra=f"{T('crop_confidence_label')}: {confidence:.1f}%",
            )
        with res_r:
            info = tr.t_crop_info(crop_raw, lang)
            with st.container(border=True):
                st.markdown(f"**📘 {T('crop_info_heading')}**")
                st.markdown(f"- **{T('crop_season_lbl')}:** {info.get('season', '-')}")
                st.markdown(f"- **{T('crop_water_lbl')}:** {info.get('water', '-')}")
                st.markdown(f"- **{T('crop_soil_lbl')}:** {info.get('soil', '-')}")
                st.markdown(f"- **{T('crop_tip_lbl')}:** {info.get('tip', '-')}")

        # Section B: Other Suitable Crops (>= configured probability threshold)
        other_crops = res.get("other_suitable_crops", [])
        threshold_pct = res.get("threshold_pct", ml_utils.DEFAULT_CROP_PROB_THRESHOLD)
        st.markdown(f"#### 🌿 {T('crop_other_heading')}")
        if other_crops:
            st.caption(T("crop_other_sub", threshold=threshold_pct))
            for row_start in range(0, len(other_crops), 3):
                row_items = other_crops[row_start : row_start + 3]
                cols = st.columns(3, gap="medium")
                for col, item in zip(cols, row_items):
                    with col:
                        ui.render_kpi_card(
                            tr.t_crop(item["crop"], lang),
                            f"{item['probability']:.1f}%",
                            T("crop_confidence_label"),
                        )
        else:
            st.info(T("crop_only_one_msg", crop=crop_display, threshold=threshold_pct))

        t_prob, t_inp = st.tabs([f"📊 {T('crop_prob_top_title')}", f"🧪 {T('crop_input_chart_title')}"])
        with t_prob:
            top_probs = sorted(res["probabilities"].items(), key=lambda x: x[1], reverse=True)[:10]
            probs_df = pd.DataFrame([{"Crop": tr.t_crop(k, lang), "Probability": v} for k, v in top_probs])
            fig_prob = px.bar(
                probs_df,
                x="Probability",
                y="Crop",
                orientation="h",
                labels={"Probability": T("lbl_prob"), "Crop": T("lbl_crop_name")},
                color="Probability",
                color_continuous_scale=["#A7F3D0", "#176B45"],
            )
            fig_prob.update_layout(
                yaxis=dict(autorange="reversed"),
                coloraxis_showscale=False,
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="#FFFFFF",
            )
            st.plotly_chart(fig_prob, width="stretch")

        with t_inp:
            inp_vals = res.get("inputs", [nitrogen, phosphorus, potassium, temperature, humidity, ph, rainfall])
            inp_df = pd.DataFrame(
                {
                    "Parameter": ["N", "P", "K", T("lbl_temperature"), T("lbl_humidity"), T("lbl_ph"), T("lbl_rainfall")],
                    "Value": inp_vals,
                }
            )
            fig_inp = px.bar(
                inp_df,
                x="Parameter",
                y="Value",
                labels={"Parameter": T("crop_form_title"), "Value": T("lbl_value")},
                color_discrete_sequence=["#39A96B"],
            )
            fig_inp.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="#FFFFFF")
            st.plotly_chart(fig_inp, width="stretch")


def render_fertilizer_page(user: Dict[str, Any], lang: str) -> None:
    def T(key: str, **kwargs) -> str:
        return tr.t(key, lang=lang, **kwargs)

    ui.render_page_header("🧪", T("fert_page_title"), T("fert_page_sub"))

    model, _ = ml_utils.load_fertilizer_model()
    if model is None:
        st.error(T("err_fert_model_missing"))
        return

    fert_crops = ml_utils.get_fertilizer_supported_crops()
    defaults = {
        "fert_n": 80.0,
        "fert_p": 60.0,
        "fert_k": 50.0,
        "fert_crop_select": fert_crops[0] if fert_crops else "Wheat",
        "fert_ph": 6.5,
        "fert_rain": 120.0,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

    with st.container(border=True):
        st.markdown(f"#### {T('fert_form_title')}")
        with st.form("fertilizer_recommendation_form"):
            c1, c2 = st.columns(2)
            with c1:
                nitrogen = st.number_input(T("lbl_nitrogen"), min_value=0.0, max_value=250.0, step=1.0, key="fert_n")
                phosphorus = st.number_input(T("lbl_phosphorus"), min_value=0.0, max_value=250.0, step=1.0, key="fert_p")
                potassium = st.number_input(T("lbl_potassium"), min_value=0.0, max_value=250.0, step=1.0, key="fert_k")
            with c2:
                crop_choice = st.selectbox(
                    T("lbl_select_crop"),
                    options=fert_crops,
                    format_func=lambda c, _l=lang: tr.t_crop(c, _l),
                    key="fert_crop_select",
                )
                soil_ph = st.slider(T("lbl_ph"), min_value=3.5, max_value=9.5, step=0.1, key="fert_ph")
                rainfall = st.number_input(T("lbl_rainfall"), min_value=0.0, max_value=500.0, step=1.0, key="fert_rain")

            b1, b2 = st.columns([3, 1], gap="small")
            with b1:
                submitted = st.form_submit_button(T("btn_predict_fert"), type="primary", width="stretch")
            with b2:
                st.form_submit_button(
                    f"↺ {T('btn_reset')}",
                    on_click=_reset_keys,
                    args=(defaults, ["last_fert_result"]),
                    width="stretch",
                )

    if submitted:
        result = ml_utils.predict_fertilizer(nitrogen, phosphorus, potassium, soil_ph, rainfall, crop_choice)
        if result is None:
            st.error(T("err_fert_model_missing"))
            return
        result["crop_raw"] = crop_choice
        result["npk"] = [nitrogen, phosphorus, potassium]
        st.session_state["last_fert_result"] = result
        crop_display = tr.t_crop(crop_choice, lang)
        auth.log_activity(user["id"], "act_fert", f"{crop_display} — {result['amount_kg_ha']} {T('unit_kg_ha')}")

    res = st.session_state.get("last_fert_result")
    if res:
        crop_display = tr.t_crop(res["crop_raw"], lang)
        n_val, p_val, k_val = res["npk"]
        st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)

        r_col, g_col = st.columns([1.1, 1], gap="medium")
        with r_col:
            ui.render_result_card(
                label=T("fert_result_label"),
                value=f"{res['amount_kg_ha']} {T('unit_kg_ha')}",
                extra=T("fert_for_crop", crop=crop_display),
            )
        with g_col:
            with st.container(border=True):
                st.markdown(f"**📋 {T('fert_guidance_title')}**")
                st.write(T("fert_guidance_body"))
                st.info(T(f"fert_ph_{res['ph_status']}"))

        st.markdown(f"#### {T('fert_nutrient_heading')}")
        n1, n2, n3 = st.columns(3, gap="medium")
        with n1:
            ui.render_kpi_card(T("lbl_nitrogen"), f"{n_val:.0f} {T('unit_kg_ha')}", T(f"fert_level_{res['n_level']}"))
        with n2:
            ui.render_kpi_card(T("lbl_phosphorus"), f"{p_val:.0f} {T('unit_kg_ha')}", T(f"fert_level_{res['p_level']}"))
        with n3:
            ui.render_kpi_card(T("lbl_potassium"), f"{k_val:.0f} {T('unit_kg_ha')}", T(f"fert_level_{res['k_level']}"))

        npk_df = pd.DataFrame(
            {"Nutrient": [T("lbl_nitrogen"), T("lbl_phosphorus"), T("lbl_potassium")], "Value": [n_val, p_val, k_val]}
        )
        fig_npk = px.bar(
            npk_df,
            x="Nutrient",
            y="Value",
            title=T("fert_chart_title"),
            labels={"Nutrient": T("fert_nutrient_heading"), "Value": T("lbl_value")},
            color="Nutrient",
            color_discrete_sequence=["#176B45", "#39A96B", "#68C392"],
        )
        fig_npk.update_layout(showlegend=False, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="#FFFFFF")
        st.plotly_chart(fig_npk, width="stretch")


def render_weather_page(user: Dict[str, Any], lang: str) -> None:
    def T(key: str, **kwargs) -> str:
        return tr.t(key, lang=lang, **kwargs)

    ui.render_page_header("🌦️", T("weather_page_title"), T("weather_page_sub"))

    default_city = auth.get_user_settings(user["id"]).get("default_city", "Ahmedabad")
    if "weather_city" not in st.session_state:
        st.session_state["weather_city"] = default_city

    with st.container(border=True):
        s1, s2, s3 = st.columns([3.2, 1.2, 0.9], vertical_alignment="bottom")
        with s1:
            city_input = st.text_input(
                T("weather_city_label"),
                value=st.session_state["weather_city"],
                placeholder=T("weather_city_placeholder"),
                key="weather_city_box",
            )
        with s2:
            fetch_clicked = st.button(T("btn_get_weather"), type="primary", key="weather_fetch_btn", width="stretch")
        with s3:
            if st.button(f"↺ {T('btn_reset')}", key="weather_reset_btn", width="stretch"):
                st.session_state["weather_city"] = default_city
                st.session_state["weather_result"] = ml_utils.fetch_live_weather(default_city)
                st.rerun()

        st.markdown(f"<small style='color:#52665A; font-weight:600;'>{html.escape(T('weather_quick_cities'))}:</small>", unsafe_allow_html=True)
        qc_cols = st.columns(5, gap="small")
        for idx, q_city in enumerate(["Ahmedabad", "Surat", "New Delhi", "Pune", "Jaipur"]):
            with qc_cols[idx]:
                if st.button(q_city, key=f"qcity_{q_city}", width="stretch"):
                    st.session_state["weather_city"] = q_city
                    res = ml_utils.fetch_live_weather(q_city)
                    st.session_state["weather_result"] = res
                    if res.get("ok"):
                        auth.log_activity(user["id"], "act_weather", f"{res['city']} ({res['temperature']}°C)")
                    st.rerun()

    city_changed = city_input.strip().lower() != st.session_state.get("weather_city", "").strip().lower()
    if fetch_clicked or city_changed:
        st.session_state["weather_city"] = city_input.strip()
        with st.spinner("..."):
            res = ml_utils.fetch_live_weather(city_input)
        st.session_state["weather_result"] = res
        if res.get("ok"):
            auth.log_activity(user["id"], "act_weather", f"{res['city']} ({res['temperature']}°C)")
    elif "weather_result" not in st.session_state:
        with st.spinner("..."):
            st.session_state["weather_result"] = ml_utils.fetch_live_weather(st.session_state["weather_city"])

    w = st.session_state.get("weather_result", {})
    if not w.get("ok"):
        st.warning(T(w.get("error_key", "weather_err_network")))
        return

    cond_text = tr.t_weather_code(w.get("weather_code"), lang)
    location_line = ", ".join(p for p in [w.get("city"), w.get("region"), w.get("country")] if p)
    st.markdown(f"### 📍 {location_line}")
    st.caption(T("weather_source_note", lat=w["latitude"], lon=w["longitude"]))

    m1, m2, m3, m4, m5 = st.columns(5, gap="small")
    with m1:
        ui.render_kpi_card(T("weather_temp"), f"{w['temperature']} °C")
    with m2:
        ui.render_kpi_card(T("weather_humidity"), f"{w['humidity']} %")
    with m3:
        ui.render_kpi_card(T("weather_rain"), f"{w['rainfall']} {T('unit_mm')}")
    with m4:
        ui.render_kpi_card(T("weather_wind"), f"{w['wind_speed']} {T('unit_kmh')}")
    with m5:
        ui.render_kpi_card(T("weather_cond"), cond_text)

    hourly = w.get("hourly") or {}
    times = hourly.get("time") or []
    temps = hourly.get("temperature_2m") or []
    rains = hourly.get("rain") or []
    if times and temps:
        h_df = pd.DataFrame(
            {"Time": [t_str.split("T")[-1] for t_str in times], "Temp": temps, "Rain": rains if rains else [0] * len(times)}
        )
        t_temp, t_rain = st.tabs([f"🌡️ {T('weather_hourly_title')}", f"🌧️ {T('weather_rain_title')}"])
        with t_temp:
            fig_t = px.area(h_df, x="Time", y="Temp", labels={"Time": T("lbl_time"), "Temp": T("lbl_temperature")}, color_discrete_sequence=["#176B45"])
            fig_t.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="#FFFFFF")
            st.plotly_chart(fig_t, width="stretch")
        with t_rain:
            fig_r = px.bar(h_df, x="Time", y="Rain", labels={"Time": T("lbl_time"), "Rain": T("lbl_rainfall")}, color_discrete_sequence=["#39A96B"])
            fig_r.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="#FFFFFF")
            st.plotly_chart(fig_r, width="stretch")


def render_irrigation_page(user: Dict[str, Any], lang: str) -> None:
    def T(key: str, **kwargs) -> str:
        return tr.t(key, lang=lang, **kwargs)

    ui.render_page_header("💧", T("irrig_page_title"), T("irrig_page_sub"))

    last_w = st.session_state.get("weather_result", {})
    defaults = {
        "irrig_temp": float(last_w["temperature"]) if last_w.get("ok") and last_w.get("temperature") is not None else 29.0,
        "irrig_hum": float(last_w["humidity"]) if last_w.get("ok") and last_w.get("humidity") is not None else 55.0,
        "irrig_rain": float(last_w["rainfall"]) if last_w.get("ok") and last_w.get("rainfall") is not None else 18.0,
        "irrig_use_sm": True,
        "irrig_sm": 38,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

    with st.container(border=True):
        st.markdown(f"#### {T('irrig_form_title')}")
        with st.form("irrigation_advice_form"):
            c1, c2 = st.columns(2)
            with c1:
                temperature = st.number_input(T("lbl_temperature"), min_value=-5.0, max_value=55.0, step=0.5, key="irrig_temp")
                humidity = st.number_input(T("lbl_humidity"), min_value=0.0, max_value=100.0, step=1.0, key="irrig_hum")
            with c2:
                rainfall = st.number_input(T("lbl_rainfall"), min_value=0.0, max_value=500.0, step=1.0, key="irrig_rain")
                use_soil = st.checkbox(T("lbl_use_soil_moisture"), key="irrig_use_sm")
                soil_moisture = st.slider(T("lbl_soil_moisture"), min_value=0, max_value=100, key="irrig_sm")

            b1, b2 = st.columns([3, 1], gap="small")
            with b1:
                submitted = st.form_submit_button(T("btn_get_irrigation"), type="primary", width="stretch")
            with b2:
                st.form_submit_button(
                    f"↺ {T('btn_reset')}",
                    on_click=_reset_keys,
                    args=(defaults, ["last_irrig_result"]),
                    width="stretch",
                )

    if submitted:
        sm_val = float(soil_moisture) if use_soil else None
        res = ml_utils.evaluate_irrigation(temperature, humidity, rainfall, sm_val)
        st.session_state["last_irrig_result"] = res
        auth.log_activity(user["id"], "act_irrig", T(f"irrig_status_{res['status']}"))

    res = st.session_state.get("last_irrig_result")
    if res:
        status = res["status"]
        status_title = T(f"irrig_status_{status}")
        advice_text = T(res["advice_key"])
        schedule_text = T(res["schedule_key"])

        border_color = {"urgent": "#C62828", "moderate": "#D97706", "optimal": "#176B45"}[status]
        bg_color = {"urgent": "#FEF2F2", "moderate": "#FFFBEB", "optimal": "#F0FAF4"}[status]
        badge_icon = {"urgent": "🚨", "moderate": "⚠️", "optimal": "✅"}[status]

        st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
        c_left, c_right = st.columns(2, gap="medium")
        with c_left:
            st.markdown(
                f"""
                <div style="background:{bg_color}; border:1px solid {border_color}40; border-left:6px solid {border_color}; border-radius:16px; padding:1.4rem;">
                    <div style="font-size:0.85rem; font-weight:700; color:{border_color}; text-transform:uppercase;">{badge_icon} {html.escape(status_title)}</div>
                    <p style="margin:0.6rem 0 0 0; font-size:0.98rem; color:#162A1F; line-height:1.5;">{html.escape(advice_text)}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with c_right:
            with st.container(border=True):
                st.markdown(f"**🕒 {T('irrig_sched_title')}**")
                st.write(schedule_text)


def render_yield_page(user: Dict[str, Any], lang: str) -> None:
    def T(key: str, **kwargs) -> str:
        return tr.t(key, lang=lang, **kwargs)

    ui.render_page_header("📊", T("yield_page_title"), T("yield_page_sub"))

    all_crops = sorted(set(ml_utils.get_supported_crops()) | set(ml_utils.get_fertilizer_supported_crops()))
    defaults = {
        "y_crop_select": all_crops[0] if all_crops else "Rice",
        "y_area": 2.5,
        "y_exp": 1600.0,
        "y_loss": 5.0,
        "y_price": 26.0,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

    with st.container(border=True):
        st.markdown(f"#### {T('yield_form_title')}")
        with st.form("yield_estimation_form"):
            c1, c2 = st.columns(2)
            with c1:
                crop_name = st.selectbox(
                    T("lbl_crop_name"),
                    options=all_crops,
                    format_func=lambda c, _l=lang: tr.t_crop(c, _l),
                    key="y_crop_select",
                )
                area_acres = st.number_input(T("lbl_land_area"), min_value=0.1, step=0.5, key="y_area")
                exp_yield = st.number_input(T("lbl_exp_yield"), min_value=0.0, step=50.0, key="y_exp")
            with c2:
                loss_pct = st.slider(T("lbl_post_harvest_loss"), min_value=0.0, max_value=30.0, step=1.0, key="y_loss")
                proj_price = st.number_input(T("lbl_proj_price"), min_value=0.0, step=0.5, key="y_price")

            b1, b2 = st.columns([3, 1], gap="small")
            with b1:
                submitted = st.form_submit_button(T("btn_calc_yield"), type="primary", width="stretch")
            with b2:
                st.form_submit_button(
                    f"↺ {T('btn_reset')}",
                    on_click=_reset_keys,
                    args=(defaults, ["last_yield_only"]),
                    width="stretch",
                )

    if submitted:
        res = ml_utils.calculate_yield_estimation(area_acres, exp_yield, loss_pct, proj_price)
        res["crop_raw"] = crop_name
        st.session_state["last_yield_only"] = res
        crop_disp = tr.t_crop(crop_name, lang)
        auth.log_activity(user["id"], "act_yield", f"{crop_disp} — {res['net_production_kg']:,.0f} {T('unit_kg')}")

    y_res = st.session_state.get("last_yield_only")
    if not y_res:
        st.info(T("yield_prompt"))
        return

    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
    m1, m2, m3 = st.columns(3, gap="medium")
    with m1:
        ui.render_kpi_card(
            T("yield_gross_prod"),
            f"{y_res['gross_production_kg']:,.0f} {T('unit_kg')}",
            tr.t_crop(y_res["crop_raw"], lang),
        )
    with m2:
        ui.render_kpi_card(
            T("yield_net_prod"),
            f"{y_res['net_production_kg']:,.0f} {T('unit_kg')}",
            T("yield_quintals_tonnes", q=y_res["net_quintals"], t=y_res["net_tonnes"]),
        )
    with m3:
        ui.render_kpi_card(
            T("yield_proj_value"),
            f"₹ {y_res['projected_value']:,.2f}",
        )

    y_df = pd.DataFrame(
        {
            "Metric": [T("yield_gross_prod"), T("yield_net_prod"), T("lbl_post_harvest_loss")],
            "Amount": [y_res["gross_production_kg"], y_res["net_production_kg"], y_res["loss_kg"]],
        }
    )
    fig_y = px.bar(
        y_df,
        x="Metric",
        y="Amount",
        title=T("yield_chart_title"),
        labels={"Metric": T("yield_form_title"), "Amount": T("unit_kg")},
        color="Metric",
        color_discrete_sequence=["#39A96B", "#176B45", "#D97706"],
    )
    fig_y.update_layout(showlegend=False, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="#FFFFFF")
    st.plotly_chart(fig_y, width="stretch")


def render_cost_page(user: Dict[str, Any], lang: str) -> None:
    def T(key: str, **kwargs) -> str:
        return tr.t(key, lang=lang, **kwargs)

    ui.render_page_header("💰", T("cost_page_title"), T("cost_page_sub"))

    all_crops = sorted(set(ml_utils.get_supported_crops()) | set(ml_utils.get_fertilizer_supported_crops()))
    defaults = {
        "c_crop_select": all_crops[0] if all_crops else "Rice",
        "c_area": 2.5,
        "c_yield": 1600.0,
        "c_price": 26.0,
        "c_seed": 2200.0,
        "c_fert": 3000.0,
        "c_irr": 1800.0,
        "c_labour": 4500.0,
        "c_other": 2500.0,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

    with st.container(border=True):
        st.markdown(f"#### {T('cost_form_title')}")
        with st.form("cost_estimation_form"):
            r1c1, r1c2, r1c3 = st.columns(3)
            with r1c1:
                crop_name = st.selectbox(
                    T("lbl_crop_name"),
                    options=all_crops,
                    format_func=lambda c, _l=lang: tr.t_crop(c, _l),
                    key="c_crop_select",
                )
                seed_cost = st.number_input(T("lbl_seed_cost"), min_value=0.0, step=100.0, key="c_seed")
                labour_cost = st.number_input(T("lbl_labour_cost"), min_value=0.0, step=100.0, key="c_labour")
            with r1c2:
                area_acres = st.number_input(T("lbl_land_area"), min_value=0.1, step=0.5, key="c_area")
                fert_cost = st.number_input(T("lbl_fert_cost"), min_value=0.0, step=100.0, key="c_fert")
                other_cost = st.number_input(T("lbl_other_cost"), min_value=0.0, step=100.0, key="c_other")
            with r1c3:
                exp_yield = st.number_input(T("lbl_exp_yield"), min_value=0.0, step=50.0, key="c_yield")
                irr_cost = st.number_input(T("lbl_irr_cost"), min_value=0.0, step=100.0, key="c_irr")
                selling_price = st.number_input(T("lbl_selling_price"), min_value=0.0, step=0.5, key="c_price")

            b1, b2 = st.columns([3, 1], gap="small")
            with b1:
                submitted = st.form_submit_button(T("btn_calc_cost"), type="primary", width="stretch")
            with b2:
                st.form_submit_button(
                    f"↺ {T('btn_reset')}",
                    on_click=_reset_keys,
                    args=(defaults, ["last_cost_result"]),
                    width="stretch",
                )

    if submitted:
        res = ml_utils.calculate_yield_and_cost(
            area_acres=area_acres,
            expected_yield_per_acre=exp_yield,
            selling_price_per_kg=selling_price,
            seed_cost_per_acre=seed_cost,
            fert_cost_per_acre=fert_cost,
            irr_cost_per_acre=irr_cost,
            labour_cost_per_acre=labour_cost,
            other_expenses=other_cost,
        )
        res["crop_raw"] = crop_name
        res["cost_per_acre"] = res["total_investment"] / area_acres if area_acres > 0 else 0.0
        st.session_state["last_cost_result"] = res
        crop_disp = tr.t_crop(crop_name, lang)
        auth.log_activity(user["id"], "act_cost", f"{crop_disp} — ₹ {res['estimated_profit']:,.0f}")

    c_res = st.session_state.get("last_cost_result")
    if not c_res:
        st.info(T("yc_prompt_calc"))
        return

    st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)
    m1, m2, m3, m4 = st.columns(4, gap="medium")
    with m1:
        ui.render_kpi_card(T("yc_total_inv"), f"₹ {c_res['total_investment']:,.2f}", f"{T('cost_per_acre')}: ₹ {c_res['cost_per_acre']:,.0f}")
    with m2:
        ui.render_kpi_card(T("yc_exp_rev"), f"₹ {c_res['expected_revenue']:,.2f}")
    with m3:
        ui.render_kpi_card(T("yc_est_profit"), f"₹ {c_res['estimated_profit']:,.2f}", f"{T('yc_roi_label')}: {c_res['roi_percent']:.1f}%")
    with m4:
        ui.render_kpi_card(T("yc_total_prod"), f"{c_res['total_production']:,.0f} {T('unit_kg')}", tr.t_crop(c_res["crop_raw"], lang))

    t1, t2 = st.tabs([f"🍩 {T('yc_cost_pie_title')}", f"📊 {T('yc_finance_bar_title')}"])
    with t1:
        pie_df = pd.DataFrame(
            {
                "Category": [T("yc_cat_seed"), T("yc_cat_fert"), T("yc_cat_irr"), T("yc_cat_labour"), T("yc_cat_other")],
                "Cost": [c_res["seed_total"], c_res["fert_total"], c_res["irr_total"], c_res["labour_total"], c_res["other_expenses"]],
            }
        )
        fig_pie = px.pie(pie_df, names="Category", values="Cost", hole=0.45, color_discrete_sequence=["#176B45", "#248858", "#39A96B", "#6ED199", "#A7E8C3"])
        fig_pie.update_layout(paper_bgcolor="#FFFFFF")
        st.plotly_chart(fig_pie, width="stretch")
    with t2:
        fin_df = pd.DataFrame(
            {
                "Metric": [T("yc_total_inv"), T("yc_exp_rev"), T("yc_est_profit")],
                "Amount": [c_res["total_investment"], c_res["expected_revenue"], c_res["estimated_profit"]],
            }
        )
        fig_bar = go.Figure(
            data=[
                go.Bar(
                    x=fin_df["Metric"],
                    y=fin_df["Amount"],
                    marker_color=["#D97706", "#39A96B", "#176B45"],
                    text=[f"₹ {v:,.0f}" for v in fin_df["Amount"]],
                    textposition="auto",
                )
            ]
        )
        fig_bar.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="#FFFFFF")
        st.plotly_chart(fig_bar, width="stretch")


def render_history_page(user: Dict[str, Any], lang: str) -> None:
    def T(key: str, **kwargs) -> str:
        return tr.t(key, lang=lang, **kwargs)

    ui.render_page_header("📜", T("hist_page_title"), T("hist_page_sub"))

    filter_opts = ["all", "act_crop", "act_fert", "act_weather", "act_irrig", "act_yield", "act_cost"]
    selected = st.selectbox(
        T("hist_filter_label"),
        options=filter_opts,
        format_func=lambda k, _l=lang: tr.t("hist_filter_all", _l) if k == "all" else tr.t(k, _l),
        key="history_filter_select",
    )

    action_filter = None if selected == "all" else [selected]
    records = auth.get_recent_activities(user["id"], limit=100, action_types=action_filter)

    if st.session_state.pop("hist_cleared_flash", False):
        st.success(T("hist_cleared_msg"))

    with st.container(border=True):
        st.caption(T("hist_total_shown", count=len(records)))
        if not records:
            st.info(T("hist_empty"))
        else:
            df_hist = pd.DataFrame(
                [
                    {
                        T("col_action"): T(r["action_type"]),
                        T("col_details"): r["details"],
                        T("col_time"): r["created_at"],
                    }
                    for r in records
                ]
            )
            st.dataframe(df_hist, width="stretch", hide_index=True)

            c_dl, c_clr = st.columns([2, 1], gap="small")
            with c_dl:
                st.download_button(
                    f"⬇️ {T('hist_download_csv')}",
                    data=df_hist.to_csv(index=False).encode("utf-8-sig"),
                    file_name="smart_agri_history.csv",
                    mime="text/csv",
                    width="stretch",
                )
            with c_clr:
                if st.button(f"🗑️ {T('hist_clear_btn')}", key="hist_clear_action_btn", width="stretch"):
                    auth.clear_activities(user["id"])
                    st.session_state["hist_cleared_flash"] = True
                    st.rerun()


def render_profile_page(
    user: Dict[str, Any],
    lang: str,
    on_logout: Callable[[], None],
) -> None:
    def T(key: str, **kwargs) -> str:
        return tr.t(key, lang=lang, **kwargs)

    ui.render_page_header("👤", T("profile_title"), T("profile_sub"))

    user_initials = "".join(p[0].upper() for p in user["full_name"].split()[:2]) or "U"
    total_acts = auth.get_activity_count(user["id"])

    p_left, p_right = st.columns([1.05, 1.25], gap="large")
    with p_left:
        with st.container(border=True):
            st.markdown(
                f"""
                <div style="display:flex; align-items:center; gap:16px; margin-bottom:1rem;">
                    <div class="user-avatar-circle" style="width:64px; height:64px; font-size:1.5rem;">{html.escape(user_initials)}</div>
                    <div>
                        <h3 style="margin:0; color:#162A1F;">{html.escape(user['full_name'])}</h3>
                        <div style="color:#52665A; font-size:0.9rem;">{html.escape(user['email'])}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.markdown(f"- **{T('profile_created')}:** {user['created_at']}")
            st.markdown(f"- **{T('profile_total_acts')}:** {total_acts}")
            st.markdown(f"- **{T('profile_lang_pref')}:** {tr.LANGUAGE_OPTIONS[lang]}")
            st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)
            st.button(f"🚪 {T('logout_btn')}", key="profile_logout_btn", type="primary", on_click=on_logout, width="stretch")

    with p_right:
        t_edit, t_pwd = st.tabs([f"✏️ {T('profile_edit_heading')}", f"🔒 {T('profile_pwd_heading')}"])
        with t_edit:
            with st.form("edit_profile_form"):
                new_name = st.text_input(T("full_name_label"), value=user["full_name"])
                if st.form_submit_button(T("btn_save_profile"), type="primary", width="stretch"):
                    ok, msg_k = auth.update_user_profile(user["id"], new_name)
                    if ok:
                        st.session_state["user"]["full_name"] = new_name.strip()
                        st.success(T(msg_k))
                    else:
                        st.error(T(msg_k))

        with t_pwd:
            with st.form("change_password_form"):
                cur_pwd = st.text_input(T("lbl_current_pwd"), type="password")
                new_pwd = st.text_input(T("new_password_label"), type="password")
                conf_pwd = st.text_input(T("confirm_new_password_label"), type="password")
                if st.form_submit_button(T("btn_change_pwd"), type="primary", width="stretch"):
                    ok, msg_k = auth.change_user_password(user["id"], cur_pwd, new_pwd, conf_pwd)
                    if ok:
                        st.success(T(msg_k))
                    else:
                        st.error(T(msg_k))


def render_settings_page(user: Dict[str, Any], lang: str) -> None:
    def T(key: str, **kwargs) -> str:
        return tr.t(key, lang=lang, **kwargs)

    ui.render_page_header("⚙️", T("settings_page_title"), T("settings_page_sub"))

    current_settings = auth.get_user_settings(user["id"])
    c_left, c_right = st.columns([1.2, 1], gap="large")

    with c_left:
        with st.container(border=True):
            st.markdown(f"#### 🌐 {T('settings_pref_heading')}")
            with st.form("portal_settings_form"):
                codes = list(tr.LANGUAGE_OPTIONS.keys())
                idx = codes.index(lang) if lang in codes else 0
                sel_lang = st.selectbox(
                    T("profile_lang_pref"),
                    options=codes,
                    index=idx,
                    format_func=lambda c: tr.LANGUAGE_OPTIONS[c],
                    key="settings_lang_box",
                )
                sel_city = st.text_input(
                    T("lbl_default_city"),
                    value=current_settings.get("default_city", "Ahmedabad"),
                    key="settings_city_box",
                )
                if st.form_submit_button(T("btn_save_settings"), type="primary", width="stretch"):
                    auth.save_user_settings(user["id"], sel_city, sel_lang)
                    st.session_state["lang"] = sel_lang
                    st.session_state["dash_city"] = sel_city.strip() or "Ahmedabad"
                    st.session_state["weather_city"] = sel_city.strip() or "Ahmedabad"
                    st.session_state.pop("dash_weather_cache", None)
                    st.session_state.pop("weather_result", None)
                    st.session_state["settings_saved_flash"] = True
                    st.rerun()

            if st.session_state.pop("settings_saved_flash", False):
                st.success(T("msg_settings_saved"))

    with c_right:
        with st.container(border=True):
            st.markdown(f"#### 🗂️ {T('settings_data_heading')}")
            st.write(T("settings_clear_desc"))
            if st.button(f"🗑️ {T('hist_clear_btn')}", key="settings_clear_hist_btn", width="stretch"):
                auth.clear_activities(user["id"])
                st.success(T("hist_cleared_msg"))
