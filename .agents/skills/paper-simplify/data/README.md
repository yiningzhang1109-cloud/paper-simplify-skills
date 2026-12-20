# 词表数据说明

本文件夹里的词表来自 New General Service List（NGSL）官网 https://www.newgeneralservicelist.com/ ，下载日期 2026-12-18，未做任何修改：

| 文件 | 内容 |
|---|---|
| NGSL_12_lemmatized_for_teaching.csv | NGSL 1.2（2,809 词）按词头列出屈折形式，用于词形还原 |
| NGSL_12_stats.csv | NGSL 1.2 的频率排名（SFI Rank） |
| SUP_lemmatized.csv | 52 个补充词（星期、月份、数字等），官网未给排名 |
| NGSL-GR_rank.csv | NGSL Graded Reader 的词头排名（1–8 级各 400 词，9–11 级各 600 词） |

## 许可和署名
- 这些词表采用 **Creative Commons Attribution-ShareAlike 4.0 International（CC BY-SA 4.0）**，官网页面注明需要署名；引用方式：Browne, C., & Culligan, B.（NGSL-GR 为 Browne & Culligan, 2024）。
- 请保留本说明。分享本 skill 给团队时，请连同本文件夹一起给出。
- 我们没有修改词表本身。如果以后要修改或再发布修改后的词表，需要按相同许可共享。这是一般性提示，不是法律意见。

## 用法
`python3 ../tools/vocab_check.py <稿件.md> --level primary|middle`
