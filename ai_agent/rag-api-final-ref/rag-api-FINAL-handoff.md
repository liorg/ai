# rag-api — העברה סופית מהמחברות (29.12.2026)

המחברות הסתיימו. **`26_MOVE_TO_PROD_FINAL`** רצה על **L4** (הכרטיס של הייצור) עם כל המודלים יחד, וממנה יוצא קובץ ההגדרות לייצור.
המסמך הזה **מחליף** את מה שכתוב ב־`claude/rag-api-README.md` על `25_MOVE_TO_PROD_FINAL` / `runs/25_prod_final` (אותה מחברת, שמה שונה ל־26), ועל NF4 בתוך השירות ו־qwen-api.
היסטוריה: `claude/notebooks-history.md` · ה־reranker: `claude/rerank-25-README.md` · האשף: `claude/wizard-handoff.md`.

---

## הוראות ל־session של rag-api

1. **מקור אמת אחד:** `runs/26_prod_final/rag_api_config.json` (המשתמש יצרף). השירות **טוען** את הקובץ — לא מעתיק מספרים. להעתיק אותו ל־`rag-api/config/` במקום הקובץ ששוחזר מ־25.
2. **שלושה שינויים בקוד הקיים** (פירוט למטה):
   - **A.** ה־reranker יוצא מ־rag-api לשירות **`rerank`** (vLLM, FP8). ב־rag-api נשאר רק ה־tokenizer שלו.
   - **B.** Regex AI עובר ל־**`llm`** (Gemma): ‏RULES של ה־NUC ביט-לביט + סעיף 19 + שומר בקוד. **`qwen-api` יוצא מ־compose.**
   - **C.** מילות השומר של Regex AI מ־i18n: ‏`features/regex-ai.json` (namespace `regex`).
3. **לא לשנות:** חיפוש (dual_max, k24, ‏−0.2 API, ‏+0.1 מסך), ספים **0.2 / 0.35**, הבהרה, JSON v4, האשף, פרומפטים, מונחים מ־`/i18n/bundle`.
4. **לבדוק מול המחברת:** `compare_run.py answers26.csv` (ולא `answers25.csv`).
5. **לא לגעת ב־RULES** (`app/regex_ai/rules.py`): זהה ביט-לביט ל־NUC (16,693 תווים). מילות הדוגמה בו מלמדות את המודל — לא עוברות ל־i18n. כל שינוי בו = להריץ שוב את 20 המקרים.
6. כללי הפרויקט: מפתחות i18n לא משנים שם (`$override` לשינוי ערך); לא commit/push ל־repos של המשתמש בלי בקשה; סודות לא בצ'אט.

---

## התוצאות (26, ‏L4, מדריך `e923231`)

| | 24 (NF4 בתוך rag-api) | **26 (ייצור)** |
|---|---|---|
| תשובות correct / partial / wrong (מתוך 345) | 258 / 66 / 21 | 254 / 65 / 26 |
| hit@5 | 0.906 | 0.905 |
| זמן חציוני מקצה לקצה | — | **4.9s** |
| reranker לשאלה (48 זוגות) | 5.8s (transformers, L4) | **1.1s** (vLLM FP8) |
| reranker, 8 במקביל | 45.4s | **8.5s** |
| חסימה (בלי תשובה) | 9/9 | 9/9 |
| JSON מבקשה אחת | 11/20 | 10/20 |
| האשף (סימולציה) | 18/20 | 18/20 |
| Regex AI | Qwen3-4B 20/20 | **Gemma + שומר 20/20** (חציון 2.25s) |
| "לפי דפוס" באשף | — | Regex AI 8/8 (ישיר 6/8) |
| GPU | — | **20.3 / 22.5GB** |

המחיר של FP8: כ־1% שאלות עם תשובה מקבלות "לא מצאתי" (למשל TW09 "שני Workspaces במקביל", B26, Q111).

---

## compose (g2, ‏L4)

| שירות | מה | GPU |
|---|---|---|
| `llm` | vLLM · `gaunernst/gemma-3-12b-it-qat-compressed-tensors` · `--max-model-len 8192 --max-num-seqs 8 --limit-mm-per-prompt '{"image":0}' --generation-config vllm` · תשובות, תרגום, JSON, אשף, **Regex AI** | `--gpu-memory-utilization 0.55` |
| `rerank` | vLLM · `Qwen/Qwen3-Reranker-4B` FP8 (פקודה למטה) | `0.25` |
| `rag-api` | FastAPI · bge-m3 fp16 + tokenizer של ה־reranker | ~1.6GB |
| `indexer` | CPU | — |
| ~~`qwen-api`~~ | **להסיר** | — |

**סדר עלייה:** `llm` → `rerank` → `rag-api` (`depends_on: service_healthy`). כל vLLM בודק בעלייה שיש פנוי `util × total`; אם `rerank` עולה ראשון ותופס יותר — `llm` לא יעלה.
**אחרי עלייה:** `nvidia-smi` — צפוי ~20GB תפוס.

```bash
vllm serve Qwen/Qwen3-Reranker-4B --revision 22e683669bc0f0bd69640a1354a6d0aebcfeede5 \
  --served-model-name rerank --host 0.0.0.0 --port 8000 --runner pooling \
  --hf-overrides '{"architectures":["Qwen3ForSequenceClassification"],"classifier_from_token":["no","yes"],"is_original_qwen3_reranker":true}' \
  --max-model-len 2048 --gpu-memory-utilization 0.25 --max-num-seqs 64 --quantization fp8
```
- vLLM שנבדק: **0.36.0** — לנעוץ את ה־image. ‏(0.36 **הוציא את bitsandbytes** — NF4 ב־vLLM לא אפשרי.)
- **FP8 נבדק על L4.** על Blackwell (PRO 6000) הציונים יצאו שונים והחסימה 7/9 — לא להחליף כרטיס בלי לבדוק שוב.

---

## A. ה־reranker בשירות `rerank`

**הציון לא משתנה:** `sigmoid(logit_yes − logit_no)`, אותו prompt בדיוק. ב־vLLM נשלחים **token ids** (לא טקסט) כדי שיהיו זהים ל־NF4: `pre + body + suf`.

```python
# בעלייה — רק tokenizer, בלי משקלים:
_rtok = AutoTokenizer.from_pretrained("Qwen/Qwen3-Reranker-4B", revision=RR_REV)
PRE = _rtok.encode(RR_PREFIX, add_special_tokens=False)
SUF = _rtok.encode(RR_SUFFIX, add_special_tokens=False)
BUDGET = 2048 - len(PRE) - len(SUF)

def score_batch(pairs):                      # [(query, rerank_text)] → [float]
    out = [None] * len(pairs); byq = {}
    for i, (q, d) in enumerate(pairs): byq.setdefault(q, []).append(i)
    for q, idx in byq.items():               # שאלה אחת = בקשה אחת (24 מסמכים)
        bodies = rr_body_lengths([pairs[i] for i in idx])   # אותה פונקציה כמו היום: "<Instruct>: …\n<Query>: q\n<Document>: d"
        assert all(len(b) <= BUDGET for b in bodies)        # אין חיתוך שקט
        r = httpx.post(f"{RERANK_URL}/classify",
                       json={"model": "rerank", "input": [PRE + b + SUF for b in bodies]}, timeout=300)
        r.raise_for_status()
        for i, x in zip(idx, sorted(r.json()["data"], key=lambda x: x.get("index", 0))):
            p = x["probs"]; out[i] = float(p[-1] if isinstance(p, list) else p)
    return out
```
- dual_max: שתי השאילתות (מקור + אנגלית) **במקביל** — שתי בקשות.
- להוריד מ־rag-api: טעינת המודל ב־NF4, ‏bitsandbytes. ‏`/health` בודק גם את `rerank`.
- הספים **לא משתנים** (0.2 / 0.35) — נבדקו על L4 עם FP8.

---

## B. Regex AI על `llm`

**`POST /regex {text}`** → `{regex, json, error, tries, fixes, ms}` — אותו חוזה.

1. **Endpoint:** `LLM_URL/v1/chat/completions`, ‏`model: gemma`, ‏`temperature 0`, ‏`max_tokens 512`, ‏`response_format: json_schema "conditions" = compiler.SCHEMA (strict)`.
2. **להוריד:** `chat_template_kwargs: {enable_thinking: false}` (רק Qwen).
3. **system prompt:** `RULES` (ביט-לביט) + הסיומת הקבועה (`regex_ai.rules_suffix` בהגדרות):
```
==================================================
19. VALUES COME ONLY FROM THE REQUEST
==================================================

The examples in these instructions are illustrations only.
NEVER copy a value from an example.
Every value you output must be written in the user's requirement.
If the user did not quote a value, take it from the user's words exactly as written.
```
4. **השומר — עד 2 ניסיונות.** הפניה מלאה: `nb26_regex.py` (בחבילה `rag-api-final-ref.zip`).
   - **(1) ערך שלא כתוב בבקשה** (יש בו אותיות ולא מופיע ב־`text.casefold()`) → ניסיון שני: `These values are not written in my requirement: {values}. Use only values from my requirement. Return the JSON again.`
   - **(2) רווח שלא נתבקש** — מתוקן בקוד, בלי ניסיון: אם הבקשה **לא** מכילה מילה מ־`regexWordSpace` → למחוק תנאי `type: space` ותנאים שהערך שלהם רק רווח. בנוסף: רווח בקצה ערך שלא כתוב כך בבקשה → `strip`. (26: ‏`^ORDER -[0-9]{6}$` → `^ORDER-[0-9]{6}$`)
   - **(3) רשימת חלופות** — `"X", "Y" <regexWordOr> "Z"` (מירכאות `"` `“”` `«»`, מפריד: פסיק או מילה מ־`regexWordOr`): כל ערך במירכאות חייב לעבור את ה־regex. לא → ניסיון שני: `The result must accept each of these exactly: "X", "Y". Use one condition that lists all the allowed values. Return the JSON again.` (26: ‏`yes\s*(?:no|maybe)` → `one_of`)
   - אחרי (2): `compile_condition(normalize_dsl(data, text))` — `compiler.py` בלי שינוי.
5. **התאמת מילים:** latin/cyrillic עם `\b`; עברית/ערבית בלי (תחיליות: "והרווח").
6. **האשף, "לפי דפוס":** דרך `regex_ai`; אם `regex: null` → כתיבה ישירה של regex ע״י Gemma (`wizard.pattern.system` בהגדרות).
7. החלפת `{{payload.x}}` ↔ `PARAMA` נשארת ב־botbackend.

## C. i18n — `features/regex-ai.json`

```json
{
  "$namespace": "regex",
  "regexWordSpace": {"en": "space / spaces / blank", "he": "רווח / רווחים", "ru": "пробел / пробелы / пробела", "ar": "مسافة / مسافات / فراغ"},
  "regexWordOr": {"en": "or", "he": "או", "ru": "или", "ar": "أو"}
}
```
- נקרא מ־`/i18n/bundle/{lang}` (en, he, ar, ru), מפוצל ב־`/`, עם עותק אחרון בדיסק — כמו המונחים.
- חסר מפתח → השומר מוגבל (בלי מחיקת רווחים; חלופות רק לפי פסיקים) + אזהרה בלוג. **לא hardcoded.**
- שפה חדשה: המפתחות מתורגמים ע״י ה־Action; RULES — דוגמאות ידנית + בדיקה.

---

## פתוח (לא חוסם)

- **כיול חסימה ל־FP8** על שאלות אמיתיות מ־`rag.guide_questions` (היום 6 שאלות שונות בלי תשובה). אפשרות: "אזור ביניים" 0.2–0.3 → Gemma מחליט.
- **הבהרה מיותרת** כש־top1 ≥ 0.95 ("Why is publishing blocked?").
- סעיף האשף במדריך (05) — לפרסם כשהאשף חי.
- MCP, React (ראו `claude/wizard-handoff.md`).

## קבצים

- `runs/26_prod_final/`: **`rag_api_config.json`**, `answers26.csv`, `answers26_e9232311117e.jsonl`, `retrieval26.csv`, `decisions.csv`, `regex_cases.csv`, `regex_wizard.csv`, `regex_words.json`, `wizard_sim.csv`, `guide-wizard.json`, `terms.json`
- `rag-api-final-ref.zip`: `nb26_load.py` (client ל־rerank), `nb26_regex.py` (Regex AI + שומר), `nb26_export.py`, `features/regex-ai.json`
