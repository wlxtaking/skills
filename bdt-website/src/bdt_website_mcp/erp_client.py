"""ERP 配置与 HTTP 客户端（官网资讯）。"""

from __future__ import annotations

import time
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import httpx
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

from bdt_website_mcp.auth import build_auth_headers, require_config

_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(_ENV_FILE)


class ErpSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="BDT_ERP_",
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    base_url: str = "https://erptestdev.8dt.com/supply/"
    secret: str = ""
    client_id: str = ""
    cu_id: str = ""
    user_id: str = ""
    dc: str = ""
    timeout: float = 60.0
    # 微信/135 抓取可能较慢，单独超时
    wechat_timeout: float = 120.0
    # 官网前台预览前缀，保存后拼成 {preview_base_url}{id}
    preview_base_url: str = "https://test.8dt.com/news/"

    @property
    def timeout_seconds(self) -> float:
        return self.timeout

    @property
    def wechat_timeout_seconds(self) -> float:
        return self.wechat_timeout

    def build_preview_url(self, item_id: str | None) -> str | None:
        cid = (item_id or "").strip()
        if not cid:
            return None
        base = (self.preview_base_url or "https://test.8dt.com/news/").rstrip("/")
        return f"{base}/{cid}"

    def validate_credentials(self) -> None:
        require_config(
            {
                "BDT_ERP_SECRET": self.secret,
                "BDT_ERP_CLIENT_ID": self.client_id,
                "BDT_ERP_CU_ID": self.cu_id,
                "BDT_ERP_USER_ID": self.user_id,
                "BDT_ERP_DC": self.dc,
            },
            [
                "BDT_ERP_SECRET",
                "BDT_ERP_CLIENT_ID",
                "BDT_ERP_CU_ID",
                "BDT_ERP_USER_ID",
                "BDT_ERP_DC",
            ],
        )


@lru_cache(maxsize=1)
def get_settings() -> ErpSettings:
    return ErpSettings()


class ErpClient:
    """调用八达通 ERP 官网资讯接口。"""

    SAVE_DATA_ITEM_API = "website/dataItem/saveByMap"
    GET135_EDITOR_API = "basedata/framework/get135EditorContent"
    INFORMATION_TREE_API = "website/informations/simpleTreeDataForData"
    RELEASE_DATA_ITEM_API = "website/dataItem/releaseOrNot"

    def __init__(self, settings: ErpSettings | None = None) -> None:
        self.settings = settings or get_settings()
        self.settings.validate_credentials()

    def _url(self, api_path: str) -> str:
        base = self.settings.base_url
        if not base.endswith("/"):
            base += "/"
        return urljoin(base, f"{api_path}?djrqformat=pcjson")

    def _post(
        self,
        api_path: str,
        payload: dict[str, Any],
        *,
        timeout: float | None = None,
        retries: int = 3,
    ) -> dict[str, Any]:
        headers = build_auth_headers(
            secret=self.settings.secret,
            third_client_id=self.settings.client_id,
            third_cu_id=self.settings.cu_id,
            third_user_id=self.settings.user_id,
            third_dc=self.settings.dc,
            api_path=api_path,
        )
        request_timeout = timeout if timeout is not None else self.settings.timeout_seconds
        last_error: Exception | None = None
        for attempt in range(max(1, retries)):
            try:
                with httpx.Client(timeout=request_timeout) as client:
                    response = client.post(
                        self._url(api_path), headers=headers, json=payload
                    )
                    response.raise_for_status()
                    data = response.json()
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                time.sleep(0.6 * (attempt + 1))
                continue
            if not isinstance(data, dict):
                raise RuntimeError(f"ERP 返回非 JSON 对象: {type(data)}")
            # 903: QPS 限流；901: 业务超时（微信抓取常见）
            if data.get("resultType") in (903, "903", 901, "901"):
                last_error = RuntimeError(
                    str(data.get("resultMsg") or data.get("resultAllMsg") or "请求限流/超时")
                )
                time.sleep(1.2 * (attempt + 1))
                headers = build_auth_headers(
                    secret=self.settings.secret,
                    third_client_id=self.settings.client_id,
                    third_cu_id=self.settings.cu_id,
                    third_user_id=self.settings.user_id,
                    third_dc=self.settings.dc,
                    api_path=api_path,
                )
                continue
            return data
        if last_error:
            raise RuntimeError(f"ERP 请求失败: {last_error}") from last_error
        raise RuntimeError("ERP 请求失败")

    def get_135_editor_content(self, url: str) -> dict[str, Any]:
        """抓取微信公众号文章（basedata/framework/get135EditorContent）。"""
        return self._post(
            self.GET135_EDITOR_API,
            {"url": url.strip()},
            timeout=self.settings.wechat_timeout_seconds,
            retries=3,
        )

    def list_information_tree(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """资讯栏目树（website/informations/simpleTreeDataForData）。"""
        return self._post(self.INFORMATION_TREE_API, payload or {})

    def save_data_item(self, payload: dict[str, Any]) -> dict[str, Any]:
        """保存官网资讯（website/dataItem/saveByMap）。"""
        return self._post(self.SAVE_DATA_ITEM_API, payload)

    def release_data_item(self, *, item_id: str, status: int = 2) -> dict[str, Any]:
        """发布/取消发布资讯（website/dataItem/releaseOrNot）。"""
        return self._post(
            self.RELEASE_DATA_ITEM_API,
            {"id": item_id.strip(), "status": int(status)},
        )
