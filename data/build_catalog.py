# -*- coding: utf-8 -*-
"""把 GitHub 检索结果构建成网站目录数据。
- merged_all.json: 近一年活跃仓库（GitHub Search API）
- readme_extract.json / readme_cn.json: README 安装命令提取
- CURATED: 人工编写的中文名/分类/简介/安装备注（仅对有把握的仓库）
"""
import json, re, datetime, os

BASE = os.path.dirname(os.path.abspath(__file__))

def load(name):
    p = os.path.join(BASE, name)
    if os.path.exists(p):
        return json.load(open(p, encoding="utf-8"))
    return {}

merged = load("merged_all.json")
readme_top = load("readme_extract.json")
readme_cn = load("readme_cn.json")

# ---------- 分类 ----------
CATS = {
    "guide":   "入门 · 技能市场与合集",
    "product": "产品 · 运营 · 增长",
    "content": "内容创作 · 自媒体",
    "design":  "设计 · 视频 · PPT",
    "data":    "数据 · 研究 · 学习",
    "office":  "效率工具 · 自动化",
    "dev":     "编程开发 · 工程质量",
    "career":  "求职 · 职场",
}

# 自动分类关键词（按优先级从上到下；只保留强信号，避免宽泛单词误判）
RULES = [
    ("career", ["resume", "job search", "interview", "求职", "简历", "面试", "招聘", "career coach"]),
    ("product", ["marketing", "growth", "seo", "sem", "product manager", "prd", "竞品", "运营", "增长",
                 "小红书", "xiaohongshu", "wecom", "企微", "社群", "电商", "ecommerce", "tiktok shop",
                 "pm skill", "营销", "私域", "转化", "投放", "用户增长", "留存", "召回", "客户成功"]),
    ("content", ["writing", "writer", "copywriting", "文案", "写作", "公众号", "wechat", "小说", "novel",
                 "短视频", "shortvideo", "video script", "自媒体", "去ai", "humanizer", "公文", "rednote",
                 "选题", "内容运营", "爆款", "小红书"]),
    ("design", ["ui/ux", "figma", "ppt", "slide", "presentation", "poster", "logo", "diagram",
                "视频剪辑", "视频生成", "video editing", "video generation", "海报", "插画",
                "原型", "prototype", "draw.io", "信息图", "排版", "设计系统", "3d model", "动画"]),
    ("data", ["research", "academic", "论文", "scientific", "data analysis", "analytics",
              "数据分析", "统计", "知识管理", "obsidian", "deep research", "文献", "调研", "可视化"]),
    ("office", ["excel", "word", "pdf", "docx", "xlsx", "飞书", "lark", "google workspace",
                "browser", "playwright", "automation", "自动化", "chrome", "爬虫", "scrape",
                "crawler", "文档", "表格", "wps", "邮件", "calendar", "日程", "会议纪要", "ocr"]),
    ("dev", ["code review", "debug", "refactor", "security", "vulnerab", "代码", "编程",
             "developer", "frontend", "backend", "react", "typescript", "lint", "ci/cd",
             "deploy", "devops", "coding", "软件开发", "单元测试", "代码审查"]),
    ("guide", ["awesome", "marketplace", "plugin", "skills collection", "curated", "directory",
               "技能合集", "技能市场", "导航", "教程", "tutorial", "starter", "资源清单"]),
]

def auto_cat(r):
    text = " ".join([r.get("full_name", ""), r.get("description", "") or "",
                      " ".join(r.get("topics", []))]).lower()
    for cat, kws in RULES:
        for kw in kws:
            if kw.lower() in text:
                return cat
    return "office"

# 类型判定：合集/市场 / 单个技能 / 平台工具 / 教程
def kind_of(r):
    text = (r.get("description", "") or "").lower() + " " + r.get("full_name", "").lower()
    if any(k in text for k in ["awesome", "marketplace", "directory", "curated list", "collection of",
                               "技能库", "合集", "技能包", "1000+", "4028", "452", "277", "139"]):
        return "合集/市场"
    if any(k in text for k in ["platform", "self-hosted", "client", "dashboard", "framework", "低代码",
                               "中台", "管理系统", "sdk", "runtime", "proxy", "gateway", "relay",
                               "中转", "客户端", "浏览器", "terminal", "ide"]):
        return "工具/平台"
    if any(k in text for k in ["tutorial", "guide", "教程", "入门", "learn"]):
        return "教程/资源"
    return "单个技能"

# 安装方式类型（用于前端徽章与说明）
def install_type_of(cmd):
    c = (cmd or "").lower()
    if "marketplace add" in c or "plugin marketplace" in c:
        return "插件市场"
    if "npx skills add" in c or "npx -y skills" in c:
        return "npx 一键"
    if "git clone" in c:
        return "手动克隆"
    if ("curl " in c or "wget " in c) and ("bash" in c or "sh " in c or "| sh" in c):
        return "脚本安装"
    if "pip install" in c:
        return "Python 包"
    if "npm install" in c or "pnpm add" in c or "yarn add" in c:
        return "Node 包"
    if "brew install" in c:
        return "Homebrew"
    if "uvx" in c or "uv tool" in c:
        return "uv 工具"
    return "查看 README"

# ---------- 人工精选 ----------
# (repo): (中文名, 分类, 一句话简介, 安装备注[可空], 标签[可空])
CURATED = {
 # 入门 / 市场 / 合集
 "anthropics/skills": ("Anthropic 官方技能库", "guide", "Claude 官方维护的 Agent Skills 示例与规范，包含文档、表格、PPT、PDF 等常用技能，是判断技能质量的基准。", "", ["官方","免费"]),
 "anthropics/claude-plugins-official": ("Claude 官方插件目录", "guide", "Anthropic 官方整理的高质量 Claude Code 插件与技能市场，可直接用 /plugin 安装。", "", ["官方","插件市场"]),
 "ComposioHQ/awesome-claude-skills": ("Claude 技能精选清单", "guide", "社区维护的 Claude Skills 资源大全，按用途分类，适合先逛一圈找灵感。", "", ["导航","合集"]),
 "VoltAgent/claude-code-skills": ("1000+ 技能合集", "guide", "从官方开发团队等来源精选的 1000 多个 Claude Code 技能，覆盖开发、写作、办公等。", "", ["合集","高星"]),
 "sickn33/agentic-awesome-skills": ("4028 个可复用技能库", "guide", "面向 Claude Code、Codex、Cursor、Gemini CLI 的 4000+ 可复用技能，带核心包。", "", ["合集","超大量"]),
 "VoltAgent/awesome-openclaw-skills": ("OpenClaw 技能精选", "guide", "从 ClawHub 6000+ 技能中筛出的 OpenClaw 技能合集，适合 OpenClaw 用户。", "", ["合集","OpenClaw"]),
 "wshobson/agents": ("插件·智能体·技能市场", "guide", "Claude Code / Codex / Cursor 等通用的插件、子智能体、技能与命令市场。", "", ["插件市场"]),
 "davila7/claude-code-templates": ("Claude Code 组件模板库", "guide", "技能、命令、钩子、MCP 等组件的注册表与命令行工具，可一键生成配置。", "", ["模板","CLI"]),
 "github/awesome-copilot": ("GitHub Copilot 官方资源", "guide", "GitHub 官方社区贡献的指令、智能体、技能与配置，用于最大化 Copilot 能力。", "", ["官方","Copilot"]),
 "openai/skills": ("OpenAI Codex 技能目录", "guide", "OpenAI 官方的 Codex Skills 目录，适合使用 Codex CLI 的用户。", "", ["官方","Codex"]),
 "agentskills/agentskills": ("Agent Skills 规范文档", "guide", "Agent Skills 的官方规范与文档，想自己写技能时先看它。", "", ["规范","开发"]),
 "laolaoshiren/claude-code-skills-zh": ("中文精选技能库（452+）", "guide", "中文社区整理的 452 个高质量 Claude Code 技能，按场景分类，中文说明更友好。", "", ["中文","合集"]),
 "jnMetaCode/superpowers-zh": ("Superpowers 中文增强包", "guide", "知名技能框架 Superpowers 的汉化版，提供需求拆解、计划、调试等一整套工作流。", "", ["中文","工作流"]),
 "KKKKhazix/khazix-skills": ("卡兹克技能合集", "guide", "数字生命卡兹克开源的技能集合，含多模型协作、信息分析、整理等实用技能。", "", ["中文","合集"]),
 "liyupi/ai-guide": ("鱼皮 AI 资源与零基础教程", "guide", "程序员鱼皮的 AI 资源大全与 Vibe Coding 保姆级教程，适合零基础入门。", "", ["中文","教程"]),
 "xianyu110/awesome-openclaw-tutorial": ("OpenClaw 中文教程", "guide", "OpenClaw 从安装到上手的中文教程合集，含常见问题与配置。", "", ["中文","教程"]),
 "alchaincyf/nuwa-skill": ("女娲：把人蒸馏成技能", "guide", "把某位专家的思维方式、决策启发式和表达风格提炼成可复用技能，适合做个人经验沉淀。", "", ["中文","思维蒸馏"]),
 "virgiliojr94/book-to-skill": ("把书变成技能", "guide", "把书籍和文档自动结构化为可检索、可调用的 Agent 技能，方便学习与引用。", "", ["知识管理"]),
 "JimLiu/baoyu-skills": ("宝玉技能集", "guide", "知名博主宝玉整理的 Claude Code 技能集合，偏内容创作与效率场景。", "", ["中文","合集"]),
 "vinvcn/mattpocock-skills-zh-CN": ("Matt Pocock 技能汉化", "guide", "TypeScript 专家 Matt Pocock 的技能包简体中文版，适合前端与类型工程。", "", ["中文","前端"]),
 "zLanqing/codex-claude-academic-skills": ("学术研究技能合集", "guide", "面向科研与论文写作的技能集合，覆盖选题、文献、写作、润色、审稿。", "", ["中文","学术"]),

 # 开发
 "addyosmani/agent-skills": ("生产级工程技能", "dev", "Google 工程师 Addy Osmani 整理的生产级 AI 编程技能，覆盖代码质量、测试与交付。", "", ["工程质量"]),
 "garrytan/gstack": ("可信代码交付套件", "dev", "给 AI 写的代码加审查、QA、危险命令拦截和 PR 流程，降低“能跑但不靠谱”的风险。", "", ["代码审查","安全"]),
 "alibaba/open-code-review": ("阿里代码审查工具", "dev", "阿里大规模实战的代码审查工具，混合架构，安全快速，可接入 AI 审查。", "", ["代码审查","阿里"]),
 "mksglu/context-mode": ("上下文压缩插件", "dev", "本地插件，把工具输出挡在上下文窗口之外，显著减少 token 占用。", "", ["省token"]),
 "headroomlabs-ai/headroom": ("上下文压缩工具", "dev", "在工具输出、日志、文件和 RAG 片段进入大模型前压缩，减少约两成 token。", "", ["省token"]),
 "rtk-ai/rtk": ("命令行 Token 压缩代理", "dev", "对常见开发命令的输出做压缩，可减少 60%-90% 的 token 消耗，单文件 Rust 实现。", "", ["CLI","省token"]),
 "JuliusBrussee/caveman": ("极简回答技能", "dev", "让 AI 用更少的 token 回答问题，避免长篇大论，适合追求效率的开发者。", "", ["省token"]),
 "shanraisshan/claude-code-best-practice": ("Claude Code 最佳实践", "dev", "从 vibe coding 到工程化智能体的实践指南，含大量配置与工作流示例。", "", ["教程"]),
 "OthmanAdi/planning-with-files": ("文件式规划技能", "dev", "用 Markdown 文件做任务规划，中断后可恢复进度，适合长周期开发。", "", ["项目管理"]),
 "Graphify-Labs/graphify": ("代码知识图谱", "dev", "把代码库、文档、SQL、配置和 PDF 转成可查询的知识图谱，帮助 AI 理解项目。", "", ["知识图谱"]),
 "DeusData/codebase-memory-mcp": ("代码库记忆 MCP", "dev", "为 AI 智能体连接代码、文档和基础设施的本地代码智能，建立持久索引。", "", ["MCP","记忆"]),
 "oraios/serena": ("语义检索与编辑工具", "dev", "强大的 MCP 工具包，提供代码语义检索与编辑能力，支持多种语言。", "", ["MCP","代码理解"]),
 "elementalsouls/Claude-BugHunter": ("漏洞挖掘技能包", "dev", "88 个技能与 17 个斜杠命令，用于授权范围内的缺陷挖掘与红队测试。仅可用于合法授权场景。", "", ["安全","需授权"]),
 "mukul975/Anthropic-Cybersecurity-Skills": ("网络安全技能库", "dev", "817 个结构化网络安全技能，映射 MITRE ATT&CK 等框架，仅用于合规安全工作。", "", ["安全","合规"]),
 "zhaoxuya520/reverse-skill": ("逆向与渗透技能路由", "dev", "逆向工程、授权渗透测试与安全研究的技能路由包，仅限合法授权用途。", "", ["安全","需授权"]),

 # 产品 / 运营 / 增长
 "coreyhaines31/marketingskills": ("营销增长技能包", "product", "面向 AI 智能体的营销技能：转化率优化、文案、SEO、数据分析与增长实验。", "", ["营销","增长"]),
 "phuryn/pm-skills": ("产品经理技能市场", "product", "100+ 产品经理技能、命令与插件，覆盖从需求发现到策略、落地的全流程。", "", ["产品经理"]),
 "wuwu119/lenny-pm-skills": ("Lenny 产品经理技能（中文）", "product", "基于 Lenny Rachitsky 产品洞察的 86 个产品管理技能，中文翻译版。", "", ["中文","产品经理"]),
 "killvxk/pm-skills-zh": ("PM 技能市场中文版", "product", "65 个产品经理技能与 36 个工作流的简体中文版，翻译自海外 PM Skills 市场。", "", ["中文","产品经理"]),
 "beautfulmt/PM-K12--skills": ("产品全流程工作流", "product", "从需求调研、PRD、交互原型、功能验收到数据分析的完整产品工作流技能。", "", ["中文","PRD"]),
 "konglong87/superPM": ("超级产品经理技能", "product", "面向产品经理的 AI 工具技能，一键跑通产品管理全生命周期。", "", ["中文","产品经理"]),
 "Fokkyp/claude-skills": ("产品经理实战技能", "product", "在商业环境测试过的产品经理技能，含竞品分析、需求文档等。", "", ["产品经理"]),
 "ShenyuanNext/wepr-growth-skills": ("97 个增长技能", "product", "覆盖品牌战略、SEO/GEO、客户运营、海外公关、社媒拓词、短视频选题等增长技能。", "", ["中文","增长"]),
 "vivy-yi/xiaohongshu-skills": ("小红书运营 139 项技能", "product", "完整的小红书运营技能体系：内容创作、账号运营、互动、数据分析、电商转化与平台规则。", "", ["中文","小红书","运营"]),
 "zhuchenyan212/wecom-group-sop": ("企微社群 SOP 技能", "product", "面向企业微信客户群与门店主管的社群运营 SOP，覆盖群运营全流程。", "", ["中文","私域","企微"]),
 "WangDark1/xuehui-shortvideo-skill": ("短视频营销蒸馏技能", "product", "把薛辉短视频营销体系蒸馏为技能：账号定位、选题、脚本、黄金 3 秒、拍摄分镜。", "", ["中文","短视频"]),
 "wendysun718/my-codex-skills": ("电商真实业务技能", "product", "面向电商业务的可复用技能：妙手 ERP、TikTok Shop、商品图、朋友圈文案与带货。", "", ["中文","电商"]),
 "qwqess121/ecommerce-ai-skills": ("跨境电商 AI 套件", "product", "亚马逊运营（选品、竞品、Listing 诊断、广告、内容）与 TikTok 等跨境电商技能。", "", ["跨境电商"]),
 "leonforcode/baidu-sem-marketing-skill": ("百度 SEM 投放技能", "product", "通过百度营销 API 管理搜索推广与信息流账户，支持计划、创意、关键词与自动调价。", "", ["SEM","广告"]),
 "xinyuefangfang/pmprd": ("PRD 与原型一体", "product", "左侧原型、右侧需求文档与技术规格，支持多人协作与版本注释。", "", ["PRD","原型"]),
 "Renais-Star/html-style-generator": ("快速原型生成技能", "product", "输入产品需求，约 10 分钟生成多风格 Web 高保真原型。", "", ["原型"]),
 "franklinxkk/ai-delivery-spec": ("需求与交付规格技能", "product", "用于产品发现、需求工程、PRD 与 AI 交付规格的智能体技能。", "", ["需求","PRD"]),

 # 内容 / 自媒体
 "KKKKhazix/human-writing": ("中文去 AI 味写作", "content", "让中文文案更像真人写的，减少 AI 腔，适合公众号、小红书、职场材料。", "", ["中文","去AI味"]),
 "op7418/Humanizer-zh": ("Humanizer 中文汉化版", "content", "消除文本中 AI 生成痕迹的技能汉化版，是英文 Humanizer 的中文对应。", "", ["中文","去AI味"]),
 "blader/humanizer": ("英文去 AI 味技能", "content", "去除英文文本中 AI 生成痕迹的经典技能，适合英文内容与代码注释。", "", ["去AI味"]),
 "Rexray117/De-AI-Writing-Skill": ("中文去 AI 味总控", "content", "先判断文体再量化 AI 痕迹并改写，覆盖文章、说明、代码注释与界面文案。", "", ["中文","去AI味"]),
 "gongyu0918-debug/chinese-official-writing-skill": ("公文写作与国标排版", "content", "中文公文、政务与职场材料的写作、审校和 GB/T 9704 国标 Word 排版，强调零编造。", "", ["中文","公文"]),
 "mizzlelover/gongwen-gbt9704-skill": ("公文国标排版技能", "content", "按 GB/T 9704 党政机关公文格式生成与排版 Word 文档。", "", ["中文","公文"]),
 "AIPMAndy/Andy-Writing-Skill": ("多平台写作调度器", "content", "一个入口智能调度写作技能，覆盖 Threads、X、公众号、小红书、口播与商业文案。", "", ["中文","写作"]),
 "HeyMulight/human-social-copy": ("社交短帖文案", "content", "把产品更新、实测笔记和项目资料整理成适合 X、Threads 的短帖，并附改写对照。", "", ["中文","文案"]),
 "aislinn-yang/rednote-writing-skill": ("小红书笔记写作", "content", "面向小红书的笔记写作技能，把选题与素材转成有爆款潜力的图文文案。", "", ["中文","小红书"]),
 "IT-Althusser/wechat-writer-skills": ("公众号写作技能", "content", "基于 WeWrite 改编的微信公众号写作技能，强调活人感与更简单的工作流。", "", ["中文","公众号"]),
 "PenglongHuang/chinese-novelist-skill": ("中文小说创作技能", "content", "辅助长篇中文小说的大纲、人物、章节与连续性管理，适合网文作者。", "", ["中文","小说"]),
 "chubbyguan/chubbyskills": ("全渠道内容采集", "content", "采集多平台内容并整理为可复用素材的技能集，适合选题与竞品调研。", "", ["中文","采集"]),
 "Jesseovo/last30days-skill-cn": ("近 30 天中文热点研究", "content", "检索近 30 天中文互联网讨论，输出热点与观点，适合选题和舆情判断。", "", ["中文","热点"]),
 "LearnPrompt/awesome-seedance": ("Seedance 视频提示词库", "content", "面向 Seedance 视频生成的提示词与案例库，按场景检索可复用片段。", "", ["视频","提示词"]),
 "zhuyansen/awesome-claude-video-skills": ("AI 视频技能合集", "content", "整理 Claude Code 视频创作相关技能，覆盖脚本、分镜、生成与剪辑。", "", ["视频","合集"]),
 "PandoraReads/onedraft": ("本地 AI 视频剪辑工作台", "content", "支持口播+录屏、配音素材、成片重剪，并内置文案写作与剪辑技能。", "", ["视频","剪辑"]),
 "Vincentwei1021/video-shotcraft": ("产品宣传片技能", "content", "用 Remotion 生成电影感、可编辑的产品宣传片，含 124 个镜头模板。", "", ["视频","产品"]),
 "zhouxiaoka/autoclip": ("自动切片工具", "content", "开源的 OpusClip 替代方案，本地优先的长视频自动切片与 MCP 服务。", "", ["视频","切片"]),
 "JuneYaooo/rea-video": ("视频逆向复刻", "content", "逐镜头拆解任意视频（实拍、AI 生成或代码制作），并指导如何复刻。", "", ["视频","逆向"]),
 "heygen-com/hyperframes": ("开源 AI 视频编辑器", "content", "用 Claude Code 等智能体剪辑、生成和重做视频的开源编辑器。", "", ["视频","剪辑"]),
 "latent-spaces/brag": ("项目成果短视频", "content", "把刚做完的项目转成可分享的发布短视频，适合个人作品集与增长传播。", "", ["视频","个人品牌"]),

 # 设计 / PPT
 "nextlevelbuilder/ui-ux-pro-max-skill": ("专业 UI/UX 设计技能", "design", "为 AI 编程智能体提供设计智能，跨平台生成专业的界面与交互。", "", ["UI","UX"]),
 "pbakaus/impeccable": ("设计词汇与评审技能", "design", "给编码智能体一套设计语言：用更克制的方式打磨界面，并做设计评审。", "", ["设计","评审"]),
 "Leonxlnx/taste-skill": ("设计品味技能", "design", "为 AI 编程智能体注入审美：艺术指导、参考图与浏览器自检。", "", ["审美"]),
 "Nutlope/hallmark": ("反 AI 模板设计技能", "design", "消除“AI 味”的设计技能，让界面摆脱千篇一律的模板感。", "", ["设计","去AI味"]),
 "heydamir/unslop": ("去 AI 味 UI 技能", "design", "把 AI 生成的、看起来很假的界面改造成有设计感的成品。", "", ["UI"]),
 "cathrynlavery/diagram-design": ("图表设计技能", "design", "为 Claude Code、Cursor 等生成编辑级信息图与架构图。", "", ["图表"]),
 "tt-a1i/archify": ("架构图与一页纸", "design", "把想法、计划或代码库转成可交互的图表或一页式答案，支持多种图型。", "", ["架构图"]),
 "DayuanJiang/next-ai-draw-io": ("对话式画图", "design", "通过聊天用 AI 绘制和编辑 draw.io 图表，提供网页、桌面端与 MCP。", "", ["图表","MCP"]),
 "zarazhangrui/frontend-slides": ("网页幻灯片技能", "design", "用前端技能生成精美的网页版幻灯片，适合演示与路演。", "", ["PPT","网页"]),
 "op7418/guizang-ppt-skill": ("高级 HTML 幻灯片", "design", "生成杂志风、瑞士排版等高质量 HTML 演示文稿的技能。", "", ["PPT","HTML"]),
 "alchaincyf/huashu-design": ("华叔一站式设计", "design", "一句话生成可交付设计：网页/App 原型/宣传图/小红书图文/可编辑 PPTX/动画。", "", ["中文","PPT","小红书"]),
 "img2threejs/img2threejs": ("图片转 3D", "design", "把参考图中的物体重建为纯代码、可动画的 3D 模型，并做质量检查。", "", ["3D"]),
 "lemomo-ai/lemo-opuscar": ("电影风格工具箱", "design", "为 Claude Code 提供 99 种可直接使用的电影级画面风格。", "", ["视频","风格"]),

 # 数据 / 研究 / 学习
 "K-Dense-AI/scientific-agent-skills": ("AI 科学家技能库", "data", "把智能体变成科研助手的技能库，覆盖实验设计、数据分析与论文写作。", "", ["科研"]),
 "Imbad0202/academic-research-skills": ("学术研究全流程", "data", "学术研究技能：选题、检索、写作、审稿、修改到定稿的完整链路。", "", ["学术"]),
 "wanshuiyin/Auto-claude-code-research-in-sleep": ("自动科研（睡眠研究）", "data", "纯 Markdown 的自主机器学习研究技能，可在无人值守时持续做实验。", "", ["科研","自动化"]),
 "mvanhorn/last30days-skill": ("近 30 天社媒研究", "data", "跨 Reddit、X、YouTube 等平台研究任意话题的智能体搜索技能。", "", ["调研","海外社媒"]),
 "Panniantong/Agent-Reach": ("全网读取技能", "data", "让 AI 智能体读取和搜索 Twitter、Reddit、YouTube、GitHub 等平台内容。", "", ["联网","采集"]),
 "obsidianmd/obsidian-skills": ("Obsidian 笔记技能", "data", "教智能体使用 Obsidian 与 Markdown、Bases、JSON Canvas 等开放格式。", "", ["笔记","知识管理"]),
 "thedotmack/claude-mem": ("跨会话记忆", "data", "为智能体保存每次会话的上下文，实现跨对话的长期记忆。", "", ["记忆"]),

 # 办公 / 自动化
 "idukang/office-skills-zh": ("中文办公四件套", "office", "PDF/Word/Excel/PPT 处理技能的中文深度定制版，适配国内办公场景。", "", ["中文","Office"]),
 "iOfficeAI/OfficeCLI": ("AI 办公命令行", "office", "专为 AI 智能体设计的 Office 套件，可读取、编辑和自动化处理文档。", "", ["Office","CLI"]),
 "googleworkspace/cli": ("Google Workspace CLI", "office", "Google Workspace 官方社区 CLI，可操作文档、表格、日历、邮件等。", "", ["Google"]),
 "jackwener/OpenCLI": ("网站转 CLI 与浏览器自动化", "office", "把任意网站变成命令行工具，并让 AI 操作你已登录的 Chrome。", "", ["浏览器","自动化"]),
 "citrolabs/ego-lite": ("AI 浏览器自动化", "office", "为智能体运行浏览器自动化而设计的快速浏览器，可复用登录状态。", "", ["浏览器"]),
 "peterfei/ai-agent-team": ("AI 开发团队", "office", "24 小时在线的多角色 AI 团队：产品、前端、后端、测试、DevOps、技术负责人。", "", ["多智能体","中文"]),
 "ruvnet/ruflo": ("多智能体编排框架", "office", "原始的智能体运行框架，可部署多智能体集群并协调自主工作流。", "", ["多智能体"]),
 "Yeachan-Heo/oh-my-claudecode": ("多智能体编排", "office", "面向团队的 Claude Code 多智能体编排工具，支持并行与协作。", "", ["多智能体"]),

 # 求职
 "career-ops-hq/career-ops": ("开源求职智能体", "career", "本地运行的 AI 求职助手，聚合大量在招岗位，支持投递流程与岗位地图。", "", ["求职","开源"]),
 "ai-job-search-dev/ai-job-search": ("本地 AI 求职框架", "career", "基于 Claude Code 的求职应用框架，覆盖简历、岗位匹配与投递。", "", ["求职"]),
 "reactive-resume/reactive-resume": ("隐私优先简历生成器", "career", "完全自托管、注重隐私的简历构建工具，可自定义模板并导出。", "", ["简历"]),
 "hoelhoel020311-art/interview-prep-skill": ("校招面试准备技能", "career", "面向 AI 产品运营/增长/营销方向，打磨八大问、按 JD 准备并模拟面试。", "", ["中文","面试"]),
 "shishuohongdou36-del/resume-pm-rewriter": ("产品经理简历重构", "career", "把执行动作堆砌改写为“痛点—判断—机制—价值闭环”的高级简历表达。", "", ["中文","简历"]),
}

# ---------- 类型校正 ----------
# 技能强信号：仓库名含 skill，或 README 明确出现 SKILL.md / skills 目录 / 插件市场等结构。
# 注意：正文里泛泛提到 “skill”（如平台介绍“支持 agent skills”）不算，避免把工具误判成技能。
def has_skill_signal(blob, fn=""):
    if re.search(r"skills?", fn.lower()):
        return True
    strong = ["skill.md", ".claude/skills", "skills directory", "skills folder",
              "skills/", "plugin marketplace", "技能目录", "技能包", "技能库",
              "技能合集", "技能市场", "skill 目录"]
    return any(s in blob for s in strong)

TOOL_SIGNALS = ["platform", "self-hosted", "dashboard", "framework", "sdk", "runtime",
                "proxy", "gateway", "relay", "cli", "mcp server", "docker", "daemon",
                "low-code", "低代码", "中台", "管理系统", "客户端", "浏览器", "终端",
                "ide", "server", "api gateway", "desktop app", "web app"]

def blob_of(r):
    parts = [r.get("full_name", ""), r.get("description", "") or "",
             " ".join(r.get("topics", []))]
    fn = r["full_name"]
    if fn in readme_top:
        parts.append(readme_top[fn].get("snippet", "") or "")
    if fn in readme_cn:
        parts.append(readme_cn[fn])
    return " ".join(parts).lower()

def refine_kind(r, install, blob, fallback, curated=False):
    """优先用真实安装命令与 README 信号校正类型，避免把工具误判成技能。"""
    fn = r["full_name"]
    c = (install or "").lower()
    if "plugin marketplace add" in c:
        return "合集/市场"
    if "npx skills add" in c or "npx -y skills" in c:
        return "单个技能"
    if "git clone" in c:
        if ".claude/skills" in c or "skills" in c or has_skill_signal(blob, fn):
            return "单个技能"
        return "工具/平台"
    if any(x in c for x in ["pip install", "npm install", "pnpm add", "yarn add",
                            "brew install", "curl ", "wget ", "uvx", "uv tool",
                            "docker run", "docker compose"]):
        return "工具/平台"
    # 无明确命令时看文本信号
    if any(k in blob for k in ["awesome", "marketplace", "directory", "curated list",
                               "collection of", "技能库", "合集", "技能市场", "技能包"]):
        return "合集/市场"
    if has_skill_signal(blob, fn):
        return "单个技能"
    if any(k in blob for k in ["tutorial", "教程", "入门", "learn", "资源清单", "guide"]):
        return "教程/资源"
    if any(k in blob for k in TOOL_SIGNALS):
        return "工具/平台"
    # 人工精选且无相反证据时，默认按“单个技能”处理；其余保守归为工具
    if curated:
        return "单个技能"
    return fallback if fallback in ("合集/市场", "教程/资源") else "工具/平台"

# 安装命令兜底：仅对“技能 / 合集市场”给通用技能安装方式；
# 独立工具、教程资源不生成错误的 skills 目录克隆命令。
def generic_install(r, kind, blob, curated=False):
    fn = r["full_name"]
    # 合集里只有明确是插件市场的才给 marketplace 命令；纯资源清单不伪造安装方式
    if kind == "合集/市场" and "plugin marketplace" in blob:
        return f"/plugin marketplace add {fn}"
    # 单个技能：有结构信号，或属于人工精选（已人工确认是技能）才给克隆命令
    if kind == "单个技能" and (has_skill_signal(blob, fn) or curated):
        return f"git clone https://github.com/{fn}.git ~/.claude/skills/{fn.split('/')[-1]}"
    return ""

def extract_install(fn):
    # 1) top README 提取
    if fn in readme_top and readme_top[fn].get("cmds"):
        return readme_top[fn]["cmds"][0]
    # 2) 中文 README 正则
    if fn in readme_cn:
        t = readme_cn[fn]
        pats = [r'(?:/plugin\s+marketplace\s+add\s+[^\s`\n\r]+)',
                r'(?:/plugin\s+install\s+[^\s`\n\r]+)',
                r'(?:npx\s+skills\s+add\s+[^\s`\n\r]+)',
                r'(?:git\s+clone\s+[^\s`\n\r]+)',
                r'(?:curl[^\n\r]*(?:\||&&)[^\n\r]+)',
                r'(?:npm\s+i(?:nstall)?\s+[^\s`\n\r]+)',
                r'(?:pip\s+install\s+[^\s`\n\r]+)']
        for p in pats:
            m = re.search(p, t)
            if m:
                return m.group(0).strip().rstrip('`')
    return None

items = []
missing = []
for r in merged:
    fn = r["full_name"]
    cur = CURATED.get(fn)
    cat = cur[1] if cur else auto_cat(r)
    note = ""
    tags = []
    cn = ""
    desc_cn = ""
    if cur:
        cn, cat, desc_cn, note, tags = cur

    blob = blob_of(r)
    install = extract_install(fn)
    kind = refine_kind(r, install, blob, kind_of(r), curated=bool(cur))
    if install:
        src = "readme"
    else:
        install = generic_install(r, kind, blob, curated=bool(cur))
        src = "generic" if install else "none"

    raw_desc = (r.get("description") or "").strip()
    # 没有人工中文简介时，若仓库自带中文描述则直接采用（不伪造中文名）
    if not desc_cn and any("一" <= ch <= "鿿" for ch in raw_desc):
        desc_cn = raw_desc

    items.append({
        "repo": fn,
        "cn": cn,
        "desc_cn": desc_cn,
        "desc": raw_desc,
        "cat": cat,
        "kind": kind,
        "stars": r["stars"],
        "forks": r["forks"],
        "updated": r["pushed_at"][:10],
        "created": r["created_at"][:10],
        "lang": r.get("language") or "",
        "license": r.get("license") or "",
        "url": r["html_url"],
        "install": install,
        "install_type": install_type_of(install),
        "install_source": src,
        "note": note,
        "tags": tags,
        "curated": bool(cur),
        "archived": r.get("archived", False),
    })

# 检查 curated 中未命中的
for fn in CURATED:
    if not any(i["repo"] == fn for i in items):
        missing.append(fn)

items.sort(key=lambda x: (x["curated"], x["stars"]), reverse=True)
# 上面排序：curated True 在前，组内按星标；但我们希望默认全量按星标，前端自己排
items.sort(key=lambda x: x["stars"], reverse=True)

out = {
    "generated_at": datetime.date.today().isoformat(),
    "total": len(items),
    "curated_count": sum(1 for i in items if i["curated"]),
    "cats": CATS,
    "items": items,
}
json.dump(out, open(os.path.join(BASE, "catalog.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("total", len(items), "curated", out["curated_count"])
print("missing curated:", missing)
from collections import Counter
print(Counter(i["cat"] for i in items))
print("with install:", sum(1 for i in items if i["install"]))
