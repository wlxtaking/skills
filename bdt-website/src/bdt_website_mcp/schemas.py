"""官网资讯保存请求/响应模型。"""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class CamelModel(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True,
        ser_json_by_alias=True,
    )


class SaveDataItemResult(CamelModel):
    success: bool
    id: str | None = None
    title: str | None = None
    informations_id: str | None = Field(default=None, alias="informationsId")
    status: int | None = None
    publish_date: str | None = Field(default=None, alias="publishDate")
    language: str | None = None
    preview_url: str | None = Field(default=None, alias="previewUrl")
    result_type: Any = Field(default=None, alias="resultType")
    result_msg: str | None = Field(default=None, alias="resultMsg")
    request_id: str | None = Field(default=None, alias="requestId")
    data: Any = None
    message: str | None = None
    next_step: str | None = Field(default=None, alias="nextStep")


class InformationCategory(CamelModel):
    id: str
    name: str
    type: str | None = None
    idx: int | None = None


class InformationCategoryListResult(CamelModel):
    success: bool
    count: int = 0
    categories: list[InformationCategory] = Field(default_factory=list)
    result_type: Any = Field(default=None, alias="resultType")
    result_msg: str | None = Field(default=None, alias="resultMsg")
    request_id: str | None = Field(default=None, alias="requestId")
    message: str | None = None


class ReleaseDataItemResult(CamelModel):
    success: bool
    id: str | None = None
    status: int | None = None
    preview_url: str | None = Field(default=None, alias="previewUrl")
    result_type: Any = Field(default=None, alias="resultType")
    result_msg: str | None = Field(default=None, alias="resultMsg")
    request_id: str | None = Field(default=None, alias="requestId")
    message: str | None = None


class WechatArticleDraft(CamelModel):
    """get135EditorContent 抓取结果的精简草稿。"""

    success: bool
    source_url: str | None = Field(default=None, alias="sourceUrl")
    title: str | None = None
    summary: str | None = None
    coverimg: str | None = None
    material_arr: str | None = Field(default=None, alias="materialArr")
    content_length: int | None = Field(default=None, alias="contentLength")
    content_preview: str | None = Field(default=None, alias="contentPreview")
    content: str | None = None
    result_type: Any = Field(default=None, alias="resultType")
    result_msg: str | None = Field(default=None, alias="resultMsg")
    request_id: str | None = Field(default=None, alias="requestId")
    message: str | None = None


def _as_json_string(value: str | None, *, default: str) -> str:
    text = (value or "").strip()
    if not text:
        return default
    # 已是 JSON 字符串则校验后原样返回；否则当作普通字符串包一层
    try:
        json.loads(text)
        return text
    except json.JSONDecodeError:
        return json.dumps(text, ensure_ascii=False)


def normalize_coverimg_path(coverimg: str | None) -> str:
    """把封面路径规范成 materialArr.path 相对路径。"""
    value = (coverimg or "").strip()
    if not value:
        return ""
    if value.startswith("http://") or value.startswith("https://"):
        marker = "/images/"
        idx = value.find(marker)
        if idx >= 0:
            value = value[idx + len(marker) :]
        else:
            value = value.split("/")[-1]
    if value.startswith("images/"):
        value = value[len("images/") :]
    return value.lstrip("/")


def coverimg_to_material_arr(coverimg: str | None) -> str:
    """coverimg 相对路径 → materialArr JSON 字符串。"""
    path = normalize_coverimg_path(coverimg)
    if not path:
        return "[]"
    return json.dumps(
        [{"id": "", "name": "", "path": path, "type": "image"}],
        ensure_ascii=False,
    )


def summarize_wechat_article(
    resp: dict[str, Any],
    *,
    source_url: str,
    include_full_content: bool = True,
) -> WechatArticleDraft:
    result_type = resp.get("resultType")
    result_msg = resp.get("resultMsg") or resp.get("resultAllMsg")
    success = result_type in (1, "1", True) or (
        isinstance(result_msg, str) and "成功" in result_msg
    )
    title = str(resp.get("name") or "").strip() or None
    content = str(resp.get("content") or "")
    summary = str(resp.get("summary") or "").strip() or None
    coverimg = normalize_coverimg_path(str(resp.get("coverimg") or "")) or None
    material_arr = coverimg_to_material_arr(coverimg)
    preview = content.strip().replace("\n", " ")
    if len(preview) > 160:
        preview = preview[:160] + "…"
    return WechatArticleDraft(
        success=bool(success),
        sourceUrl=source_url,
        title=title,
        summary=summary,
        coverimg=coverimg,
        materialArr=material_arr if material_arr != "[]" else None,
        contentLength=len(content),
        contentPreview=preview or None,
        content=content if include_full_content and success else None,
        resultType=result_type,
        resultMsg=str(result_msg) if result_msg is not None else None,
        requestId=str(resp["requestId"]) if resp.get("requestId") is not None else None,
        message=None if success else (str(result_msg) if result_msg else "抓取公众号文章失败"),
    )


def build_save_payload(
    *,
    title: str,
    content: str,
    informations_id: str,
    status: int = 2,
    item_id: str = "",
    data_type: str = "",
    href_url: str = "",
    source: str = "",
    sectitle: str = "",
    language: str = "Chinese",
    publish_date: str = "",
    material_arr: str = "",
    video: str = "",
    seo_title: str = "",
    seo_key_word: str = "",
    seo_remark: str = "",
    force_authorise: int = 0,
    force_authorise_show: bool = False,
    enable_comment: bool = False,
    listing_ids: str = "",
    init_click_num: str = "",
    init_read_num: str = "",
    eb_ids: str = "",
    feed_id: str = "",
    view_count: str = "",
) -> dict[str, Any]:
    """组装 saveByMap 请求体（字段名对齐 ERP 前端）。"""
    payload: dict[str, Any] = {
        "status": int(status),
        "id": (item_id or "").strip(),
        "title": title.strip(),
        "dataType": (data_type or "").strip(),
        "hrefUrl": (href_url or "").strip(),
        "source": (source or "").strip(),
        "sectitle": (sectitle or "").strip(),
        "content": content,
        "forceAuthorise": int(force_authorise),
        "forceAuthoriseShow": bool(force_authorise_show),
        "enableComment": bool(enable_comment),
        "listingIds": (listing_ids or "").strip(),
        "initClickNum": (init_click_num or "").strip(),
        "initReadNum": (init_read_num or "").strip(),
        "seoTitle": (seo_title or "").strip(),
        "seoKeyWord": (seo_key_word or "").strip(),
        "seoRemark": (seo_remark or "").strip(),
        "ebIds": (eb_ids or "").strip(),
        "feedId": (feed_id or "").strip(),
        "viewCount": (view_count or "").strip(),
        "language": (language or "Chinese").strip() or "Chinese",
        "publishDate": (publish_date or "").strip(),
        "materialArr": _as_json_string(material_arr, default="[]"),
        "video": _as_json_string(video, default="[]"),
        "informations.id": informations_id.strip(),
    }
    return payload


def summarize_save_result(
    resp: dict[str, Any],
    *,
    title: str | None = None,
    informations_id: str | None = None,
    status: int | None = None,
    publish_date: str | None = None,
    language: str | None = None,
    item_id: str | None = None,
    preview_url: str | None = None,
) -> SaveDataItemResult:
    result_type = resp.get("resultType")
    result_msg = resp.get("resultMsg")
    success = result_type in (1, "1", True) or (
        isinstance(result_msg, str) and "成功" in result_msg
    )
    data = resp.get("data")
    resolved_id = item_id
    if isinstance(data, dict) and data.get("id") is not None:
        resolved_id = str(data.get("id"))
    elif isinstance(data, str) and data.strip():
        resolved_id = data.strip()
    msg = str(result_msg) if result_msg is not None else None
    return SaveDataItemResult(
        success=bool(success),
        id=resolved_id,
        title=title,
        informationsId=informations_id,
        status=status,
        publishDate=publish_date,
        language=language,
        previewUrl=preview_url,
        resultType=result_type,
        resultMsg=msg,
        requestId=str(resp["requestId"]) if resp.get("requestId") is not None else None,
        data=data,
        message=msg if msg else (None if success else "保存失败"),
        nextStep=(
            "已保存，但还没有发布。请把预览链接发给用户；"
            "用户确认没问题后，再执行「发布资讯」。"
            if success and preview_url
            else None
        ),
    )


def summarize_information_categories(resp: dict[str, Any]) -> InformationCategoryListResult:
    result_type = resp.get("resultType")
    result_msg = resp.get("resultMsg")
    success = result_type in (1, "1", True)
    raw = resp.get("data")
    items = raw if isinstance(raw, list) else []
    categories: list[InformationCategory] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        cid = item.get("id")
        name = item.get("name")
        if cid is None or not str(name or "").strip():
            continue
        categories.append(
            InformationCategory(
                id=str(cid),
                name=str(name).strip(),
                type=str(item["type"]) if item.get("type") is not None else None,
                idx=item.get("idx") if isinstance(item.get("idx"), int) else None,
            )
        )
    msg = str(result_msg) if result_msg is not None else None
    return InformationCategoryListResult(
        success=bool(success),
        count=len(categories),
        categories=categories,
        resultType=result_type,
        resultMsg=msg,
        requestId=str(resp["requestId"]) if resp.get("requestId") is not None else None,
        message=msg if msg else (None if success else "查询栏目失败"),
    )


def summarize_release_result(
    resp: dict[str, Any],
    *,
    item_id: str,
    status: int,
    preview_url: str | None = None,
) -> ReleaseDataItemResult:
    result_type = resp.get("resultType")
    result_msg = resp.get("resultMsg")
    success = result_type in (1, "1", True)
    msg = str(result_msg) if result_msg is not None else None
    return ReleaseDataItemResult(
        success=bool(success),
        id=item_id,
        status=status,
        previewUrl=preview_url,
        resultType=result_type,
        resultMsg=msg,
        requestId=str(resp["requestId"]) if resp.get("requestId") is not None else None,
        message=msg if msg else (None if success else "发布失败"),
    )
