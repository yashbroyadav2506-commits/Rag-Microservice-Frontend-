import os
from html import escape

import requests
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError


def get_api_url() -> str:
    environment_url = os.getenv("BACKEND_URL") or os.getenv("API_URL")
    if environment_url:
        return environment_url.rstrip("/")

    try:
        secrets_url = st.secrets.get("BACKEND_URL") or st.secrets.get("API_URL")
    except StreamlitSecretNotFoundError:
        secrets_url = None

    return (secrets_url or "http://localhost:8000").rstrip("/")


API_URL = get_api_url()


def api_post(path: str, *, headers: dict[str, str] | None = None, **kwargs):
    response = requests.post(f"{API_URL}{path}", headers=headers, timeout=300, **kwargs)
    if not response.ok:
        try:
            detail = response.json().get("detail", response.text)
        except ValueError:
            detail = response.text
        raise RuntimeError(f"API error ({response.status_code}): {detail}")
    return response.json()


def inject_custom_css() -> None:
    interface_font = st.session_state.get("interface_font_size", 15)
    response_font = st.session_state.get("response_font_size", 18)
    dark_mode = st.session_state.get("dark_mode", False)
    palette = {
        "page": "#1B1B1A" if dark_mode else "#FAF9F6",
        "sidebar": "#20201F" if dark_mode else "#F4F2EF",
        "surface": "#2D2D2B" if dark_mode else "#FFFEFC",
        "input": "#30302E" if dark_mode else "#FFFFFF",
        "surface_hover": "#363634" if dark_mode else "#F3F1ED",
        "user_message": "#2A2A29" if dark_mode else "#F0F0F0",
        "assistant_message": "#1B1B1A" if dark_mode else "#FFFEFC",
        "assistant_border": "transparent" if dark_mode else "#E5E5E5",
        "code": "#242423" if dark_mode else "#F4F4F4",
        "text": "#EEEDEA" if dark_mode else "#333333",
        "muted": "#B9B7B2" if dark_mode else "#666666",
        "border": "#41413F" if dark_mode else "#E5E5E5",
        "header": "rgba(27, 27, 26, 0.94)" if dark_mode else "rgba(250, 249, 246, 0.94)",
        "input_shadow": "0 5px 22px rgba(0, 0, 0, 0.28)" if dark_mode else "0 4px 6px rgba(0, 0, 0, 0.05)",
        "badge": "#2D2D2B" if dark_mode else "#F0EFEC",
        "badge_text": "#E2E0DC" if dark_mode else "#3D3B37",
        "quick_action": "#2D2D2B" if dark_mode else "#FFFFFF",
        "quick_action_text": "#EEEDEA" if dark_mode else "#1A1A1A",
    }
    sidebar_visibility_css = ""
    if not st.session_state.get("token"):
        sidebar_visibility_css = """
        [data-testid="stSidebar"],
        [data-testid="collapsedControl"],
        [data-testid="stSidebarCollapsedControl"] {
            display: none !important;
        }
        """
    st.markdown(
        f"""
        <style>
        {sidebar_visibility_css}

        :root {{
            --interface-font-size: {interface_font}px;
            --response-font-size: {response_font}px;
            --page-bg: {palette["page"]};
            --sidebar-bg: {palette["sidebar"]};
            --surface: {palette["surface"]};
            --input-bg: {palette["input"]};
            --surface-hover: {palette["surface_hover"]};
            --user-message-bg: {palette["user_message"]};
            --assistant-message-bg: {palette["assistant_message"]};
            --assistant-border-color: {palette["assistant_border"]};
            --code-bg: {palette["code"]};
            --text-color: {palette["text"]};
            --muted-color: {palette["muted"]};
            --border-color: {palette["border"]};
            --header-bg: {palette["header"]};
            --input-shadow: {palette["input_shadow"]};
            --badge-bg: {palette["badge"]};
            --badge-color: {palette["badge_text"]};
            --quick-action-bg: {palette["quick_action"]};
            --quick-action-color: {palette["quick_action_text"]};
            color-scheme: {"dark" if dark_mode else "light"};
        }}

        body,
        .stApp,
        [data-testid="stAppViewContainer"] {{
            background: var(--page-bg);
            color: var(--text-color);
            font-family: 'Inter', 'Segoe UI', sans-serif !important;
            font-size: var(--interface-font-size) !important;
        }}

        [data-testid="stHeader"] {{
            background: var(--header-bg);
        }}

        [data-testid="stBottom"],
        [data-testid="stBottomBlockContainer"] {{
            background: var(--page-bg) !important;
            background-color: var(--page-bg) !important;
        }}

        [data-testid="stBottom"]::before,
        [data-testid="stBottomBlockContainer"]::before {{
            background: linear-gradient(transparent, var(--page-bg)) !important;
        }}

        [data-testid="stMainBlockContainer"] {{
            box-sizing: border-box;
            max-width: 800px !important;
            margin: 0 auto !important;
            padding: 2rem 1.5rem 100px !important;
        }}

        [data-testid="stMain"] p,
        [data-testid="stMain"] li {{
            color: var(--text-color) !important;
            font-family: 'Inter', 'Segoe UI', sans-serif !important;
            font-size: var(--interface-font-size) !important;
            line-height: 1.65 !important;
        }}

        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] label,
        [data-testid="stCaptionContainer"] {{
            color: var(--muted-color) !important;
            font-family: 'Inter', 'Segoe UI', sans-serif !important;
            font-size: var(--interface-font-size) !important;
            line-height: 1.6 !important;
        }}

        h1, h2, h3, h4 {{
            color: var(--text-color) !important;
        }}

        [data-testid="stSidebar"] {{
            background: var(--sidebar-bg);
            border-right: 1px solid var(--border-color);
        }}

        [data-testid="stSidebar"] [data-testid="stSidebarContent"],
        [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {{
            min-height: calc(100vh - 1rem);
        }}

        [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {{
            display: flex;
            flex-direction: column;
        }}

        [data-testid="stSidebarUserContent"] > div {{
            display: flex;
            flex: 1;
            flex-direction: column;
            min-height: 100%;
        }}

        [data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"] {{
            flex: 1;
            min-height: 100%;
        }}

        [data-testid="stSidebarUserContent"] [data-testid="stVerticalBlock"]
        > [data-testid="stLayoutWrapper"]:has([class*="st-key-sidebar-settings"]) {{
            margin-top: auto !important;
        }}

        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {{
            font-size: calc(var(--interface-font-size) - 1px) !important;
        }}

        [data-testid="stSidebar"] [class*="st-key-sidebar-settings"] {{
            position: sticky;
            bottom: 0;
            z-index: 5;
            margin-top: auto;
            padding: 0.75rem 0 0.25rem;
            border-top: 1px solid var(--border-color);
            background: var(--sidebar-bg);
            box-shadow: 0 -8px 18px rgba(0, 0, 0, 0.04);
        }}

        .settings-heading {{
            margin: 0;
            color: var(--text-color);
            font-size: 1rem;
            font-weight: 600;
        }}

        [data-testid="stForm"] {{
            border: 1px solid var(--border-color);
            border-radius: 14px;
            background: var(--surface);
        }}

        h1 {{
            color: var(--text-color) !important;
            font-family: Georgia, serif !important;
            font-size: 2rem !important;
            font-weight: 400 !important;
            letter-spacing: -0.035em;
        }}

        [data-testid="stChatMessage"] {{
            margin: 0.75rem 0;
            padding: 1.5rem;
            border: 1px solid var(--border-color);
            border-radius: 12px;
            background: transparent;
            color: var(--text-color);
            line-height: 1.65;
            box-shadow: none;
        }}

        [data-testid="stChatMessage"] p,
        [data-testid="stChatMessage"] li {{
            color: var(--text-color) !important;
            line-height: 1.65 !important;
        }}

        [data-testid="stChatMessage"][aria-label*="user" i],
        [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {{
            background: var(--user-message-bg);
        }}

        [data-testid="stChatMessage"][aria-label*="assistant" i],
        [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) {{
            background: var(--assistant-message-bg);
            border-color: var(--assistant-border-color);
        }}

        [data-testid="stChatMessage"][aria-label*="assistant" i]
        [data-testid="stChatMessageContent"],
        [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"])
        [data-testid="stChatMessageContent"] {{
            font-size: var(--response-font-size) !important;
            line-height: 1.65 !important;
        }}

        [data-testid="stChatMessage"] pre {{
            padding: 1rem;
            border: 1px solid var(--border-color);
            border-radius: 12px;
            background: var(--code-bg);
            color: var(--text-color);
            font-family: 'Fira Code', 'Courier New', monospace;
        }}

        [data-testid="stChatMessage"] code {{
            border-radius: 4px;
            background: var(--code-bg);
            color: var(--text-color);
            font-family: 'Fira Code', 'Courier New', monospace;
            font-size: 0.94em;
        }}

        [data-testid="stChatMessage"] pre code {{
            background: transparent;
        }}

        [data-testid="stChatInput"] {{
            border: 1px solid var(--border-color);
            border-radius: 12px;
            background: var(--input-bg);
            box-shadow: var(--input-shadow);
            transition: border-color 120ms ease, box-shadow 120ms ease;
        }}

        [data-testid="stChatInput"]:focus-within {{
            border-color: {"#737C8A" if dark_mode else "#AAB5C2"};
            box-shadow: 0 0 0 2px {"rgba(115, 124, 138, 0.18)" if dark_mode else "rgba(170, 181, 194, 0.22)"};
        }}

        [data-testid="stChatInput"] textarea {{
            color: var(--text-color) !important;
            font-family: 'Inter', 'Segoe UI', sans-serif !important;
            font-size: var(--interface-font-size) !important;
        }}

        [data-testid="stAppViewContainer"] input:not([type="checkbox"]):not([type="radio"]):not([type="range"]),
        [data-testid="stAppViewContainer"] textarea {{
            background: var(--input-bg) !important;
            color: var(--text-color) !important;
            font-size: var(--interface-font-size) !important;
        }}

        [data-testid="stAppViewContainer"] input:not([type="checkbox"]):not([type="radio"]):not([type="range"])::placeholder,
        [data-testid="stAppViewContainer"] textarea::placeholder {{
            color: var(--muted-color) !important;
            opacity: 1;
        }}

        [data-testid="stSidebar"] [data-testid="stBaseButton-primary"],
        [data-testid="stSidebar"] button[kind="primary"] {{
            min-height: 2.75rem;
            border: 1px solid #454441 !important;
            border-radius: 9px;
            background: #30302E !important;
            color: #FFFFFF !important;
            font-weight: 600;
        }}

        [data-testid="stSidebar"] [data-testid="stBaseButton-primary"] *,
        [data-testid="stSidebar"] button[kind="primary"] * {{
            color: #FFFFFF !important;
        }}

        [data-testid="stSidebar"] [data-testid^="stBaseButton-secondary"],
        [data-testid="stSidebar"] button[kind="secondary"] {{
            border-color: var(--border-color) !important;
            background: var(--surface) !important;
            color: var(--text-color) !important;
        }}

        [data-testid="stSidebar"] [data-testid^="stBaseButton-secondary"] * {{
            color: var(--text-color) !important;
        }}

        [data-testid="stMain"] [data-testid^="stBaseButton-secondary"] {{
            min-height: 3rem;
            border: 1px solid var(--border-color) !important;
            border-radius: 12px;
            background: var(--surface) !important;
            color: var(--text-color) !important;
            transition: border-color 120ms ease, background 120ms ease;
        }}

        [data-testid="stMain"] [data-testid^="stBaseButton-secondary"] *,
        [data-testid="stMain"] button[kind="secondary"] * {{
            color: var(--text-color) !important;
        }}

        [data-testid="stMain"] button[kind="secondary"] {{
            border: 1px solid var(--border-color) !important;
            border-radius: 12px;
            background: var(--surface) !important;
            color: var(--text-color) !important;
        }}

        [data-testid="stMain"] [class*="st-key-quick-action-"] button {{
            min-height: 3rem;
            border: 1px solid var(--border-color) !important;
            border-radius: 12px;
            background: var(--quick-action-bg) !important;
            color: var(--quick-action-color) !important;
            opacity: 1 !important;
            transition: none !important;
        }}

        [data-testid="stMain"] [class*="st-key-quick-action-"] button * {{
            color: var(--quick-action-color) !important;
        }}

        [data-testid="stMain"] [data-testid^="stBaseButton-secondary"]:hover,
        [data-testid="stMain"] button[kind="secondary"]:hover {{
            background: var(--surface-hover) !important;
        }}

        [data-testid="stMain"] [class*="st-key-quick-action-"] button:hover,
        [data-testid="stMain"] [class*="st-key-quick-action-"] button:active {{
            border-color: var(--border-color) !important;
            background: var(--quick-action-bg) !important;
            color: var(--quick-action-color) !important;
            transform: none !important;
        }}

        .welcome-state {{
            display: flex;
            min-height: 42vh;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            padding: 2rem 0 1rem;
            text-align: center;
        }}

        .welcome-greeting {{
            color: var(--text-color);
            font-family: Georgia, serif;
            font-size: 2.5rem;
            letter-spacing: -0.04em;
        }}

        .welcome-greeting span {{
            color: #E0783F;
        }}

        .welcome-subtitle {{
            margin-top: 0.75rem;
            color: var(--muted-color);
            font-family: 'Inter', 'Segoe UI', sans-serif;
            font-size: var(--interface-font-size);
            line-height: 1.6;
        }}

        .source-badges {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.45rem;
            margin-top: 0.75rem;
        }}

        .source-badge {{
            display: inline-block;
            padding: 4px 9px;
            border: 1px solid var(--border-color);
            border-radius: 7px;
            background: var(--badge-bg);
            color: var(--badge-color);
            font-family: "Cascadia Code", Consolas, monospace;
            font-size: 0.88rem;
            line-height: 1.45;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def initialize_session_state() -> None:
    if "messages" not in st.session_state:
        st.session_state.messages = list(st.session_state.get("chat_history", []))
    st.session_state.setdefault("recent_repositories", [])
    st.session_state.setdefault("dark_mode", False)
    st.session_state.setdefault("settings_open", False)


def render_theme_toggle() -> None:
    dark_mode = st.session_state.get("dark_mode", False)
    icon = "☀️" if dark_mode else "🌙"
    target_mode = "bright" if dark_mode else "dark"
    if st.button(icon, help=f"Switch to {target_mode} mode", key="theme_toggle"):
        st.session_state.dark_mode = not dark_mode
        st.rerun()


def render_settings_section() -> None:
    with st.container(key="sidebar-settings"):
        if st.session_state.get("settings_open", False):
            st.markdown(
                '<p class="settings-heading">Appearance Settings</p>',
                unsafe_allow_html=True,
            )
            theme_column, _ = st.columns([1, 5])
            with theme_column:
                render_theme_toggle()
            st.slider(
                "Interface Font Size",
                min_value=12,
                max_value=20,
                value=15,
                key="interface_font_size",
            )
            st.slider(
                "Response Font Size",
                min_value=14,
                max_value=24,
                value=18,
                key="response_font_size",
            )

        settings_column, _ = st.columns([1, 5])
        with settings_column:
            if st.button(
                "⚙️",
                help=(
                    "Close appearance settings"
                    if st.session_state.settings_open
                    else "Open appearance settings"
                ),
                key="settings_toggle",
            ):
                st.session_state.settings_open = not st.session_state.settings_open
                st.rerun()

def render_source_badges(sources: list[str]) -> None:
    if not sources:
        return
    badges = "".join(
        f'<span class="source-badge">📄 {escape(source)}</span>'
        for source in sources
    )
    st.markdown(
        f'<div class="source-badges">{badges}</div>',
        unsafe_allow_html=True,
    )


def render_authentication() -> None:
    st.markdown(
        '<div class="welcome-state"><div class="welcome-greeting">'
        "Let's code <span>*</span></div>"
        '<div class="welcome-subtitle">A focused workspace for exploring your code.</div></div>',
        unsafe_allow_html=True,
    )
    mode = st.radio("Account", ["Log in", "Create account"], horizontal=True)
    with st.form("authentication"):
        username = st.text_input("Username", max_chars=64)
        password = st.text_input("Password", type="password", max_chars=256)
        submitted = st.form_submit_button(mode)

    if submitted:
        path = "/login" if mode == "Log in" else "/register"
        try:
            result = api_post(path, json={"username": username, "password": password})
            st.session_state.token = result["access_token"]
            st.session_state.username = result["username"]
            st.session_state.messages = []
            st.session_state.recent_repositories = []
            st.rerun()
        except (requests.RequestException, RuntimeError, KeyError) as exc:
            st.error(str(exc))


def render_sidebar(headers: dict[str, str]) -> None:
    with st.sidebar:
        st.markdown("### Codebase Copilot")

        if st.button("+ New Chat", use_container_width=True):
            st.session_state.messages = []
            st.session_state.pop("pending_prompt", None)
            st.rerun()

        st.divider()
        st.subheader("Recent Repositories")
        repositories = st.session_state.get("recent_repositories", [])
        if repositories:
            for repository in repositories:
                st.caption(repository)
        else:
            st.caption("Repositories you ingest will appear here.")

        st.divider()
        st.subheader("Connect a repository")
        repo_url = st.text_input(
            "GitHub Repository URL",
            placeholder="https://github.com/username/repo",
            key="repo_url",
        )
        if st.button(
            "Ingest Repository",
            type="primary",
            use_container_width=True,
            disabled=not repo_url.strip(),
        ):
            try:
                with st.spinner(
                    "Cloning and analyzing repository... This may take a few minutes."
                ):
                    result = api_post(
                        "/ingest_repo",
                        headers=headers,
                        json={"repo_url": repo_url.strip()},
                    )
                if not isinstance(result, dict) or not isinstance(
                    result.get("message"), str
                ):
                    raise RuntimeError(
                        "The repository service returned an invalid response."
                    )
                recent_repositories = list(
                    st.session_state.get("recent_repositories", [])
                )
                recent_repositories = [
                    repo for repo in recent_repositories if repo != repo_url.strip()
                ]
                st.session_state.recent_repositories = [
                    repo_url.strip(),
                    *recent_repositories[:4],
                ]
                st.success(result["message"])
            except (requests.RequestException, RuntimeError, KeyError) as exc:
                st.error(str(exc))

        st.caption(
            "Note: Only small to medium repositories are supported on the free tier."
        )
        st.divider()
        st.caption(f"Signed in as {st.session_state.username}")
        if st.button("Log out", use_container_width=True):
            st.session_state.clear()
            st.rerun()
        render_settings_section()


def render_quick_actions() -> None:
    quick_actions = (
        ("Explain Code", "Explain the main components and flow of this codebase."),
        ("Find Bug", "Help me investigate a potential bug in this codebase."),
        ("Write Tests", "Suggest useful tests for the most important code paths."),
    )
    columns = st.columns(3)
    for column, (label, prompt) in zip(columns, quick_actions):
        action_clicked = False
        with column:
            with st.container(key=f"quick-action-{label.lower().replace(' ', '-')}"):
                action_clicked = st.button(label, use_container_width=True)
        if action_clicked:
            st.session_state.pending_prompt = prompt
            st.rerun()


def render_chat_main(headers: dict[str, str]) -> None:
    st.title("Codebase Copilot")
    question = st.chat_input("How can I help you today?")
    pending_prompt = st.session_state.pop("pending_prompt", None)
    question = question or pending_prompt
    messages = st.session_state.messages

    if not messages and not question:
        st.markdown(
            '<div class="welcome-state"><div class="welcome-greeting">'
            "Let's code <span>*</span></div>"
            '<div class="welcome-subtitle">Explore, understand, and improve your codebase.</div></div>',
            unsafe_allow_html=True,
        )
        render_quick_actions()

    for message in messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message["role"] == "assistant":
                render_source_badges(message.get("sources", []))

    if question:
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        try:
            with st.spinner("Thinking..."):
                result = api_post(
                    "/query",
                    headers=headers,
                    json={"question": question},
                )
            if not isinstance(result, dict) or not isinstance(
                result.get("answer"), str
            ):
                raise RuntimeError(
                    "The question-answering service returned an invalid response."
                )

            sources = result.get("sources", [])
            if not isinstance(sources, list) or not all(
                isinstance(source, str) for source in sources
            ):
                raise RuntimeError(
                    "The question-answering service returned invalid sources."
                )

            assistant_message = {
                "role": "assistant",
                "content": result["answer"],
                "sources": sources,
            }
            st.session_state.messages.append(assistant_message)
            with st.chat_message("assistant"):
                st.markdown(result["answer"])
                render_source_badges(sources)
        except (requests.RequestException, RuntimeError, KeyError) as exc:
            st.error(str(exc))


st.set_page_config(page_title="Codebase Copilot", page_icon="💬", layout="wide")
initialize_session_state()

if st.session_state.get("token"):
    request_headers = {"Authorization": f"Bearer {st.session_state.token}"}
    render_sidebar(request_headers)

inject_custom_css()

if st.session_state.get("token"):
    render_chat_main(request_headers)
else:
    render_authentication()
