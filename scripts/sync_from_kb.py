#!/usr/bin/env python3
"""
Sync and generate Painless Challenge Cards (初中数学无痛闯关卡) from Open K-12 Math KB.
Supports local repository data (`../open-k12-math-kb/math`) and remote git clone fallback.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LOCAL_KB_DIR = ROOT.parent / "open-k12-math-kb" / "math"
GITHUB_REPO_URL = "https://github.com/vivian571/open-k12-math-kb.git"

# Pedagogical metaphors mapping for Math chapters (c01 - c11)
METAPHORS_MAP = {
    "c01": {
        "concept": "有理数的基本概念",
        "metaphor": "正负数就像‘电梯楼层与温度计’：0 是地面大厅，正数是地上楼层，负数是地下车库；数轴就是把所有数排成一条笔直的队伍，绝对值则是每个人到 0 号原点站的距离，距离永远是非负数！",
        "radar": "【避坑雷达】：0 既不是正数也不是负数！带负号的字母 -a 不一定是负数（当 a = -5 时，-a = 5 是正数）！"
    },
    "c02": {
        "concept": "有理数的运算体系",
        "metaphor": "有理数加减就像‘正负战队拔河’：同号相加是同一队合体壮大，异号相加是两队抵消看谁人多；乘除运算则遵守‘奇负偶正’口诀，数清楚负号个数就能定正负！",
        "radar": "【避坑雷达】：区分 -2² 与 (-2)²！-2² 是先算 2² 再加负号等于 -4，而 (-2)² 是两个 -2 相乘等于 +4！"
    },
    "c03": {
        "concept": "代数式与整式初步",
        "metaphor": "字母就像‘贴着标签的神秘盲盒’：未知数 x 可以代表任意数字，单项式是数字和字母乘在一起的‘独行侠’，多项式则是几个单项式用加减号手拉手组成的‘联合舰队’。",
        "radar": "【避坑雷达】：π 是常数不是字母！单项式的系数要连同前面的符号一起算，分母里含字母的式子（如 1/x）不是整式！"
    },
    "c04": {
        "concept": "整式的加法与减法",
        "metaphor": "合并同类项就像‘超市货架整理’：苹果只能和苹果合并，香蕉只能和香蕉相加（字母和对应指数必须完全相同），不同类绝对不能硬凑；去括号则像发通知，括号前是负号，里面每一项都要变号！",
        "radar": "【避坑雷达】：去括号遇上负号时，千万别只变第一项而忘了后面的项！如 -(a - b + c) = -a + b - c。"
    },
    "c05": {
        "concept": "一元一次方程的解法",
        "metaphor": "解方程就像‘维护天平平衡’：等号两边重量永远相等，移项就像‘过河’，从等号一边跨到另一边必须变号；去分母时要给方程里的每一个整数项都乘上最小公倍数，不能漏掉常数项！",
        "radar": "【避坑雷达】：去分母时‘常数 1 也要乘分母最小公倍数’！分子如果是多项式，去分母后务必加上括号！"
    },
    "c06": {
        "concept": "一元一次方程与实际问题",
        "metaphor": "列方程解应用题就像‘数学翻译官’：把文字里的“比…多”、“共”、“打折”、“相遇”翻译成等号两边的代数式，抓住题目中不变的总量或相等关系就能一击破题。",
        "radar": "【避坑雷达】：利润率公式的分母永远是‘进价（成本）’而不是标价！顺水速度 = 静水速度 + 水速，逆水要减水速。"
    },
    "c07": {
        "concept": "几何图形与数据统计",
        "metaphor": "几何展开图就像‘拆快递纸盒’，相对的面在展开图里永远隔着一个格子（Z字两端或间隔一行）；而数据抽样调查就像‘喝汤试咸淡’，不用把整锅汤喝完（普查），搅拌均匀舀一勺（随机抽样）就够了！",
        "radar": "【避坑雷达】：具有破坏性的检测（如灯泡寿命、烟花燃放）绝对不能用全面普查！线段中点题要注意是否需要分类讨论。"
    },
    "c08": {
        "concept": "相交线与平行线",
        "metaphor": "平行线就像‘两条笔直的高铁轨道’，永远保持平行不相交；被第三条直线斜穿过去时，记住字母密码：F 形是同位角，Z 形是内错角，U 形是同旁内角！",
        "radar": "【避坑雷达】：‘同位角相等’的前提是‘两直线平行’，没有平行条件时同位角不一定相等！过拐点作平行线是几何辅助线大杀器。"
    },
    "c10": {
        "concept": "整式的乘法与除法",
        "metaphor": "幂的运算就像‘同底数家族的升级打怪’：同底数幂相乘是指数相加（a^m · a^n = a^{m+n}），幂的乘方是指数相乘；完全平方公式 (a±b)² 别忘了中间还有个 ‘2ab 桥梁’！",
        "radar": "【避坑雷达】：(a+b)² ≠ a²+b²！必须加上 2ab！任何非零数的 0 次幂都等于 1（a^0 = 1, a ≠ 0）。"
    },
    "c11": {
        "concept": "因式分解",
        "metaphor": "因式分解就像‘把散装积木打包成整箱乘积’：和整式乘法正好互为逆过程。口诀‘一提（公因式）、二套（平方差/完全平方公式）、三检查（分解到不能再分为止）’！",
        "radar": "【避坑雷达】：分解结果的右边绝对不能残留加减号（如 x(x-2)+1 不是因式分解），且公因式要提彻底，不能留尾巴！"
    }
}


def load_markdown_files() -> list[Path]:
    """Load math markdown files from local repo or remote git clone."""
    if LOCAL_KB_DIR.exists() and any(LOCAL_KB_DIR.glob("*.md")):
        print(f"Loading math KB from local directory: {LOCAL_KB_DIR}")
        return sorted(LOCAL_KB_DIR.glob("*.md"))

    print(f"Local KB not found, cloning {GITHUB_REPO_URL} to temp dir...")
    tmp_dir = Path(tempfile.mkdtemp(prefix="math_kb_"))
    subprocess.run(
        ["git", "clone", "--depth", "1", GITHUB_REPO_URL, str(tmp_dir)],
        check=True,
        capture_output=True,
        text=True,
    )
    math_dir = tmp_dir / "math"
    return sorted(math_dir.glob("*.md"))


def parse_math_md(md_path: Path) -> dict:
    """Parse a single open-k12-math-kb markdown file into a Painless Challenge Card."""
    text = md_path.read_text(encoding="utf-8")
    topic_id = md_path.stem.replace("kb_math_m_", "")  # e.g. c01_p01
    ch_key = topic_id.split("_")[0] if "_" in topic_id else "c01"
    meta_info = METAPHORS_MAP.get(ch_key, METAPHORS_MAP["c01"])

    # Title
    title_m = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    title = title_m.group(1).strip() if title_m else md_path.stem

    # Chapter & Page Ref
    chap_m = re.search(r"\*\*章节\*\*：(.+)", text)
    category = chap_m.group(1).strip() if chap_m else meta_info["concept"]

    ref_m = re.search(r"\*\*出处\*\*：(.+)", text)
    page_ref = ref_m.group(1).strip() if ref_m else "初中数学核心考点"

    # Split sections by ##
    sections: dict[str, str] = {}
    current_sec = ""
    buf: list[str] = []
    for line in text.splitlines():
        if line.startswith("## "):
            if current_sec:
                sections[current_sec] = "\n".join(buf).strip()
            current_sec = line[3:].strip()
            buf = []
        else:
            if current_sec:
                buf.append(line)
    if current_sec:
        sections[current_sec] = "\n".join(buf).strip()

    # Core rules
    rules_raw = sections.get("核心定义与规则", "")
    rules_lines = [line.strip() for line in rules_raw.splitlines() if line.strip()]
    formula_summary = "\n".join(rules_lines) if rules_lines else "掌握核心数学概念与运算规律。"

    # Pitfall
    pitfall_raw = sections.get("易错陷阱", "").strip()
    pitfall = pitfall_raw if pitfall_raw else meta_info["radar"]

    # Textbook citation
    cite_raw = sections.get("教材定义与例句", "")
    cite_src = "义务教育数学教科书"
    cite_text_parts: list[str] = []
    cite_tip = ""
    for line in cite_raw.splitlines():
        s = line.strip()
        if s.startswith("### "):
            cite_src = s[4:].strip()
        elif s.startswith("> "):
            cite_text_parts.append(s[2:].strip())
        elif s.startswith("💡"):
            cite_tip = s.lstrip("💡").strip().strip("*")

    cite_text = " ".join(cite_text_parts) if cite_text_parts else formula_summary

    # Exercises
    ex_raw = sections.get("实战演练", "")
    exercises = parse_exercises(ex_raw, title)
    primary_ex = exercises[0]

    return {
        "card_id": f"card_{topic_id}",
        "topic_id": topic_id,
        "chapter_key": ch_key,
        "type": "math_checkpoint",
        "title": title,
        "category": category,
        "page_ref": page_ref,
        "level": "中考必考 · 无痛通关",
        "stage_1_metaphor": {
            "name": "关卡 1 · 心智隐喻破壁",
            "content": meta_info["metaphor"],
            "key_tip": cite_tip,
        },
        "stage_2_radar": {
            "name": "关卡 2 · 避坑雷达与公式",
            "formula": formula_summary,
            "pitfall": pitfall,
            "citation": {
                "source": cite_src,
                "text": cite_text,
            },
        },
        "stage_3_challenge": {
            "name": "关卡 3 · 登顶闯关实战",
            "question": primary_ex["question"],
            "options": primary_ex["options"],
            "answer_index": primary_ex["answer_index"],
            "painless_hint": f"💡 提示：{cite_tip}" if cite_tip else "💡 提示：先抓已知条件与隐含限制（如分母不为0、符号方向），再逐步推导。",
            "explanation": primary_ex["explanation"],
            "exercises": exercises,
        },
    }


def parse_exercises(ex_raw: str, title: str) -> list[dict]:
    """Parse ### 练习 N blocks from the 实战演练 section."""
    blocks = re.split(r"(?=^###\s+练习)", ex_raw, flags=re.MULTILINE)
    exercises: list[dict] = []

    for blk in blocks:
        blk = blk.strip()
        if not blk or not blk.startswith("###"):
            continue

        q_m = re.search(r"\*\*题目\*\*：(.+?)(?=\n\*\*选项\*\*：|\Z)", blk, re.DOTALL)
        question = q_m.group(1).strip() if q_m else ""

        options: list[str] = []
        for line in blk.splitlines():
            s = line.strip()
            if re.match(r"^-\s+[A-D]\.", s):
                options.append(s[2:].strip())

        ans_m = re.search(r"\*\*正确答案\*\*：(.+)", blk)
        ans_str = ans_m.group(1).strip() if ans_m else "A"
        ans_letter_m = re.match(r"^([A-D])\b", ans_str)
        ans_idx = "ABCD".index(ans_letter_m.group(1)) if ans_letter_m else 0

        exp_m = re.search(r"\*\*解析\*\*：(.+)", blk, re.DOTALL)
        explanation = exp_m.group(1).strip() if exp_m else "紧扣定义与公式逐步推导。"

        if question and options:
            exercises.append({
                "question": question,
                "options": options,
                "answer_index": min(ans_idx, len(options) - 1),
                "explanation": explanation,
            })

    if not exercises:
        exercises.append({
            "question": f"关于【{title}】，下列理解或变形最准确的是：",
            "options": [
                "A. 严格依据定义与前提条件逐步推导",
                "B. 忽略符号与隐含条件直接套用",
                "C. 凭直觉估算结果",
                "D. 随意省略步骤",
            ],
            "answer_index": 0,
            "explanation": "紧扣数学概念边界与运算律，一步步验证即可。",
        })

    return exercises


def generate_painless_cards() -> list[dict]:
    md_files = load_markdown_files()
    cards = [parse_math_md(p) for p in md_files]
    print(f"Generated {len(cards)} Math Painless Challenge Cards from {len(md_files)} KB files.")
    return cards


def export_all(cards: list[dict]) -> None:
    """Export cards to JSON, Anki TSV, Printable Markdown, and inject into index.html if present."""
    data_dir = ROOT / "data"
    exports_dir = ROOT / "exports"
    data_dir.mkdir(parents=True, exist_ok=True)
    exports_dir.mkdir(parents=True, exist_ok=True)

    # 1. JSON
    cards_json_path = data_dir / "cards.json"
    cards_json_path.write_text(json.dumps(cards, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Exported JSON: {cards_json_path}")

    # 2. Anki TSV
    anki_lines = []
    for c in cards:
        ex = c["stage_3_challenge"]
        front = (
            f"<div style='font-size:16px; font-weight:bold; color:#0ea5e9;'>【{c['category']}】{c['title']}</div>"
            f"<div style='margin-top:8px; font-size:14px;'><b>🎯 闯关挑战：</b><br>{ex['question'].replace(chr(10), '<br>')}</div>"
            f"<div style='margin-top:6px; font-size:12px; color:#6b7280;'>{c['page_ref']}</div>"
        )
        formula_html = c["stage_2_radar"]["formula"].replace("\n", "<br>")
        back = (
            f"<div style='border-left:3px solid #0ea5e9; padding-left:8px; margin-bottom:8px;'>"
            f"<b>💡 关卡1 心智隐喻：</b><br>{c['stage_1_metaphor']['content']}</div>"
            f"<div style='border-left:3px solid #f59e0b; padding-left:8px; margin-bottom:8px;'>"
            f"<b>⚡ 关卡2 核心公式与避坑雷达：</b><br>{formula_html}<br>"
            f"<span style='color:#dc2626;'>{c['stage_2_radar']['pitfall']}</span></div>"
            f"<div style='border-left:3px solid #10b981; padding-left:8px;'>"
            f"<b>🚀 关卡3 破题答案与推导：</b><br>"
            f"<b>正确选项：</b> {ex['options'][ex['answer_index']]}<br>"
            f"<b>详细解析：</b> {ex['explanation']}</div>"
        )
        safe_front = front.replace("\t", " ")
        safe_back = back.replace("\t", " ")
        anki_lines.append(f"{safe_front}\t{safe_back}\t{c['category']}")

    anki_path = exports_dir / "anki_deck.tsv"
    anki_path.write_text("\n".join(anki_lines), encoding="utf-8")
    print(f"Exported Anki TSV: {anki_path}")

    # 3. Printable Markdown
    md_lines = [
        "# 初中数学全量无痛闯关卡 (Painless Math Challenge Cards)",
        "",
        "> 基于《Open K-12 Math KB》动态同步生成 · 心智隐喻 + 核心公式 + 避坑雷达 + 实战闯关",
        "",
        "---",
        "",
    ]
    for idx, c in enumerate(cards, 1):
        md_lines.append(f"## Card #{idx:02d} | 【{c['category']}】{c['title']}")
        md_lines.append(f"- **考点标识**：`{c['topic_id']}` | **定位出处**：{c['page_ref']}")
        md_lines.append("\n### 🌊 关卡 1 · 心智隐喻破壁")
        md_lines.append(f"> {c['stage_1_metaphor']['content']}\n")
        md_lines.append("### ⚡ 关卡 2 · 核心公式与避坑雷达")
        md_lines.append(c["stage_2_radar"]["formula"])
        md_lines.append(f"\n- **避坑警示**：{c['stage_2_radar']['pitfall']}")
        if c["stage_2_radar"].get("citation"):
            md_lines.append(f"- **教材定义**：*{c['stage_2_radar']['citation']['source']}* —— “{c['stage_2_radar']['citation']['text']}”")
        md_lines.append("\n### 🏆 关卡 3 · 登顶闯关实战")
        for ex_idx, ex in enumerate(c["stage_3_challenge"]["exercises"], 1):
            md_lines.append(f"**练习 {ex_idx}**：{ex['question']}")
            for opt in ex["options"]:
                md_lines.append(f"- {opt}")
            md_lines.append(f"\n> **正确答案**：{ex['options'][ex['answer_index']]}")
            md_lines.append(f"> **答案解析**：{ex['explanation']}\n")
        md_lines.append("---\n")

    md_path = exports_dir / "cards_printable.md"
    md_path.write_text("\n".join(md_lines), encoding="utf-8")
    print(f"Exported Printable Markdown: {md_path}")

    # 4. Inject into index.html if markers exist
    index_path = ROOT / "index.html"
    if index_path.exists():
        html = index_path.read_text(encoding="utf-8")
        start_marker = "/* CARDS_DATA_START */"
        end_marker = "/* CARDS_DATA_END */"
        if start_marker in html and end_marker in html:
            json_blob = json.dumps(cards, ensure_ascii=False)
            pattern = re.compile(
                re.escape(start_marker) + r".*?" + re.escape(end_marker),
                re.DOTALL,
            )
            new_html = pattern.sub(
                f"{start_marker}\n    const EMBEDDED_CARDS = {json_blob};\n    {end_marker}",
                html,
            )
            index_path.write_text(new_html, encoding="utf-8")
            print(f"Injected {len(cards)} cards into {index_path}")


def main():
    parser = argparse.ArgumentParser(description="Math Painless Challenge Cards Sync Engine")
    parser.add_argument("--sync", action="store_true", default=True, help="Sync cards from Math KB")
    parser.parse_args()

    cards = generate_painless_cards()
    export_all(cards)
    print("\n✓ Sync completed successfully! All math cards updated with latest KB data.")


if __name__ == "__main__":
    main()
