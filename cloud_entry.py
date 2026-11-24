"""Streamlit Community Cloud 部署入口。

正式部署仍以 ``app.py`` 为入口（systemd unit / launcher.py）；本文件只用于
Streamlit Community Cloud：先按 Secrets 初始化首个超级管理员，再原样运行 app.py。

为什么需要它：Cloud 不会执行 ``reagent-manager --setup``，而空库没有任何账号，
登录页永远进不去。这里只在库里缺少该用户时创建一次，已存在则跳过，可安全重复执行。

Secrets 配置（Cloud 应用 Settings → Secrets）::

    BCLRM_BOOTSTRAP_ADMIN = "admin"
    BCLRM_BOOTSTRAP_PASSWORD = "至少6位"

未配置时不做任何事，应用照常启动（只是没有账号可登录）。
"""
import os
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _read_setting(key: str) -> str:
    """优先读环境变量，其次读 Streamlit Secrets。"""
    value = (os.environ.get(key) or "").strip()
    if value:
        return value
    try:
        import streamlit as st

        return str(st.secrets.get(key, "") or "").strip()
    except Exception:
        return ""


def _bootstrap_admin() -> None:
    username = _read_setting("BCLRM_BOOTSTRAP_ADMIN")
    password = _read_setting("BCLRM_BOOTSTRAP_PASSWORD")
    if not username or not password:
        return

    from config.settings import ensure_data_dirs
    from db.database import init_all_schemas
    from services.base.person_service import PersonService

    ensure_data_dirs()
    init_all_schemas()

    service = PersonService()
    if service.get_by_name(username) is None:
        service.create({"name": username, "role": "super_admin"})
        service.set_password(username, password)


_bootstrap_admin()

runpy.run_path(str(ROOT / "app.py"), run_name="__main__")
