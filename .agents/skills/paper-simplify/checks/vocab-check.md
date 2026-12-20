# 英文词汇检查（小学版、小升初版）

- 词表（放在 `data/`，来源和许可见 `data/README.md`）：NGSL 1.2（2,809 词）和 NGSL-Graded Reader（11 级，1–8 级各 400 词）。
- **基线，不是硬上限**：小学版基线约 500 词头（NGSL 的 SFI 排名前 500）；小升初版基线约 1600 词头（NGSL-GR 前 1600，即第 1–4 级）。
- **适度超纲被允许，而且是希望达到的**（有助于学习）。小学版允许超到 NGSL-GR 前 1600（即下一档的基线）；小升初版允许超到 NGSL-GR 前 2400（第 5–6 级，暂定，待用户确认）。
- 只有**过头**的词（超出下一等级，或不在任何词表里的常用词）才需要处理。

## 做法
1. 对 `primary.en.md` 和 `middle.en.md` 各运行一次：
   `python3 .agents/skills/paper-simplify/tools/vocab_check.py 输出/<PDF文件名>/primary.en.md --level primary`
   `python3 .agents/skills/paper-simplify/tools/vocab_check.py 输出/<PDF文件名>/middle.en.md --level middle`
   （路径按实际项目调整。需要 python3；脚本只用标准库。）
2. 脚本输出清单：适度超纲的词（被允许，只登记）、过头的词（需要处理）、不在词表里的词、可能是专有名词的词。**它们是待判断的清单，不是通过/不通过的结论**。脚本不识别专有名词和术语，词形还原对少数词会失败。
3. 处理清单：
   - “适度超纲”的词：不用改，只登记。
   - “过头”的普通词：能换成下一等级之内的词且意思不变，就换；换不了的，保留并登记。
   - 科学术语（如 oximeter、infrared）：放进文末小词汇表（中英对照加简短解释）；放进词汇表的词不再计入超纲。
   - 不要为了降低数字而改坏意思，把最终数字如实写进 review-notes.md。
4. 数字词（one、two、four 等）、星期、月份在补充词表里，会被放行。
5. 把脚本输出的汇总数字和仍然保留的超纲词清单，写进 `review-notes.md` 的“英文超纲词清单”。
6. 如果电脑上没有 python3，改用人工比对，并在 review-notes.md 里注明“未运行脚本，人工目测”。
