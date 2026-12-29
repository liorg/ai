# 26 — המודלים כמו בייצור (על L4):
#   rag-api: bge-m3 בתוך התהליך (25: CPU איטי פי 10)
#   llm:     Gemma 3 12B QAT ב־vLLM — תשובות, תרגום, JSON, האשף, Regex AI
#   rerank:  Qwen3-Reranker-4B FP8 ב־vLLM — 25ב על L4: 1.1s לשאלה (NF4 ב־transformers 5.8s), חסימה 9/9, hit@5 0.921
step('טעינת מודלים: bge-m3 + Gemma (llm) + Qwen3-Reranker-4B FP8 (rerank)')
E_CFG=EMBED_MODELS[EMBED_KEY];R_CFG=dict(RERANKERS[RERANK_KEY],batch=48)
EMB=load_embedder(E_CFG)
doc_path=BUILD/f"doc_emb__{E_CFG['key']}__{E_CFG['rev'][:12]}.npy"
if doc_path.is_file():DOC_VECS=np.load(doc_path)
else:
    log(f'{EMBED_KEY}: מקודד {len(DOC_TEXTS)} רשומות...')
    DOC_VECS=_unit(encode_docs(EMB,E_CFG,DOC_TEXTS));np.save(doc_path,DOC_VECS)
assert DOC_VECS.shape[0]==len(IDS)
_tot=gpu_mem()[1]/1024
GEMMA_GIB=12.7;RR_GIB=5.8                                   # התקציב על L4 (~23GB): 12.7 + 5.8 + bge-m3 ~1.6
VLLM_UTIL=round(min(0.6,GEMMA_GIB/_tot),2);RR_UTIL=round(min(0.4,RR_GIB/_tot),2)
log(f'GPU {GPU}: {_tot:.1f}GB → llm util {VLLM_UTIL} · rerank util {RR_UTIL}')
LOG_FILE.parent.mkdir(parents=True,exist_ok=True)
start_llm(LOG_FILE.parent/f'server_{LLM_ENGINE}.log')        # קודם Gemma: start_llm סוגר כל vllm serve אחר

# ── rerank ──
from transformers import AutoTokenizer
RR_REPO=R_CFG['repo'];RR_REV=R_CFG['rev'];RR_PORT=8096
_rtok=AutoTokenizer.from_pretrained(RR_REPO,revision=RR_REV)
_pre=_rtok.encode(RR_PREFIX,add_special_tokens=False);_suf=_rtok.encode(RR_SUFFIX,add_special_tokens=False)
RR={'family':'qwen','tok':_rtok,'pre':_pre,'suf':_suf,'budget':RR_MAX_LENGTH-len(_pre)-len(_suf)}
RR_OVERRIDES='{"architectures":["Qwen3ForSequenceClassification"],"classifier_from_token":["no","yes"],"is_original_qwen3_reranker":true}'
RR_SERVE=['serve',RR_REPO,'--revision',RR_REV,'--served-model-name','rerank','--host','127.0.0.1','--port',str(RR_PORT),'--runner','pooling',
          '--hf-overrides',RR_OVERRIDES,'--max-model-len',str(RR_MAX_LENGTH),'--gpu-memory-utilization',str(RR_UTIL),'--max-num-seqs','64','--quantization','fp8']
RSRV=[None,None]
def stop_rr():
    p,f=RSRV
    if p is not None and p.poll() is None:
        p.terminate()
        try:p.wait(timeout=60)
        except subprocess.TimeoutExpired:p.kill();p.wait()
    if f is not None and not f.closed:f.close()
    RSRV[:]=[None,None]
def start_rr():
    stop_rr();lp=LOG_FILE.parent/'server_rerank.log'
    f=open(lp,'w',encoding='utf-8');p=subprocess.Popen([str(LOCAL/'vllm_env'/'bin'/'vllm'),*RR_SERVE],stdout=f,stderr=subprocess.STDOUT,text=True);RSRV[:]=[p,f]
    secs=_wait(p,f,RR_PORT,lp);log(f'rerank מוכן ב־{secs:.0f}s | {RR_REPO} FP8 | {vram()}')
start_rr()
def score_batch(rr,pairs):
    """אותו ציון כמו NF4: sigmoid(yes − no) על pre + body + suf — אבל ב־vLLM (FP8), שאלה אחת = בקשה אחת."""
    out=[None]*len(pairs);byq={}
    for i,(q,d) in enumerate(pairs):byq.setdefault(q,[]).append(i)
    for q,idx in byq.items():
        bodies=rr_body_lengths(rr,[pairs[i] for i in idx])
        assert all(len(b)<=rr['budget'] for b in bodies),'קלט reranker ארוך מ־MAX_LENGTH; אין חיתוך שקט.'
        r=requests.post(f'http://127.0.0.1:{RR_PORT}/classify',json={'model':'rerank','input':[rr['pre']+b+rr['suf'] for b in bodies]},timeout=300)
        if not r.ok:raise RuntimeError(f'rerank: HTTP {r.status_code} {r.text[:300]}')
        for i,x in zip(idx,sorted(r.json()['data'],key=lambda x:x.get('index',0))):
            p=x['probs'];out[i]=float(p[-1] if isinstance(p,list) else p)
    return out
_f,_t=gpu_mem();log(f'הכול עלה: {EMBED_KEY} + Gemma + rerank FP8 | תפוס {(_t-_f)/1024:.1f}GB מתוך {_t/1024:.1f}GB')
