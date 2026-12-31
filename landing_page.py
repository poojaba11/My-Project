"""Public Website Pages (Home Landing Page + About, Features, Benefits, Contact) & Shared Public Navbar."""

import html
from typing import Callable
import streamlit as st

import ml_utils
import translations as tr
import ui_components as ui


def render_public_navbar(
    lang: str,
    active_public_page: str,
    is_authenticated: bool,
    render_lang_fn: Callable[[str], None],
    on_open_public: Callable[[str], None],
    on_open_auth: Callable[[str], None],
    on_open_dashboard: Callable[[], None],
    on_logout: Callable[[], None],
    lang_widget_key: str = "pub_lang_select",
) -> None:
    """Shared top navigation bar across all 7 Public Website pages."""

    def T(key: str, **kwargs) -> str:
        return tr.t(key, lang=lang, **kwargs)

    # Hide sidebar on all Public Website pages
    st.markdown(
        """
        <style>
        section[data-testid="stSidebar"],
        [data-testid="collapsedControl"] {
            display: none !important;
        }
        .block-container {
            max-width: 1260px !important;
            padding-top: 0.9rem !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div id="home-top"></div>', unsafe_allow_html=True)
    with st.container(border=True):
        col_weights = [4.0, 1.35, 2.15] if is_authenticated else [4.6, 1.45, 1.05]
        c_links, c_lang, c_actions = st.columns(
            col_weights,
            vertical_alignment="center",
            gap="small",
        )

        pub_links = [
            ("home", "home_nav_home"),
            ("about", "home_nav_about"),
            ("features", "home_nav_features"),
            ("benefits", "home_nav_benefits"),
            ("contact", "home_nav_contact"),
        ]
        nav_links_html = "".join(
            f'<a class="pub-nav-link {"active" if active_public_page == pid else ""}" '
            f'href="?view=home&page={pid}" target="_self">{html.escape(T(lkey))}</a>'
            for pid, lkey in pub_links
        )

        with c_links:
            st.markdown(
                f"""
                <nav class="pub-nav-bar">{nav_links_html}</nav>
                <details class="mobile-nav-menu">
                    <summary>☰ Menu</summary>
                    <div class="mobile-nav-dropdown">{nav_links_html}</div>
                </details>
                """,
                unsafe_allow_html=True,
            )

        with c_lang:
            render_lang_fn(lang_widget_key)

        with c_actions:
            if is_authenticated:
                act1, act2 = st.columns([0.95, 1.2], gap="small", vertical_alignment="center")
                with act1:
                    st.markdown('<div class="nav-pill-btn">', unsafe_allow_html=True)
                    st.button(
                        T("logout_btn"),
                        key=f"pub_logout_{active_public_page}",
                        type="secondary",
                        on_click=on_logout,
                        width="stretch",
                    )
                    st.markdown("</div>", unsafe_allow_html=True)
                with act2:
                    st.markdown('<div class="nav-pill-btn">', unsafe_allow_html=True)
                    st.button(
                        T("nav_dashboard"),
                        key=f"pub_dash_{active_public_page}",
                        type="primary",
                        on_click=on_open_dashboard,
                        width="stretch",
                    )
                    st.markdown("</div>", unsafe_allow_html=True)
            else:
                st.markdown('<div class="nav-pill-btn">', unsafe_allow_html=True)
                st.button(
                    T("home_btn_login"),
                    key=f"pub_login_{active_public_page}",
                    type="primary",
                    on_click=on_open_auth,
                    args=("login",),
                    width="stretch",
                )
                st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div style='height:0.55rem;'></div>", unsafe_allow_html=True)


def _render_about_section(lang: str, crop_count: int) -> None:
    def T(key: str, **kwargs) -> str:
        return tr.t(key, lang=lang, **kwargs)

    st.markdown('<div id="about-us" class="section-anchor"></div>', unsafe_allow_html=True)
    about_img_uri = ui.get_image_data_uri("about_farm.jpg") or ui.get_image_data_uri("hero_farm.jpg")

    ab_left, ab_right = st.columns([1.05, 1.15], gap="large", vertical_alignment="center")
    with ab_left:
        if about_img_uri:
            st.markdown(
                f'<div class="about-img-frame"><img src="{about_img_uri}" alt="Smart Agriculture"></div>',
                unsafe_allow_html=True,
            )
    with ab_right:
        st.markdown(
            f"""
            <div>
                <span class="section-eyebrow">🌱 {html.escape(T('about_eyebrow'))}</span>
                <h2 class="section-title">{html.escape(T('about_heading'))}</h2>
                <p style="font-size:0.98rem; line-height:1.7; color:#2D3B32; margin-top:0.65rem;">
                    {html.escape(T('about_body'))}
                </p>
                <div class="about-fact-grid">
                    <div class="about-fact-tile">
                        <div class="about-fact-val">{html.escape(T('about_fact_1_val', count=crop_count))}</div>
                        <div class="about-fact-lbl">{html.escape(T('about_fact_1_lbl'))}</div>
                    </div>
                    <div class="about-fact-tile">
                        <div class="about-fact-val">{html.escape(T('about_fact_2_val'))}</div>
                        <div class="about-fact-lbl">{html.escape(T('about_fact_2_lbl'))}</div>
                    </div>
                    <div class="about-fact-tile">
                        <div class="about-fact-val">{html.escape(T('about_fact_3_val'))}</div>
                        <div class="about-fact-lbl">{html.escape(T('about_fact_3_lbl'))}</div>
                    </div>
                    <div class="about-fact-tile">
                        <div class="about-fact-val">{html.escape(T('about_fact_4_val'))}</div>
                        <div class="about-fact-lbl">{html.escape(T('about_fact_4_lbl'))}</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def _render_features_section(lang: str) -> None:
    def T(key: str, **kwargs) -> str:
        return tr.t(key, lang=lang, **kwargs)

    st.markdown('<div id="features" class="section-anchor"></div>', unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="section-header-center">
            <span class="section-eyebrow">⚡ {html.escape(T('feat_eyebrow'))}</span>
            <h2 class="section-title">{html.escape(T('feat_heading'))}</h2>
            <p class="section-sub">{html.escape(T('feat_sub'))}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    features_6 = [
        ("🌾", "feat_1_title", "feat_1_desc"),
        ("🧪", "feat_2_title", "feat_2_desc"),
        ("🌦️", "feat_3_title", "feat_3_desc"),
        ("💧", "feat_4_title", "feat_4_desc"),
        ("📊", "feat_5_title", "feat_5_desc"),
        ("💰", "feat_6_title", "feat_6_desc"),
    ]
    for row_idx in range(0, 6, 3):
        f_cols = st.columns(3, gap="medium")
        for col_idx, col in enumerate(f_cols):
            icon, title_k, desc_k = features_6[row_idx + col_idx]
            with col:
                st.markdown(
                    f"""
                    <div class="landing-feat-card">
                        <div class="feature-icon-box">{icon}</div>
                        <h4 class="feature-card-title">{html.escape(T(title_k))}</h4>
                        <p class="feature-card-desc">{html.escape(T(desc_k))}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)

    st.markdown(
        f"""
        <div class="landing-feat-card" style="min-height:auto; display:flex; align-items:center; gap:18px; border-left:5px solid #176B45; background:linear-gradient(135deg, #FFFFFF 0%, #F0FAF4 100%);">
            <div class="feature-icon-box" style="margin-bottom:0; width:54px; height:54px; font-size:1.7rem;">🏠</div>
            <div>
                <h4 class="feature-card-title" style="margin-bottom:0.25rem;">{html.escape(T('feat_7_title'))}</h4>
                <p class="feature-card-desc">{html.escape(T('feat_7_desc'))}</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_how_it_works_section(lang: str) -> None:
    def T(key: str, **kwargs) -> str:
        return tr.t(key, lang=lang, **kwargs)

    st.markdown('<div id="how-it-works" class="section-anchor"></div>', unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="section-header-center">
            <span class="section-eyebrow">🧭 {html.escape(T('how_eyebrow'))}</span>
            <h2 class="section-title">{html.escape(T('how_heading'))}</h2>
            <p class="section-sub">{html.escape(T('how_sub'))}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    steps = [
        ("🔐", "step_1_num", "step_1_title", "step_1_desc"),
        ("📝", "step_2_num", "step_2_title", "step_2_desc"),
        ("🤖", "step_3_num", "step_3_title", "step_3_desc"),
        ("🌿", "step_4_num", "step_4_title", "step_4_desc"),
    ]
    s_cols = st.columns(4, gap="medium")
    for (icon, num_k, title_k, desc_k), col in zip(steps, s_cols):
        with col:
            st.markdown(
                f"""
                <div class="step-card">
                    <div class="step-badge">{icon} {html.escape(T(num_k))}</div>
                    <h4 class="feature-card-title">{html.escape(T(title_k))}</h4>
                    <p class="feature-card-desc">{html.escape(T(desc_k))}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )


def _render_benefits_and_why_section(lang: str) -> None:
    def T(key: str, **kwargs) -> str:
        return tr.t(key, lang=lang, **kwargs)

    st.markdown('<div id="benefits" class="section-anchor"></div>', unsafe_allow_html=True)
    b_col, w_col = st.columns([1.05, 1], gap="large")

    with b_col:
        st.markdown(
            f"""
            <span class="section-eyebrow">✅ {html.escape(T('ben_eyebrow'))}</span>
            <h2 class="section-title" style="margin-bottom:1rem;">{html.escape(T('ben_heading'))}</h2>
            """,
            unsafe_allow_html=True,
        )
        for bk in ["ben_1", "ben_2", "ben_3", "ben_4", "ben_5", "ben_6", "ben_7"]:
            st.markdown(
                f"""
                <div class="benefit-pill">
                    <span class="benefit-check">✓</span>
                    <span>{html.escape(T(bk))}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with w_col:
        why_rows = "".join(
            f'<div class="why-row"><span style="color:#176B45; font-size:1.1rem;">🌿</span><span>{html.escape(T(wk))}</span></div>'
            for wk in ["why_1", "why_2", "why_3", "why_4", "why_5"]
        )
        st.markdown(
            f"""
            <div class="why-panel">
                <span class="section-eyebrow">🌟 {html.escape(T('why_eyebrow'))}</span>
                <h2 class="section-title" style="margin-bottom:1rem;">{html.escape(T('why_heading'))}</h2>
                {why_rows}
            </div>
            """,
            unsafe_allow_html=True,
        )


def _render_cta_section(
    lang: str,
    is_authenticated: bool,
    on_open_auth: Callable[[str], None],
    on_open_dashboard: Callable[[], None],
    on_logout: Callable[[], None],
    key_prefix: str = "cta",
) -> None:
    def T(key: str, **kwargs) -> str:
        return tr.t(key, lang=lang, **kwargs)

    st.markdown(
        f"""
        <div class="cta-banner">
            <h2 class="cta-title">{html.escape(T('cta_heading'))}</h2>
            <p class="cta-sub">{html.escape(T('cta_sub'))}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, cta_c1, cta_c2, _ = st.columns([1.3, 1.2, 1.2, 1.3], gap="small")
    if is_authenticated:
        with cta_c1:
            st.button(
                f"🏠 {T('home_btn_dashboard')}",
                key=f"{key_prefix}_dash_btn",
                type="primary",
                on_click=on_open_dashboard,
                width="stretch",
            )
        with cta_c2:
            st.button(
                f"🚪 {T('logout_btn')}",
                key=f"{key_prefix}_logout_btn",
                type="secondary",
                on_click=on_logout,
                width="stretch",
            )
    else:
        with cta_c1:
            st.button(
                f"✨ {T('cta_btn_register')}",
                key=f"{key_prefix}_register_btn",
                type="primary",
                on_click=on_open_auth,
                args=("register",),
                width="stretch",
            )
        with cta_c2:
            st.button(
                f"🔐 {T('cta_btn_login')}",
                key=f"{key_prefix}_login_btn",
                type="secondary",
                on_click=on_open_auth,
                args=("login",),
                width="stretch",
            )


def render_public_footer(lang: str) -> None:
    def T(key: str, **kwargs) -> str:
        return tr.t(key, lang=lang, **kwargs)

    st.markdown('<div id="contact"></div>', unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="landing-footer">
            <div class="landing-footer-grid">
                <div>
                    <div style="display:flex; align-items:center; gap:10px; margin-bottom:0.75rem;">
                        {ui.get_logo_svg(36)}
                        <div style="font-size:1.1rem; font-weight:800; color:#FFFFFF;">{html.escape(T('app_name'))}</div>
                    </div>
                    <p>{html.escape(T('footer_about_desc'))}</p>
                </div>
                <div>
                    <h4>{html.escape(T('footer_quick_links'))}</h4>
                    <ul>
                        <li><a href="#home-top">{html.escape(T('home_nav_home'))}</a></li>
                        <li><a href="#about-us">{html.escape(T('home_nav_about'))}</a></li>
                        <li><a href="#features">{html.escape(T('home_nav_features'))}</a></li>
                        <li><a href="#benefits">{html.escape(T('home_nav_benefits'))}</a></li>
                    </ul>
                </div>
                <div>
                    <h4>{html.escape(T('footer_features_col'))}</h4>
                    <ul>
                        <li>{html.escape(T('feat_1_title'))}</li>
                        <li>{html.escape(T('feat_2_title'))}</li>
                        <li>{html.escape(T('feat_3_title'))}</li>
                        <li>{html.escape(T('feat_4_title'))}</li>
                        <li>{html.escape(T('feat_5_title'))}</li>
                        <li>{html.escape(T('feat_6_title'))}</li>
                        <li>{html.escape(T('feat_7_title'))}</li>
                    </ul>
                </div>
                <div>
                    <h4>{html.escape(T('footer_contact_col'))}</h4>
                    <ul>
                        <li>{html.escape(T('footer_contact_1'))}</li>
                        <li>{html.escape(T('footer_contact_2'))}</li>
                        <li>{html.escape(T('footer_contact_3'))}</li>
                        <li>{html.escape(T('footer_contact_4'))}</li>
                    </ul>
                </div>
            </div>
            <div class="landing-footer-bottom">
                {html.escape(T('footer_copyright'))}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_public_site(
    public_page: str,
    lang: str,
    is_authenticated: bool,
    render_lang_fn: Callable[[str], None],
    on_open_public: Callable[[str], None],
    on_open_auth: Callable[[str], None],
    on_open_dashboard: Callable[[], None],
    on_logout: Callable[[], None],
) -> None:
    """Render the active Public Website page (Home, About, Features, Benefits, Contact)."""

    def T(key: str, **kwargs) -> str:
        return tr.t(key, lang=lang, **kwargs)

    render_public_navbar(
        lang=lang,
        active_public_page=public_page,
        is_authenticated=is_authenticated,
        render_lang_fn=render_lang_fn,
        on_open_public=on_open_public,
        on_open_auth=on_open_auth,
        on_open_dashboard=on_open_dashboard,
        on_logout=on_logout,
        lang_widget_key="home_lang_select",
    )

    crop_count = ml_utils.get_available_crops_count()

    if public_page == "about":
        _render_about_section(lang, crop_count)
        _render_cta_section(lang, is_authenticated, on_open_auth, on_open_dashboard, on_logout, key_prefix="about_cta")
    elif public_page == "features":
        _render_features_section(lang)
        _render_cta_section(lang, is_authenticated, on_open_auth, on_open_dashboard, on_logout, key_prefix="feat_cta")
    elif public_page == "benefits":
        _render_benefits_and_why_section(lang)
        _render_cta_section(lang, is_authenticated, on_open_auth, on_open_dashboard, on_logout, key_prefix="ben_cta")
    elif public_page == "contact":
        ui.render_page_header("📬", T("home_nav_contact"), T("footer_about_desc"))
        c1, c2 = st.columns(2, gap="large")
        with c1:
            with st.container(border=True):
                st.markdown(f"#### 🌿 {T('footer_contact_col')}")
                st.markdown(f"- {T('footer_contact_1')}")
                st.markdown(f"- {T('footer_contact_2')}")
                st.markdown(f"- {T('footer_contact_3')}")
                st.markdown(f"- {T('footer_contact_4')}")
        with c2:
            with st.container(border=True):
                st.markdown(f"#### 🚀 {T('cta_heading')}")
                st.write(T("cta_sub"))
                if is_authenticated:
                    st.button(T("home_btn_dashboard"), key="contact_dash_btn", type="primary", on_click=on_open_dashboard, width="stretch")
                else:
                    b1, b2 = st.columns(2, gap="small")
                    with b1:
                        st.button(T("cta_btn_login"), key="contact_login_btn", type="secondary", on_click=on_open_auth, args=("login",), width="stretch")
                    with b2:
                        st.button(T("cta_btn_register"), key="contact_reg_btn", type="primary", on_click=on_open_auth, args=("register",), width="stretch")
    else:
        # Full Home Landing Page in Exact Requested Section Order
        hero_uri = ui.get_image_data_uri("hero_farm.jpg")
        if hero_uri:
            hero_bg_css = (
                f"background-image: linear-gradient(120deg, rgba(11, 56, 35, 0.88) 0%, "
                f"rgba(23, 107, 69, 0.78) 55%, rgba(16, 78, 50, 0.56) 100%), url('{hero_uri}');"
            )
        else:
            hero_bg_css = "background: linear-gradient(135deg, #0F4C31 0%, #176B45 55%, #39A96B 100%);"

        st.markdown(
            f"""
            <div class="landing-hero-box" style="{hero_bg_css}">
                <div class="landing-hero-badge">🌿 {html.escape(T('hero_badge'))}</div>
                <h1 class="landing-hero-title">{html.escape(T('hero_main_heading'))}</h1>
                <p class="landing-hero-sub">{html.escape(T('hero_main_sub'))}</p>
                <div class="landing-hero-pills">
                    <span class="landing-hero-pill">{html.escape(T('hero_pill_crops', count=crop_count))}</span>
                    <span class="landing-hero-pill">{html.escape(T('hero_pill_ml'))}</span>
                    <span class="landing-hero-pill">{html.escape(T('hero_pill_weather'))}</span>
                    <span class="landing-hero-pill">{html.escape(T('hero_pill_langs'))}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        h_btn1, h_btn2, _ = st.columns([1.2, 1.2, 3.6], gap="small")
        with h_btn1:
            if is_authenticated:
                st.button(
                    f"{T('home_btn_dashboard')} →",
                    key="hero_dash_btn",
                    type="primary",
                    on_click=on_open_dashboard,
                    width="stretch",
                )
            else:
                st.button(
                    f"{T('home_btn_get_started')} →",
                    key="hero_get_started_btn",
                    type="primary",
                    on_click=on_open_auth,
                    args=("register",),
                    width="stretch",
                )
        with h_btn2:
            st.markdown(
                f'<a class="landing-explore-anchor" href="#features">{html.escape(T("hero_btn_explore"))} ↓</a>',
                unsafe_allow_html=True,
            )

        _render_about_section(lang, crop_count)
        _render_features_section(lang)
        _render_benefits_and_why_section(lang)
        _render_cta_section(lang, is_authenticated, on_open_auth, on_open_dashboard, on_logout, key_prefix="cta")

    render_public_footer(lang)
