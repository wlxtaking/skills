# 八达通官网资讯 MCP Server

基于第三方签名鉴权，调用永利通八达通 ERP：

- 栏目列表：`POST website/informations/simpleTreeDataForData?djrqformat=pcjson`
- 公众号抓取：`POST basedata/framework/get135EditorContent?djrqformat=pcjson`
- 资讯保存：`POST website/dataItem/saveByMap?djrqformat=pcjson`
- 资讯发布：`POST website/dataItem/releaseOrNot?djrqformat=pcjson`

支持通过 **`npx @takingwang/website-mcp`** 一键启动（Node 启动器 + Python MCP 实现）。

## 功能

| Tool | 说明 |
|------|------|
| `list_information_categories` | 查询可保存的资讯栏目（保存前必选） |
| `import_wechat_article` | 公众号链接 → 抓取 → 预览/保存（推荐） |
| `fetch_wechat_article` | 仅抓取公众号文章（不保存） |
| `save_website_data_item` | 按字段保存/更新官网资讯 |
| `save_website_data_item_raw` | 用完整 JSON 载荷保存（高级） |
| `release_website_data_item` | 预览通过后发布资讯 |

> 保存工具选定栏目后**直接写库**，返回 `previewUrl`。  
> **保存 ≠ 发布**：须再调 `release_website_data_item(confirm=true)`。  
> `resultType=1` 表示成功；有 `resultMsg` 时原样返回。

## 推荐流程

```text
list_information_categories（用户选栏目）
        ↓
import_wechat_article / save_website_data_item（confirm=true）
        ↓
previewUrl = https://test.8dt.com/news/{id}（用户预览）
        ↓
release_website_data_item（confirm=true）发布
```

## 公众号录入映射

```text
{"url":"https://mp.weixin.qq.com/s/xxxx"}
        ↓ get135EditorContent
name / content / coverimg / summary
        ↓ 映射后 saveByMap
官网资讯入库
```

| 返回字段 | 保存字段 |
|----------|----------|
| `name` | `title` |
| `content` | `content` |
| `coverimg` | `materialArr`（`[{"path":"...","type":"image"}]`） |
| `summary` | `seoRemark` |
| 原文 url | `source` / `hrefUrl` |

## 快速开始（npx）

前提：本机有 **Node.js ≥ 18**，以及 **uv** 或 **Python 3.10+**。

### 发布到 npm 后

```bash
npx -y @takingwang/website-mcp
```

Cursor / WorkBuddy `mcp.json`：

```json
{
  "mcpServers": {
    "bdt-website": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@takingwang/website-mcp"],
      "env": {
        "BDT_ERP_BASE_URL": "https://erptestdev.8dt.com/supply/",
        "BDT_ERP_SECRET": "your-secret",
        "BDT_ERP_CLIENT_ID": "your-client-id",
        "BDT_ERP_CU_ID": "your-cu-id",
        "BDT_ERP_USER_ID": "your-user-id",
        "BDT_ERP_DC": "your-dc"
      }
    }
  }
}
```

### 本地未发布时

```bash
npx -y /absolute/path/to/bdt_silks/mcp/bdt-website
```

## 环境变量

| 变量 | 说明 |
|------|------|
| `BDT_ERP_BASE_URL` | 默认测试环境 `https://erptestdev.8dt.com/supply/` |
| `BDT_ERP_SECRET` | 第三方 secret |
| `BDT_ERP_CLIENT_ID` | thirdClientId |
| `BDT_ERP_CU_ID` | thirdCuId |
| `BDT_ERP_USER_ID` | thirdUserId |
| `BDT_ERP_DC` | thirdDc |
| `BDT_ERP_TIMEOUT` | 普通接口超时秒数，默认 60 |
| `BDT_ERP_WECHAT_TIMEOUT` | 公众号抓取超时秒数，默认 120 |
| `BDT_ERP_PREVIEW_BASE_URL` | 前台预览前缀，默认 `https://test.8dt.com/news/` |

## 请求字段约定

对齐 ERP 前端 `saveByMap`：

| 字段 | 说明 |
|------|------|
| `title` | 标题（必填） |
| `content` | 正文 HTML（必填） |
| `informations.id` | 栏目 ID（必填） |
| `status` | 状态，示例常用 `2` |
| `id` | 资讯 ID；更新时传，新建可空 |
| `publishDate` | `YYYY-MM-DD` |
| `language` | 默认 `Chinese` |
| `materialArr` | 封面素材 JSON **字符串** |
| `video` | 视频 JSON **字符串**，默认 `[]` |
| `source` / `sectitle` / `hrefUrl` / SEO 字段 | 可选 |

`materialArr` 示例：

```json
[{"id":"1a01d6660d72740","name":"","path":"supply/ylbdt1/product/19f2062ab53e63d.png","type":"image"}]
```

## 跨系统注意

不要把 Windows 上的 `.venv` / `.npx-venv` 拷到 Mac（或反过来）。  
启动器会自动忽略异平台虚拟环境，并在本机重建；也可手动删除后重开：

```bash
# macOS / Linux
rm -rf .venv .npx-venv
```

```powershell
# Windows
Remove-Item -Recurse -Force .venv, .npx-venv -ErrorAction SilentlyContinue
```

## 本地开发

```bash
cd mcp/bdt-website
python -m venv .venv
# Windows:
.venv\Scripts\activate
pip install -e ".[dev]"
pytest
bdt-website-mcp
```

或用 uv：

```bash
uv sync --extra dev
uv run bdt-website-mcp
```

## 鉴权说明

签名算法与 `bdt-customer` / `bdt-product` 相同：

1. 将 `secret, thirdClientId, thirdtimestamp, thirdCuId, thirdUserId, thirdDc, apiPath` 字典序排序
2. 拼接后做 SHA1 hex，写入请求头 `djthirdsign`
3. `apiPath` 不含 host 与 query  
   - 栏目：`website/informations/simpleTreeDataForData`  
   - 抓取：`basedata/framework/get135EditorContent`  
   - 保存：`website/dataItem/saveByMap`  
   - 发布：`website/dataItem/releaseOrNot`
