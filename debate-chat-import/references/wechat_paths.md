# 微信聊天记录：存在哪 / 怎么导出（Windows）

微信 PC 端**没有**官方「导出为 TXT/HTML」按钮（设置→聊天→备份与迁移 只能备份到手机/电脑，不产出可读文件）。要做整理只能走下面三条路。

## 一、本机数据目录（给你自己找，别直接发给别人）

### 微信 4.x（当前新版）

- 数据根目录由安装时选择，写在微信自己的配置里：`%APPDATA%\Tencent\xwechat\config\*.ini`（内容形如 `D:\Documents`）
- 常见位置：`<数据根>\xwechat_files\<wxid>_<4位后缀>\`
  - 聊天数据库：`db_storage\message\message_<n>.db`（**分片**，数量不固定，用 glob `message_*.db`）
  - 会话列表：`db_storage\session\session.db`；联系人/群：`db_storage\contact\contact.db`
  - 媒体：`db_storage\media_<n>.db`、图片按会话存在 `msg\attach\...` 下的 `.dat`（**加密**，改后缀打不开）
- 数据库是**加密**的 SQLite（SQLCipher），需要从内存/配置取 key 才能读 —— 不要手改，用导出工具

### 微信 3.x（旧版）

- 默认：`C:\Users\<用户名>\Documents\WeChat Files\<wxid>\`
  - 消息库：`Msg\Multi\MSG0.db` 等（同样加密）
  - 图片：`FileStorage\Image\...`（`.dat` 加密）

> 提醒：数据库/整个微信目录含隐私，只在本机处理，不要上传到外部服务或发给别人。给 AI 也只给**导出的文本/图片**，不给 `db_storage`。

## 二、可用的导出工具（任选其一，导出成 txt/csv/xlsx/html 后再交给本技能）

| 工具 | 形态 | 适用 | 备注 |
|---|---|---|---|
| **WeChatMsg / 留痕**（github.com/LC044/WeChatMsg 及其 4.0 适配 fork） | 开源 | 3.x 与 4.0 | 导出 HTML / CSV / XLSX / TXT，含图片；原仓库已停更，4.0 用社区 fork |
| **Wechat-Export**（github.com/minglin2012/Wechat-Export） | 开源，命令行/GUI | 4.1.x 实测 | 导出 HTML/CSV/Excel/PDF/TXT/JSON |
| 楼月微信聊天记录导出软件 | 商业 | 3.x/4.x | 图形界面，导出 HTM/TXT |

导出后把**目标群**的记录给本技能即可：选 CSV/XLSX/TXT/HTML 都行，`parse_chat.py` 会自动识别列名和时间格式；带图片的导出会把图片一并拆出。

## 三、最轻的三条替代路（不想装工具时）

1. **手动复制**：聊天窗口里选中需要的消息（右键→多选）→ 复制 → 粘贴进 txt，或直接贴给 AI
2. **截图**：把数据消息/图片截图存到一个文件夹 → `parse_chat.py <文件夹>` → AI 用 `read` 看图识别数字
3. **转发到「文件传输助手」**：把关键文件/图片先转存到本机文件夹，再指路径给技能

## 四、隐私边界

- 只处理**目标群、目标时间段**的记录；不要整库导出给 AI
- `chat_work/` 里的图片和 `messages.jsonl` 整理完是否保留由用户决定
