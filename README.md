# Open K-12 Math Cards (初中数学无痛闯关闪卡)

基于 [open-k12-math-kb](https://github.com/vivian571/open-k12-math-kb) 自动同步生成的初中数学无痛闯关闪卡项目。

## 核心特性

- **LaTeX 公式渲染**：前端 [index.html](index.html) 集成 KaTeX，自动渲染行内 `$...$` 与块级 `$$...$$` 数学公式。
- **三阶无痛闯关**：每张卡片包含 **关卡 1 · 心智隐喻破壁**、**关卡 2 · 核心公式与避坑雷达**、**关卡 3 · 登顶闯关实战**（支持一卡多题切换）。
- **三种学习模式**：支持「闯关刷题」「翻转闪卡」「全览图谱」，并内置本地错题过滤与掌握进度记录（`localStorage`）。
- **多端导出**：自动生成 JSON ([data/cards.json](data/cards.json))、Anki 牌组 ([exports/anki_deck.tsv](exports/anki_deck.tsv)) 以及可打印 Markdown ([exports/cards_printable.md](exports/cards_printable.md))。
- **自动同步**：通过 [scripts/sync_from_kb.py](scripts/sync_from_kb.py) 与 GitHub Actions 定时/手动同步最新数学知识库。

## 本地运行同步

```bash
python3 scripts/sync_from_kb.py
```
