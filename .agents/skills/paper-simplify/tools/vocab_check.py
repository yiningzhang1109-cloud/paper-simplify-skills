#!/usr/bin/env python3
"""英文孩子版词汇检查（只用标准库）。

用法：
  python3 vocab_check.py <稿件.md> --level primary|middle [--out 报告.md]
  primary：基线 NGSL 1.2 前 500 个词头（按 SFI 排名）；允许超纲到 NGSL-GR 前 1600
  middle ：基线 NGSL-GR 前 1600 个词头（第 1–4 级）；允许超纲到 NGSL-GR 前 2400（第 5–6 级，暂定）
适度超纲是被允许、也是希望达到的（有助于学习）；超出“下一等级”才算过头。
输出是“待人工判断的清单”，不是通过/不通过的结论。
词表数据在 ../data/（CC BY-SA 4.0，见 ../data/README.md）。
"""
import argparse, csv, os, re, sys
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')
# 基线 / 允许超纲的上限（“下一等级之内”）。primary: 基线用 NGSL 的 SFI 排名前 500，上限用 NGSL-GR 前 1600（即小升初的基线）。
# middle: 基线用 NGSL-GR 前 1600，上限用 NGSL-GR 前 2400（第 5–6 级，这是暂定值，待用户确认）。
LIMITS = {'primary': (500, 1600), 'middle': (1600, 2400)}

def load_forms():
    """屈折形式 -> 词头（小写）。"""
    forms = {}
    path = os.path.join(DATA, 'NGSL_12_lemmatized_for_teaching.csv')
    with open(path, encoding='utf-8-sig') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            parts = [p.strip().lower() for p in line.split(',') if p.strip()]
            if not parts:
                continue
            head = parts[0]
            for p in parts:
                forms.setdefault(p, head)
    sup = os.path.join(DATA, 'SUP_lemmatized.csv')
    if os.path.exists(sup):
        with open(sup, encoding='utf-8-sig') as f:
            for line in f:
                parts = [p.strip().lower() for p in line.split(',') if p.strip()]
                for p in parts:
                    forms.setdefault(p, parts[0])
    return forms

def load_sup():
    """补充词表（星期、月份、数字等），不排名，一律放行。"""
    s = set()
    path = os.path.join(DATA, 'SUP_lemmatized.csv')
    if os.path.exists(path):
        with open(path, encoding='utf-8-sig') as f:
            for line in f:
                for p in line.split(','):
                    p = p.strip().lower()
                    if p:
                        s.add(p)
    return s

def load_ranks():
    sfi = {}
    with open(os.path.join(DATA, 'NGSL_12_stats.csv'), encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            sfi[row['Lemma'].strip().lower()] = int(row['SFI Rank'])
    gr = {}
    with open(os.path.join(DATA, 'NGSL-GR_rank.csv'), encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            gr.setdefault(row['Word'].strip().lower(), int(row['WordID']))
    return sfi, gr

def gr_level(rank):
    if rank <= 3200:
        return (rank - 1) // 400 + 1
    return 8 + (rank - 3200 - 1) // 600 + 1

SUFFIX_RULES = [('ies', 'y'), ('ied', 'y'), ('ing', ''), ('ing', 'e'), ('ed', ''), ('ed', 'e'),
                ('es', ''), ('s', ''), ('ly', ''), ('er', ''), ('er', 'e'), ('est', ''), ('est', 'e')]

def lookup(word, forms):
    w = word.lower()
    if w in forms:
        return forms[w]
    for suf, rep in SUFFIX_RULES:
        if w.endswith(suf) and len(w) - len(suf) >= 2:
            base = w[:-len(suf)] + rep
            cands = [base]
            if len(base) > 2 and base[-1] == base[-2]:
                cands.append(base[:-1])
            for c in cands:
                if c in forms:
                    return forms[c]
    return None

TOKEN = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")
GLOSS_HEAD = re.compile(r'^#{1,6}\s*.*(glossary|word list|word bank|vocabulary|词汇表|小词汇)', re.I)

def split_sections(text):
    """标题行不计入正文；词汇表标题之后的内容归入词汇表。"""
    body, gloss, in_gloss = [], [], False
    for line in text.split('\n'):
        if line.startswith('#'):
            in_gloss = bool(GLOSS_HEAD.match(line))
            continue
        (gloss if in_gloss else body).append(line)
    return body, gloss

def gloss_words(lines):
    words = set()
    for l in lines:
        l = l.strip().lstrip('-*|• ').strip()
        m = re.match(r"\**([A-Za-z][A-Za-z' -]*?)\**\s*(?:[:：—–|(（]|\s-\s)", l)
        if m:
            for w in TOKEN.findall(m.group(1)):
                words.add(w.lower())
    return words

def strip_md(line):
    line = re.sub(r'`[^`]*`', ' ', line)
    line = re.sub(r'\]\([^)]*\)', ']', line)
    line = re.sub(r'[*_>|]', ' ', line)
    return line

def tokenize(body):
    toks = []
    for ln, line in enumerate(body, 1):
        line = strip_md(line)
        for m in TOKEN.finditer(line):
            t = m.group(0)
            start = m.start()
            prev = line[:start].rstrip()
            sentence_start = (prev == '' or prev[-1] in '.!?"“”:')
            for suf in ("n't", "'s", "'re", "'ll", "'d", "'ve", "'m"):
                if t.lower().endswith(suf):
                    t = t[:-len(suf)]
                    break
            if t:
                toks.append((t, ln, sentence_start))
    return toks

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('file')
    ap.add_argument('--level', required=True, choices=list(LIMITS))
    ap.add_argument('--out')
    a = ap.parse_args()
    text = open(a.file, encoding='utf-8').read()
    forms = load_forms()
    sfi, gr = load_ranks()
    sup = load_sup()
    base, ceil = LIMITS[a.level]
    rank_of = (lambda h: sfi.get(h)) if a.level == 'primary' else (lambda h: gr.get(h))
    body, gloss = split_sections(text)
    gw = gloss_words(gloss)
    toks = tokenize(body)

    within, stretch, over, unknown, names = OrderedDict(), OrderedDict(), OrderedDict(), OrderedDict(), OrderedDict()
    inglossary, total = 0, 0
    for t, ln, ss in toks:
        total += 1
        lw = t.lower()
        if lw in gw or (lookup(lw, forms) in gw):
            inglossary += 1
            continue
        head = lookup(lw, forms)
        if head is None:
            if t[0].isupper() and not ss:
                names.setdefault(t, [0, ln])[0] += 1
            else:
                unknown.setdefault(lw, [0, ln])[0] += 1
            continue
        if head in sup or lw in sup:
            within.setdefault(head, 0)
            within[head] += 1
            continue
        r = rank_of(head)
        g = gr.get(head)
        if r is not None and r <= base:
            within.setdefault(head, 0)
            within[head] += 1
        elif g is not None and g <= ceil:
            e = stretch.setdefault(head, [0, ln, g, set()])
            e[0] += 1
            e[3].add(lw)
        else:
            e = over.setdefault(head, [0, ln, g, set()])
            e[0] += 1
            e[3].add(lw)

    out = []
    p = out.append
    p(f"# 英文词汇检查：{os.path.basename(a.file)}（档位 {a.level}，基线 {base} 词头，允许超纲到 {ceil}）")
    p("")
    p("这是**待人工判断的清单**，不是通过/不通过的结论。脚本不能判断专有名词、术语和拼写变体，需要人看。")
    p("")
    p(f"- 正文词数（不含标题和词汇表）：{total}")
    p(f"- 在基线内的不同词头：{len(within)}")
    p(f"- 适度超纲（超出基线、在下一等级之内，被允许）的不同词头：{len(stretch)}")
    p(f"- **过头**（超出下一等级，或不在任何词表里的常用词）的不同词头：{len(over)}")
    p(f"- 不在词表里、也不像专有名词的词：{len(unknown)}")
    p(f"- 可能是专有名词（句中大写）：{len(names)}")
    p(f"- 因已在文末词汇表里而放行的词次：{inglossary}")
    p("")
    def table(title, rows, header):
        p(f"## {title}")
        p("")
        if not rows:
            p("（无）"); p(""); return
        p(header); p("|" + "---|" * (header.count('|') - 1))
        for r in rows:
            p(r)
        p("")
    def rows_of(d):
        rows = []
        for h, (c, ln, g, vs) in sorted(d.items(), key=lambda kv: (kv[1][2] is None, kv[1][2] or 0)):
            if g is None:
                rr = '不在 GR 词表'
            else:
                rr = f"{g}（第 {gr_level(g)} 级）"
            rows.append(f"| {h} | {', '.join(sorted(vs))} | {rr} | {c} | 第 {ln} 行 |")
        return rows
    hdr = "| 词头 | 出现形式 | GR 排名（级别） | 次数 | 首次位置 |"
    table("适度超纲的词（被允许；有助于学习，列出来供你看）", rows_of(stretch), hdr)
    table("过头的词（需要处理：换成更简单的词，或作为术语放进文末词汇表）", rows_of(over), hdr)
    table("不在词表里的词（可能是术语、拼写或词形还原失败）",
          [f"| {w} | {c} | 第 {ln} 行 |" for w, (c, ln) in unknown.items()], "| 词 | 次数 | 首次位置 |")
    table("可能是专有名词", [f"| {w} | {c} | 第 {ln} 行 |" for w, (c, ln) in names.items()], "| 词 | 次数 | 首次位置 |")
    rep = '\n'.join(out)
    if a.out:
        open(a.out, 'w', encoding='utf-8').write(rep + '\n')
    print(rep)

if __name__ == '__main__':
    main()
