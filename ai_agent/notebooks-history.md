# היסטוריית המחברות — עוזר המדריך של ScenarioBot

RAG על המדריך הציבורי (`liorg/scenariobot-guide`), בעברית, אנגלית, ערבית ורוסית.
הניסויים רצו על RunPod A40 (48GB). הייצור: GCP g2 (‏L4, ‏24GB), דרייבר 580-server-open.

---

## ציר הזמן

| # | תאריך | מחברת | שאלה | תשובה |
|---|---|---|---|---|
| 01–05 | לפני 12.12 | (לפני ה־lab) | ‏Qwen3 0.6B embed/rerank, ‏DictaLM | נקודת המוצא: hit@5 בעברית 0.75, הזיות בשאלות בלי מקור |
| 06 | 13.12 | `06_RunPod_Chunks_Rebuild` | האם אפשר לשחזר את הקטלוג מה־repo? | כן: 849/849 chunks זהים (`cd696c6`) |
| 07 | 13.12 | `07_RunPod_Retrieval_Matrix_V3_150` | מה משפר retrieval בעברית? | ‏embedding 0.6B היה צוואר הבקבוק. ‏bge-m3 + rr-4b + תרגום: hit@5 ‏0.747 → **0.960** |
| 07.1 | 13.12 | `07_1_RunPod_BGE_Rerankers` | איזה reranker על bge-m3? | ‏bge-reranker עדיף על rr-0.6b; ‏rr-4b הכי טוב ב־hit@1 |
| 08 | 13.12 | `08_RunPod_Retrieval_Holdout_30` | זה מחזיק על שאלות חדשות? | כן. עברית hit@1 ‏0.50 → **0.79**. ‏HE015–17 היו כשלי retrieval, לא הזיה |
| 08.1 | 13.12 | `08_1_RunPod_Holdout_Rerankers` | rerankers על holdout | hit@5 זהה לכולם; ההבדל בהפרדה בין "יש תשובה" ל"אין" |
| 08.2 | 13.12 | `08_2_RunPod_RR4B_NF4` | rr-4b ב־NF4? צריך תרגום? | ‏NF4 ≈ bf16 (‏r=0.992, ‏3.55GB). **סף 0.2** חוסם 6/6 בלי תשובה. תרגום רק מתחת לסף |
| 09 | 13.12 | `09_RunPod_Decoder_Gemma3_vs_DictaLM` | איזה decoder? | **Gemma 3 12B**: ‏30/30 בערבית וברוסית. ‏DictaLM עונה באנגלית |
| 09.1 | 13.12 | `09_1_RunPod_Gemma3_Quant` | קוונטיזציה | ‏QAT Q4_0: אותה איכות כמו Q8, מהיר יותר (63 tok/s) |
| 09.2 | 14.12 | `09_2_RunPod_Gemma_vLLM` | ‏vLLM או llama.cpp? | **vLLM + QAT compressed-tensors**: אותה איכות, ×4.5 בעומס. ‏AWQ נפסל. ‏Regex AI נשאר על Qwen3-4B |
| 10 | 13–14.12 | `10_RunPod_Playground` | לשאול חופשי | ‏Playground + פעולות מסך ראשונות |
| 11 | 13–14.12 | `11_Guide_to_Answer` | מקצה לקצה מהמדריך ב־GitHub | clone → קטלוג → GT remap → תשובה. סט 71: **33 → 48** (תיקוני מדריך + בחירת פעולות ע״י LLM) |
| 12 | 15.12 | `12_RunPod_Decoders` | decoder אחר? פרומפט? | ‏Gemma, פרומפט חדש, טמפ׳ 0 (‏~48/71, בלי ניקוד). ‏Qwen3-14B נפסל: מערבב שפות |
| 13 | 15.12 | `13_RunPod_Search_Scope` | להיעזר במסך שהמשתמש נמצא בו? | בונוס **0.1** לפרקי המסך (פרק נכון 0.485 → 0.909). **"חפש בדף הזה"** + שומר 0.95 (‏32/33, ‏26/28) |
| 14 | 16.12 | `14_RunPod_Clarify` | שאלות הבהרה — איך לזהות שאלה עמומה? | 3 שיטות נכשלו (ראו למטה). נשארת לתיעוד |
| 15 | 16.12 | `15_RunPod_Clarify_Rule` | הכלל הדטרמיניסטי | עמומות **10/12** dev, **8/12** holdout; הבהרה מיותרת 3/431; סט 71 ‏45/71 בלי אף הבהרה |
| 16 | 17.12 | `16_RunPod_Dual_Retrieval` | המדריך באנגלית בלבד (בלי 48 מילות מפתח בעברית) — 45 → 38. חיפוש עם תרגום תמיד? | `dual_max` (מקור + אנגלית, max): **43/71**; `dual_en` 42. עולה ~1.8 שנ׳ |
| 17 | 17.12 | `17_RunPod_Dual_Final` | + סעיף "Deleting a scenario", עונש 0.2 לפרקי API, ‏rerank_k | **`dual_api_k24`: 44/71**, 5.1 שנ׳ חציון. hit@1 ‏0.744 → 0.802, שאלות API 20/20, חסימה 8/9 ללא שינוי. ההבהרה: 11/12 · 9/12 · 2/431 |
| 18 | ~20.12 | `18_RunPod_Audit_All_Questions` | ביקורת על כל הסטים | בסיס ההשוואה (base18) למחברות הבאות |
| 19 | 24.12 | `19_RunPod_Terms` | מילון מונחים (`term*` מ־`/i18n/bundle`, 45 לשפה) בפרומפט התרגום ובתשובה | מול base18 על אותן 293 שאלות: correct **216 → 223**, עברית 119/182 → 124/183, אנגלית ללא שינוי. החלטות dev ‏411 → **423**/426 (13 תוקנו, 1 נשבר). retrieval כמעט זהה (hit@5 עברית 0.867 → 0.870). סט 71: 41 → 40 (רעש). 25 שאלות השתפרו, 19 נחלשו — כולן בעברית. guide `a01fbec` |
| 20 | 25.12 | `20_RunPod_JSON` | נתיב `json`: "תבנה לי תרחיש JSON" → Scenario JSON מוכן לייבוא. סטים חדשים: Agent Tab and Step Pairs, Scenario JSON (‏SJ01–SJ10, he+en), Team and Sign-in, Checker Phone | JSON: **6/20**. ‏Gemma כותב JSON תקין, אבל מפספס סוגי צעדים, compiled ו־capture |
| 21 | 26.12 | `21_RunPod_JSON2` | JSON v2: שלב תכנון לפני הכתיבה | **0/20** — התכנון בלבל את המודל. נפסל |
| 22 | 26.12 | `22_RunPod_JSON3` | JSON v3 + השוואת מודלים | ‏Gemma **8/20**, ‏Qwen3-14B-AWQ 5/20, ‏Qwen3-4B-AWQ 2/20. **Gemma נשאר** |
| 23 | 27.12 | `23_RunPod_JSON4` | JSON v4: להעביר לקוד את מה שהמודל טועה בו | **11/20, אפס wrong**. תשובות רגילות 258/66/21. guide `e923231` (בלי Cloud API, GT 27.12c) |
| 24 | 27–28.12 | `24_RunPod_Wizard` → **`24_VER2`** | אשף: לבנות תרחיש בשאלות במקום בקשה אחת | אשף **18/20** בסימולציה. JSON מבקשה אחת 11/20 (+onFailure stop). החלטות 0.992 · hit@5 0.907 ללא שינוי |

---

## התצורה היום (24)

```
POST /ask {question, screen?, page_only?, choice?, wizard?, answer?}
  ├─ wizard פעיל / פקודת אשף קצרה      → wizard_step (בלי session, state חוזר ללקוח)
  ├─ שפה לפי הכתב (he/ar/ru/zh/ja/ko/fa/…); לא אנגלית → תרגום לאנגלית (Gemma + מילון מונחים)
  ├─ bge-m3: Top20 מהמקור + Top20 מהאנגלית → לסירוגין, 24 → Qwen3-Reranker-4B NF4 מול שתיהן → max
  │   −0.2 לפרקי API (18/19) כשהשאלה לא מזכירה API · +0.1 לפרקי המסך
  ├─ חסימה: מקור < 0.2 וגם אנגלית < 0.3
  ├─ החלטה:
  │    בקשת JSON מלאה                    → json (v4): טיוטה + fix_scenario + בדיקות צורה
  │    יש מסך                          → המסך הוא האובייקט, לא שואלים
  │    פועל כללי ואין term (באנגלית)   → clarify: פרקים מ־verb_chapters, עד 6
  │    מתחת לסף                         → no_info
  │    אחרת                             → Gemma 3 12B QAT (vLLM, טמפ׳ 0) מ־Top5 + 0–2 פעולות
  └─ choice → חיפוש רק בפרק שנבחר → תשובה עם topic
```

הקובץ לייצור: **`runs/24_wizard/rag_api_config.json`** (`notebook: 24_RunPod_Wizard`) — retrieval, clarify, prompts, messages, `json`, `wizard`.

| רכיב | מודל | זיכרון |
|---|---|---|
| embedding | BAAI/bge-m3 (fp16) | ~1.1GB |
| reranker | Qwen/Qwen3-Reranker-4B ב־NF4 | ~3.5GB |
| decoder | gaunernst/gemma-3-12b-it-qat-compressed-tensors (vLLM, util 0.55) | ~13GB |
| Regex AI | Qwen/Qwen3-4B-AWQ (vLLM, util 0.2) | ~4.8GB |
| **סה״כ על L4** | | **~22.5 / 24GB** |

---

## שאלות הבהרה (14–15) — מה נוסה

| שיטה | תוצאה | למה |
|---|---|---|
| ציוני ה־reranker לפי פרק | ❌ 1/12 בכל 270 צירופי הספים | ה־reranker תמיד בטוח בפרק אחד, או חוסם |
| Gemma כמסווג (enum של פרקים) | ❌ | סימן גם "איך מוחקים תרחיש שלם?" כעמומה |
| reranker מול תיאורי הפעולות | ❌ | ציונים 0.00–0.05 גם בשאלות ברורות |
| embedding (פיזור בין פרקים) | ❌ 8/24 אפשרויות נכונות | פרקי ה־API עולים בכל שאלה |
| **כלל: פועל בלי שם עצם** | ✅ | intent + slot חסר. האפשרויות מה־id של הפעולות במדריך |

**במדריך:** `label` + `terms` (אנגלית) בכל פרק, `clarify.json` (פעלים, include/exclude, `max_options`, הודעות),
`_build_index.py` → `index.json["clarify"]` + `i18n/guide.json` (108 מחרוזות, namespace `guide`). לא נכנס ל־chunks.

---

## Scenario JSON (20–23) — מה נוסה

| גרסה | מחברת | מה השתנה | תוצאה |
|---|---|---|---|
| v1 | 20 | Gemma כותב JSON מלא מה־Top5 + סכמה | 6/20 |
| v2 | 21 | שלב תכנון (רשימת צעדים) לפני JSON | 0/20 ❌ |
| v3 | 22 | פרומפט מתוקן, סוגי צעדים מהמדריך | 8/20 (Qwen3-14B 5, Qwen3-4B 2) |
| **v4** | 23 | **הקוד מתקן את מה שהמודל טועה בו** | **11/20, 0 wrong** |

**מה v4 עושה בקוד (לא במודל):**
- `select_steps` עם תיאור כל סוג מטבלת 06; מילים של נציג → `agent_transfer`; input אחרי sms/mail/agent → `sms_input` / `mail_input` / `agent_send_back`.
- הגדרות גם מ־regex על הבקשה (`_SET_RE`).
- `fix_scenario`: fileName מהבקשה; מחיקת description/endMessage/metadata; senders/subjects `[]`; capture.mode מהבקשה (4/6/33, גם בעברית); compiled מטבלת "The compiled block"; compiled של agent מה־match.format; `\\`→`\`; **onFailure stop כשכתוב "עצור" ויש EXPECT אחד** (24).
- `shape_checks`: pattern מתקמפל, תיאור צורה חייב pattern, code של card_sender הוא פונקציה, capture.mode חובה. עד 2 סבבי תיקון.

**נשאר ב־one-shot:** SJ04 ttl/retry · SJ05 arrowData · SJ07-en 6 במקום 33 · SJ08 match חסר · SJ10 regex.
**מגבלת הבודק:** `json_grade` משווה את `value` של pattern כמחרוזת (`\d{5}` ≠ `[0-9]{5}`).

---

## האשף (24)

**הרעיון:** במקום בקשה חופשית אחת — שאלות קצרות עם כפתורים. גם חלקי זה בסדר: קודם מציעים הקלטה (07-playback), ואם לא — אשף.

- **נפתח:** פקודה קצרה ("בנה לי תרחיש", "Build me a scenario"), ≤ 8 מילים, בלי `?`, לא בקשת JSON מלאה. אף אחת מ־453 השאלות בסטים לא פותחת אותו.
- **זרימה:** הקלטה/אשף → שם → trigger/scheduler → interval → לולאה: סוג EXPECT (text/menu/buttons/sms/mail/agent) → שדות → "מתקדם" (waitUntil · onFailure · ttl) → ה־SEND המתאים לפי הזוגות → השהיה → הבא/סיימתי.
- **הערכים מהמדריך בכל טעינה:** matchMode, onFailure, agentKind, match.mode, capture, interval presets (`guide_section` על כותרות 06).
- **המודל רק ב"לפי דפוס":** תיאור → regex (בייצור: Regex AI).
- **בלי session:** התשובה מחזירה `wizard.state`; הלקוח שולח אותו בחזרה עם `answer`. תשובה לא תקינה → אותה שאלה עם `error`.
- **סוף:** `type: json` + `json` + `todo` + `actions` (`copy_json`, `download_json`). הקלטה → `type: recording` + `run-playback`.
- **i18n:** `features/guide-wizard.json` — 82 מפתחות `guideWiz*` (en+he), הועלה.
- **סימולציה:** 18/20. שתי ההחמצות ב־SJ10 — הקוד של Code card נשאר לעורך (בכוונה) + מגבלת הבודק.
- **UI במחברת:** סעיף 19 — כפתורים, 📋 העתקה, הורדה, קובץ ב־`runs/24_wizard/wizard/`.
- **מדריך:** `05-scenarios-wizard-section.md` ("Building one with the assistant") — לפרסם רק כשהאשף חי.

**ההמלצה:** "בנה לי תרחיש" → האשף כמסלול הראשי. בקשת JSON מלאה → טיוטת one-shot.

---

## מה נפסל לאורך הדרך

| | מחברת | למה |
|---|---|---|
| Qwen3-Embedding 0.6B | 07 | hit@20 בעברית 0.68 |
| Qwen3-Reranker 0.6B | 07.1 | חלש ואיטי מ־bge-reranker |
| bge-reranker | 08.2 | אי אפשר לקבוע סף |
| DictaLM 12B | 09 | עונה באנגלית לערבית/רוסית |
| llama.cpp | 09.2 | לא מרוויח מבקשות במקביל |
| Gemma AWQ | 09.2 | פחות "אין מידע", יותר תוספות |
| Qwen3-14B | 12, 22 | מערבב שפות בעברית; JSON 5/20 מול 8 של Gemma |
| Qwen3-4B (ל־JSON) | 22 | 2/20 |
| Mistral 24B / Gemma 27B | 12 | לא נכנסים ל־L4 עם השאר |
| בונוס מסך 0.2 / סינון קשיח | 13 | פוגע בשאלות לא קשורות / שאלות קצרות נחסמות |
| ציטוט חובה מ־Gemma | 13 | תמיד מוצא משפט, גם לא קשור |
| 4 שיטות זיהוי עמימות | 14 | ראו למעלה |
| שלב תכנון ל־JSON | 21 | 0/20 |

---

## מגבלות פתוחות

- **Gemma נתפס למילה משותפת** (~6/71). ‏`not_supported`: ממציא דרך במקום "אי אפשר".
- **רעש vLLM:** ±1–2 שאלות בין ריצות גם בטמפ׳ 0.
- **מדריך באנגלית בלבד:** 48 מילות המפתח בעברית בגיבוי (`_backup/keywords-he-2026-12-16`).
- **שפות בכתב לטיני** (ספרדית, צרפתית) מזוהות כאנגלית: בלי תרגום ובלי הבהרה.
- **HE030:** שאלה על פיצוי לא נחסמת. צריך עוד שאלות בלי תשובה לכיול הסף.
- **סף השומר 0.95** ו־**holdout של ההבהרה** נבדקו על סטים קטנים. לאמת על שאלות מהייצור.
- **הבהרה:** "results" ו־"cancel" לא נתפסים; "greyed out" צריך סעיפים בפרקים 05 ו־20.
- **ערבית ורוסית:** תרגום מכונה — צריך שאלות של דוברים.
- **JSON one-shot** 11/20 — טיוטה בלבד, לא מוכן לייבוא בלי בדיקה.
- **אשף — הודעת העברה:** דורש `<?>`; במקלדת טלפון `<` `>` מתחלפים. שיפור: הודעה עם שם אמיתי + "מה השם?".
- **מטמון התשובות:** seed מעתיק תשובות מהריצה הקודמת רק אם קובץ היעד לא קיים — שינוי בנתיב דורש מחיקת השורות שלו.

---

## הבא

1. g2: דרייבר 580-server-open ✅, Docker + Container Toolkit, compose: ‏`llm`, ‏`qwen-api`, ‏`rag-api`, ‏`indexer`.
2. **rag-api** (FastAPI) לפי `runs/24_wizard/rag_api_config.json` — retrieval ותרגום במקביל, נתיבי `json` ו־`wizard`, לוג לכל שאלה ב־Supabase. פירוט: `claude/wizard-handoff.md`.
3. צ'אט ב־React: תשובה, מקורות, פעולות, כפתורי הבהרה (`label_key`), "חפש בדף הזה", **אשף** (כפתורים, העתקה, הורדה, todo).
4. פרסום סעיף האשף ב־05 כשהפיצ'ר חי → commit חדש → ריצה מלאה.
5. MCP עם הטוקן של המשתמש ואישור לפני כתיבה.

> כל סט holdout הוא 24–30 שאלות: שאלה אחת = 3–4 נקודות. הפרשים של 0.04 ומטה בגבולות הרעש.
