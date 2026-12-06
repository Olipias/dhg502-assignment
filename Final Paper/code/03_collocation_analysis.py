import sys, itertools
from common import *
from qhchina import find_collocates,compare_collocates
from contextlib import contextmanager
import qhchina.analytics.collocations as collocation_package

TARGETS=['女兄','女弟','姊','妹','姊妹','姐','姐妹','兄弟','昆弟']
GROUPS=['historical','Early','Middle','P5_Official','P5_Vernacular']
POOLS=[(['女兄','女弟'],'女兄/女弟'),(['姊妹','姐妹'],'姊妹/姐妹')]

def cache_signature():
    parameters={'qhchina':'0.2.7','targets':TARGETS,'pools':POOLS,'groups':GROUPS,'horizons':[3,5,8],
        'method':'window','measures':['mi','log_dice','log_likelihood'],'correction':'fdr_bh',
        'min_obs_local':3,'high_frequency_min_obs_local':5,'max_sentence_length':None}
    return sha(json.dumps(parameters,ensure_ascii=False,sort_keys=True).encode()+
        Path(__file__).with_name('stopwords_classical.txt').read_bytes()+
        ''.join(sha(p.read_bytes()) for p in token_files()).encode())

def write_window_cache_index(origin='current_package_run'):
    files={}
    for name in GROUPS:
        for h in [3,5,8]:
            path=RESULTS/f'collocations_{name}_h{h}.csv'
            f=pd.read_csv(path,float_precision='round_trip')
            assert len(f)>0 and (f.subcorpus==name).all() and (f.horizon==h).all()
            assert {'target','collocate','ratio_local','obs_local','p_value','adjusted_p_value'}.issubset(f.columns)
            files[path.name]={'sha256':sha(path.read_bytes()),'rows':len(f)}
    dump(RESULTS/'collocation_window_cache.json',{'input_signature':cache_signature(),'origin':origin,'files':files})

def valid_window_cache():
    path=RESULTS/'collocation_window_cache.json'
    if not path.exists(): return False
    cache=json.loads(path.read_text())
    expected={f'collocations_{name}_h{h}.csv' for name in GROUPS for h in [3,5,8]}
    return set(cache['files'])==expected and cache['input_signature']==cache_signature() and all(
        (RESULTS/name).exists() and sha((RESULTS/name).read_bytes())==row['sha256'] for name,row in cache['files'].items())

@contextmanager
def cached_comparison_inputs(groups,tables,stops):
    # Reuse the exact qhchina h5 association tables, not a reimplementation of
    # comparison statistics. Empty selections retain their column schema.
    # This also fixes qhchina 0.2.7's columnless-empty-frame comparison bug.
    original=collocation_package.find_collocates
    names={id(ss):name for name,ss in groups.items()}
    def fetch(corpus,target_words,**kwargs):
        assert kwargs['method']=='window' and kwargs['horizon']==5
        assert kwargs['correction']=='fdr_bh' and kwargs['max_sentence_length'] is None
        assert kwargs['filters']['stopwords']==stops
        words=[target_words] if isinstance(target_words,str) else target_words
        full=tables[(names[id(corpus)],5)]
        if kwargs.get('pooled',False):
            label=next(label for pool,label in POOLS if set(pool)==set(words))
            f=full[full.target==label].copy(); f['target']='pooled'
        else:
            f=full[full.target.isin(words)].copy()
        minimum=kwargs['filters']['min_obs_local']
        assert minimum==(5 if set(words)=={'兄弟','姊','妹'} else 3)
        return f.sort_values('obs_local',ascending=False).copy()
    collocation_package.find_collocates=fetch
    try: yield
    finally: collocation_package.find_collocates=original

def main():
    stops=Path(__file__).with_name('stopwords_classical.txt').read_text().split()
    groups={k:[] for k in GROUPS}
    for r in token_records():
        p,g=r['composition_period'],r['genre']
        if p==PERIODS[5]: continue
        ss=[[sys.intern(w) for w in s] for s in r['sentences']]
        groups['historical'].extend(ss)
        key='Early' if p in PERIODS[:2] else 'Middle' if p in PERIODS[2:4] else 'P5_Official' if g==GENRES[1] else 'P5_Vernacular' if g==GENRES[3] else None
        if key: groups[key].extend(ss)
    sensitivity={}; highlights={}; comparisons={}; tables={}
    cached=valid_window_cache()
    for name,ss in groups.items():
        top={}; highlights[name]={}
        for h in [3,5,8]:
            if cached:
                full=pd.read_csv(RESULTS/f'collocations_{name}_h{h}.csv',float_precision='round_trip')
            else:
                full=calculate_window(ss,name,h,stops)
            tables[(name,h)]=full
            assert len(full)>0
            top[h]={t:set(x.loc[x.p_adj<.05].head(20).collocate) for t,x in full.groupby('target',sort=False)}
            if h==5:
                for t,x in full.groupby('target',sort=False):
                    highlights[name][t]=x.loc[x.p_adj<.05,['collocate','obs_local','p_value','p_adj','pmi','log_dice','ll']].head(10).to_dict('records')
            print('CACHED' if cached else 'CALCULATED',name,'horizon',h,'rows',len(full),flush=True)
        sensitivity[name]={}
        for t in TARGETS+['女兄/女弟','姊妹/姐妹']:
            sensitivity[name][t]={}
            for a,b in [(3,5),(5,8),(3,8)]:
                aa,bb=top[a].get(t,set()),top[b].get(t,set())
                sensitivity[name][t][f'{a}_vs_{b}']={'jaccard':len(aa&bb)/len(aa|bb) if aa|bb else None,'n_a':len(aa),'n_b':len(bb)}
    if not cached: write_window_cache_index()
    with cached_comparison_inputs(groups,tables,stops):
        comparisons=calculate_comparisons(groups,stops)
    dump(RESULTS/'collocation_sensitivity.json',{'top_k':20,'ranking':'FDR<0.05 then logDice descending','horizons':[3,5,8],
        'stopwords':stops,'stopwords_sha256':sha(Path(__file__).with_name('stopwords_classical.txt').read_bytes()),
        'multiple_testing_family':'each target/subcorpus/horizon after stopword and min_obs>=3 filters; high frequency targets additionally min_obs>=5',
        'statistics':'one-sided Fisher p-value; signed G² log_likelihood; MI; logDice; qhchina 0.2.7; full sentences without truncation',
        'comparison_inputs':'exact qhchina h5 tables reused with preserved empty-table schema; package compare_collocates executes unchanged',
        'window_cache_input_signature':cache_signature(),
        'comparisons':comparisons,'comparison_caveat':'historical overlaps its component groups; comparisons are descriptive association differences, not independent-sample tests',
        'results':sensitivity})
    dump(RESULTS/'collocation_highlights.json',highlights)

def calculate_window(ss,name,h,stops):
    frames=[]
    kwargs=dict(method='window',horizon=h,measures=['mi','log_dice','log_likelihood'],
        filters={'min_obs_local':3,'stopwords':stops},correction='fdr_bh',max_sentence_length=None)
    frames.append(find_collocates(ss,[w for w in TARGETS if w not in ['兄弟','姊','妹']],**kwargs))
    high=kwargs|{'filters':{'min_obs_local':5,'stopwords':stops}}
    frames.append(find_collocates(ss,['兄弟','姊','妹'],**high))
    for pool,label in [(['女兄','女弟'],'女兄/女弟'),(['姊妹','姐妹'],'姊妹/姐妹')]:
        f=find_collocates(ss,pool,pooled=True,**kwargs); f['target']=label; frames.append(f)
    full=pd.concat(frames,ignore_index=True)
    full['p_adj']=full['adjusted_p_value']; full['pmi']=full['mi']; full['ll']=full['log_likelihood']
    full['subcorpus']=name; full['horizon']=h
    full=full.sort_values(['target','log_dice'],ascending=[True,False])
    full.to_csv(RESULTS/f'collocations_{name}_h{h}.csv',index=False)
    return full

def calculate_comparisons(groups,stops):
    comparisons={}
    for a,b in itertools.combinations(groups,2):
        frames=[]
        kwargs=dict(method='window',horizon=5,measures=['mi','log_dice','log_likelihood'],
            filters={'min_obs_local':3,'stopwords':stops},correction='fdr_bh',max_sentence_length=None)
        frames.append(compare_collocates(groups[a],groups[b],[w for w in TARGETS if w not in ['兄弟','姊','妹']],min_obs=3,**kwargs))
        frames.append(compare_collocates(groups[a],groups[b],['兄弟','姊','妹'],min_obs=5,
            **(kwargs|{'filters':{'min_obs_local':5,'stopwords':stops}})))
        for pool,label in [(['女兄','女弟'],'女兄/女弟'),(['姊妹','姐妹'],'姊妹/姐妹')]:
            f=compare_collocates(groups[a],groups[b],pool,pooled=True,min_obs=3,**kwargs)
            f['target']=label; frames.append(f)
        f=pd.concat(frames,ignore_index=True)
        # compare_collocates reports differences in association, not a direct
        # between-corpus significance test. Export the package result faithfully.
        f.to_csv(RESULTS/f'collocations_compare_{a}_vs_{b}.csv',index=False)
        assert len(f)>0
        comparisons[a+'_vs_'+b]={'rows':len(f),'targets':sorted(f.target.unique().tolist()),
            'status_counts':f.status.value_counts().to_dict()}
        print('COMPARE',a,b,'rows',len(f),flush=True)
    return comparisons

if __name__=='__main__': main()
