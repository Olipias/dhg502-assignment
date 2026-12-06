import re, json, random, math
from collections import Counter,defaultdict
from scipy.stats import chi2
from common import *

def poisson(k,n):
    return (0.0 if k==0 else chi2.ppf(.025,2*k)/2/n*1e5,chi2.ppf(.975,2*(k+1))/2/n*1e5)

def audit(clause,term,start):
    before,after=clause[:start],clause[start+len(term):]
    if term=='女弟' and after.startswith('子'):
        return 'ambiguous_boundary','potential_female_disciple_女弟子'
    if term=='女兄' and after.startswith('弟'):
        return 'ambiguous_boundary','potential_gender_modifier_of_兄弟'
    if before.endswith(('有','男女','生','子')):
        return 'ambiguous_boundary', 'preceding_birth_child_or_existential_context'
    if before.endswith(('之','其','为','同母','同产')) or after.startswith(('女兄','女弟')) or (term=='女弟' and before.endswith('女兄')):
        return 'rule_supported','possessive_or_parallel_kinship'
    if after.startswith(('嫁','适','妻','名','曰','字','某','归','为','也')):
        return 'rule_supported','following_predicate_or_name'
    return 'review_required','no_high_specificity_rule'

def main():
    tok=tokenizer(); random.seed(502)
    ds=list(docs()); meta={x['doc_id']:x for x in ds}; records=[]
    groupcounts=defaultdict(Counter); groupchars=Counter(); tokens=defaultdict(Counter)
    kwic=defaultdict(list); checks=[]; perdoc=[]
    for di,d in enumerate(ds,1):
        cs=clauses(d['text']); sentences=[tokenize(c,tok) for c in cs]
        ct=Counter(w for s in sentences for w in s)
        exact=Counter({w:sum(len(list(re.finditer(re.escape(w),c))) for c in cs) for w in TERMS})
        records.append({k:d[k] for k in ['doc_id','composition_period','subject_period','genre']}|{'sentences':sentences})
        groups=[('composition_period',d['composition_period'],''),('subject_period',d['subject_period'],''),('composition_period_x_genre',d['composition_period'],d['genre'])]
        if d['composition_period']!=PERIODS[5] or d['genre']==GENRES[4]:
            groups.append(('composition_modern_only',d['composition_period'],''))
        for key in groups:
            groupcounts[key].update(exact); tokens[key].update({w:ct[w] for w in TERMS}); groupchars[key]+=d['char_count_cjk']
        perdoc.append({'doc_id':d['doc_id'],**{w:exact[w] for w in TERMS},**{w+'_token':ct[w] for w in TERMS}})
        for w in ['女兄','女弟']:
            checks.append({'doc_id':d['doc_id'],'term':w,'regex_count':exact[w],'segmented_count':ct[w],'difference':ct[w]-exact[w]})
        for c in cs:
            for w in ['女兄','女弟','兄弟']:
                if w=='兄弟' and not re.search(r'妻|女|妇|姊|妹|嫁|娶|妾|妯娌',c): continue
                for m in re.finditer(w,c):
                    label,reason=audit(c,w,m.start())
                    kwic[w].append({k:d[k] for k in ['doc_id','work_title','chapter_title','composition_period','genre']}|{
                        'term':w,'left_context':c[max(0,m.start()-45):m.start()],'match':w,'right_context':c[m.end():m.end()+65],
                        'clause':c,'audit_label':label,'audit_reason':reason,'female_inclusive_verified':False})
        if di%1000==0: print('TOKENIZED',di,'/',len(ds),flush=True)
    write_shards(records,'tokens')
    pd.DataFrame(perdoc).to_csv(RESULTS/'frequency_by_document.csv',index=False)
    pd.DataFrame(checks).to_csv(RESULTS/'tokenization_exact_audit.csv',index=False)
    assert all(x['difference']==0 for x in checks)
    rows=[]
    for (dim,p,g),n in sorted(groupchars.items()):
        for w in TERMS:
            k=groupcounts[(dim,p,g)][w]; lo,hi=poisson(k,n); kt=tokens[(dim,p,g)][w]; lt,ht=poisson(kt,n)
            rows.append(dict(dimension=dim,period=p,genre=g,term=w,count=k,token_count=kt,denominator_cjk=n,
                per_100k=k/n*1e5,ci_low=lo,ci_high=hi,token_per_100k=kt/n*1e5,token_ci_low=lt,token_ci_high=ht))
    pd.DataFrame(rows).to_csv(RESULTS/'frequencies.csv',index=False)
    samples=[]; audits={}
    for w,items in kwic.items():
        # Stratified sample: seeded round-robin over period/genre cells.
        cells=defaultdict(list)
        for x in items: cells[(x['composition_period'],x['genre'])].append(x)
        for v in cells.values(): random.shuffle(v)
        chosen=[]; keys=sorted(cells)
        while len(chosen)<min(50,len(items)):
            for key in keys:
                if cells[key] and len(chosen)<50: chosen.append(cells[key].pop())
        samples+=chosen
        pd.DataFrame(items).to_csv(DATA/'kwic_samples'/f'all_hits_{w}.csv',index=False)
        labels=Counter(x['audit_label'] for x in items); n=len(items); k=labels['rule_supported']; z=1.96
        center=(k+z*z/2)/(n+z*z); half=z*math.sqrt(k*(n-k)/n+z*z/4)/(n+z*z) if n else 0
        audits[w]={'hits':n,'sample_size':len(chosen),'labels':dict(labels),'rule_supported_fraction':k/n if n else None,
            'wilson_low':max(0,center-half),'wilson_high':min(1,center+half),
            'interpretation':'heuristic syntax support rate, not human-validated precision; cooccurrence does not prove female-inclusive reference'}
    pd.DataFrame(samples).to_csv(DATA/'kwic_samples'/'stratified_kwic_sample.csv',index=False)
    (DATA/'kwic_samples'/'stratified_150.csv').unlink(missing_ok=True)
    expected_n = sum(min(50, len(v)) for v in kwic.values())
    assert len(samples) == expected_n
    dump(RESULTS/'kwic_boundary_audit.json',audits)
    # Translation cell counts are aligned-sentence co-occurrences, not forced
    # word alignments; multiple source or target categories may occur in one pair.
    categories={'elder_sister':r'姐姐|(?<!姐)姐(?!妹|姐)','younger_sister':r'妹妹|(?<!妹)妹(?!妹)',
        'sisters':r'姐妹|姊妹','brothers':r'兄弟|哥哥|弟弟','elder_brother':r'哥哥|兄长',
        'younger_brother':r'弟弟','retained_nv_xiong':r'女兄','retained_nv_di':r'女弟'}
    matrix=Counter(); den=Counter(); examples=[]; pairtotal=0
    for p in sorted((DATA/'processed').glob('parallel_*.jsonl')):
        for line in p.open(encoding='utf-8'):
            r=json.loads(line); pairtotal+=1
            for w in ['女兄','女弟','姊','妹','兄弟']:
                if not any(w in c for c in clauses(r['source'])): continue
                den[w]+=1; matched=[]
                for cat,pat in categories.items():
                    if re.search(pat,r['target']): matrix[(w,cat)]+=1; matched.append(cat)
                if not matched: matrix[(w,'no_listed_rendering')]+=1
                examples.append(r|{'classical_term':w,'matched_modern_categories':matched})
    mrows=[{'classical_term':w,'modern_category':cat,'aligned_sentence_count':matrix[(w,cat)],'source_term_sentence_count':den[w],
        'fraction_of_source_sentences':matrix[(w,cat)]/den[w] if den[w] else 0} for w in ['女兄','女弟','姊','妹','兄弟'] for cat in list(categories)+['no_listed_rendering']]
    pd.DataFrame(mrows).to_csv(RESULTS/'parallel_translation_stats.csv',index=False)
    dump(RESULTS/'parallel_translation_stats.json',{'pair_count':pairtotal,'source_sentence_denominators':dict(den),'cells':mrows,
        'method':'sentence-level category cooccurrence; nonexclusive categories; no causal or word-alignment claims'})
    # Verbatim pair examples are primary-source extracts.
    dump(RESULTS/'parallel_translation_examples.json',examples)
    extract_passages(ds)
    dump(RESULTS/'frequency_summary.json',{'counting':'Exact within-clause substring occurrences; overlapping terms intentionally non-additive. Separate atomic-token counts supplied.',
        'interval':'Exact Garwood Poisson 95%, conditional on observed CJK exposure; ignores work-level clustering.',
        'clauses':'All Chinese/ASCII sentence and clause punctuation, quote/bracket boundaries; no crossing allowed.',
        'rows':rows,'token_audit_mismatches':0,'kwic_sample_size':len(samples),'syntax_audit':audits})
    print('documents',len(ds),'frequency rows',len(rows),'parallel pairs',pairtotal,'KWIC',len(samples),flush=True)

def extract_passages(ds):
    candidates=[]; raw_cache={}
    for d in ds:
        if d['genre']=='modern_comparison': continue
        if d['raw_path'] not in raw_cache:
            raw_cache[d['raw_path']]=read_raw(ROOT/d['raw_path'])
        raw=raw_cache[d['raw_path']]; segment=raw[d['raw_start']:d['raw_end']]
        # A window remains a literal substring even if edition line wrapping occurs.
        pat=re.compile(r'女兄|女弟|兄弟|昆弟|姊|姐|妹')
        for m in pat.finditer(segment):
            left=max(segment.rfind('。',0,m.start()),segment.rfind('！',0,m.start()),segment.rfind('？',0,m.start()))+1
            end=segment.find('。',m.end()); end=len(segment) if end<0 else end+1
            if d['work_title']=='世说新语':
                left=max(left,segment.rfind('\n',0,m.start())+1)
                next_line=segment.find('\n',m.end())
                if next_line>=0: end=min(end,next_line)
            left=max(left,m.start()-180); end=min(end,m.end()+260)
            quote=segment[left:end]
            if len(quote.strip())<10: continue
            term=m.group(); score=(10 if term in ['女兄','女弟'] else 0)+ (8 if d['work_title'] in ['尔雅','释名','说文解字','仪礼','孟子'] else 0)
            female=term in ['兄弟','昆弟'] and bool(re.search('女子|姊妹|姐妹|女兄|女弟|妇人',quote))
            score+=12 if female else 0
            compact=re.sub(r'\s+','',quote)
            explicit_sisters=d['work_title']=='孟子' and bool(re.search(r'[弥彌]子之妻[与與]子路之妻[，,]?兄弟也',compact))
            lexical_gloss=d['work_title'] in ['尔雅','说文解字','释名'] and ('先生为姊' in quote or '女兄' in quote or '女弟' in quote or '姊积也' in compact or '妹昧也' in compact)
            if explicit_sisters: score+=200
            if lexical_gloss: score+=80
            if re.search('姊妹|姐妹',quote): score+=30
            if term in ['姊','妹'] and d['work_title'] not in ['尔雅','说文解字','释名']: score+=25
            if d['work_title']=='能改斋漫录' and '近世多以女兄为姐' in compact: score+=200
            if d['work_title']=='世说新语' and '林下风气' in compact and '闺房之秀' in compact: score+=150
            candidates.append({k:d[k] for k in ['doc_id','work_title','chapter_title','composition_period','subject_period','genre','source_url','raw_path','sha256']}|
                {'term':term,'passage_verbatim':quote,'raw_character_start':d['raw_start']+left,'raw_character_end':d['raw_start']+end,
                 'verbatim_verified':True,'female_reference_candidate':female or explicit_sisters,
                 'female_inclusive_verified':explicit_sisters,
                 'semantic_status':'explicit_two_wives_referred_to_as_兄弟' if explicit_sisters else 'context_requires_reading','_score':score})
    # At least one per specified source family, then diverse high-scoring hits.
    preferred=['尔雅','说文解字','释名','仪礼','孟子','礼记','史记','前汉书','后汉书','三国志','晋书','宋书','世说新语','旧唐书','新唐书','能改斋漫录','朱子语类','明史','清史稿','红楼梦','儒林外史']
    chosen=[]; used=set()
    def add(c):
        key=(c['raw_path'],c['raw_character_start'],c['raw_character_end'])
        if key not in used: chosen.append(c); used.add(key)
    for c in sorted([c for c in candidates if c['_score']>=80],key=lambda x:-x['_score']):
        if sum(x['work_title']==c['work_title'] for x in chosen)<2: add(c)
    for title in preferred:
        pool=[c for c in candidates if c['work_title']==title]
        for term in ['女兄','女弟']:
            hits=[c for c in pool if c['term']==term]
            if hits: add(max(hits,key=lambda x:x['_score']))
        if pool: add(max(pool,key=lambda x:x['_score']))
    for term in ['女兄','女弟','兄弟','昆弟']:
        pool=[c for c in candidates if c['term']==term]
        seen=set()
        for c in sorted(pool,key=lambda x:-x['_score']):
            if c['work_title'] in seen: continue
            add(c); seen.add(c['work_title'])
            if len(seen)>=6: break
    for c in sorted(candidates,key=lambda x:-x['_score']):
        if len(chosen)>=70: break
        if sum(x['doc_id']==c['doc_id'] for x in chosen)<2: add(c)
    for n,c in enumerate(chosen,1):
        c.pop('_score'); c['passage_id']=f'Q{n:02d}'
        raw=raw_cache[c['raw_path']]
        assert raw[c['raw_character_start']:c['raw_character_end']]==c['passage_verbatim']
    assert len(chosen)>=35
    dump(RESULTS/'verified_primary_passages.json',chosen)
    dump(RESULTS/'primary_passage_coverage.json',{
        'extraction_code_sha256':sha(Path(__file__).read_bytes()),
        'offset_unit':'Python Unicode character indices in UTF-8-sig decoded raw bytes; original CR/LF characters preserved; BOM excluded',
        'sources':{title:{'available_hits':dict(Counter(c['term'] for c in candidates if c['work_title']==title)),
            'selected':dict(Counter(c['term'] for c in chosen if c['work_title']==title))} for title in preferred},
        'passage_count':len(chosen),'all_offsets_verified':True})

if __name__=='__main__': main()
