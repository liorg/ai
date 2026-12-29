# 26 — Regex AI על Gemma: אפשר לכבות את qwen-api?
# RULES ו־compiler כמו בייצור. שני מצבים על אותו Gemma:
#   rules  — RULES ביט-לביט (מה שנכשל ב־9.2 ב־en02: העתיק "שלום" מהדוגמאות)
#   gemma  — RULES_GEMMA = RULES + סעיף 19 קבוע (prefix caching עדיין תופס) + שומר בקוד: ערך מילולי שלא כתוב בבקשה → ניסיון שני
# ובאשף: "לפי דפוס" דרך Regex AI (תנאים → compiler) מול הכתיבה הישירה של regex (24).
import copy,time,statistics
RULES_GEMMA=RULES+"""

==================================================
19. VALUES COME ONLY FROM THE REQUEST
==================================================

The examples in these instructions are illustrations only.
NEVER copy a value from an example.
Every value you output must be written in the user's requirement.
If the user did not quote a value, take it from the user's words exactly as written.
"""
RX_LOG=RUN14/'regex_gemma.jsonl'
def _rx_vals(d):
    out=[]
    for c in (d or {}).get('conditions') or []:
        v=c.get('value');out+=v if isinstance(v,list) else ([v] if isinstance(v,str) else [])
    return out
def _foreign(d,req):
    r=req.casefold()
    return [v for v in _rx_vals(d) if re.search(r'[^\W\d_]',v or '') and v.casefold() not in r]
# ── מילים לשומר: מה־DB (namespace regex), לא מהקוד — כמו המונחים. features/regex-ai.json → i18n_sync ──
REGEX_WORD_KEYS={'space':'regexWordSpace','or':'regexWordOr'};REGEX_WORD_LANGS=['en','he','ar','ru'];REGEX_WORDS_FILE=RUN14/'regex_words.json'
def load_regex_words():
    for base in I18N_CANDIDATES:
        try:
            out={k:{} for k in REGEX_WORD_KEYS}
            for L in REGEX_WORD_LANGS:
                b=_bundle(base,L)
                for k,key in REGEX_WORD_KEYS.items():
                    if b.get(key):out[k][L]=[x.strip() for x in b[key].split('/') if x.strip()]
            if any(out.values()):savej(REGEX_WORDS_FILE,{'base':base,'words':out});return out,base
        except Exception as e:log(f'i18n {base}: {str(e)[:80]}')
    if REGEX_WORDS_FILE.is_file():return readj(REGEX_WORDS_FILE)['words'],f'cache {REGEX_WORDS_FILE}'
    return {k:{} for k in REGEX_WORD_KEYS},'אין'
REGEX_WORDS,REGEX_WORDS_SRC=load_regex_words()
def _alt(ws):
    """latin/cyrillic → גבולות מילה; עברית/ערבית → בלי (תחיליות: "והרווח")."""
    return '|'.join((rf'\b{re.escape(w)}\b' if re.match(r'[A-Za-z\u0400-\u04FF]',w) else re.escape(w)) for w in sorted(set(ws),key=len,reverse=True))
_sw=[w for L in REGEX_WORDS['space'].values() for w in L];_ow=[w for L in REGEX_WORDS['or'].values() for w in L]
_SPACE_WORD=re.compile(_alt(_sw),re.I) if _sw else None
_ALT_RE=re.compile(r'["”»]\s*(?:,'+(('|'+_alt(_ow)) if _ow else '')+r')\s*["“«]',re.I)   # "X", "Y" או "Z" — רשימת חלופות
print('מילות השומר מ:',REGEX_WORDS_SRC,'|',{k:{L:len(v) for L,v in d.items()} for k,d in REGEX_WORDS.items()})
if not _sw or not _ow:log('⚠️ חסרים regexWordSpace / regexWordOr ב־DB — להעלות features/regex-ai.json. בלי space: לא מסירים רווחים; בלי or: רק פסיקים.')
def _trim_vals(d,req):
    """רווח שהבקשה לא ביקשה → מוסר. 26: Gemma הוסיף {"type":"space"} בין "ORDER" ל־"-" (‏^ORDER -[0-9]{6}$).
    (1) תנאי space / ערך שכולו רווח — כשהבקשה לא מזכירה רווח; (2) רווח בקצה של ערך שלא כתוב כך בבקשה."""
    n=0;cs=(d or {}).get('conditions') or []
    if _SPACE_WORD is not None and not _SPACE_WORD.search(req):
        keep=[c for c in cs if not (c.get('type')=='space' or (isinstance(c.get('value'),str) and c['value'] and not c['value'].strip()))]
        n+=len(cs)-len(keep);cs[:]=keep
    for c in cs:
        v=c.get('value')
        if isinstance(v,str) and v!=v.strip() and v.strip() and v not in req:c['value']=v.strip();n+=1
        elif isinstance(v,list):
            nv=[x.strip() if isinstance(x,str) and x!=x.strip() and x.strip() and x not in req else x for x in v]
            n+=sum(x!=y for x,y in zip(v,nv));c['value']=nv
    return n

_QUOTED_RE=re.compile(r'"([^"]+)"|“([^”]+)”|«([^»]+)»')
def _selfcheck(rx,req):
    """"X", "Y" או "Z" (רשימת חלופות) → כל ערך במירכאות חייב לעבור את ה־regex. 26: Gemma כתב yes\\s*(?:no|maybe) ל־"yes", "no" or "maybe"."""
    if not _ALT_RE.search(req):return []
    vals=[next(g for g in m if g) for m in _QUOTED_RE.findall(req)]
    if len(vals)<2:return []
    R=re.compile(_py_rx(rx));return [v for v in vals if not R.search(v)]
def regex_ai(text,rules=None,guard=True):
    """תנאי במילים → {'regex','json','error','tries','ms'}. בייצור: אותו דבר מול llm (Gemma), בלי chat_template_kwargs של Qwen.
    guard: (1) ערך שלא כתוב בבקשה → ניסיון שני; (2) רווחים בקצות ערכים → מנוקים בקוד; (3) "רק X, Y או Z" → כל ערך חייב לעבור, אחרת ניסיון שני."""
    text=text.strip();msgs=[{'role':'system','content':rules or RULES_GEMMA},{'role':'user','content':text}]
    t=time.perf_counter();data=None;err=None;tries=0;rx=None;fixes=[]
    for _ in range(2 if guard else 1):
        tries+=1;rx=None
        body={'model':LLM_MODEL,'messages':msgs,'max_tokens':512,'temperature':0.0,'seed':SEED,
              'response_format':{'type':'json_schema','json_schema':{'name':'conditions','schema':SCHEMA,'strict':True}}}
        r=requests.post(LLM_URL+'/v1/chat/completions',json=body,timeout=120)
        if not r.ok:raise RuntimeError(f'LLM: HTTP {r.status_code}\n{r.text[:1000]}')
        raw=(r.json()['choices'][0]['message'].get('content') or '').strip()
        try:data=json.loads(raw);err=None
        except Exception as e:data=None;err=f'JSON: {e}';continue
        bad=_foreign(data,text) if guard else []
        if bad:
            err=f'values not in the request: {bad}'
            msgs=msgs+[{'role':'assistant','content':raw},{'role':'user','content':'These values are not written in my requirement: '+', '.join(bad)+
                        '. Use only values from my requirement. Return the JSON again.'}];continue
        if guard and _trim_vals(data,text):fixes.append('trim')
        try:rx=compile_condition(normalize_dsl(copy.deepcopy(data),text));re.compile(rx)
        except Exception as e:rx=None;err=f'{type(e).__name__}: {e}';continue
        miss=_selfcheck(rx,text) if guard else []
        if not miss:err=None;break
        err=f'regex rejects allowed values: {miss}';rx=None
        msgs=msgs+[{'role':'assistant','content':raw},{'role':'user','content':'The result must accept each of these exactly: '+', '.join(f'"{v}"' for v in miss)+
                    '. Use one condition that lists all the allowed values. Return the JSON again.'}]
    return {'regex':rx,'json':data,'error':err,'tries':tries,'fixes':fixes,'ms':round((time.perf_counter()-t)*1000)}
def _rx_ok(rx,match,no):
    if not rx:return False,list(match)+list(no)
    R=re.compile(_py_rx(rx));bad=[s for s in match if not R.search(s)]+[s for s in no if R.search(s)]
    return not bad,bad

# ── 1. 20 המקרים של 9.2 (26 ריצה 1: rules 19/20, gemma+שומר 18/20 — en01 רווח, en02 one_of; תוקן: _trim_vals, _selfcheck) ──
step('Regex AI — 20 המקרים (rules · gemma)')
_rows=[]
for mode,rules,guard in [('rules',RULES,False),('gemma',RULES_GEMMA,True)]:
    for c in REGEX_CASES:
        r=regex_ai(c['request'],rules,guard);ok,bad=_rx_ok(r['regex'],c.get('match',[]),c.get('no',[]))
        _rows.append({'mode':mode,'id':c['id'],'request':c['request'],'passed':ok,'regex':r['regex'] or r['error'],'tries':r['tries'],'fixes':','.join(r.get('fixes',[])),'ms':r['ms'],'failed':' | '.join(bad)})
RXC=pd.DataFrame(_rows);RXC.to_csv(RUN14/'regex_cases.csv',index=False,encoding='utf-8-sig')
display(RXC.groupby('mode').agg(passed=('passed','sum'),n=('id','size'),retries=('tries',lambda v:int((v>1).sum())),ms_median=('ms','median')))
_f=RXC[~RXC.passed]
if len(_f):display(_f[['mode','id','request','regex','failed']].reset_index(drop=True))

# ── 2. האשף: "לפי דפוס" — תיאור בלי מירכאות, כמו שמשתמש כותב ──
WIZ_PATTERN_CASES=[
 ('Exactly ORDER- followed by five digits',['ORDER-12345'],['ORDER-1234','ORDER-123456','xORDER-12345']),
 ('בדיוק 6 ספרות',['123456'],['12345','1234567','12a456']),
 ('מתחיל במילה קוד, רווח ואז 4 ספרות',['קוד 1234'],['קוד 123','1234','קוד1234']),
 ('yes or no only',['yes','no'],['yes please','maybe']),
 ('contains the word confirmed',['your order is confirmed'],['your order is pending']),
 ('ההודעה מכילה "אושר" ולא מכילה "בוטל"',['התור אושר'],['התור בוטל','אושר ובוטל']),
 ('Starts with Hello',['Hello there'],['Oh Hello']),
 ('5 ספרות, מקף ואז 2 אותיות',['12345-ab'],['1234-ab','12345ab','12345-abc']),
]
_direct=globals().get('_pattern_regex_24',pattern_regex);_pattern_regex_24=_direct
_rows=[]
for desc,m,n in WIZ_PATTERN_CASES:
    t=time.perf_counter();d=_direct(desc);dms=round((time.perf_counter()-t)*1000)
    r=regex_ai(desc);okd,_=_rx_ok(d,m,n);oka,bad=_rx_ok(r['regex'],m,n)
    _rows.append({'desc':desc,'direct':okd,'direct_rx':d,'regex_ai':oka,'regex_ai_rx':r['regex'] or r['error'],'ms_direct':dms,'ms_regex_ai':r['ms'],'failed':' | '.join(bad)})
RXW=pd.DataFrame(_rows);RXW.to_csv(RUN14/'regex_wizard.csv',index=False,encoding='utf-8-sig')
step('האשף — "לפי דפוס"');display(RXW[['desc','direct','regex_ai','direct_rx','regex_ai_rx']])

# ── 3. ההחלטה ──
_n=len(REGEX_CASES);_g=int(RXC[RXC['mode']=='gemma'].passed.sum());_r=int(RXC[RXC['mode']=='rules'].passed.sum())
_wa=int(RXW.regex_ai.sum());_wd=int(RXW.direct.sum())
REGEX_ON_GEMMA=_g==_n
REGEX_RESULT={'cases':_n,'rules_as_is':_r,'rules_gemma_guard':_g,'retries':int((RXC[RXC['mode']=='gemma'].tries>1).sum()),
              'ms_median':int(RXC[RXC['mode']=='gemma'].ms.median()),'wizard_cases':len(RXW),'wizard_regex_ai':_wa,'wizard_direct':_wd,
              'on_gemma':REGEX_ON_GEMMA}
# האשף: Regex AI כשהוא לא פחות טוב; אם הוא מחזיר שגיאה (ערך לא מהבקשה, תנאי לא נתמך) → כתיבה ישירה
WIZ_PATTERN_VIA='regex_ai' if _wa>=_wd else 'direct'
def pattern_regex(desc):
    if WIZ_PATTERN_VIA=='regex_ai':
        r=regex_ai(desc)
        if r['regex']:return r['regex']
    return _pattern_regex_24(desc)
print(f"\nRegex AI על Gemma: RULES כמו שהם {_r}/{_n} · RULES_GEMMA + שומר {_g}/{_n} (ניסיון שני: {REGEX_RESULT['retries']}) · חציון {REGEX_RESULT['ms_median']}ms")
print(f"האשף: Regex AI {_wa}/{len(RXW)} · ישיר {_wd}/{len(RXW)} → {WIZ_PATTERN_VIA}")
print('✅ אפשר לכבות את qwen-api: Regex AI → llm (Gemma), RULES_GEMMA, בלי chat_template_kwargs' if REGEX_ON_GEMMA else
      '❌ qwen-api נשאר: Gemma לא עבר את כל המקרים (ראו למעלה)')
