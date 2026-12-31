"""Smart Agri Portal – Complete Public Website & Farmer Panel Router."""

import html
import json
import streamlit as st
import streamlit.components.v1 as components

import auth
import farmer_pages
import landing_page
import translations as tr
import ui_components as ui

# ---------------------------------------------------------------------------
# 1. Page Configuration & Design System
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Smart Agri Portal",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded",
)

auth.init_db()
ui.load_styles()

# ---------------------------------------------------------------------------
# 2. Session, Routing, Query Params & Language State
# ---------------------------------------------------------------------------
PUBLIC_PAGES = {"home", "about", "features", "benefits", "contact"}
FARMER_PAGES = {"dashboard", "crop", "fertilizer", "weather", "irrigation", "yield", "cost", "history", "profile", "settings"}

if "lang" not in st.session_state:
    st.session_state["lang"] = "en"

if "auth_view" not in st.session_state:
    st.session_state["auth_view"] = "login"  # login | register | forgot

if "public_page" not in st.session_state:
    st.session_state["public_page"] = "home"

if "current_page" not in st.session_state:
    st.session_state["current_page"] = "dashboard"

if "view_mode" not in st.session_state:
    st.session_state["view_mode"] = "home"  # home | auth | app

if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False
    st.session_state["user"] = None
    st.session_state["session_token"] = None

REMEMBER_COOKIE_NAME = "sap_remember_token"


def _flush_pending_cookie_op() -> None:
    """Apply pending Remember-Me cookie set/clear in the parent browser document."""
    op = st.session_state.pop("_pending_cookie_op", None)
    if not op:
        return
    action, token = op
    if action == "set" and token:
        js_val = json.dumps(token)
        components.html(
            f"""<script>
            try {{
                window.parent.document.cookie = "{REMEMBER_COOKIE_NAME}=" + {js_val} + "; path=/; max-age=604800; SameSite=Lax";
            }} catch (e) {{}}
            </script>""",
            height=0,
        )
    elif action == "clear":
        components.html(
            f"""<script>
            try {{
                window.parent.document.cookie = "{REMEMBER_COOKIE_NAME}=; path=/; max-age=0; SameSite=Lax";
            }} catch (e) {{}}
            </script>""",
            height=0,
        )


# Restore remembered session from secure browser cookie (or fallback query param)
if not st.session_state["authenticated"]:
    cookie_token = None
    try:
        raw_cookie = st.context.cookies.get(REMEMBER_COOKIE_NAME)
        if isinstance(raw_cookie, str) and raw_cookie.strip():
            cookie_token = raw_cookie.strip()
    except Exception:
        cookie_token = None

    remember_token = cookie_token or st.query_params.get("session")
    if remember_token:
        restored_user = auth.get_user_by_token(remember_token)
        if restored_user:
            st.session_state["authenticated"] = True
            st.session_state["user"] = restored_user
            st.session_state["session_token"] = remember_token
            st.session_state["view_mode"] = "app"
            st.session_state["current_page"] = "dashboard"
            u_settings = auth.get_user_settings(restored_user["id"])
            st.session_state["dash_city"] = u_settings.get("default_city", "Ahmedabad")
            st.session_state["weather_city"] = u_settings.get("default_city", "Ahmedabad")
        else:
            st.session_state["_pending_cookie_op"] = ("clear", "")
            st.query_params.pop("session", None)

# Safe query-param state synchronization for Back/Forward navigation
qp_view = st.query_params.get("view")
qp_page = st.query_params.get("page")
if qp_view is None:
    if not st.session_state["authenticated"]:
        st.session_state["view_mode"] = "home"
        st.session_state["public_page"] = "home"
elif qp_view == "home" and qp_page in PUBLIC_PAGES:
    st.session_state["view_mode"] = "home"
    st.session_state["public_page"] = qp_page
elif qp_view == "auth" and qp_page in {"login", "register", "forgot", "reset"}:
    if not st.session_state["authenticated"]:
        st.session_state["view_mode"] = "auth"
        st.session_state["auth_view"] = qp_page
        if qp_page == "reset" and st.query_params.get("token"):
            st.session_state["reset_token"] = st.query_params.get("token")
    else:
        st.session_state["view_mode"] = "app"
        st.session_state["current_page"] = "dashboard"
        st.query_params["view"] = "app"
        st.query_params["page"] = "dashboard"
elif qp_view == "app" and qp_page in FARMER_PAGES:
    if st.session_state["authenticated"]:
        st.session_state["view_mode"] = "app"
        st.session_state["current_page"] = qp_page
    else:
        # Block unauthenticated direct URL or Back-button access to protected pages
        st.session_state["view_mode"] = "auth"
        st.session_state["auth_view"] = "login"
        st.query_params["view"] = "auth"
        st.query_params["page"] = "login"

_flush_pending_cookie_op()


def lang() -> str:
    return st.session_state.get("lang", "en")


def T(key: str, **kwargs) -> str:
    return tr.t(key, lang=lang(), **kwargs)


def _sync_url(view_mode: str, page_name: str) -> None:
    st.query_params["view"] = view_mode
    st.query_params["page"] = page_name


def _sync_language(widget_key: str) -> None:
    new_lang = st.session_state[widget_key]
    st.session_state["lang"] = new_lang
    if st.session_state.get("authenticated") and st.session_state.get("user"):
        uid = st.session_state["user"]["id"]
        cur_settings = auth.get_user_settings(uid)
        auth.save_user_settings(uid, cur_settings.get("default_city", "Ahmedabad"), new_lang)


def render_language_selector(widget_key: str) -> None:
    codes = list(tr.LANGUAGE_OPTIONS.keys())
    current_idx = codes.index(lang()) if lang() in codes else 0
    st.selectbox(
        T("lang_label"),
        options=codes,
        index=current_idx,
        format_func=lambda c: tr.LANGUAGE_OPTIONS[c],
        key=widget_key,
        on_change=_sync_language,
        args=(widget_key,),
        label_visibility="collapsed",
    )


def _set_auth_view(view_name: str) -> None:
    st.session_state["view_mode"] = "auth"
    st.session_state["auth_view"] = view_name
    _sync_url("auth", view_name)


def _open_public(page_id: str = "home") -> None:
    target = page_id if page_id in PUBLIC_PAGES else "home"
    st.session_state["view_mode"] = "home"
    st.session_state["public_page"] = target
    _sync_url("home", target)


def _open_auth(auth_view: str = "login") -> None:
    st.session_state["view_mode"] = "auth"
    st.session_state["auth_view"] = auth_view
    _sync_url("auth", auth_view)


def _open_dashboard() -> None:
    if not st.session_state.get("authenticated"):
        _open_auth("login")
        return
    st.session_state["view_mode"] = "app"
    st.session_state["current_page"] = "dashboard"
    _sync_url("app", "dashboard")


def navigate_to(page_key: str) -> None:
    if not st.session_state.get("authenticated"):
        _open_auth("login")
        return
    target = page_key if page_key in FARMER_PAGES else "dashboard"
    st.session_state["view_mode"] = "app"
    st.session_state["current_page"] = target
    _sync_url("app", target)


def perform_logout() -> None:
    token = st.session_state.get("session_token")
    auth.delete_session_token(token)
    st.query_params.pop("session", None)
    saved_lang = lang()
    for k in list(st.session_state.keys()):
        del st.session_state[k]
    st.session_state["lang"] = saved_lang
    st.session_state["authenticated"] = False
    st.session_state["view_mode"] = "home"
    st.session_state["public_page"] = "home"
    st.session_state["auth_view"] = "login"
    st.session_state["_pending_cookie_op"] = ("clear", "")
    _sync_url("home", "home")


# ---------------------------------------------------------------------------
# 3. Authentication Views (Login, Registration, Forgot Password)
# ---------------------------------------------------------------------------
def render_auth_pages() -> None:
    view = st.session_state.get("auth_view", "login")
    landing_page.render_public_navbar(
        lang=lang(),
        active_public_page=view,
        is_authenticated=False,
        render_lang_fn=render_language_selector,
        on_open_public=_open_public,
        on_open_auth=_open_auth,
        on_open_dashboard=_open_dashboard,
        on_logout=perform_logout,
        lang_widget_key="auth_lang_select",
    )

    left_col, right_col = st.columns([1.15, 1], gap="large", vertical_alignment="top")
    with left_col:
        ui.render_auth_hero(
            pill=T("auth_pill"),
            title=T("auth_hero_title"),
            desc=T("auth_hero_desc"),
            chips=[
                T("auth_chip_crop"),
                T("auth_chip_fert"),
                T("auth_chip_weather"),
                T("auth_chip_lang"),
            ],
        )

    with right_col:
        with st.container(border=True):
            logo_svg_card = ui.get_logo_svg(42)

            if view == "login":
                st.markdown(
                    f"""
                    <div class="auth-card-header">
                        <div class="auth-brand-row">
                            {logo_svg_card}
                            <div>
                                <div class="auth-brand-name">{html.escape(T('app_name'))}</div>
                                <div class="auth-brand-tag">{html.escape(T('app_tagline'))}</div>
                            </div>
                        </div>
                        <h2 class="auth-heading">{html.escape(T('login_heading'))}</h2>
                        <p class="auth-subtitle">{html.escape(T('login_subtitle'))}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                if st.session_state.get("auth_flash_success"):
                    st.success(T(st.session_state.pop("auth_flash_success")))

                email = st.text_input(
                    T("email_label"),
                    placeholder=T("email_placeholder"),
                    key="login_email",
                )
                show_pwd = st.toggle(T("show_password"), value=False, key="login_show_pwd")
                password = st.text_input(
                    T("password_label"),
                    placeholder=T("password_placeholder"),
                    type="default" if show_pwd else "password",
                    key="login_password",
                )

                rem_col, forgot_col = st.columns([1.1, 1], vertical_alignment="center")
                with rem_col:
                    remember_me = st.checkbox(T("remember_me"), value=True, key="login_remember")
                with forgot_col:
                    st.button(
                        T("forgot_password_link"),
                        key="go_forgot_btn",
                        on_click=_set_auth_view,
                        args=("forgot",),
                        width="stretch",
                    )

                st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)
                if st.button(T("login_btn"), type="primary", key="login_submit_btn", width="stretch"):
                    ok, msg_key, user = auth.authenticate_user(email, password)
                    if ok and user:
                        st.session_state["authenticated"] = True
                        st.session_state["user"] = user
                        st.session_state["view_mode"] = "app"
                        st.session_state["current_page"] = "dashboard"
                        _sync_url("app", "dashboard")
                        u_settings = auth.get_user_settings(user["id"])
                        st.session_state["dash_city"] = u_settings.get("default_city", "Ahmedabad")
                        st.session_state["weather_city"] = u_settings.get("default_city", "Ahmedabad")
                        if remember_me:
                            token = auth.create_session_token(user["id"], days_valid=7)
                            st.session_state["session_token"] = token
                            st.session_state["_pending_cookie_op"] = ("set", token)
                        else:
                            st.session_state["session_token"] = None
                            st.session_state["_pending_cookie_op"] = ("clear", "")
                        st.success(T(msg_key))
                        st.rerun()
                    else:
                        st.error(T(msg_key))

                st.markdown("<hr style='margin:1rem 0 0.85rem 0; border-color:rgba(23,107,69,0.12);'>", unsafe_allow_html=True)
                p_col, b_col = st.columns([1.2, 1], vertical_alignment="center")
                with p_col:
                    st.markdown(
                        f"<div style='font-size:0.88rem; color:#52665A;'>{html.escape(T('no_account_prompt'))}</div>",
                        unsafe_allow_html=True,
                    )
                with b_col:
                    st.button(
                        T("create_account_link"),
                        key="go_register_btn",
                        on_click=_set_auth_view,
                        args=("register",),
                        width="stretch",
                    )

            elif view == "register":
                st.markdown(
                    f"""
                    <div class="auth-card-header">
                        <div class="auth-brand-row">
                            {logo_svg_card}
                            <div>
                                <div class="auth-brand-name">{html.escape(T('app_name'))}</div>
                                <div class="auth-brand-tag">{html.escape(T('app_tagline'))}</div>
                            </div>
                        </div>
                        <h2 class="auth-heading">{html.escape(T('register_heading'))}</h2>
                        <p class="auth-subtitle">{html.escape(T('register_subtitle'))}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                full_name = st.text_input(
                    T("full_name_label"),
                    placeholder=T("full_name_placeholder"),
                    key="reg_name",
                )
                reg_email = st.text_input(
                    T("email_label"),
                    placeholder=T("email_placeholder"),
                    key="reg_email",
                )
                reg_show_pwd = st.toggle(T("show_password"), value=False, key="reg_show_pwd")
                reg_pwd = st.text_input(
                    T("password_label"),
                    placeholder=T("password_placeholder"),
                    type="default" if reg_show_pwd else "password",
                    key="reg_pwd",
                )
                reg_cpwd = st.text_input(
                    T("confirm_password_label"),
                    placeholder=T("confirm_password_placeholder"),
                    type="default" if reg_show_pwd else "password",
                    key="reg_cpwd",
                )

                st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)
                if st.button(T("register_btn"), type="primary", key="reg_submit_btn", width="stretch"):
                    ok, msg_key = auth.register_user(full_name, reg_email, reg_pwd, reg_cpwd)
                    if ok:
                        st.session_state["auth_flash_success"] = msg_key
                        st.session_state["auth_view"] = "login"
                        _sync_url("auth", "login")
                        st.rerun()
                    else:
                        st.error(T(msg_key))

                st.markdown("<hr style='margin:1rem 0 0.85rem 0; border-color:rgba(23,107,69,0.12);'>", unsafe_allow_html=True)
                p_col, b_col = st.columns([1.2, 1], vertical_alignment="center")
                with p_col:
                    st.markdown(
                        f"<div style='font-size:0.88rem; color:#52665A;'>{html.escape(T('have_account_prompt'))}</div>",
                        unsafe_allow_html=True,
                    )
                with b_col:
                    st.button(
                        T("back_to_login"),
                        key="reg_to_login_btn",
                        on_click=_set_auth_view,
                        args=("login",),
                        width="stretch",
                    )

            elif view == "forgot":
                st.markdown(
                    f"""
                    <div class="auth-card-header">
                        <div class="auth-brand-row">
                            {logo_svg_card}
                            <div>
                                <div class="auth-brand-name">{html.escape(T('app_name'))}</div>
                                <div class="auth-brand-tag">{html.escape(T('app_tagline'))}</div>
                            </div>
                        </div>
                        <h2 class="auth-heading">{html.escape(T('forgot_heading'))}</h2>
                        <p class="auth-subtitle">{html.escape(T('forgot_subtitle'))}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                f_email = st.text_input(T("email_label"), placeholder=T("email_placeholder"), key="f_email")

                st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)
                if st.button(T("btn_send_reset_link"), type="primary", key="f_submit_btn", width="stretch"):
                    ok, msg_key = auth.request_password_reset(f_email)
                    if ok:
                        st.success(T(msg_key))
                    else:
                        st.error(T(msg_key))

                st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)
                st.button(
                    T("back_to_login"),
                    key="f_back_btn",
                    on_click=_set_auth_view,
                    args=("login",),
                    width="stretch",
                )

            elif view == "reset":
                st.markdown(
                    f"""
                    <div class="auth-card-header">
                        <div class="auth-brand-row">
                            {logo_svg_card}
                            <div>
                                <div class="auth-brand-name">{html.escape(T('app_name'))}</div>
                                <div class="auth-brand-tag">{html.escape(T('app_tagline'))}</div>
                            </div>
                        </div>
                        <h2 class="auth-heading">{html.escape(T('reset_heading'))}</h2>
                        <p class="auth-subtitle">{html.escape(T('reset_subtitle'))}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                raw_token = st.session_state.get("reset_token") or st.query_params.get("token", "")
                tok_ok, tok_err, _ = auth.verify_reset_token(raw_token)
                if not tok_ok:
                    st.error(T(tok_err))
                else:
                    r_show = st.toggle(T("show_password"), value=False, key="r_show")
                    r_pwd = st.text_input(
                        T("new_password_label"),
                        type="default" if r_show else "password",
                        key="r_pwd",
                    )
                    r_cpwd = st.text_input(
                        T("confirm_new_password_label"),
                        type="default" if r_show else "password",
                        key="r_cpwd",
                    )
                    st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)
                    if st.button(T("reset_password_btn"), type="primary", key="r_submit_btn", width="stretch"):
                        ok, msg_key = auth.complete_password_reset(raw_token, r_pwd, r_cpwd)
                        if ok:
                            st.session_state["auth_flash_success"] = msg_key
                            st.session_state.pop("reset_token", None)
                            st.query_params.pop("token", None)
                            st.session_state["auth_view"] = "login"
                            _sync_url("auth", "login")
                            st.rerun()
                        else:
                            st.error(T(msg_key))

                st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)
                st.button(
                    T("back_to_login"),
                    key="r_back_btn",
                    on_click=_set_auth_view,
                    args=("login",),
                    width="stretch",
                )

    landing_page.render_public_footer(lang())


# ---------------------------------------------------------------------------
# 4. Route: Public Website vs Auth vs Protected Farmer Panel
# ---------------------------------------------------------------------------
if st.session_state.get("view_mode", "home") == "home":
    landing_page.render_public_site(
        public_page=st.session_state.get("public_page", "home"),
        lang=lang(),
        is_authenticated=bool(st.session_state.get("authenticated") and st.session_state.get("user")),
        render_lang_fn=render_language_selector,
        on_open_public=_open_public,
        on_open_auth=_open_auth,
        on_open_dashboard=_open_dashboard,
        on_logout=perform_logout,
    )
    st.stop()

if not st.session_state.get("authenticated") or not st.session_state.get("user"):
    render_auth_pages()
    st.stop()


# ---------------------------------------------------------------------------
# 5. Authenticated Farmer Panel (12-Item Sidebar + Topbar + Protected Pages)
# ---------------------------------------------------------------------------
USER = st.session_state["user"]
USER_NAME = USER["full_name"]
USER_EMAIL = USER["email"]
USER_INITIALS = "".join(p[0].upper() for p in USER_NAME.split()[:2]) or "U"

PANEL_NAV_ITEMS = [
    ("dashboard", "📊", "nav_dashboard"),
    ("crop", "🌾", "nav_crop"),
    ("fertilizer", "🧪", "nav_fertilizer"),
    ("weather", "🌦️", "nav_weather"),
    ("irrigation", "💧", "nav_irrigation"),
    ("yield", "📈", "nav_yield"),
    ("cost", "💰", "nav_cost"),
    ("history", "📜", "nav_history"),
    ("profile", "👤", "nav_profile"),
    ("settings", "⚙️", "nav_settings"),
]

with st.sidebar:
    st.markdown(
        f"""
        <div class="sidebar-brand">
            {ui.get_logo_svg(38)}
            <div>
                <div class="sidebar-brand-title">{html.escape(T('app_name'))}</div>
                <div class="sidebar-brand-sub">{html.escape(T('active_session'))}</div>
            </div>
        </div>
        <div class="sidebar-user-box">
            <div class="user-avatar-circle">{html.escape(USER_INITIALS)}</div>
            <div style="overflow:hidden;">
                <div class="sidebar-user-name">{html.escape(USER_NAME)}</div>
                <div class="sidebar-user-email">{html.escape(USER_EMAIL)}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 1. Home
    st.button(
        f"🏠  {T('nav_home')}",
        key="side_home_btn",
        type="secondary",
        on_click=_open_public,
        args=("home",),
        width="stretch",
    )

    # 2..11. Dashboard through Settings
    active_page = st.session_state.get("current_page", "dashboard")
    for page_key, icon, label_key in PANEL_NAV_ITEMS:
        btn_type = "primary" if active_page == page_key else "secondary"
        st.button(
            f"{icon}  {T(label_key)}",
            key=f"side_nav_{page_key}",
            type=btn_type,
            on_click=navigate_to,
            args=(page_key,),
            width="stretch",
        )

    # 12. Logout
    st.markdown("<hr style='margin:0.85rem 0; border-color:rgba(23,107,69,0.14);'>", unsafe_allow_html=True)
    st.button(
        f"🚪  {T('logout_btn')}",
        key="side_logout_btn",
        type="secondary",
        on_click=perform_logout,
        width="stretch",
    )

# Common Top Navigation Bar (Consistent bordered header card across all 10 Farmer Panel pages)
active_meta = next((item for item in PANEL_NAV_ITEMS if item[0] == active_page), PANEL_NAV_ITEMS[0])
with st.container(border=True):
    nav_logo, nav_crumb, nav_lang, nav_user, nav_logout = st.columns(
        [1.9, 2.6, 1.35, 1.35, 1.05], vertical_alignment="center", gap="small"
    )

    with nav_logo:
        st.markdown('<div class="brand-home-btn">', unsafe_allow_html=True)
        st.button(
            f"🌿 {T('app_name')}",
            key="topbar_brand_home_btn",
            on_click=_open_public,
            args=("home",),
            width="stretch",
        )
        st.markdown("</div>", unsafe_allow_html=True)

    with nav_crumb:
        st.markdown(
            f"""
            <div style="padding:0.15rem 0.4rem;">
                <div class="top-nav-title" style="font-size:1.02rem; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">{active_meta[1]} {html.escape(T(active_meta[2]))}</div>
                <div class="top-nav-crumb" style="white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">{html.escape(T('app_name'))} / {html.escape(T(active_meta[2]))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with nav_lang:
        render_language_selector("topbar_lang_select")

    with nav_user:
        st.markdown('<div class="nav-pill-btn">', unsafe_allow_html=True)
        st.button(
            f"👤 {USER_NAME}",
            key="top_profile_btn",
            type="secondary",
            on_click=navigate_to,
            args=("profile",),
            width="stretch",
        )
        st.markdown("</div>", unsafe_allow_html=True)

    with nav_logout:
        st.markdown('<div class="nav-pill-btn">', unsafe_allow_html=True)
        st.button(
            f"🚪 {T('logout_btn')}",
            key="top_logout_btn",
            type="secondary",
            on_click=perform_logout,
            width="stretch",
        )
        st.markdown("</div>", unsafe_allow_html=True)

st.markdown("<div style='height:0.8rem;'></div>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# 6. Page Dispatcher
# ---------------------------------------------------------------------------
if active_page == "dashboard":
    farmer_pages.render_dashboard_page(USER, lang(), navigate_to)
elif active_page == "crop":
    farmer_pages.render_crop_page(USER, lang())
elif active_page == "fertilizer":
    farmer_pages.render_fertilizer_page(USER, lang())
elif active_page == "weather":
    farmer_pages.render_weather_page(USER, lang())
elif active_page == "irrigation":
    farmer_pages.render_irrigation_page(USER, lang())
elif active_page == "yield":
    farmer_pages.render_yield_page(USER, lang())
elif active_page == "cost":
    farmer_pages.render_cost_page(USER, lang())
elif active_page == "history":
    farmer_pages.render_history_page(USER, lang())
elif active_page == "profile":
    farmer_pages.render_profile_page(USER, lang(), perform_logout)
elif active_page == "settings":
    farmer_pages.render_settings_page(USER, lang())
else:
    farmer_pages.render_dashboard_page(USER, lang(), navigate_to)

ui.render_footer(T("footer_text"))
