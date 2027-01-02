# 书脉 · 读书智能体（Shumai Reading Agent）

「书脉」是一个**单文件、可离线运行**的读书学习智能体：搜书名/作者即可生成速读报告，导入 PDF / 扫描件 / DOC / DOCX / TXT / 图片可自动拆章、OCR 识字与按书名纠错；概念卡 + Canvas 动画讲解；内置书架与自测。
v1.1 起接入 **EQ 智能体（小阮）同款内核**：本地大模型配置 + 多步工具调用 + 长期读书记忆，成为真正会自己查书、翻书、出题、点评的读书智能体。

- 线上页面：https://vcnue66gx9cj.doubao.link/app/app_17mhe8fvus6
- Android APP（v1.5.0）：`dist/shumai-agent-v1.5.0.apk`（本次安装包随书脉直接交付；历史版本可在 Releases 查看）
- 豆包插件（个人）：书脉·读书智能体（name: `shumai-reader`，连接器 `shumai`，工具 `open_shumai`）
- 开源仓库：https://github.com/wanger1221/shumai-agent

## 功能一览

### 1. 读书 / 速读
- 首页搜书名、作者，或点「完整书库 · 共 61 本」直接挑书：内置 61 本（含传统经典 16 本、中医经典 7 本、堪舆文献 4 本、近现代经典 9 本、现当代名著 10 本、现代成长 20 余本）直接出精读速读报告；未收录时联网简介兜底
- **原文全本（21 本公版古籍）**：速读报告出现「📜 原文全本已收录」入口，可读全本/选卷原文，支持下拉选节、上一节/下一节；原文里选中词句照常查学者注解。现代版权书不收录全文，如实显示「原文说明」，引导正规渠道阅读或自行导入
- **名家领读 + 读法框架（61 本全覆盖）**：每本速读报告新增知名学者/教授的读后感受、他/她怎么读、3 步读法框架与「要不要读原文」建议（观点整理，非逐字引文，以原著为准）
- **原文 · 注疏 / 导读 · 注疏**：速读报告底部入口打开阅读器，长按/拖选不懂的词句 → 点「✦ 查注解」：先显示本地收录的真实学者注疏/论述（朱熹、王弼、郑玄、郭象、毛郑、三家注、杨伯峻、陈鼓应、钱穆、费孝通、罗翔、李泽厚、黄仁宇、夏志清等）并标注出处；再联网搜索别人写过的注解（默认百度百科公开词条；也可在「应用权限」里配置自己的后台注疏接口 POST `{query,book,author}` → `{items:[{scholar,src,note,url}]}`）。本地与联网分区标注，本地未收录如实提示，不伪造学者解释；现代书只提供书脉自写导读，不收录版权原文
- 导入书籍：TXT / MD / PDF（文字版 + 扫描版 OCR）/ DOC / DOCX / 图片截图
- 扫描件 / 图片 OCR 后按**书名、内置书库词、全文高频词**自动纠正形近字与标点（纠错引擎 v2）
- 速读报告：一句话主旨 + 关键论点 + 全书脉络（按章摘要/关键词/金句）+ 核心概念
- 概念卡：原文定义 → 一句话懂 → 打个比方 → 举个例 → Canvas 动画 / 四步分镜小剧场
- 自测：选词填空 3 题；阅读路线：按天安排
- 书架、收藏、全部数据在浏览器 localStorage 本地保存，不上传服务器

### 1.1 每日好书推荐（编辑精选 / 抖音读书 / 豆瓣 / 当当文学）

- 首页搜索框下方「每日推荐」卡片，每天自动从公开榜单同步**口碑好书**（已去掉番茄小说等短句爽文榜单）：
  - **好书推荐**：编辑精选池 40 本经典/通识好书，按日期轮换 12 本（与内置书库重合的可直接加入书架精读）
  - **抖音读书**：读取抖音公开热榜中读书/书单话题；没有时使用 24 本公认好书组成的「抖音读书热门池」按日期轮换（明确标注来源，不伪造实时排名）
  - **豆瓣**：豆瓣读书 Top250
  - **当当文学**：当当近 7 日文学畅销榜（过滤教材教辅/少儿绘本）
- 前端从 GitHub 上的 `data/daily-recommendations.json` 拉取（jsDelivr / raw / statically 三路并发，失败用上次缓存或内置示例书单兜底）
- **选书加入我的书库**：每条推荐右侧有「＋ 书库」可一键加入；也可点「选书」勾选多本后「加入书库」（可全选本页，切到具体榜单可挑该榜单全部条目）。内置书库有的直接进入已精读书架，其余进入首页「我的书库 · 待读」并持久保存；待读点「阅读」会联网生成速读结果，成功后自动转为已精读。已在书库的条目标注「✓ 已在书库」，不会重复加入。
- **手机编辑**：点「编辑」可增删推荐、改书名/作者/来源/推荐理由/链接，保存后本机立即生效；填 GitHub Token 后可「发布到云端」写回仓库，多设备同步，且后续每日更新会保留带 `edited:true` 的条目
- 仓库 `scripts/update_daily_recs.py` 与 `.github/workflows/update-daily-recs.yml` 每天北京时间 06:10 自动抓取提交
- 数据仅供发现好书，来自公开榜单/话题，不保证实时性与完整版权页信息

### 1.2 应用权限（手机可直接改）

- 首页右上角盾牌图标打开「应用权限与联网」：联网检索、每日好书自动同步、大模型/智能体、后台续读与重开直达、本地保存书架与笔记 5 个开关，随时开关、立即生效并保存在本机
- 安卓 APP 内点「打开系统应用权限设置」可直接跳到本应用的系统权限页（`MainActivity` 新增 `ShumaiNative.openAppSettings()`），由用户在手机上查看/修改联网等系统权限

### 2. 智能体模式（EQ · 小阮同款内核）
右上角齿轮 或 输入框上方「⚡ 接入大模型」打开**智能体设置**：
- 只要兼容 OpenAI `/chat/completions` 的接口即可（内置预设：DeepSeek、豆包·火山方舟、通义千问、智谱、Kimi、OpenAI、自定义）
- 填入 Base URL / 模型名 / API Key，只保存在本机浏览器
- 多步工具循环（最多 6 步）：模型输出 `{"tool":"…","args":{…}}` → 本地执行 → 把结果回灌 → 再决策 → 最终回复
- 回答过程中气泡顶部实时显示工具调用轨迹（如：读取读书档案 → 出一道自测题 → 写入读书记忆）

**智能体可调用的工具（11 个）**

| 工具 | 作用 |
| --- | --- |
| `get_profile` | 读取读书档案：书架、当前书、自测统计、最近作答、长期读书记忆 |
| `list_shelf` | 查看书架、示例书、内置书库 |
| `open_book` | 按书名/作者翻开书架/示例书/内置书库中的某一本 |
| `get_chapters` | 查看当前书的全书脉络 |
| `read_chapter` | 细读第 N 章（速览、关键词、金句、正文节选） |
| `search_book` | 在当前书里找相关原文（最多 3 条） |
| `explain_concept` | 返回概念讲解并在屏幕打开概念卡（含动画） |
| `reading_plan` | 生成按天阅读路线 |
| `quiz_question` | 基于当前书出一道选词填空，进入「等作答」状态 |
| `save_note` | 把薄弱点 / 偏好 / 提醒写入长期读书记忆 |
| `find_annotation` | 在真实学者注解库中查字词句的权威注解与出处（未收录如实说明） |

**做题闭环**：`quiz_question` 出题后，用户的下一句话即视为作答（支持 `A/B/C/D` 或直接写答案）→ 本地判分并写入记忆 → 把「题、选项、你的回答、对错、原句」交给模型点评 → 模型可调用 `save_note` 记下薄弱点。

**降级保护**：网页直连大模型若被网络 / 跨域（CORS）拦截或 Key 失效，会自动提示原因并降级用本地速读引擎回答，不影响原有功能。

**快捷说**：「让书脉自己安排」= 先读档案再决定带读章节 / 出题 / 给下一步建议，直接开做。

## 目录结构

```
E:\开源软件\书脉智能体
├── src/index.html          # H5 完整源码（单文件：HTML+CSS+JS，无构建依赖）
├── android/                # Android 原生外壳（WebView + ShumaiNative 原生网络通道 + 文件选择）
│   ├── AndroidManifest.xml
│   ├── src/com/shumai/agent/MainActivity.java
│   ├── res/                # 主题、应用名、各密度启动图标
│   └── assets/index.html   # 构建时由 src/index.html 同步
├── build_apk.ps1           # 一键构建签名 APK（复用「小阮」目录的 JDK17 + Android SDK 34）
├── dist/                   # 构建产物 APK（gitignore，发布在 GitHub Releases）
├── plugin/                 # 豆包个人插件工程（shumai-reader：mcp.json / plugin.json / SKILL.md / 图标）
├── scripts/
│   ├── publish.ps1         # 发布 H5 到豆包托管（app_17mhe8fvus6）
│   ├── sync-github.ps1     # 提交并同步到 GitHub（每次修改后运行）
│   └── update_daily_recs.py # 每日好书推荐抓取（编辑精选/抖音/豆瓣/当当文学）
├── data/daily-recommendations.json  # 每日推荐数据（Actions 每天自动更新）
├── .github/workflows/update-daily-recs.yml # 每日 06:10 自动更新 workflow
├── 修改记录.md              # 每次修改都在这里追加一条
├── README.md
└── .gitignore
```

## Android APP

```powershell
# 构建 APK（需要 JDK 17 + Android SDK build-tools 34；默认复用 E:\开源软件\小阮\tools）
pwsh -File build_apk.ps1
# 产物：dist\shumai-agent-v1.2.0.apk（中文名副本：dist\书脉-读书智能体-v1.2.0.apk）
adb install -r dist\shumai-agent-v1.2.0.apk
```

- APP 内置整份书脉页面，**离线可用**（速读、概念动画、书架等都在本地）
- 小阮同款 `ShumaiNative` 原生 HTTPS 通道：APP 内调用大模型不走 WebView 的 CORS 限制
- 支持从手机里选择 PDF / DOC / DOCX / TXT / 图片导入
- 签名文件 `keystore/shumai-release.keystore`（本地保存，不提交）；包名 `com.shumai.agent`

## 本地预览

直接用浏览器打开 `src/index.html` 即可（纯静态，无后端）。

## 接入大模型

1. 打开页面，点右上角齿轮（或输入框上方的「⚡ 接入大模型」）
2. 选择服务商预设，或选「自定义」填任意 OpenAI 兼容接口的 Base URL（如 `https://api.deepseek.com/v1`）
3. 填模型名与 API Key → 「保存并启用」
4. 在书桌里直接提问，或说「让书脉自己安排」

> 提示：部分服务商不允许浏览器跨域直连；此时页面会提示并自动降级本地模式。可改用允许 CORS 的服务商 / 自己的反代。

## 发布与同步（每次修改后）

```powershell
# 1) 发布 H5 新版到线上
powershell -ExecutionPolicy Bypass -File scripts\publish.ps1

# 2) 在 修改记录.md 追加一条，然后提交并推送到 GitHub
powershell -ExecutionPolicy Bypass -File scripts\sync-github.ps1 -Message "feat: 本次改了什么"
```

GitHub 首次使用需在仓库根目录放 `.github_token`（已被 gitignore，不会提交）：一个具有 `repo` 权限的 GitHub Personal Access Token。`sync-github.ps1` 会用它自动创建 `wanger1221/shumai-agent` 仓库（若不存在）并推送 `main`。

## 许可

MIT License