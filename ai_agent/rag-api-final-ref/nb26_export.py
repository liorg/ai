# rag_api_config.json הסופי (26): כמו 24 + Regex AI על Gemma + רשימת השירותים ל־compose.
API_CFG['notebook']='26_MOVE_TO_PROD_FINAL'
API_CFG['regex_ai']={
 'service':'llm' if REGEX_ON_GEMMA else 'qwen-api',
 'model':VLLM_REPO if REGEX_ON_GEMMA else 'Qwen/Qwen3-4B-AWQ',
 'endpoint':'/v1/chat/completions','temperature':0.0,'max_tokens':512,
 'response_format':'json_schema "conditions" = compiler.SCHEMA (strict)',
 'rules':'RULES (services/regex_ai/rules.py, unchanged) + rules_suffix' if REGEX_ON_GEMMA else 'RULES unchanged',
 'rules_suffix':RULES_GEMMA[len(RULES):] if REGEX_ON_GEMMA else None,
 'guard':{'values_must_appear_in_request':True,'retries':1,
          'drop_unrequested_space':'type space / whitespace-only value / edge spaces, unless the request has a word from i18n regexWordSpace',
          'alternatives_selfcheck':'"X", "Y" <regexWordOr> "Z" → every quoted value must match, else retry',
          'words_from_i18n':{'namespace':'regex','keys':list(REGEX_WORD_KEYS.values()),'split':'/','langs':REGEX_WORD_LANGS},
          'retry_message':'These values are not written in my requirement: {values}. Use only values from my requirement. Return the JSON again.'} if REGEX_ON_GEMMA else None,
 'remove':['chat_template_kwargs.enable_thinking (Qwen only)'] if REGEX_ON_GEMMA else [],
 'compiler':'normalize_dsl → compile_condition (unchanged)',
 'results':REGEX_RESULT}
API_CFG['wizard']['pattern']={'via':WIZ_PATTERN_VIA,'fallback':'direct (llm writes the regex)','system':PATTERN_SYSTEM,
                              'results':{'regex_ai':REGEX_RESULT['wizard_regex_ai'],'direct':REGEX_RESULT['wizard_direct'],'n':REGEX_RESULT['wizard_cases']}}
API_CFG['models']['rerank']={'key':'rr-4b-fp8-vllm','repo':RR_REPO,'revision':RR_REV,'serving':'vllm','service':'rerank','quantization':'fp8',
 'endpoint':'/classify','input':'token ids: tokenize(RR_PREFIX) + tokenize(<Instruct>/<Query>/<Document> body) + tokenize(RR_SUFFIX), max 2048',
 'score':'probs[-1] = sigmoid(logit_yes - logit_no)','threshold':THRESHOLD,'tr_threshold':TR_THRESHOLD,
 'serve':'vllm '+' '.join(RR_SERVE[:-6]+['--gpu-memory-utilization','0.25','--max-num-seqs','64','--quantization','fp8']).replace(RR_OVERRIDES,"'"+RR_OVERRIDES+"'").replace('--host 127.0.0.1','--host 0.0.0.0').replace(f'--port {RR_PORT}','--port 8000'),
 'chosen_in':'25/25b on L4: p50 1.1s (NF4 transformers 5.8s), 8 parallel 8.5s (45.4s), no_info 9/9, hit@5 0.921'}
API_CFG['services']={
 'llm':{'model':VLLM_REPO,'gpu_memory_utilization':0.55,'max_model_len':8192,
        'serves':['answers','translation','json','wizard pattern']+(['regex_ai'] if REGEX_ON_GEMMA else [])},
 'rerank':{'model':RR_REPO,'quantization':'fp8','gpu_memory_utilization':0.25,'max_model_len':RR_MAX_LENGTH},
 'rag-api':{'models':[API_CFG['models']['embed']['repo']],'gpu':'bge-m3 only (~1.6GB)','rerank_url':'http://rerank:8000'},
 'indexer':{'gpu':False},
 **({} if REGEX_ON_GEMMA else {'qwen-api':{'model':'Qwen/Qwen3-4B-AWQ','gpu_memory_utilization':0.2,'warning':'does not fit on L4 next to llm 0.55 + rerank 0.25'}})}
_f,_t=gpu_mem();API_CFG['services']['measured']={'gpu':GPU,'used_gib':round((_t-_f)/1024,1),'total_gib':round(_t/1024,1),'llm_util_here':VLLM_UTIL,'rerank_util_here':RR_UTIL}
API_CFG['results']['final']={'answers':_sum(A26).to_dict() if 'A26' in globals() else None,
                             'json_one_shot':{'correct':int((J.verdict=='correct').sum()),'n':len(J)} if 'J' in globals() and len(J) else None,
                             'wizard_sim':API_CFG['wizard']['sim']}
savej(RUN14/'rag_api_config.json',API_CFG)
print('נשמר:',RUN14/'rag_api_config.json','|',API_CFG['notebook'],'| Regex AI →',API_CFG['regex_ai']['service'],'| שירותים:',', '.join(API_CFG['services']))
print('GPU כאן:',API_CFG['services']['measured'])
if not REGEX_ON_GEMMA:print('⚠️ Regex AI לא עבר על Gemma — qwen-api לא ייכנס ל־L4 לצד llm + rerank. צריך החלטה.')
