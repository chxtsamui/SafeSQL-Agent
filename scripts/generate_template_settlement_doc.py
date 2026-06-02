from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "docs"
OUTPUT_FILE = OUTPUT_DIR / "高频问题模板沉淀方案.rtf"


def rtf_escape(text: str) -> str:
    parts: list[str] = []
    for ch in text:
        if ch == "\\":
            parts.append("\\\\")
        elif ch == "{":
            parts.append("\\{")
        elif ch == "}":
            parts.append("\\}")
        elif ch == "\n":
            parts.append("\\par ")
        elif ord(ch) <= 127:
            parts.append(ch)
        else:
            parts.append(f"\\u{ord(ch)}?")
    return "".join(parts)


def para(
    text: str,
    *,
    fs: int = 22,
    bold: bool = False,
    color: int | None = None,
    align: str = "l",
    before: int = 60,
    after: int = 60,
    left: int = 0,
    first_indent: int = 0,
    line: int = 320,
) -> str:
    align_map = {"l": "\\ql", "c": "\\qc", "r": "\\qr", "j": "\\qj"}
    parts = [
        "\\pard",
        align_map.get(align, "\\ql"),
        f"\\sb{before}",
        f"\\sa{after}",
        f"\\sl{line}",
        "\\slmult1",
        f"\\li{left}",
    ]
    if first_indent:
        parts.append(f"\\fi{first_indent}")
    if bold:
        parts.append("\\b")
    if color is not None:
        parts.append(f"\\cf{color}")
    parts.append(f"\\fs{fs}")
    parts.append(rtf_escape(text))
    if color is not None:
        parts.append("\\cf0")
    if bold:
        parts.append("\\b0")
    parts.append("\\par\n")
    return "".join(parts)


def bullet(text: str, level: int = 0) -> str:
    left = 280 + level * 240
    return para(f"• {text}", fs=21, before=20, after=20, left=left, first_indent=-180, line=300)


def divider() -> str:
    return "\\pard\\qc\\sb40\\sa90\\brdrb\\brdrs\\brdrw18\\brdrcf1\\fs2 \\par\n"


def section(title: str) -> str:
    return (
        para(title, fs=28, bold=True, color=1, before=120, after=20)
        + divider()
    )


def build_document() -> str:
    parts = [
        r"""{\rtf1\ansi\ansicpg936\deff0
{\fonttbl
{\f0\fnil\fcharset134 Microsoft YaHei;}
{\f1\fnil\fcharset134 SimSun;}
}
{\colortbl;
\red47\green84\blue150;
\red95\green95\blue95;
}
\viewkind4\uc1
\paperw11907\paperh16840
\margl900\margr900\margt900\margb900
""",
        para("SafeSQL-Agent 高频问题模板沉淀方案", fs=34, bold=True, color=1, align="c", before=120, after=30),
        para("版本：讨论整理版（可直接继续编辑）", fs=18, color=2, align="c", before=0, after=120),

        section("一、目标"),
        para("本方案用于把 SafeSQL-Agent 中高频、低风险、成功执行且成本偏高的分析问题沉淀成可复用的常用分析模板，从而降低 token 消耗、减少 LLM 调用次数、提升查询稳定性与响应速度。", fs=21, align="j"),
        bullet("沉淀对象不是所有查询，而是满足安全条件、统计条件、并且值得复用的问题。"),
        bullet("正式沉淀后的模板将存储 SQL 模板，并可在前端作为“加入快捷查询/常用分析模板”展示。"),

        section("二、日志中需要记录的核心字段"),
        para("为了支撑后续的高频模板统计，不存整个 plan_json，而是在 audit_logs 中记录 plan 的核心字段。", fs=21, align="j"),
        bullet("plan_intent：业务意图，例如 top_priced_product、channel_new_users。"),
        bullet("plan_metrics：指标集合，建议排序后以字符串保存，例如 price、new_users、gmv。"),
        bullet("plan_tables：涉及表集合，建议排序后保存，例如 products、channels,users。"),
        bullet("plan_time_range：时间范围标签，例如 all_time、last_week、this_month、recent_100。"),
        bullet("plan_query_type：查询类型，例如 aggregate、detail。"),
        bullet("plan_signature：由上述核心字段拼接得到，用于后续聚合统计。"),
        bullet("final_sql：经过 SQL Guard 后的最终安全 SQL，供正式模板复用使用。"),
        bullet("estimated_tokens、llm_calls、execution_time_ms：用于成本和效率统计。"),

        section("三、plan_signature 定义"),
        para("plan_signature 只由核心字段组成，不直接保存整份 plan。推荐格式如下：", fs=21, align="j"),
        para("{plan_intent}|{plan_metrics}|{plan_tables}|{plan_time_range}|{plan_query_type}", fs=20, bold=True, color=1, before=20, after=30, left=200),
        bullet("示例 1：top_priced_product|price|products|all_time|detail"),
        bullet("示例 2：channel_new_users|new_users|channels,users|last_week|aggregate"),
        bullet("这样不同问法但属于同一类分析的问题，会被聚合到同一个 signature 下。"),

        section("四、进入沉淀统计的前提条件"),
        bullet("status = success"),
        bullet("allowed = 1"),
        bullet("risk_level = low"),
        bullet("need_approval = 0"),
        bullet("plan_signature 不为空"),
        bullet("final_sql 不为空"),
        bullet("不统计被拒绝、高风险、审批型中风险、敏感字段和危险 SQL。"),

        section("五、当前采用的沉淀触发标准"),
        para("当前确认采用“成本高，提前推荐”的标准 B 作为模板沉淀触发规则。", fs=21, align="j"),
        para("触发条件", fs=22, bold=True, color=1, before=40, after=20),
        bullet("usage_count >= 3"),
        bullet("avg_estimated_tokens >= 500"),
        para("解释", fs=22, bold=True, color=1, before=40, after=20),
        bullet("当同一个 plan_signature 的成功低风险查询累计达到 3 次，且平均 token 消耗达到 500 以上时，说明该问题已经具有明显的重复性和成本优化价值。"),
        bullet("这类问题应进入“可沉淀”状态，并在前端显示“加入快捷查询/加入常用分析模板”的提示。"),

        section("六、统计指标定义"),
        bullet("usage_count：同一个 plan_signature 的成功低风险查询次数。"),
        bullet("avg_estimated_tokens：该 signature 在成功执行记录中的平均 token 消耗。"),
        bullet("avg_llm_calls：该 signature 在成功执行记录中的平均 LLM 调用次数，可作为辅助手段。"),
        bullet("avg_execution_time_ms：该 signature 的平均响应耗时，可作为后续扩展指标。"),
        bullet("sample_question：取最近一次或最常见的问题表述，用于前端展示。"),
        bullet("final_sql：用于后续真正模板复用的 SQL。"),

        section("七、完整沉淀流程（加入我们的假定实现）"),
        para("下面是包含三智能体主链、日志记录、模板统计、模板复用的完整流程。", fs=21, align="j"),
        para("1. 用户发起查询", fs=22, bold=True, color=1, before=40, after=20),
        bullet("前端调用 /api/query，请求中带自然语言问题。"),
        bullet("后端创建 task_id 和初始 state，进入 LangGraph 工作流。"),

        para("2. 第一个 Agent：Query Planner Agent", fs=22, bold=True, color=1, before=40, after=20),
        bullet("负责把自然语言问题转换成结构化 plan。"),
        bullet("产出 plan_intent、plan_metrics、plan_tables、plan_time_range、plan_query_type。"),
        bullet("同时基于这些字段生成 plan_signature。"),

        para("3. 第二个 Agent：SQL Safety Executor Agent", fs=22, bold=True, color=1, before=40, after=20),
        bullet("先根据 plan_tables 获取 schema。"),
        bullet("再根据 plan 生成 SQL，并经过 SQL Guard 判定 low / medium / high。"),
        bullet("本方案的假定实现：在生成 SQL 前，优先根据 plan_signature 去正式模板表中查询是否已有可复用 sql_template。", level=1),
        bullet("如果命中模板表：直接取出 sql_template，继续走 SQL Guard 和执行链。", level=1),
        bullet("如果未命中模板表：再走规则模板或 LLM 生成 SQL。", level=1),
        bullet("执行后得到 final_sql、risk_level、执行结果和成本信息。"),

        para("4. 第三个 Agent：Report & Audit Agent", fs=22, bold=True, color=1, before=40, after=20),
        bullet("生成业务报告。"),
        bullet("写审计日志。"),
        bullet("在 audit_logs 中记录：plan_intent、plan_metrics、plan_tables、plan_time_range、plan_query_type、plan_signature、final_sql、estimated_tokens、llm_calls、execution_time_ms。"),

        para("5. 高频模板统计阶段", fs=22, bold=True, color=1, before=40, after=20),
        bullet("系统从 audit_logs 中筛选 success + low risk + final_sql 非空的记录。"),
        bullet("按 plan_signature 聚合。"),
        bullet("计算 usage_count、avg_estimated_tokens、avg_llm_calls、avg_execution_time_ms。"),
        bullet("如果某个 signature 满足：usage_count >= 3 且 avg_estimated_tokens >= 500，则标记为可沉淀。"),

        para("6. 前端提示阶段", fs=22, bold=True, color=1, before=40, after=20),
        bullet("当后端识别某个查询对应的 plan_signature 已达到可沉淀阈值时，返回 can_promote = true。"),
        bullet("前端在 Query 页面显示“加入快捷查询/加入常用分析模板”按钮。"),

        para("7. 人工确认后正式沉淀", fs=22, bold=True, color=1, before=40, after=20),
        bullet("用户或管理员点击确认后，把该问题写入正式模板表。"),
        bullet("正式模板表中保存：skill_name（或 template_name）、description、plan_signature、example_question、sql_template、risk_level、usage_count、is_quick_query。"),
        bullet("其中 sql_template 必须保存 final_sql，而不是 generated_sql。"),

        para("8. 后续复用", fs=22, bold=True, color=1, before=40, after=20),
        bullet("以后同类问题再次进入工作流时，第一个 Agent 仍正常生成 plan。"),
        bullet("第二个 Agent 在生成 SQL 前，优先按 plan_signature 查正式模板表。"),
        bullet("命中后直接复用 sql_template，再经过 SQL Guard 和执行链。"),
        bullet("这样就形成“查询 -> 统计 -> 提示 -> 沉淀 -> 复用”的闭环。"),

        section("八、为什么采用这套标准"),
        bullet("比按 question 原文统计更稳定，因为不同说法的同类问题会被归到同一个 plan_signature。"),
        bullet("比按整份 plan_json 直接比较更可控，因为只保留用于聚类的核心字段。"),
        bullet("比单纯看次数更合理，因为 avg_estimated_tokens >= 500 能确保“值得优化”的问题优先进入模板化。"),
        bullet("沉淀时只接受低风险成功查询，可以保证模板库本身是安全可复用的。"),

        section("九、落地建议"),
        bullet("第一步：给 audit_logs 新增核心 plan 字段和 final_sql。"),
        bullet("第二步：在第三个 Agent 写审计日志时同步记录这些字段。"),
        bullet("第三步：实现按 plan_signature 聚合统计的查询或离线任务。"),
        bullet("第四步：实现 can_promote 判定规则：usage_count >= 3 且 avg_estimated_tokens >= 500。"),
        bullet("第五步：前端增加“加入快捷查询”按钮。"),
        bullet("第六步：第二个 Agent 在生成 SQL 前接入“按 plan_signature 查模板表”的复用逻辑。"),

        para("备注：本文件为讨论后的整理版，适合继续补字段设计、接口设计、统计 SQL 和前端交互说明。", fs=18, color=2, before=180, after=60),
        "}",
    ]
    return "".join(parts)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(build_document(), encoding="utf-8")
    print(OUTPUT_FILE)


if __name__ == "__main__":
    main()
