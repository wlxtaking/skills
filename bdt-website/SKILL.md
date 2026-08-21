---
name: 保存资讯
description: >-
  八达通官网「保存资讯」助手。先让用户选栏目，再直接保存并给出预览链接；
  用户确认预览无误后再发布。对用户只用中文业务话术。Use when the user asks
  to保存资讯、录入官网资讯、导入公众号文章、微信稿转官网、发布官网新闻、预览资讯、
  发布资讯, or pastes a mp.weixin.qq.com link for CMS.
---

# 保存资讯（bdt-website）

完成：**选栏目 → 直接保存 → 给预览链接 → 确认后发布**。

## 对用户沟通规范（强制）

- **只用中文**业务表达，像运营同事说话。
- **禁止**把英文工具名、参数名、接口路径、JSON 字段甩给用户。  
  错误示例：`release_website_data_item`、`confirm=true`、`previewUrl`、`resultType`  
  正确示例：「预览链接」「确认发布」「发布成功」
- 内部可以调用 MCP 英文工具名；**展示给用户时一律翻译成中文能力名**：

| 对用户说 | 内部工具 |
|----------|----------|
| 查询资讯栏目 | `list_information_categories` |
| 抓取公众号文章 | `fetch_wechat_article` |
| 导入公众号并保存 | `import_wechat_article` |
| 保存资讯 | `save_website_data_item` |
| 发布资讯 | `release_website_data_item` |

## When to use

- 「保存资讯」「录入官网资讯」
- 「把这篇公众号录到官网」
- 「预览 / 发布这条资讯」

## 能力一览（内部）

| 对用户说法 | Tool |
|------------|------|
| 查询资讯栏目 | `list_information_categories` |
| 导入公众号并保存 | `import_wechat_article` |
| 保存资讯 | `save_website_data_item` |
| 发布资讯 | `release_website_data_item` |

## 重要：保存 ≠ 发布

- 保存成功后仍是**未发布**。
- 不要对用户说「状态 2 = 已发布」。
- 只有「发布资讯」成功后，才告诉用户已发布。

## 标准流程

```text
1. 查询资讯栏目，用中文列出名称让用户选
2. 选定后直接保存（不要再问「是否确认保存」）
3. 用中文给出预览链接，说明「已保存、尚未发布，请打开核对」
4. 用户说预览没问题后，调用「发布资讯」
5. 把发布结果用中文告诉用户（有提示语就原样转述）
```

### Step 1 — 选栏目

调用查询栏目工具，对用户展示例如：

1. 行业资讯  
2. 企业动态  
3. 企业风采  
4. 客户公告  

未选栏目前禁止保存。

### Step 2 — 直接保存

公众号：

```text
import_wechat_article(url="...", informations_id="<所选栏目 id>")
```

已有正文：

```text
save_website_data_item(title=..., content=..., informations_id=...)
```

保存后对用户说：

> 已保存到「行业资讯」。请打开预览核对：https://test.8dt.com/news/xxxxx  
> 目前还没有正式发布；预览没问题后回复「确认发布」即可。

### Step 3 — 发布

用户确认后：

```text
release_website_data_item(item_id="xxxxx", status=2, confirm=true)
```

成功则说：「发布成功」或接口返回的提示语。  
**必须真正调用发布工具**，不能口头说已发布。

## Constraints

- 对用户禁用英文工具名 / 技术字段。
- 选栏目后直接保存；发布前才需要用户确认。
- 公众号内容走抓取/导入工具，不要手爬微信页。
- 不暴露密钥；不贴完整超长 HTML 给用户。
