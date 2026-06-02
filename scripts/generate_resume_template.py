from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "resume_template"
OUTPUT_FILE = OUTPUT_DIR / "蓝白简历模板.rtf"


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
    pieces = [
        "\\pard",
        align_map.get(align, "\\ql"),
        f"\\sb{before}",
        f"\\sa{after}",
        f"\\sl{line}",
        "\\slmult1",
        f"\\li{left}",
    ]
    if first_indent:
        pieces.append(f"\\fi{first_indent}")
    if bold:
        pieces.append("\\b")
    if color is not None:
        pieces.append(f"\\cf{color}")
    pieces.append(f"\\fs{fs}")
    pieces.append(rtf_escape(text))
    if color is not None:
        pieces.append("\\cf0")
    if bold:
        pieces.append("\\b0")
    pieces.append("\\par\n")
    return "".join(pieces)


def bullet(text: str) -> str:
    return para(f"• {text}", fs=21, before=20, after=20, left=260, first_indent=-180, line=300)


def table_row(cells: list[dict[str, str | int]]) -> str:
    row = ["\\trowd\\trgaph108\\trleft0"]
    cellx = 0
    for cell in cells:
        width = int(cell["width"])
        cellx += width
        bg = cell.get("bg")
        if bg is not None:
            row.append(f"\\clcbpat{bg}")
        border = cell.get("border")
        if border:
            row.append(border)
        valign = cell.get("valign", "\\clvertalt")
        row.append(str(valign))
        row.append(f"\\cellx{cellx}")
    for cell in cells:
        content = str(cell.get("content", ""))
        row.append(content)
        row.append("\\cell")
    row.append("\\row\n")
    return "".join(row)


def section_title(title: str) -> str:
    return table_row(
        [
            {
                "width": 9400,
                "bg": 1,
                "border": "\\clbrdrb\\brdrs\\brdrw10\\brdrcf1",
                "content": para(f"||  {title}", fs=22, bold=True, color=2, before=45, after=45),
            }
        ]
    )


def divider() -> str:
    return (
        "\\pard\\qc\\sb40\\sa120"
        "\\brdrb\\brdrs\\brdrw24\\brdrcf1\\fs2 \\par\n"
    )


def build_document() -> str:
    header = r"""{\rtf1\ansi\ansicpg936\deff0
{\fonttbl
{\f0\fnil\fcharset134 Microsoft YaHei;}
{\f1\fnil\fcharset134 SimSun;}
}
{\colortbl;
\red47\green84\blue150;
\red255\green255\blue255;
\red233\green238\blue246;
\red115\green115\blue115;
\red235\green235\blue235;
}
\viewkind4\uc1
\paperw11907\paperh16840
\margl720\margr720\margt720\margb720
"""
    parts = [header]

    photo_box = (
        "\\pard\\qc\\sb120\\sa120\\brdrall\\brdrs\\brdrw10\\brdrcf5\\cbpat5\\fs20 "
        + rtf_escape("照片") +
        "\\par\n"
        "\\pard\\qc\\sb80\\sa80\\fs18 " + rtf_escape("一寸/两寸证件照") + "\\par\n"
    )
    name_block = (
        para("你的姓名", fs=36, bold=True, color=1, before=140, after=100)
        + para("求职方向：算法 / 后端 / AI / 数据分析（可编辑）", fs=20, color=4, before=0, after=60)
    )
    info_block = (
        para("年龄：22", fs=21, bold=True, before=120, after=25)
        + para("学历：本科 / 硕士", fs=21, bold=True, before=0, after=25)
        + para("电话：138-XXXX-XXXX", fs=21, bold=True, before=0, after=25)
        + para("邮箱：yourname@example.com", fs=21, bold=True, before=0, after=25)
        + para("地点：上海 / 北京 / 深圳", fs=21, bold=True, before=0, after=60)
    )
    parts.append(
        table_row(
            [
                {
                    "width": 1500,
                    "content": photo_box,
                    "border": "\\clbrdrt\\brdrs\\brdrw10\\brdrcf5\\clbrdrl\\brdrs\\brdrw10\\brdrcf5\\clbrdrb\\brdrs\\brdrw10\\brdrcf5\\clbrdrr\\brdrs\\brdrw10\\brdrcf5",
                },
                {"width": 3600, "content": name_block},
                {"width": 4300, "content": info_block},
            ]
        )
    )
    parts.append(divider())

    parts.append(section_title("教育背景"))
    parts.append(para("2022.09 - 2026.06            XX大学 / XX学院            计算机科学与技术", fs=23, bold=True, before=80, after=30))
    parts.append(bullet("主修课程：数据结构、操作系统、数据库原理、计算机网络、机器学习、软件工程。"))
    parts.append(bullet("成绩亮点：GPA / 排名 / 奖学金 / 英语成绩等写在这里，支持自由修改。"))
    parts.append(para("2026.09 - 2028.06            XX大学 / XX学院            人工智能硕士（可选）", fs=23, bold=True, before=80, after=30))
    parts.append(bullet("研究方向：用 1-2 句话概括你的方向，例如大模型应用、推荐系统、数据分析平台等。"))

    parts.append(section_title("实习经验"))
    parts.append(para("2025.06 - 2025.09            XX科技有限公司（算法/后端/数据团队）            实习生", fs=23, bold=True, before=80, after=30))
    parts.append(bullet("项目背景：一句话说明你所在业务场景，例如智能问答、数据分析、推荐系统、风控平台等。"))
    parts.append(bullet("核心工作：按“做了什么 + 用了什么技术 + 解决了什么问题”的结构填写。"))
    parts.append(bullet("量化结果：例如准确率提升 12%，响应时间降低 35%，人工处理成本下降 40%。"))
    parts.append(para("2024.07 - 2024.09            XX公司 / XX部门            实习生（可选）", fs=23, bold=True, before=80, after=30))
    parts.append(bullet("如有第二段实习，可继续按相同格式补充，建议每段保留 2-4 个重点 bullet。"))

    parts.append(section_title("项目经历"))
    parts.append(para("2026.03 - 2026.05            SafeSQL-Agent：企业级安全数据分析多智能体平台            核心开发", fs=23, bold=True, before=80, after=30))
    parts.append(bullet("基于 FastAPI、LangGraph、MySQL、React 搭建安全数据分析平台，支持自然语言转 SQL、RBAC、审批流、审计日志与前端控制台。"))
    parts.append(bullet("设计 SQL Guard 与多智能体执行链，对危险 SQL、敏感字段和中风险明细查询进行分级拦截与审批。"))
    parts.append(bullet("高频问题模板化后，平均响应时间从 3.82s 降到 2.18s，P95 延迟下降 53.42%，平均 token 消耗下降 40.73%。"))
    parts.append(para("2025.10 - 2026.01            另一个项目名称            主要贡献", fs=23, bold=True, before=80, after=30))
    parts.append(bullet("建议写 2-3 个与你投递方向最相关的项目，重点突出技术难点、个人贡献和量化结果。"))

    parts.append(section_title("技能证书"))
    parts.append(bullet("编程语言：Python / Java / C++ / SQL"))
    parts.append(bullet("技术栈：FastAPI、Spring Boot、LangGraph、LangChain、MySQL、Redis、Docker、Git"))
    parts.append(bullet("前端工具：React、TypeScript、Vite、Ant Design"))
    parts.append(bullet("证书成绩：CET-6 / 竞赛奖项 / 云证书 / 大模型课程证书等"))

    parts.append(section_title("自我评价"))
    parts.append(bullet("建议写 2 条即可：强调学习能力、执行力、沟通协作、工程落地能力，避免空泛堆词。"))
    parts.append(bullet("如果是投技术岗，尽量把“自我评价”写成与你岗位相关的能力总结。"))

    parts.append(
        para(
            "使用说明：本模板可直接用 Word 打开并编辑。替换姓名、时间、学校、公司、项目内容即可；若不需要照片，可直接删除左上角照片框。",
            fs=18,
            color=4,
            before=180,
            after=40,
            line=280,
        )
    )
    parts.append("}")
    return "".join(parts)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(build_document(), encoding="utf-8")
    print(OUTPUT_FILE)


if __name__ == "__main__":
    main()
