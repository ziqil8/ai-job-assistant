import os
import json
import re
from dataclasses import dataclass
from typing import List, Dict, Tuple

import streamlit as st

try:
    from openai import OpenAI
except Exception:
    OpenAI = None


st.set_page_config(page_title="互联网求职助手", page_icon="💼", layout="wide")
print("🔥 我被执行了")


@dataclass
class UserProfile:
    name: str
    school: str
    major: str
    skills: str
    internships: str
    target_role: str
    target_city: str
    resume_text: str


SAMPLE_JOBS = [
    {
        "category": "产品",
        "company": "字节跳动",
        "title": "产品经理实习生",
        "city": "北京/上海",
        "keywords": ["产品设计", "用户需求", "数据分析", "需求文档", "跨团队协作"],
        "description": "参与用户需求分析、产品方案设计、PRD撰写、数据复盘与功能迭代。",
    },
    {
        "category": "产品",
        "company": "腾讯",
        "title": "平台产品实习生",
        "city": "深圳/北京",
        "keywords": ["平台产品", "B端产品", "流程优化", "用户研究", "项目推进"],
        "description": "负责平台工具和业务流程优化，协同研发、设计和运营推动功能落地。",
    },
    {
        "category": "运营",
        "company": "小红书",
        "title": "内容运营实习生",
        "city": "上海",
        "keywords": ["内容运营", "社区运营", "活动策划", "用户增长", "数据复盘"],
        "description": "参与社区内容策划、达人沟通、活动执行和内容增长数据分析。",
    },
    {
        "category": "运营",
        "company": "美团",
        "title": "用户运营实习生",
        "city": "北京",
        "keywords": ["用户运营", "增长策略", "用户分层", "活动运营", "转化分析"],
        "description": "负责用户分层、活动策略执行、效果复盘和用户生命周期运营支持。",
    },
    {
        "category": "市场",
        "company": "阿里巴巴",
        "title": "市场营销实习生",
        "city": "杭州/上海",
        "keywords": ["市场营销", "品牌传播", "整合营销", "竞品分析", "campaign"],
        "description": "参与市场活动策划、品牌传播、竞品调研和营销项目执行。",
    },
    {
        "category": "市场",
        "company": "京东",
        "title": "新媒体营销实习生",
        "city": "北京",
        "keywords": ["新媒体", "社媒运营", "文案", "短视频", "传播数据"],
        "description": "负责新媒体内容策划、文案撰写、账号运营和传播效果分析。",
    },
    {
        "category": "数据",
        "company": "快手",
        "title": "数据分析实习生",
        "city": "北京",
        "keywords": ["SQL", "Python", "数据分析", "指标体系", "A/B测试"],
        "description": "支持业务指标建设、数据看板、实验分析和策略效果评估。",
    },
    {
        "category": "数据",
        "company": "拼多多",
        "title": "商业分析实习生",
        "city": "上海",
        "keywords": ["商业分析", "SQL", "Excel", "策略分析", "数据洞察"],
        "description": "参与业务专题分析、用户行为研究、经营数据复盘和策略建议输出。",
    },
    {
        "category": "算法",
        "company": "百度",
        "title": "算法实习生",
        "city": "北京",
        "keywords": ["机器学习", "深度学习", "推荐算法", "NLP", "模型评估"],
        "description": "参与推荐、搜索或自然语言处理相关算法建模、实验和效果优化。",
    },
    {
        "category": "算法",
        "company": "腾讯",
        "title": "搜索推荐算法实习生",
        "city": "深圳",
        "keywords": ["推荐系统", "搜索排序", "召回", "特征工程", "离线评估"],
        "description": "支持搜索推荐场景的召回、排序、特征构建和实验分析。",
    },
    {
        "category": "开发",
        "company": "字节跳动",
        "title": "前端开发实习生",
        "city": "北京/上海/深圳",
        "keywords": ["前端开发", "JavaScript", "TypeScript", "React", "工程化"],
        "description": "参与Web端产品功能开发、组件建设、性能优化和工程化实践。",
    },
    {
        "category": "开发",
        "company": "美团",
        "title": "后端开发实习生",
        "city": "北京/上海",
        "keywords": ["后端开发", "Java", "Python", "数据库", "接口设计"],
        "description": "负责服务端接口开发、业务逻辑实现、数据存储和系统稳定性优化。",
    },
    {
        "category": "设计",
        "company": "小红书",
        "title": "UI/UX设计实习生",
        "city": "上海",
        "keywords": ["UI设计", "UX设计", "交互设计", "Figma", "用户体验"],
        "description": "参与移动端和Web端产品界面设计、交互原型、设计规范和用户体验优化。",
    },
    {
        "category": "设计",
        "company": "网易",
        "title": "视觉设计实习生",
        "city": "杭州/广州",
        "keywords": ["视觉设计", "品牌设计", "活动设计", "平面设计", "创意表达"],
        "description": "负责运营活动视觉、品牌物料、社媒图片和设计资产制作。",
    },
    {
        "category": "HR",
        "company": "某互联网公司",
        "title": "人力资源实习生",
        "city": "武汉/上海",
        "keywords": ["招聘", "人力资源", "沟通协调", "员工关系", "面试安排"],
        "description": "负责招聘支持、简历筛选、候选人沟通与面试流程协调。",
    },
    {
        "category": "HR",
        "company": "快手",
        "title": "招聘运营实习生",
        "city": "北京",
        "keywords": ["招聘运营", "候选人管理", "流程优化", "数据统计", "沟通协调"],
        "description": "支持招聘流程推进、候选人体验维护、招聘数据统计和校招项目执行。",
    },
]


def profile_to_text(profile: UserProfile) -> str:
    return f"""
姓名：{profile.name}
学校：{profile.school}
专业：{profile.major}
技能：{profile.skills}
实习/项目关键词：{profile.internships}
目标岗位：{profile.target_role}
目标城市：{profile.target_city}
简历文本：
{profile.resume_text}
""".strip()


def build_resume_prompt(profile: UserProfile) -> str:
    return f"""
你是一名资深互联网招聘顾问和职业发展顾问。请针对下面候选人的背景和目标岗位，输出：
1. 适合投递的互联网岗位方向
2. 简历最需要优化的3个点
3. 可以直接替换到简历中的3条优化表述
4. 一段100字以内的个人定位总结

要求：
- 必须围绕候选人的“目标岗位”生成，不要默认套用单一岗位模板。
- 如果目标岗位和经历不完全一致，请强调可迁移能力和需要补强的能力。

候选人信息：
{profile_to_text(profile)}

请使用清晰的小标题和分点，直接输出中文结果。
""".strip()


def build_interview_prompt(profile: UserProfile) -> str:
    return f"""
你是一名互联网大厂面试官，正在面试候选人的目标岗位：{profile.target_role}。请根据候选人的背景，生成：
1. 8道高频面试题
2. 每道题考察点
3. 每道题的回答框架（简短）
4. 额外给出3道项目深挖题

要求：
- 面试题必须适配目标岗位，不要默认生成单一岗位的问题。
- 题目要覆盖岗位动机、核心技能、项目经历、业务理解和协作沟通。

候选人背景：
{profile_to_text(profile)}

请使用清晰的小标题和分点，直接输出中文结果。
""".strip()


def build_job_match_prompt(profile: UserProfile, jobs: List[Dict]) -> str:
    jobs_json = json.dumps(jobs, ensure_ascii=False, indent=2)
    return f"""
你是一名招聘顾问。请根据候选人的背景和目标岗位，直接判断最适合的岗位。

要求：
1. 你的判断要优先考虑“目标岗位”和“用户实际意图”，不要只看技术关键词。
2. 如果候选人的目标岗位和其背景不完全一致，也要根据可迁移能力做出合理推荐。
3. 从给定岗位中选出最匹配的3个岗位。
4. 每个岗位说明：
   - 岗位名称
   - 匹配理由（2-3点）
   - 为什么排在这个位置
5. 最后给出申请优先级建议和建议补强能力。
6. 用中文回答，格式清晰，不要输出 JSON。

候选人信息：
{profile_to_text(profile)}

候选岗位列表：
{jobs_json}
""".strip()


def build_eval_prompt(profile: UserProfile, feature: str, result: str, jobs: List[Dict]) -> str:
    jobs_json = json.dumps(jobs, ensure_ascii=False, indent=2)
    return f"""
你是一个求职产品评测 Agent。请评估 AI 求职助手刚刚生成的结果是否真的帮助求职者。

请按以下维度分别给 1-5 分，并给出简短理由：
1. 相关性：是否围绕目标岗位和候选人背景
2. 证据性：是否能对应到简历经历或岗位 JD
3. 可执行性：建议是否可以直接修改简历、准备面试或指导投递
4. 个性化：是否避免泛泛而谈
5. 风险提示：是否指出经历缺口、能力短板或岗位错配

最后输出：
- 总分（满分25）
- 最强的一点
- 最需要改进的一点
- 3条可执行优化建议

用户资料：
{profile_to_text(profile)}

当前功能：{feature}

候选岗位知识库：
{jobs_json}

AI生成结果：
{result}

请使用中文，格式清晰，不要输出 JSON。
""".strip()


def job_to_text(job: Dict) -> str:
    keywords = " ".join(job.get("keywords", []))
    return f"{job.get('category', '')} {job.get('company', '')} {job.get('title', '')} {job.get('city', '')} {keywords} {job.get('description', '')}"


def tokenize(text: str) -> List[str]:
    normalized = text.lower()
    english_terms = re.findall(r"[a-z0-9]+", normalized)
    chinese_terms = re.findall(r"[\u4e00-\u9fff]{2,}", normalized)
    return english_terms + chinese_terms


def retrieve_jobs(profile: UserProfile, jobs: List[Dict], top_k: int = 3) -> List[Dict]:
    query = " ".join(
        [
            profile.target_role,
            profile.target_city,
            profile.skills,
            profile.internships,
            profile.resume_text,
        ]
    )
    query_terms = set(tokenize(query))
    target = profile.target_role.lower()
    target_terms = set(tokenize(profile.target_role))
    category_aliases = {
        "产品": ["产品", "pm", "prd", "需求", "用户研究", "平台"],
        "运营": ["运营", "内容", "用户增长", "活动", "社区", "增长"],
        "市场": ["市场", "营销", "品牌", "新媒体", "社媒", "传播", "campaign"],
        "数据": ["数据", "分析", "商业分析", "sql", "指标", "bi"],
        "算法": ["算法", "机器学习", "深度学习", "推荐", "搜索", "nlp", "模型"],
        "开发": ["开发", "前端", "后端", "工程师", "java", "python", "react", "全栈"],
        "设计": ["设计", "ui", "ux", "交互", "视觉", "figma"],
        "HR": ["hr", "人力", "招聘", "校招", "员工关系", "候选人"],
    }
    scored_jobs: List[Tuple[int, Dict]] = []

    for job in jobs:
        job_text = job_to_text(job).lower()
        job_terms = set(tokenize(job_text))
        title_terms = set(tokenize(job.get("title", "")))
        score = len(query_terms & job_terms)
        score += len(target_terms & job_terms) * 8
        score += len(target_terms & title_terms) * 10

        for keyword in job.get("keywords", []):
            keyword_lower = keyword.lower()
            if keyword_lower in target:
                score += 10
            elif keyword_lower in query.lower():
                score += 3

        title = job.get("title", "").lower()
        if target and (target in title or title in target):
            score += 20

        category = job.get("category", "")
        for alias in category_aliases.get(category, []):
            alias_lower = alias.lower()
            if alias_lower in target:
                score += 25
            elif alias_lower in query.lower():
                score += 1

        if profile.target_city and profile.target_city in job.get("city", ""):
            score += 2

        scored_jobs.append((score, job))

    ranked = sorted(scored_jobs, key=lambda item: item[0], reverse=True)
    return [job for _, job in ranked[:top_k]]


def render_retrieved_jobs(jobs: List[Dict]) -> str:
    lines = ["### RAG参考岗位来源"]
    for idx, job in enumerate(jobs, start=1):
        keywords = "、".join(job.get("keywords", []))
        lines.append(
            f"{idx}. [{job.get('category', '互联网')}] {job['company']} - {job['title']}（{job['city']}）  \n"
            f"关键词：{keywords}  \n"
            f"JD摘要：{job['description']}"
        )
    return "\n\n".join(lines)


def local_resume_feedback(profile: UserProfile) -> str:
    target_role = profile.target_role or "目标岗位"
    return f"""
### 适合方向
- {target_role}
- 与{target_role}相近的互联网岗位
- 能发挥现有技能和项目经验的相关业务方向

### 最需要优化的3个点
1. 强化“岗位要求—个人经历—结果证明”的对应关系
2. 把项目经历改写成更贴近{target_role}的能力表达
3. 增加可量化结果，突出影响范围、效率提升或业务价值

### 可直接替换的3条表述
- 围绕目标用户和业务问题，拆解关键需求并推进方案落地，提升项目执行效率与结果可衡量性。
- 基于数据分析和用户反馈识别优化机会，形成可执行方案并持续复盘迭代。
- 在跨团队协作中负责信息整理、进度推进和结果总结，提升沟通效率与交付质量。

### 100字以内个人定位
具备互联网项目实践、数据分析和结构化表达能力，能够围绕{target_role}要求提炼经历亮点，并在业务理解、执行推进和结果复盘中持续创造价值。
""".strip()


def local_interview_questions(profile: UserProfile) -> str:
    target_role = profile.target_role or "目标岗位"
    return f"""
### 8道高频面试题

1. 请做一下自我介绍。  
- 考察点：背景提炼、表达逻辑、岗位动机  
- 回答框架：教育背景→关键项目/实习→为什么适合{target_role}→应聘动机

2. 你为什么想投递{target_role}？  
- 考察点：岗位理解、职业动机、匹配度  
- 回答框架：岗位认知→自身经历→能力匹配→未来成长

3. 请讲一个最能体现你岗位能力的项目。  
- 考察点：项目深度、职责边界、结果意识  
- 回答框架：背景→任务→行动→结果→复盘

4. 如果你负责一个新任务，会如何拆解并推进？  
- 考察点：结构化思考、执行力、协作方式  
- 回答框架：目标→拆解→优先级→协作→复盘

5. 你如何用数据或反馈判断工作效果？  
- 考察点：指标意识、复盘能力  
- 回答框架：目标指标→过程数据→用户反馈→改进动作

6. 遇到跨团队沟通不顺，你会怎么处理？  
- 考察点：沟通协作、推进能力  
- 回答框架：澄清目标→对齐分工→同步风险→推动决策

7. 你相比其他候选人的优势是什么？  
- 考察点：自我认知、差异化表达  
- 回答框架：能力标签→经历证据→岗位价值

8. 如果入职后发现能力短板，你会如何补齐？  
- 考察点：学习能力、成长意识  
- 回答框架：识别差距→学习计划→实践验证→阶段复盘

### 项目深挖题
- 这个项目中你最核心的贡献是什么？如何证明？
- 如果重新做一次，你会优先优化哪个环节？
- 这个项目如何迁移到{target_role}的工作场景中？
""".strip()


def local_job_matches(profile: UserProfile, jobs: List[Dict]) -> str:
    lines = ["### 最推荐的3个岗位"]
    for idx, job in enumerate(jobs, start=1):
        keywords = "、".join(job.get("keywords", [])[:4])
        lines.append(
            f"{idx}. {job['company']} - {job['title']}  \n"
            f"- 匹配理由：  \n"
            f"  - 该岗位属于{job.get('category', '互联网')}方向，与目标岗位“{profile.target_role}”存在较强相关性。  \n"
            f"  - 岗位关键词包括{keywords}，可结合候选人的技能、项目和简历经历进一步证明匹配度。  \n"
            f"  - 排在该位置是因为 RAG 检索中岗位名称、关键词或城市与候选人输入更接近。"
        )

    lines.append(
        """
### 申请优先级建议
- 第一优先：目标岗位完全一致、JD关键词能被简历证明的岗位
- 第二优先：岗位族相近、能力可迁移的互联网岗位
- 第三优先：需要明显补强专业技能或行业经验的挑战型岗位

### 建议补强能力
- 针对目标岗位补充1-2个高匹配项目或作品集案例
- 在简历中增加量化结果、工具方法和业务影响
- 准备“为什么适合该岗位”和“经历如何迁移”的面试表达
""".strip()
    )
    return "\n\n".join(lines)


def local_eval_report(feature: str) -> str:
    return f"""
### 求职产品能力评测（本地 Mock）

| 维度 | 分数 | 说明 |
| --- | --- | --- |
| 相关性 | 4/5 | 结果围绕“{feature}”展开，基本贴合目标岗位。 |
| 证据性 | 3/5 | 已结合候选人背景，但还可以更多引用简历项目或岗位 JD。 |
| 可执行性 | 4/5 | 建议具备一定落地性，可用于修改简历或准备面试。 |
| 个性化 | 4/5 | 能体现技能、项目和目标岗位，但仍可减少通用表达。 |
| 风险提示 | 3/5 | 已提示能力补强方向，但可进一步指出岗位错配风险。 |

**总分：18/25**

**最强的一点**：结果能围绕求职场景给出直接可用的建议。  
**最需要改进的一点**：需要更多引用岗位 JD 和简历原文作为证据。  

**3条可执行优化建议**
1. 在岗位匹配理由中明确写出“简历证据 + JD要求”的对应关系。
2. 对每条简历优化建议补充可量化结果或面试表达角度。
3. 增加能力短板提醒，例如行业认知、指标设计或项目落地经验。
""".strip()


def get_deepseek_api_key() -> str:
    try:
        api_key = st.secrets.get("DEEPSEEK_API_KEY", "")
    except Exception:
        api_key = ""

    return api_key or os.getenv("DEEPSEEK_API_KEY", "")


def call_llm(prompt: str, system_prompt: str = None, temperature: float = 0.7, max_tokens: int = None) -> str:
    api_key = get_deepseek_api_key()
    if not api_key:
        raise RuntimeError("没有读取到 DEEPSEEK_API_KEY")

    if OpenAI is None:
        raise RuntimeError("openai SDK 未安装成功")

    client = OpenAI(
        api_key=api_key,
        base_url="https://api.deepseek.com"
    )

    request_args = {
        "model": "deepseek-chat",
        "messages": [
            {
                "role": "system",
                "content": system_prompt or "你是一个中文AI求职助手，请输出结构清晰、自然、有逻辑的中文内容。"
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": temperature,
    }
    if max_tokens is not None:
        request_args["max_tokens"] = max_tokens

    response = client.chat.completions.create(**request_args)

    content = response.choices[0].message.content
    if not content:
        raise RuntimeError("API 返回为空")
    return content


def check_api_health() -> Tuple[bool, str]:
    try:
        content = call_llm(
            "请只回复：OK",
            system_prompt="你是一个API健康检查助手。",
            temperature=0,
            max_tokens=8,
        )
        return True, content.strip()
    except Exception as e:
        return False, str(e)


st.title("💼 互联网求职助手 MVP")
st.caption("为产品、运营、市场、数据、算法、开发、设计、HR等互联网岗位求职者提供简历优化、面试题生成与岗位匹配。")

with st.sidebar:
    st.header("使用说明")
    st.write("1. 填写个人背景")
    st.write("2. 粘贴简历内容")
    st.write("3. 选择功能并生成结果")
    st.write("4. 没有 API Key 时将自动使用本地 mock 模式")
    mode = st.radio("运行模式", ["自动", "仅本地Mock"], index=0)
    eval_enabled = st.checkbox("生成后显示评测面板", value=True)

    api_key_configured = bool(get_deepseek_api_key())
    if mode == "仅本地Mock":
        st.info("当前为本地 Mock 模式，不会调用 DeepSeek。")
    elif not api_key_configured:
        st.warning("未检测到 DEEPSEEK_API_KEY，将自动使用本地 Mock。")
    else:
        if "api_health" not in st.session_state:
            st.session_state.api_health = check_api_health()
        ok, message = st.session_state.api_health
        if ok:
            st.success("DeepSeek API 已连接")
        else:
            st.error(f"DeepSeek API 连接失败：{message}")

col1, col2 = st.columns(2)
with col1:
    name = st.text_input("姓名", value="求职者")
    school = st.text_input("学校", value="某大学")
    major = st.text_input("专业", value="计算机科学 / 商科 / 设计 / 传媒等")
    target_role = st.text_input("目标岗位", value="产品经理实习生")
with col2:
    target_city = st.text_input("目标城市", value="北京/上海/深圳")
    skills = st.text_area("技能", value="数据分析, 用户研究, 项目推进, SQL, Python, Figma, 文案策划")
    internships = st.text_area("实习/项目关键词", value="校园项目, 数据分析, 用户调研, 活动运营, 产品原型, 前后端开发")

resume_text = st.text_area(
    "粘贴简历文本",
    height=260,
    placeholder="请粘贴你的简历全文或核心项目内容...",
)

profile = UserProfile(
    name=name,
    school=school,
    major=major,
    skills=skills,
    internships=internships,
    target_role=target_role,
    target_city=target_city,
    resume_text=resume_text,
)

st.divider()
feature = st.radio("选择功能", ["简历优化建议", "面试题生成", "岗位匹配"], horizontal=True)

if st.button("生成结果", type="primary"):
    if not resume_text.strip() and feature in ["简历优化建议", "面试题生成", "岗位匹配"]:
        st.warning("请先粘贴简历文本。")
        st.stop()

    use_mock = mode == "仅本地Mock"
    retrieved_jobs = retrieve_jobs(profile, SAMPLE_JOBS)
    eval_report = ""

    try:
        with st.spinner("正在分析中..."):
            if feature == "简历优化建议":
                prompt = build_resume_prompt(profile)
                if use_mock:
                    raise RuntimeError("Mock mode")
                result = "【🔥 API 成功调用】\n\n" + call_llm(prompt)

            elif feature == "面试题生成":
                prompt = build_interview_prompt(profile)
                if use_mock:
                    raise RuntimeError("Mock mode")
                result = "【🔥 API 成功调用】\n\n" + call_llm(prompt)

            else:
                prompt = build_job_match_prompt(profile, retrieved_jobs)
                if use_mock:
                    raise RuntimeError("Mock mode")
                result = "【🔥 API 成功调用】\n\n" + render_retrieved_jobs(retrieved_jobs) + "\n\n" + call_llm(prompt)

            if eval_enabled:
                eval_prompt = build_eval_prompt(profile, feature, result, retrieved_jobs)
                eval_report = call_llm(
                    eval_prompt,
                    system_prompt="你是一个严谨的中文AI产品评测Agent，请给出客观、可执行的评估。",
                    temperature=0.2,
                )

    except Exception as e:
        st.error(f"当前未成功调用 DeepSeek API，已自动切换到本地 mock。错误信息：{e}")
        print("API ERROR:", e)

        if feature == "简历优化建议":
            result = local_resume_feedback(profile)
        elif feature == "面试题生成":
            result = local_interview_questions(profile)
        else:
            result = render_retrieved_jobs(retrieved_jobs) + "\n\n" + local_job_matches(profile, retrieved_jobs)

        if eval_enabled:
            eval_report = local_eval_report(feature)

    st.subheader("生成结果")
    st.markdown(result)

    if eval_enabled and eval_report:
        with st.expander("RAG / Agent 评测面板", expanded=True):
            st.markdown(eval_report)

st.divider()
with st.expander("项目亮点（可直接写进简历 / 面试）"):
    st.markdown(
        """
- 面向互联网核心岗位求职场景设计，覆盖 **产品、运营、市场、数据、算法、开发、设计、HR** 等岗位族。
- 支持 **LLM 调用 + 本地 Mock 回退**，便于快速演示、开发与上线。
- 将用户背景结构化后生成个性化建议，体现 **Prompt 设计、产品拆解与体验设计能力**。
- 岗位匹配先基于多岗位族本地知识库做轻量 RAG 检索，再由 AI 结合用户目标岗位、背景与候选岗位描述进行判断。
- 引入 LLM-as-judge 评测 Agent，从相关性、证据性、可执行性、个性化和风险提示五个维度评估生成质量。
        """
    )
