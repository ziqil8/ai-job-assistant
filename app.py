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


st.set_page_config(page_title="AI 求职助手", page_icon="💼", layout="wide")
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
        "company": "字节跳动",
        "title": "AI产品经理实习生",
        "city": "北京/上海",
        "keywords": ["AI产品", "LLM", "推荐系统", "数据分析", "用户需求"],
        "description": "负责AI应用产品需求分析、功能设计、数据验证与策略优化。",
    },
    {
        "company": "小红书",
        "title": "推荐策略产品实习生",
        "city": "上海",
        "keywords": ["推荐系统", "用户增长", "数据分析", "内容理解"],
        "description": "参与推荐策略迭代、内容分发优化和用户体验提升。",
    },
    {
        "company": "美团",
        "title": "智能产品经理实习生",
        "city": "北京",
        "keywords": ["AI产品", "数据驱动", "平台产品", "策略优化"],
        "description": "参与智能工具和业务场景结合，推动需求分析与产品落地。",
    },
    {
        "company": "快手",
        "title": "算法产品经理实习生",
        "city": "北京",
        "keywords": ["推荐系统", "算法策略", "实验分析", "用户体验"],
        "description": "连接算法与业务团队，推动推荐/搜索产品优化。",
    },
    {
        "company": "腾讯",
        "title": "AI应用产品实习生",
        "city": "深圳",
        "keywords": ["LLM", "Agent", "Prompt", "用户研究", "产品设计"],
        "description": "负责AI助手类产品设计、交互优化和场景探索。",
    },
    {
        "company": "某互联网公司",
        "title": "人力资源实习生",
        "city": "武汉/上海",
        "keywords": ["招聘", "人力资源", "沟通协调", "员工关系", "面试安排"],
        "description": "负责招聘支持、简历筛选、候选人沟通与面试流程协调。",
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
你是一名资深AI产品经理面试官和简历顾问。请针对下面候选人的背景，输出：
1. 适合投递的AI产品方向
2. 简历最需要优化的3个点
3. 可以直接替换到简历中的3条优化表述
4. 一段100字以内的个人定位总结

候选人信息：
{profile_to_text(profile)}

请使用清晰的小标题和分点，直接输出中文结果。
""".strip()


def build_interview_prompt(profile: UserProfile) -> str:
    return f"""
你是一名大厂AI产品经理面试官。请根据下面候选人的背景，生成：
1. 8道高频面试题
2. 每道题考察点
3. 每道题的回答框架（简短）
4. 额外给出3道项目深挖题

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
    return f"{job.get('company', '')} {job.get('title', '')} {job.get('city', '')} {keywords} {job.get('description', '')}"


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
    scored_jobs: List[Tuple[int, Dict]] = []

    for job in jobs:
        job_text = job_to_text(job).lower()
        job_terms = set(tokenize(job_text))
        score = len(query_terms & job_terms)

        for keyword in job.get("keywords", []):
            if keyword.lower() in query.lower():
                score += 3

        if profile.target_city and profile.target_city in job.get("city", ""):
            score += 2

        if any(term in target for term in ["人力", "hr", "招聘"]):
            if any(term in job_text for term in ["人力", "hr", "招聘", "面试"]):
                score += 12

        if any(term in target for term in ["ai", "产品", "llm", "推荐", "智能"]):
            if any(term in job_text for term in ["ai", "产品", "llm", "推荐", "智能", "算法"]):
                score += 6

        scored_jobs.append((score, job))

    ranked = sorted(scored_jobs, key=lambda item: item[0], reverse=True)
    return [job for _, job in ranked[:top_k]]


def render_retrieved_jobs(jobs: List[Dict]) -> str:
    lines = ["### RAG参考岗位来源"]
    for idx, job in enumerate(jobs, start=1):
        keywords = "、".join(job.get("keywords", []))
        lines.append(
            f"{idx}. {job['company']} - {job['title']}（{job['city']}）  \n"
            f"关键词：{keywords}  \n"
            f"JD摘要：{job['description']}"
        )
    return "\n\n".join(lines)


def local_resume_feedback(profile: UserProfile) -> str:
    return """
### 适合方向
- AI应用产品经理
- 推荐策略产品经理
- 数据驱动型产品经理

### 最需要优化的3个点
1. 强化“用户问题—方案—结果”的表述结构
2. 增加LLM / AI应用项目，补齐大模型产品经验
3. 提升个人定位，突出“推荐系统 + 数据驱动产品设计”

### 可直接替换的3条表述
- 针对用户决策成本高的问题，设计个性化推荐系统，提升信息筛选效率与推荐相关性。
- 基于用户行为与内容特征设计混合推荐策略，有效缓解冷启动问题并优化新用户体验。
- 结合业务场景与数据分析结果推进产品优化，提升系统稳定性、准确性与用户体验。

### 100字以内个人定位
UIUC数学与计算机科学、经济学复合背景，具备推荐系统、数据分析与系统落地能力，适合AI应用产品、推荐策略产品与数据驱动型产品岗位。
""".strip()


def local_interview_questions(profile: UserProfile) -> str:
    return """
### 8道高频面试题

1. 请做一下自我介绍。  
- 考察点：背景提炼、表达逻辑、岗位动机  
- 回答框架：学校背景→项目/实习→为什么做AI产品→应聘动机

2. 设计一个帮助大学生找实习的AI产品。  
- 考察点：产品设计、用户洞察、结构化表达  
- 回答框架：目标用户→痛点→核心功能→指标→迭代

3. 你的推荐系统项目为什么要做混合推荐？  
- 考察点：项目理解、策略设计  
- 回答框架：问题→单一方案不足→混合方案→结果

4. 如何评估一个AI产品是否做得好？  
- 考察点：指标意识、产品思维  
- 回答框架：北极星指标→过程指标→用户反馈→A/B测试

5. 如果推荐结果不准，你会怎么排查？  
- 考察点：问题分析、数据思维  
- 回答框架：用户/数据/模型/策略/前端展示分层排查

6. 为什么你想做AI产品而不是纯开发？  
- 考察点：职业动机  
- 回答框架：技术理解→更关注用户价值与产品落地

7. 大模型产品和传统产品的区别是什么？  
- 考察点：AI产品认知  
- 回答框架：不确定性、Prompt、评估方式、用户预期管理

8. 实习中你做过什么最像产品经理的事情？  
- 考察点：迁移能力  
- 回答框架：场景发现→需求定义→方案设计→结果

### 项目深挖题
- 你的滑雪推荐系统用户是谁？为什么这么定义特征？
- 会议同步系统里，如何平衡过滤噪音和召回重要会议信息？
- 如果让你把路径推荐系统产品化，你会先上线哪些功能？
""".strip()


def local_job_matches(profile: UserProfile) -> str:
    target = profile.target_role.strip()
    if "人力" in target or "hr" in target.lower() or "招聘" in target:
        return """
### 最推荐的3个岗位

1. 某互联网公司 - 人力资源实习生  
- 匹配理由：
  - 目标岗位与候选人输入的人力资源方向高度一致。
  - 候选人具备较强的数据处理与沟通组织能力，可迁移到招聘支持和流程协调场景。
  - 虽然专业背景偏技术，但具备跨职能学习潜力。

2. 字节跳动 - AI产品经理实习生  
- 匹配理由：
  - 候选人技术与数据背景很强，适合作为备选方向。
  - 若未来希望回到AI产品方向，该岗位匹配度仍较高。

3. 小红书 - 推荐策略产品实习生  
- 匹配理由：
  - 候选人具备推荐系统相关项目经验。
  - 与数据分析和内容理解相关能力较匹配。

### 申请优先级建议
- 第一优先：人力资源 / 招聘相关岗位
- 第二优先：AI产品 / 智能产品岗位
- 第三优先：推荐策略 / 数据驱动岗位

### 建议补强能力
- 增加招聘流程、候选人沟通等HR场景理解
- 补充组织协调、沟通表达相关案例
- 准备说明为什么从技术背景转向HR方向
""".strip()

    return """
### 最推荐的3个岗位

1. 字节跳动 - AI产品经理实习生  
- 匹配理由：
  - 目标岗位与候选人输入的AI产品方向一致。
  - 候选人具备推荐系统、数据分析和产品落地相关背景。
  - 与岗位关键词和项目经历匹配度较高。

2. 小红书 - 推荐策略产品实习生  
- 匹配理由：
  - 候选人具备推荐系统相关项目经验。
  - 与推荐策略、内容分发和数据分析能力较匹配。

3. 腾讯 - AI应用产品实习生  
- 匹配理由：
  - 候选人具备Prompt设计与AI产品兴趣。
  - 适合作为AI应用方向的补充选择。

### 申请优先级建议
- 第一优先：推荐策略 / AI应用产品
- 第二优先：数据驱动 / 智能平台产品
- 第三优先：算法产品 / 策略产品

### 建议补强能力
- 补一个LLM应用项目
- 强化自我介绍和产品Case表达
- 准备推荐系统、指标分析、A/B测试基础问答
""".strip()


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


st.title("💼 AI 求职助手 MVP")
st.caption("为 AI 产品经理 / 推荐策略 / 数据驱动岗位求职者提供简历优化、面试题生成与岗位匹配。")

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
    name = st.text_input("姓名", value="刘子绮")
    school = st.text_input("学校", value="UIUC")
    major = st.text_input("专业", value="数学与计算机科学 + 经济学")
    target_role = st.text_input("目标岗位", value="AI产品经理实习生")
with col2:
    target_city = st.text_input("目标城市", value="北京/上海/深圳")
    skills = st.text_area("技能", value="Python, SQL, 推荐系统, 数据分析, Prompt设计")
    internships = st.text_area("实习/项目关键词", value="推荐系统, 数据平台, 会议同步系统, 路径推荐")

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
            result = render_retrieved_jobs(retrieved_jobs) + "\n\n" + local_job_matches(profile)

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
- 面向 AI 产品求职场景设计，围绕 **简历优化、面试准备、岗位匹配** 三个核心环节构建 MVP。
- 支持 **LLM 调用 + 本地 Mock 回退**，便于快速演示、开发与上线。
- 将用户背景结构化后生成个性化建议，体现 **Prompt 设计、产品拆解与体验设计能力**。
- 岗位匹配先基于本地岗位知识库做轻量 RAG 检索，再由 AI 结合用户目标岗位、背景与候选岗位描述进行判断。
- 引入 LLM-as-judge 评测 Agent，从相关性、证据性、可执行性、个性化和风险提示五个维度评估生成质量。
        """
    )
