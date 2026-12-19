# rag-api — מסמך העברה (19.12.2026)

עוזר המדריך של ScenarioBot. המחברות סגורות (01–17, ראו `claude/notebooks-history.md`). זה מה שצריך כדי לבנות את השירות.

## מקור ההגדרות
`runs/17_dual/rag_api_config.json` (מחברת 17): מודלים, ספים, חיפוש כפול, הבהרה, פרומפטים, מפתחות הודעה, דוגמת תשובה לכל סוג. **השירות טוען את הקובץ — לא מעתיק מספרים.**

## המדריך (`liorg/scenariobot-guide`)
| קובץ | מה השירות לוקח ממנו |
|---|---|
| `index.json` | `chapters[id]` → title, label, label_key, screens · `no_clarify` · `clarify` (terms, verbs, verb_chapters, max_options, messages) |
| `records.json` | פעולות (`kind: action`): url, screen, target, type, element, api, mcp |
| chunks + embeddings | Supabase `rag.guide_chunks` (ה־indexer, `match_guide_chunks`) |

i18n של הפעולות: `guideAction` + id ב־CamelCase. הודעות: `guideClarifyQuestion`, `guideNoInfo`, `guideNotOnPage`, `guideVagueOnScreen`.

## הזרימה
```
POST /ask {question, screen?, page_only?, choice?, lang}
1. שפה לפי הכתב (he/ar/ru/zh/ja/ko/fa/el/hi/th; לטיני = en)
2. לא אנגלית → תרגום לאנגלית (Gemma, 96 טוקנים) ‖ במקביל: embedding של המקור
3. retrieval (dual_max): Top20 מקור + Top20 אנגלית → לסירוגין, 24 → reranker מול שתיהן → max
   −0.2 לפרקי 18/19 אם אין בשאלה api/endpoint/token/curl/request/http/rest/json/webhook/operation
   +0.1 לפרקי המסך (screen). חסימה: מקור < 0.2 וגם אנגלית < 0.3 (בלי העונש/הבונוס)
4. החלטה:
   - יש screen → לא שואלים (המסך הוא האובייקט)
   - פועל (verbs, ‎\b..(s|ing)?\b) ואין term (‎\b..(s|es|d|ed|ing)?\b) בתרגום → clarify:
     verb_chapters, מסודרים לפי ה־retrieval, עד max_options (6)
   - חסום → no_info (עם screen: guideVagueOnScreen + 4 פעולות של המסך)
   - אחרת → Gemma מ־Top5 (temp 0) ‖ במקביל: בחירת 0–2 פעולות (JSON schema, enum מפעולות הפרקים של 3 המקורות)
5. choice=<chapter> → חיפוש רק בפרק, שאילתה "q (label)", Gemma עם topic
6. page_only + screen → שומר: Top1 מפרק אחר ≥ 0.95 → route=guard, אחרת Gemma על טקסט המסך (עד 6000 טוקנים);
   NOT_ON_PAGE → guideNotOnPage + חיפוש בכל המדריך
7. ניקוי: ניקוד; CJK שלא בשאלה
```

## התשובה (גם כ־SSE)
```
{type: answer|clarify|no_info, route: search|clarified|page|guard|not_on_page, answer, message, message_key,
 options:[{chapter,label,label_key,score}], actions:[{id,description_key,text,url,target,element,type,screen}],
 sources, top1, used, ms}
```
SSE: `meta` → `delta`* → `actions` → `done`. ב־page_only להחזיק ~15 תווים לפני שידור (NOT_ON_PAGE).

## תוצאות (A40, מדריך `f297971`)
סט 71: **44/71** (base 38; עם מילות מפתח בעברית היה 45) · זמן חציוני 5.1 שנ׳ (90%: 6.2) · hit@1 0.802, hit@5 0.967 ·
בלי תשובה נחסמו 8/9 · הבהרה: עמומות 11/12 dev, 9/12 holdout, מיותרת 2/431.

## קונטיינרים (g2, ‏L4 24GB, דרייבר 580-server-open)
`llm` (vLLM Gemma 3 12B QAT, util 0.55, max-model-len 8192) · `qwen-api` (Qwen3-4B-AWQ, util 0.2) ·
`rag-api` (FastAPI + bge-m3 + Qwen3-Reranker-4B NF4, ~4.7GB) · `indexer` (cron 15 דק׳ + `@reboot`, ‏`--queue`).

## פתוח
- לוג לכל שאלה ב־Supabase (שאלה, החלטה, ציונים, זמן) — לכיול על שאלות אמיתיות.
- שפות בכתב לטיני: langdetect.
- "results" / "cancel" / "greyed out" בהבהרה; סעיפי greyed out בפרקים 05, 20.
- UI (`assistant-ui.zip`): לעבור ל־SSE; `data-guide` על הרכיבים; `ai.assistant` ב־bot_config.
