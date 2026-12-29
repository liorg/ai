# 25 / 25ב — Reranker ב־vLLM ו־bge-m3 על CPU

28.12.2026 · מחברות `25_RunPod_Rerank_vLLM`, `25b_RunPod_BNB4_L4`, ותא כיול ספים (`rerank_threshold_cell.py`)
חומרה: RTX PRO 6000 Blackwell MIG 1g.24gb, ואחר כך **L4** (הכרטיס של הייצור) · vLLM 0.36.0 · guide `e923231`

## השאלה

1. להעביר את **Qwen3-Reranker-4B** מ־NF4 ב־transformers (Hugging Face, בתוך rag-api) לשרת **vLLM**?
2. להעביר את **bge-m3** של השאילתות ל־**CPU**, כדי ש־rag-api ירוץ בלי GPU?

## איך נבדק

- **שלב A:** NF4 של היום עבר על 727 השאלות בחיפוש המלא (dual_max, k24). נשמרו 24,532 זוגות (שאלה, מסמך) עם הציונים.
- **לכל גרסה ב־vLLM:** אותם זוגות → מתאם והפרשים מול NF4. אחר כך אותו חיפוש עם הציונים החדשים → החלטות, hit@1/5, חסימה. בנוסף מהירות (שאלה = 48 זוגות; 1/4/8 במקביל) וזיכרון.
- **הציון:** `sigmoid(logit_yes − logit_no)` במקום האחרון. ב־vLLM: `--hf-overrides` עם `is_original_qwen3_reranker`, ‏`/classify` עם ה־token ids של NF4 (prefix + גוף + suffix).

## התוצאות

### bge-m3 על CPU (8 threads) — ❌ נשאר על GPU
| | GPU | CPU |
|---|---|---|
| שאלה לבד (2 שאילתות) | 19ms | 176ms |
| 8 במקביל | 490ms | 5,000ms |
| החלטות שהשתנו | — | 0 |

האיכות זהה, אבל CPU איטי פי 10. אם בעתיד נרצה rag-api בלי GPU: לבדוק ONNX int8.

### Reranker על PRO 6000 MIG (Blackwell)
| | NF4 (transformers) | bf16 | vllm-fp8 | fp8-dynamic | gptq-w4a16 | awq-int4 |
|---|---|---|---|---|---|---|
| החלטות נכונות | 0.992 | 0.988 | 0.986 | 0.989 | 0.988 | 0.985 |
| hit@1 | 0.552 | 0.538 | 0.574 | 0.538 | 0.547 | 0.564 |
| hit@5 | 0.906 | 0.917 | 0.921 | 0.912 | 0.920 | 0.914 |
| חסימה (בלי תשובה) | 9/9 | 6/9 | 7/9 | 9/9 | 6/9 | 6/9 |
| שאלה לבד | 4.1s | 1.6s | 0.66s | 0.66s | 0.97s | 0.97s |
| 8 במקביל | 31.5s | 12.1s | 4.9s | 4.9s | 7.4s | 7.4s |
| משקלים | ~3.5GB | 7.56GB | 4.34GB | 4.18GB | 2.49GB | 2.49GB |

- **vllm-bnb4 (NF4 ב־vLLM):** לא עלה. **vLLM 0.36 הוציא את bitsandbytes** (`Unknown quantization method: bitsandbytes`) — לא קשור לכרטיס.
- **כיול ספים ל־vllm-fp8 על MIG:** בסף 0.3 → 9/9, אבל 3 שאלות עם תשובה נחסמו (ב־NF4: 0). ‏`tr_threshold` (0.35/0.4/0.45) לא השפיע.
- **השאלות שנחסמו בטעות:** "Which API returns the current user?" (0.265 מול 0.359 ב־NF4), "איך בודקים אם כבר שמור ללקוח שם…" (0.250 מול 0.619), "אפשר לעבוד בשני Workspaces…" (0.347 מול 0.589).

### Reranker על L4 (ייצור) — ✅ vllm-fp8
| | NF4 (transformers) | **vllm-fp8** |
|---|---|---|
| שאלה לבד | 5.8s | **1.1s** (פי 5.3) |
| 8 במקביל | 45.4s | **8.5s** (פי 5.3) |
| חסימה | 9/9 | **9/9** (ספים 0.2 / 0.35, בלי כיול) |
| hit@1 / hit@5 | 0.552 / 0.906 | 0.561 / **0.921** |
| החלטות נכונות | 0.992 | 0.988 |
| חסימות שהשתנו | — | 5 (כנראה שאלות עם תשובה) |
| מול NF4: mad / max / spearman | — | 0.052 / 0.94 / 0.975 (שפיות: 0.048 / 0.40 / 0.984) |
| זיכרון שנמדד | ~3.5GB | 7.5GB (util 0.33); בייצור util 0.25 |

## מה למדנו

- **FP8 "מדויק יותר" — ביחס למודל המלא.** מול NF4, ‏bf16 ו־FP8 יצאו כמעט זהים. מי שסוטה מהמודל המלא הוא NF4.
- **אז למה NF4 נראה טוב יותר בחסימה?** כל הספים כוילו עליו (08–24), על 6 שאלות שונות בלבד שאין להן תשובה (G06=HE029, G07=HE025, G08=HE026). הספים "תפורים" לציונים שלו. FP8 מעלה חלק מהציונים ומוריד אחרים, ולכן ליד הסף 0.2 שאלות מחליפות צד.
- **L4 מול Blackwell — לא "L4 טוב יותר".** L4 **איטי** יותר (NF4: ‏5.8s מול 4.1s; ‏FP8: ‏1.1s מול 0.66s). מה שהשתנה הוא **האיכות של FP8**: vLLM בוחר kernels אחרים ל־FP8 לפי הארכיטקטורה (Ada ‏`sm_89` מול Blackwell ‏`sm_120`), ועל L4 הציונים יצאו קרובים יותר ל־NF4 (הפרש מקסימלי בשפיות 0.40 מול 0.58–0.92). לכן החסימה 9/9 בלי לשנות סף.
- **מסקנה כללית:** דחיסה (FP8 ומטה) **יכולה לתת תוצאות שונות על כרטיסים שונים**, לא רק מהירות שונה. בודקים על הכרטיס של הייצור.
- **4 ביט (GPTQ / AWQ):** חוסמים 6/9 — לא מתאימים לספים האלה.
- **NF4 ב־transformers על L4 איטי מדי לייצור:** 5.8s ל־reranker בלבד, לפני התרגום ו־Gemma; ‏45s ב־8 משתמשים.

## ההחלטה

- **reranker → vLLM FP8 (המשקלים הרשמיים של Qwen), שירות `rerank`, util 0.25, ספים 0.2 / 0.35.** המחיר: כ־1% שאלות עם תשובה שמקבלות "לא מצאתי".
- **bge-m3 נשאר על GPU בתוך rag-api.**
- **qwen-api לא ייכנס ל־L4** לצד llm (0.55) + rerank (0.25) → Regex AI חייב לעבור ל־Gemma (נבדק במחברת 26).

```
vllm serve Qwen/Qwen3-Reranker-4B --revision 22e683669bc0f0bd69640a1354a6d0aebcfeede5 \
  --served-model-name rerank --runner pooling \
  --hf-overrides '{"architectures":["Qwen3ForSequenceClassification"],"classifier_from_token":["no","yes"],"is_original_qwen3_reranker":true}' \
  --max-model-len 2048 --gpu-memory-utilization 0.25 --max-num-seqs 64 --quantization fp8
```
בקשה: `POST /classify {"model":"rerank","input":[[token ids: pre + body + suf], …]}` → `probs[-1]`.

## הבא (מחר)

1. **מחברת 26** (`26_MOVE_TO_PROD_FINAL`) על ה־L4: הכול יחד כמו בייצור (bge-m3 + Gemma + rerank FP8), תשובות מחושבות מחדש, Regex AI על Gemma, ייצוא `rag_api_config.json`. ‏≈ 60–90 דק׳. לסגור קודם את ה־kernel של 25ב.
2. לבדוק את 5 החסימות שהשתנו על L4 — אילו שאלות.
3. בהמשך: יותר שאלות אמיתיות בלי תשובה (מהייצור) כדי לכייל את סף החסימה כמו שצריך; אפשרות "אזור ביניים" (0.2–0.3 → Gemma מחליט).
4. אפשרות פתוחה: NF4 ב־vLLM דורש גרסה ישנה יותר (עם bitsandbytes) — כנראה לא שווה.

## קבצים

- `runs/25_rerank/`: `rerank_variants.csv`, `rerank_result.json`, `rerank_speed.json`, `rerank_thresholds.csv`, `rerank/pairs_nf4.jsonl` (שלב A), `rerank/speed_nf4_<GPU>.json`, `rerank/server_*.log`
- גיבוי: `runs-6.zip` (מה־MIG), `24_wizard_seed.zip`
