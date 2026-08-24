"""八达通官网资讯 MCP Server 入口。"""

from __future__ import annotations

import json
from typing import Any

from mcp.server.fastmcp import FastMCP

from bdt_website_mcp.erp_client import ErpClient, get_settings
from bdt_website_mcp.schemas import (
    build_save_payload,
    coverimg_to_material_arr,
    summarize_information_categories,
    summarize_release_result,
    summarize_save_result,
    summarize_wechat_article,
)

mcp = FastMCP(
    "bdt-website",
    instructions=(
        "你是官网「保存资讯」助手。对用户说话必须用中文业务用语，"
        "禁止把英文工具名、参数名、JSON 字段甩给用户。"
        "流程：1) 先「查询资讯栏目」让用户选类别；"
        "2) 选定后直接「导入公众号并保存」或「保存资讯」（不要再问是否保存）；"
        "3) 保存后立刻给出中文说明的预览链接，并明确「已保存、尚未发布」；"
        "4) 用户确认预览无误后，必须调用「发布资讯」才会真正发布。"
        "注意：保存时的状态数字不等于已发布。resultType=1 为成功；有 resultMsg 时原样用中文转述。"
    ),
)


def _client() -> ErpClient:
    return ErpClient(get_settings())


def _preview_url(item_id: str | None) -> str | None:
    return get_settings().build_preview_url(item_id)


def _extract_saved_id(resp: dict[str, Any], *, fallback: str | None = None) -> str | None:
    data = resp.get("data")
    if isinstance(data, dict) and data.get("id") is not None:
        return str(data.get("id")).strip() or None
    if isinstance(data, str) and data.strip():
        return data.strip()
    if resp.get("id") is not None:
        return str(resp.get("id")).strip() or None
    return (fallback or "").strip() or None


def _attach_preview(result: Any) -> Any:
    item_id = getattr(result, "id", None)
    if item_id:
        result.preview_url = _preview_url(str(item_id))
        if getattr(result, "success", False):
            result.next_step = (
                "已保存，但还没有发布。"
                "请把预览链接发给用户打开核对；"
                "用户确认没问题后，再调用「发布资讯」完成发布。"
            )
    return result


def _dump(model: Any) -> str:
    if hasattr(model, "model_dump"):
        payload = model.model_dump(by_alias=True, exclude_none=True)
    else:
        payload = model
    return json.dumps(payload, ensure_ascii=False, indent=2)


@mcp.tool(
    title="查询资讯栏目",
    description="查询官网可保存的资讯栏目列表。保存前必须先调用，把栏目名称列给用户选择。",
)
def list_information_categories() -> str:
    """查询官网资讯栏目列表，供用户选择保存到哪个类别。"""
    client = _client()
    try:
        resp = client.list_information_tree()
    except Exception as exc:  # noqa: BLE001
        return _dump({"success": False, "message": str(exc)})

    result = summarize_information_categories(resp)
    out = result.model_dump(by_alias=True, exclude_none=True)
    if result.success:
        out["usageHint"] = (
            "请用中文把栏目名称和编号列给用户选择；"
            "用户选定后，再执行「导入公众号并保存」或「保存资讯」。"
            "对用户不要提英文工具名。"
        )
    return _dump(out)


@mcp.tool(
    title="抓取公众号文章",
    description="根据微信公众号链接抓取标题和正文，只抓取不保存。",
)
def fetch_wechat_article(url: str) -> str:
    """抓取微信公众号文章内容，不保存。

    Args:
        url: 微信文章链接，例如 https://mp.weixin.qq.com/s/xxxx
    """
    article_url = (url or "").strip()
    if not article_url:
        return _dump({"success": False, "message": "请提供微信文章 url"})
    if "mp.weixin.qq.com" not in article_url and "weixin.qq.com" not in article_url:
        return _dump(
            {
                "success": False,
                "message": "url 看起来不是微信公众号链接（需含 mp.weixin.qq.com）",
                "sourceUrl": article_url,
            }
        )

    client = _client()
    try:
        resp = client.get_135_editor_content(article_url)
    except Exception as exc:  # noqa: BLE001
        return _dump(
            {
                "success": False,
                "sourceUrl": article_url,
                "message": str(exc),
            }
        )

    draft = summarize_wechat_article(resp, source_url=article_url, include_full_content=True)
    return _dump(draft)


@mcp.tool(
    title="导入公众号并保存",
    description="抓取微信公众号文章并直接保存到所选栏目。保存后返回预览链接，此时尚未发布。",
)
def import_wechat_article(
    url: str,
    informations_id: str,
    status: int = 2,
    publish_date: str = "",
    language: str = "Chinese",
    item_id: str = "",
) -> str:
    """从微信公众号链接抓取内容并立即保存为官网资讯。

    Args:
        url: 微信文章链接
        informations_id: 栏目编号（先查询栏目并让用户选择）
        status: 保存状态字段，默认 2（不等于已发布）
        publish_date: 发布日期，格式 YYYY-MM-DD，可空
        language: 语言，默认 Chinese
        item_id: 更新已有资讯时传入
    """
    article_url = (url or "").strip()
    info_id = (informations_id or "").strip()
    if not article_url:
        return _dump({"success": False, "message": "请提供微信文章 url"})
    if not info_id:
        return _dump(
            {
                "success": False,
                "message": "请提供 informations_id（栏目 ID，对应 informations.id）",
            }
        )

    client = _client()
    try:
        resp = client.get_135_editor_content(article_url)
    except Exception as exc:  # noqa: BLE001
        return _dump(
            {
                "success": False,
                "sourceUrl": article_url,
                "message": f"抓取失败: {exc}",
            }
        )

    draft = summarize_wechat_article(resp, source_url=article_url, include_full_content=True)
    if not draft.success:
        return _dump(draft)

    title = (draft.title or "").strip()
    content = draft.content or ""
    if not title or not content.strip():
        return _dump(
            {
                "success": False,
                "sourceUrl": article_url,
                "message": "抓取成功但缺少标题或正文",
                "draft": draft.model_dump(by_alias=True, exclude_none=True),
            }
        )

    material_arr = draft.material_arr or coverimg_to_material_arr(draft.coverimg)
    payload = build_save_payload(
        title=title,
        content=content,
        informations_id=info_id,
        status=int(status),
        item_id=item_id,
        language=language,
        publish_date=publish_date,
        source=article_url,
        href_url=article_url,
        material_arr=material_arr,
        seo_remark=(draft.summary or ""),
        seo_title=title,
    )

    try:
        save_resp = client.save_data_item(payload)
    except Exception as exc:  # noqa: BLE001
        return _dump(
            {
                "success": False,
                "sourceUrl": article_url,
                "title": title,
                "informationsId": info_id,
                "message": f"保存失败: {exc}",
            }
        )

    result = summarize_save_result(
        save_resp,
        title=title,
        informations_id=info_id,
        status=int(status),
        publish_date=(publish_date or "").strip() or None,
        language=(language or "Chinese").strip() or "Chinese",
        item_id=_extract_saved_id(save_resp, fallback=(item_id or "").strip() or None),
    )
    result = _attach_preview(result)
    out = result.model_dump(by_alias=True, exclude_none=True)
    out["sourceUrl"] = article_url
    out["coverimg"] = draft.coverimg
    out["published"] = False
    return _dump(out)


@mcp.tool(
    title="保存资讯",
    description="按标题和正文直接保存官网资讯到所选栏目。保存后返回预览链接，此时尚未发布。",
)
def save_website_data_item(
    title: str,
    content: str,
    informations_id: str,
    status: int = 2,
    item_id: str = "",
    publish_date: str = "",
    language: str = "Chinese",
    source: str = "",
    sectitle: str = "",
    href_url: str = "",
    data_type: str = "",
    material_arr: str = "[]",
    video: str = "[]",
    seo_title: str = "",
    seo_key_word: str = "",
    seo_remark: str = "",
    force_authorise: int = 0,
    enable_comment: bool = False,
    listing_ids: str = "",
    init_click_num: str = "",
    init_read_num: str = "",
) -> str:
    """保存官网资讯到 ERP（website/dataItem/saveByMap）。选定栏目后直接保存，不要再问是否保存。

    若来源是微信公众号链接，优先用 import_wechat_article。
    保存成功不等于已发布；须用户预览后调用 release_website_data_item。

    Args:
        title: 资讯标题（必填）
        content: 资讯正文 HTML（必填，可含图片/视频标签）
        informations_id: 栏目 ID，对应请求字段 informations.id（必填）
        status: 保存状态字段，默认 2（不等于已发布）
        item_id: 资讯 ID；更新已有资讯时传入，新建可留空
        publish_date: 发布日期 YYYY-MM-DD，例如 2026-07-02
        language: 语言，默认 Chinese
        source: 来源
        sectitle: 副标题
        href_url: 外链地址（外链类资讯）
        data_type: 数据类型（可选）
        material_arr: 封面/素材 JSON 字符串
        video: 视频 JSON 字符串，默认 []
        seo_title: SEO 标题
        seo_key_word: SEO 关键字
        seo_remark: SEO 描述
        force_authorise: 是否强制授权，默认 0
        enable_comment: 是否允许评论
        listing_ids: 关联 listing（可选）
        init_click_num: 初始点击数
        init_read_num: 初始阅读数
    """
    title_text = (title or "").strip()
    body = content or ""
    info_id = (informations_id or "").strip()

    if not title_text:
        return _dump({"success": False, "message": "请提供 title（标题）"})
    if not body.strip():
        return _dump({"success": False, "message": "请提供 content（正文 HTML）"})
    if not info_id:
        return _dump(
            {
                "success": False,
                "message": "请提供 informations_id（栏目 ID，对应 informations.id）",
            }
        )

    payload = build_save_payload(
        title=title_text,
        content=body,
        informations_id=info_id,
        status=int(status),
        item_id=item_id,
        data_type=data_type,
        href_url=href_url,
        source=source,
        sectitle=sectitle,
        language=language,
        publish_date=publish_date,
        material_arr=material_arr,
        video=video,
        seo_title=seo_title,
        seo_key_word=seo_key_word,
        seo_remark=seo_remark,
        force_authorise=force_authorise,
        enable_comment=enable_comment,
        listing_ids=listing_ids,
        init_click_num=init_click_num,
        init_read_num=init_read_num,
    )

    client = _client()
    try:
        resp = client.save_data_item(payload)
    except Exception as exc:  # noqa: BLE001
        return _dump(
            {
                "success": False,
                "title": title_text,
                "informationsId": info_id,
                "message": str(exc),
            }
        )

    result = summarize_save_result(
        resp,
        title=title_text,
        informations_id=info_id,
        status=int(status),
        publish_date=(publish_date or "").strip() or None,
        language=(language or "Chinese").strip() or "Chinese",
        item_id=_extract_saved_id(resp, fallback=(item_id or "").strip() or None),
    )
    out = _attach_preview(result).model_dump(by_alias=True, exclude_none=True)
    out["published"] = False
    return _dump(out)


@mcp.tool(
    title="按完整数据保存资讯",
    description="用完整表单数据保存资讯（高级）。普通场景请用「保存资讯」或「导入公众号并保存」。",
)
def save_website_data_item_raw(
    payload_json: str,
) -> str:
    """用完整 JSON 载荷调用 website/dataItem/saveByMap（高级用法），选定后直接保存。

    适用于已从 ERP 抓到完整表单 JSON、或需要传非常规字段的场景。
    普通录入请优先用 save_website_data_item；公众号请用 import_wechat_article。
    保存成功不等于已发布，须再调 release_website_data_item。

    Args:
        payload_json: 完整请求体 JSON 字符串（须含 title、content、informations.id 等）
    """
    raw = (payload_json or "").strip()
    if not raw:
        return _dump({"success": False, "message": "请提供 payload_json"})

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        return _dump({"success": False, "message": f"payload_json 不是合法 JSON: {exc}"})

    if not isinstance(payload, dict):
        return _dump({"success": False, "message": "payload_json 必须是 JSON 对象"})

    title = str(payload.get("title") or "").strip()
    content = str(payload.get("content") or "")
    info_id = str(payload.get("informations.id") or payload.get("informationsId") or "").strip()

    if not title:
        return _dump({"success": False, "message": "payload 缺少 title"})
    if not content.strip():
        return _dump({"success": False, "message": "payload 缺少 content"})
    if not info_id:
        return _dump({"success": False, "message": "payload 缺少 informations.id"})

    if "informations.id" not in payload:
        payload = {**payload, "informations.id": info_id}
        payload.pop("informationsId", None)

    client = _client()
    try:
        resp = client.save_data_item(payload)
    except Exception as exc:  # noqa: BLE001
        return _dump({"success": False, "title": title, "message": str(exc)})

    result = summarize_save_result(
        resp,
        title=title,
        informations_id=info_id,
        status=payload.get("status") if isinstance(payload.get("status"), int) else None,
        publish_date=str(payload["publishDate"]) if payload.get("publishDate") else None,
        language=str(payload["language"]) if payload.get("language") else None,
        item_id=_extract_saved_id(
            resp,
            fallback=str(payload["id"]) if payload.get("id") else None,
        ),
    )
    out = _attach_preview(result).model_dump(by_alias=True, exclude_none=True)
    out["published"] = False
    return _dump(out)


@mcp.tool(
    title="发布资讯",
    description="将已保存的资讯正式发布。仅在用户确认预览无误后调用；confirm 必须为 true。",
)
def release_website_data_item(
    item_id: str,
    status: int = 2,
    confirm: bool = False,
) -> str:
    """发布官网资讯。

    Args:
        item_id: 资讯编号（保存成功后返回）
        status: 发布状态，默认 2
        confirm: 必须为 true 才会真正发布
    """
    cid = (item_id or "").strip()
    if not cid:
        return _dump({"success": False, "message": "请提供资讯编号"})

    preview = _preview_url(cid)
    if not confirm:
        return _dump(
            {
                "success": False,
                "preview": True,
                "message": "尚未发布。请先让用户打开预览链接核对；确认后将 confirm 设为 true 再发布。",
                "id": cid,
                "status": int(status),
                "previewUrl": preview,
            }
        )

    client = _client()
    try:
        resp = client.release_data_item(item_id=cid, status=int(status))
    except Exception as exc:  # noqa: BLE001
        return _dump(
            {
                "success": False,
                "id": cid,
                "status": int(status),
                "previewUrl": preview,
                "message": str(exc),
            }
        )

    result = summarize_release_result(
        resp,
        item_id=cid,
        status=int(status),
        preview_url=preview,
    )
    return _dump(result)


def main() -> None:
    get_settings().validate_credentials()
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
