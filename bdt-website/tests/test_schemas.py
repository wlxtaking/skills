"""payload / 微信抓取单测。"""

from __future__ import annotations

import json

from bdt_website_mcp.schemas import (
    build_save_payload,
    coverimg_to_material_arr,
    normalize_coverimg_path,
    summarize_save_result,
    summarize_wechat_article,
)


def test_build_save_payload_maps_informations_id() -> None:
    payload = build_save_payload(
        title="测试标题",
        content="<p>hello</p>",
        informations_id="19e05655cdec9f8",
        status=2,
        publish_date="2026-07-02",
        material_arr='[{"id":"1","path":"a.png","type":"image"}]',
    )
    assert payload["title"] == "测试标题"
    assert payload["content"] == "<p>hello</p>"
    assert payload["informations.id"] == "19e05655cdec9f8"
    assert payload["status"] == 2
    assert payload["publishDate"] == "2026-07-02"
    assert payload["language"] == "Chinese"
    assert payload["video"] == "[]"
    materials = json.loads(payload["materialArr"])
    assert materials[0]["path"] == "a.png"


def test_summarize_save_result_success() -> None:
    result = summarize_save_result(
        {"resultType": 1, "resultMsg": "保存成功", "requestId": "r1", "data": {"id": "abc"}},
        title="t",
        informations_id="info1",
        status=2,
    )
    assert result.success is True
    assert result.id == "abc"
    assert result.result_msg == "保存成功"


def test_coverimg_to_material_arr() -> None:
    path = "supplytest/ylbdt1/product/1a01ec02663ac42.png"
    assert normalize_coverimg_path(path) == path
    materials = json.loads(coverimg_to_material_arr(path))
    assert materials[0]["path"] == path
    assert materials[0]["type"] == "image"


def test_summarize_wechat_article() -> None:
    resp = {
        "resultType": 1,
        "resultMsg": "操作成功！",
        "requestId": "rid",
        "name": "测试标题",
        "summary": "摘要",
        "coverimg": "supplytest/ylbdt1/product/x.png",
        "content": "<p>正文很长很长</p>",
    }
    draft = summarize_wechat_article(
        resp,
        source_url="https://mp.weixin.qq.com/s/abc",
        include_full_content=True,
    )
    assert draft.success is True
    assert draft.title == "测试标题"
    assert draft.coverimg == "supplytest/ylbdt1/product/x.png"
    assert draft.content and "正文" in draft.content
    materials = json.loads(draft.material_arr or "[]")
    assert materials[0]["path"] == "supplytest/ylbdt1/product/x.png"


def test_summarize_information_categories() -> None:
    from bdt_website_mcp.schemas import summarize_information_categories

    resp = {
        "resultType": 1,
        "resultMsg": "查询成功",
        "data": [
            {"name": "资讯", "pid": "1"},
            {"name": "行业资讯", "id": "19e05655cd90aae", "type": "Information", "idx": 1},
            {"name": "企业动态", "id": "19e05655cdec9f8", "type": "Information", "idx": 2},
        ],
    }
    result = summarize_information_categories(resp)
    assert result.success is True
    assert result.count == 2
    assert result.categories[0].name == "行业资讯"
    assert result.categories[1].id == "19e05655cdec9f8"


def test_summarize_release_result() -> None:
    from bdt_website_mcp.schemas import summarize_release_result

    result = summarize_release_result(
        {"resultType": 1, "resultMsg": "发布成功", "requestId": "r2"},
        item_id="1a0230055359cd1",
        status=2,
        preview_url="https://test.8dt.com/news/1a0230055359cd1",
    )
    assert result.success is True
    assert result.message == "发布成功"
    assert result.preview_url.endswith("1a0230055359cd1")


def test_summarize_save_result_with_preview() -> None:
    result = summarize_save_result(
        {"resultType": 1, "resultMsg": "保存成功", "data": {"id": "1a0230055359cd1"}},
        title="t",
        informations_id="info1",
        status=2,
        preview_url="https://test.8dt.com/news/1a0230055359cd1",
    )
    assert result.success is True
    assert result.id == "1a0230055359cd1"
    assert result.preview_url is not None
    assert result.message == "保存成功"

