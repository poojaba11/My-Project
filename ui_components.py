"""Reusable SaaS UI components and SVG artwork for Smart Agri Portal."""

from pathlib import Path
import base64
import html
import streamlit as st

ASSETS_DIR = Path(__file__).resolve().parent / "assets"


def get_image_data_uri(filename: str) -> str:
    """Return a base64 data URI for a local asset image, or empty string if missing."""
    img_path = ASSETS_DIR / filename
    if not img_path.exists():
        return ""
    suffix = img_path.suffix.lower().lstrip(".")
    mime = "image/jpeg" if suffix in {"jpg", "jpeg"} else f"image/{suffix}"
    encoded = base64.b64encode(img_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def load_styles() -> None:
    """Load the custom CSS design system."""
    css_path = ASSETS_DIR / "styles.css"
    if css_path.exists():
        css_text = css_path.read_text(encoding="utf-8")
        st.markdown(f"<style>{css_text}</style>", unsafe_allow_html=True)


def get_logo_svg(size: int = 40) -> str:
    """Inline SVG brand logo so it always renders crisply without external requests."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" '
        f'width="{size}" height="{size}" fill="none" style="flex-shrink:0;">'
        '<defs><linearGradient id="sapLogoG" x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse">'
        '<stop offset="0%" stop-color="#176B45"/><stop offset="100%" stop-color="#39A96B"/>'
        '</linearGradient></defs>'
        '<rect width="64" height="64" rx="16" fill="url(#sapLogoG)"/>'
        '<path d="M18 44C18 29 29 19 46 18C45 34 36 45 22 45C20.5 45 19.2 44.6 18 44Z" fill="#FFFFFF" fill-opacity="0.95"/>'
        '<path d="M18 45C25 38 33 30 43 22" stroke="#176B45" stroke-width="2.8" stroke-linecap="round"/>'
        '<circle cx="44" cy="21" r="3" fill="#A7F3D0"/>'
        '<path d="M27 36L27 29" stroke="#176B45" stroke-width="2.2" stroke-linecap="round"/>'
        '<path d="M33 31L39 31" stroke="#176B45" stroke-width="2.2" stroke-linecap="round"/>'
        '</svg>'
    )


def get_agri_illustration_svg() -> str:
    """Rich vector illustration of sunlit smart farmland for the auth split-screen."""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 240" width="100%" height="190" fill="none" style="margin-top:1rem;">'
        '<defs>'
        '<linearGradient id="skyG" x1="0" y1="0" x2="0" y2="240" gradientUnits="userSpaceOnUse">'
        '<stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.14"/>'
        '<stop offset="100%" stop-color="#FFFFFF" stop-opacity="0.02"/>'
        '</linearGradient>'
        '<linearGradient id="hill1" x1="0" y1="110" x2="560" y2="240" gradientUnits="userSpaceOnUse">'
        '<stop offset="0%" stop-color="#39A96B"/><stop offset="100%" stop-color="#1D7E4E"/>'
        '</linearGradient>'
        '<linearGradient id="hill2" x1="0" y1="140" x2="560" y2="240" gradientUnits="userSpaceOnUse">'
        '<stop offset="0%" stop-color="#6EE7B7" stop-opacity="0.85"/><stop offset="100%" stop-color="#176B45"/>'
        '</linearGradient>'
        '</defs>'
        '<rect x="0" y="0" width="560" height="240" rx="18" fill="url(#skyG)" stroke="rgba(255,255,255,0.18)"/>'
        '<circle cx="445" cy="58" r="28" fill="#FDE68A" fill-opacity="0.92"/>'
        '<circle cx="445" cy="58" r="42" fill="#FDE68A" fill-opacity="0.22"/>'
        '<path d="M0 155 Q130 95 270 148 T560 132 L560 240 L0 240 Z" fill="url(#hill1)"/>'
        '<path d="M0 175 Q170 135 330 180 T560 165 L560 240 L0 240 Z" fill="url(#hill2)"/>'
        '<path d="M40 220 Q200 185 520 218" stroke="rgba(255,255,255,0.28)" stroke-width="2" stroke-dasharray="6 6"/>'
        '<path d="M85 232 Q240 198 495 230" stroke="rgba(255,255,255,0.22)" stroke-width="2" stroke-dasharray="6 6"/>'
        '<g transform="translate(72, 108)">'
        '<line x1="20" y1="68" x2="20" y2="26" stroke="#ECFDF5" stroke-width="3" stroke-linecap="round"/>'
        '<circle cx="20" cy="20" r="8" fill="#A7F3D0"/>'
        '<circle cx="20" cy="20" r="14" stroke="#A7F3D0" stroke-opacity="0.45" stroke-width="2"/>'
        '</g>'
        '<g transform="translate(175, 118)">'
        '<path d="M18 55 L18 14" stroke="#ECFDF5" stroke-width="2.5" stroke-linecap="round"/>'
        '<ellipse cx="10" cy="24" rx="8" ry="4" transform="rotate(-25 10 24)" fill="#D1FAE5"/>'
        '<ellipse cx="26" cy="28" rx="8" ry="4" transform="rotate(25 26 28)" fill="#D1FAE5"/>'
        '<ellipse cx="10" cy="38" rx="8" ry="4" transform="rotate(-25 10 38)" fill="#A7F3D0"/>'
        '<ellipse cx="26" cy="42" rx="8" ry="4" transform="rotate(25 26 42)" fill="#A7F3D0"/>'
        '</g>'
        '<g transform="translate(225, 124)">'
        '<path d="M14 50 L14 14" stroke="#ECFDF5" stroke-width="2.5" stroke-linecap="round"/>'
        '<ellipse cx="7" cy="24" rx="7" ry="3.5" transform="rotate(-25 7 24)" fill="#D1FAE5"/>'
        '<ellipse cx="21" cy="28" rx="7" ry="3.5" transform="rotate(25 21 28)" fill="#D1FAE5"/>'
        '</g>'
        '<g transform="translate(360, 104)">'
        '<rect x="0" y="12" width="52" height="32" rx="8" fill="rgba(255,255,255,0.22)" stroke="rgba(255,255,255,0.55)"/>'
        '<line x1="26" y1="44" x2="26" y2="66" stroke="#ECFDF5" stroke-width="3"/>'
        '<path d="M12 28 L22 22 L30 30 L40 20" stroke="#A7F3D0" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
        '</g>'
        '</svg>'
    )


def render_auth_hero(pill: str, title: str, desc: str, chips: list) -> None:
    """Render the left split-screen hero panel on login/register pages."""
    chips_html = "".join(f'<span class="auth-chip">{html.escape(c)}</span>' for c in chips)
    svg_art = get_agri_illustration_svg()
    st.markdown(
        f"""
        <div class="auth-hero-panel">
            <div>
                <div class="auth-hero-pill">🌿 {html.escape(pill)}</div>
                <h1 class="auth-hero-title">{html.escape(title)}</h1>
                <p class="auth-hero-desc">{html.escape(desc)}</p>
                <div class="auth-feature-chips">{chips_html}</div>
            </div>
            <div>{svg_art}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(icon: str, title: str, subtitle: str) -> None:
    """Consistent SaaS header box at the top of feature pages."""
    st.markdown(
        f"""
        <div class="page-header-box">
            <h2 class="page-header-title">{icon} {html.escape(title)}</h2>
            <p class="page-header-sub">{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, sub: str = "") -> None:
    sub_html = f'<div class="kpi-sub">{html.escape(sub)}</div>' if sub else ""
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{html.escape(label)}</div>
            <div class="kpi-value">{html.escape(str(value))}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_feature_card(icon: str, title: str, desc: str) -> None:
    st.markdown(
        f"""
        <div class="feature-card">
            <div class="feature-icon-box">{icon}</div>
            <h4 class="feature-card-title">{html.escape(title)}</h4>
            <p class="feature-card-desc">{html.escape(desc)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_result_card(label: str, value: str, extra: str = "") -> None:
    extra_html = f'<p style="margin:0.35rem 0 0 0; color:#2D3B32; font-size:0.95rem;">{html.escape(extra)}</p>' if extra else ""
    st.markdown(
        f"""
        <div class="result-card">
            <div class="result-label">{html.escape(label)}</div>
            <div class="result-value">{html.escape(value)}</div>
            {extra_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_footer(text: str) -> None:
    st.markdown(
        f'<div class="app-footer">{html.escape(text)}</div>',
        unsafe_allow_html=True,
    )
