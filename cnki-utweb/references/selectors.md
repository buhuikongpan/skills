# 站点结构、选择器与接口

脚本里已经编码的部分不必重记；这里放「改一处需要知道的东西」：为什么这么选、字段长什么样、失效了去哪儿找回来。

## utapi 契约（fastarch 探针实测，2026-11-30）

读接口已直接编码进 `utweb.py`（list/audit/draft-read）。全量底子：

- **鉴权**：HTTP 头 `authorization: <token>`，token 就是 `sessionStorage.ut_user_store` 里的 `token` 字段（base64，解开后 `校代码:学号:md5:hash` 四段）。不带 cookie、无签名、无加密。
- **⚠️ TLS 指纹拦截**：`getDocumentLiteratureList` 这类列表接口对 Python urllib/requests 的 TLS 指纹回 `code:-1 您没有该功能权限`（伪权限错误！同 token 浏览器里 200）。Windows 原生 curl（schannel）能过。`api_call` 的策略：urllib 先试，`code:-1` 自动降级 curl。排查时先怀疑这个，别去猜权限。
- **写接口**（当前未启用，留作直连备底）：保存草稿 = `POST /document/single/list/add`，JSON 体含 `subjectId/studentId/documentType/designTableId/studentYearId/documentSingleModuleId(=draftId)/isDraft:1/attachment:[]` + 每字段两个键 `column_<uniqueCode>` 和 `column_<uniqueCode>_titleZh`。响应 `{"code":200}`。
- **字段键从哪来**：`POST /designtable/getColumnInfos {designTableId}` → `data.column` 是个**内嵌 JSON 字符串**，解析后 `designTableColumnInfos[]` 每项含 `columnTitle / formTypeName(textarea|richtext) / uniqueCode / minLength / columnNotes / columnSort`。`column_<uniqueCode>` 就是这个 uniqueCode。designTableId 由 `POST /document/single/draft {subjectId,studentId,documentType}` 返回（顺带返回 `draftId`，无草稿时为空）。
- **草稿内容**：`POST /designtable/getDesignDetail {designTableId, fileId: <draftId>, menuPageCode, historyId: 0}` → `data` 直接是 `column_<uuid>: 内容` 映射。
- **附件**：`POST /file/getDocumentAttachmentDetail {number: <draftId>, menuPageCode}` → `data` 数组。上传走另一个 multipart 端点（未抓）。
- **审核状态字典**：`GET /document/single/getAuditList` → `data` 为 `[{label,value}]`（0=审核中 5=不审核 100=流程审核通过 101=不通过 r_4=待专业负责人 r_3=待指导教师 r_10=待第二导师）。列表行的 `isSubmit/hasSubmit/isNeedsSubmit` 也能判状态。
- **列表**：`POST /document/single/getDocumentLiteratureList {subjectName:"",studentYearClass:"",pageNum,pageSize,documentType}`。
- **其它已见端点**：`MenuPage/getDataByCode`、`Module/checkModule`、`SubjectUt/getSubjectById`、`academicYear/getSetTime`、`system/dictionary/noPageList?type=700x`、`doucument/documentformsort/...`（站方拼写 doucument）。

## 身份与路由

- 站点：哈尔滨工程大学本科生毕业设计（论文）管理系统，`https://u.cnki.net/utWeb/`
- 当前账号：学生 黄振欢 2023072233，智能制造工程，2026-2027 学年；`subjectId=4107`、`studentId=8355`、`secondId=7`、`majorId=62`
- hash 路由**必须**带 `dp=hrbeu`。缺了会被重定向到 `#/login` 并显示「域名拼写与学校使用的毕设系统域名不一致」的错误页——这个错和网络、登录状态都无关。
- 开题报告列表：`#/document/proposal?customType=008_004_001&code=008_004&dp=hrbeu`
- 开题报告表单：`#/document/literature/submit?subjectId=4107&…&documentType=008_004_001_001&menuPageCode=008_004_001_001&dp=hrbeu`
- 表单路由里的 `documentType` / `menuPageCode` 决定字段集合，其它文档（任务书、中期检查、指导记录）从这里换成各自的值。

## 登录态

- token 在 `sessionStorage.ut_user_store`（JSON，token 字段约 152 字符），**不是** Cookie（Cookie 只有 `SID`）。关浏览器窗口就没了，这也是必须常驻窗口的原因。
- `token-save` 把 token 存到 `~/.utweb/session.json`；`serve --restore` / `restart --restore` 用 `add_init_script` 在文档加载前写回 sessionStorage，再 goto 首页——跳过扫码。API 读命令的 token：CDP 实时读优先（永不过期），CDP 挂了才退 session.json。
- 浏览器（Chromium 内核，默认浏览器非 Chromium 时回退 Chrome/Edge）用独立 profile（`~/.utweb/profile`）跑在 `--remote-debugging-port=9333`，不与用户日常浏览器冲突。

## 列表页

`.el-table__row` 只有一行，行内文本按钮「提交」（`get_by_text('提交', exact=True)` 唯一可见）。点它跳进表单页。已提交后按钮会变成查看/编辑类文案，脚本按 `提交 → 编辑 → 查看详情 → 查看` 顺序找第一个可见的。

列表页的搜索区、其它文档的表单页（如「开题准备情况记录」`documentType=008_001_001_001`）同样有 `.el-form-item`，所以「在表单页」的判据必须是 `documentType` 命中且存在 `iframe[id^=ueditor]`，不能只看 `.el-form-item`。

## 表单页（`documentType=008_004_001_001`，7 个 `.el-form-item`）

| # | 字段 | 控件 | 约束（来自 label 第 2 行） |
|---|---|---|---|
| 0 | 起止时间 | textarea | `xxxx年xx月xx日至xxxx年xx月xx日（共xx周）` |
| 1 | 1、背景说明 | textarea | 不低于 200 字 |
| 2 | 2、主要内容 | **UEditor iframe** | 不低于 200 字；提示别插表格、图片 ≤400×300 |
| 3 | 3、工作方案 | textarea | 不低于 100 字 |
| 4 | 4、进度安排 | textarea | 无 |
| 5 | 5、主要参考资料 | textarea | 格式参照撰写规范 |
| 6 | 附件： | el-upload | ≤5 个，`.doc/.docx/.pdf/.wps/.rar/.zip` |

三条机制决定脚本怎么写：

- **label 是多行的**：第 1 行字段名，其余行是约束提示。字数下限、日期格式、富文本注意事项全在这一行里，所以校验直接读 label，而不是把阈值写死在代码里。字段名取第 1 行再切掉全角括号，得到 `5、主要参考资料`。
- **textarea 的 id 是运行时生成的**（`el-id-5835-1452` 这类），不能写死；按 `.el-form-item` 索引拿，赋值要穿透 Vue 的 v-model：`Object.getOwnPropertyDescriptor(proto,'value').set.call(ta, text)` 然后派发 `input`/`change`/`blur`。
- **UEditor**：实例挂在 `window.UE.instants`，key 每次进表单都变（`ueditorInstant0/2/…`），旧的实例不会被回收——按 `Object.keys(insts)[0]` 取会把内容写进已经不在页面上的死实例，`setContent` 返回成功但你看到、保存的都是旧文本。正确做法：拿 iframe 的 id（`ueditor_0`），找 `insts[k].iframe.id === frame.id` 的那个实例；写完用 iframe 的 `body.innerText` 核字数，对不上就退回直接写 `body.innerHTML` 再 `sync()`。`getContent()` 在死实例上会抛 `Cannot read properties of undefined (reading 'nodeType')`，回读一律走 iframe innerText。md 转 HTML 只需 `<p>` + `<br/>`。
- **上传**：隐藏的 `input.el-upload__input`，`set_input_files([...])` 直接喂本地路径，条件等待 `.el-upload-list__item-name` 数量增加（15s 超时），不固定 sleep。

按钮：`提交` / `保存草稿` / `取消`（`.el-button`）。提交后可能弹 `.el-message-box`，确认键文本是「确定」；结果提示在 `.el-message`。

## 页面卡死

对该表单路由整页 `reload()` 会让 SPA 停在四个点的 loading：`inner_text(body)` 为空、无 utapi 请求、改 hash 也不恢复（应用实例已坏）。`restart --restore` 是恢复手段。杀进程只按 `netstat -ano | findstr :9333` 拿到的 PID 精确结束，别按进程名批量杀。

## 重新勘探

`form` 打印当前表单真实字段；`dump --name X` 落盘 `html/txt/png/controls.json`（controls 里是全部 input/button/iframe 的 id、class、placeholder、可见性）。要抓接口就把 CDP 连接上挂 `page.on("response")` 再操作一遍页面，落盘后按 `utapi` 过滤。
