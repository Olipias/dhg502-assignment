import os
os.environ['MPLBACKEND']='Agg'
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from matplotlib import font_manager
import numpy as np
from common import *

COLORS=['#0072B2','#D55E00','#009E73','#CC79A7','#E69F00','#56B4E9','#555555']
LABELS=['Pre-Qin–Han','Wei–Jin / N–S','Sui–Tang / Five Dyn.','Song–Yuan','Ming–Qing','Modern translations']
GSHORT=['Classics / ritual','Official histories','Biji / anecdotes','Vernacular / yulu','Modern translations']
GLOSS={'同产':'same mother','同母':'same mother','妻':'wife','女':'woman / daughter','嫁':'marry out','娶':'take a wife',
    '姊':'elder sister','妹':'younger sister','兄':'elder brother','弟':'younger brother','父':'father','母':'mother','子':'child / son',
    '妇':'woman / wife','妾':'concubine','姑':'paternal aunt','夫':'husband','嫂':'brother’s wife','甥':'nephew','舅':'maternal uncle',
    '亲':'kin / close','长':'elder / senior','少':'younger','女兄':'elder sister','女弟':'younger sister','兄弟':'siblings / brothers',
    '昆弟':'siblings / brothers','姊妹':'sisters','姐妹':'sisters','宗':'lineage','族':'clan','婚':'marriage','姻':'marital connection',
    '适':'marry / go to','生':'give birth / born','男':'male / son','爱':'love','弟子':'disciple','友':'friend / fraternal',
    '孝':'filial','和':'harmony','妻子':'wife and children','父母':'parents','相':'mutually','从':'follow / collateral',
    '事':'serve','死':'die','哭':'weep','怜':'pity / cherish','养':'raise','怨':'resent','服':'mourning / serve',
    '丧':'mourning','婚姻':'marriage','父子':'father and son','夫妻':'husband and wife','骨肉':'close kin','恩':'kindness',
    '公主':'princess','皇后':'empress','皇帝':'emperor','王':'king / prince','曰':'say','君':'ruler','臣':'minister','家':'family',
    '婿':'son-in-law','夫人':'lady / wife','娣':'younger sister / co-wife','媵':'accompanying bride','娣姒':'co-wives',
    '姒':'elder co-wife','妯娌':'brothers’ wives','叔':'younger paternal uncle','伯':'elder / uncle','尊':'honor',
    '葬':'bury','嫁娶':'marriage','嫁与':'marry to','娶妻':'take a wife','娶妇':'take a wife','相爱':'mutual affection',
    '手足':'siblings / limbs','姊弟':'sister and brother','姊姊':'elder sister','姐':'elder sister','氏':'clan name',
    '女儿':'daughter','女婿':'son-in-law','媳妇':'daughter-in-law','姐妹们':'sisters','娘':'mother','姐姐':'elder sister',
    '妹妹':'younger sister','哥哥':'elder brother','弟弟':'younger brother','男女':'men and women','亲戚':'relatives',
    '一处':'together','两个':'two','他们':'they','们':'plural suffix','别的':'other',
    '园':'Yuan (Li Yuan)','园中':'in the garden','妊':'pregnant','姨':'maternal aunt',
    '媭':'elder sister (Chu)','子侄':'sons and nephews','张易之':'Zhang Yizhi',
    '扬古':'Buyanggu [fragment]','昂纳':'Ang + offer [boundary]','李夫人':'Lady Li',
    '汝':'you','约':'pledge / agree','结为':'form / become','迎春':'Yingchun (name)',
    '长殇':'death at age 16–19','顽':'play'}
GLOSS_NOTES={'园':'personal-name token in Li Yuan (李园), not garden in the displayed rare-target contexts',
    '扬古':'jieba name fragment from 布扬古 (Buyanggu)',
    '昂纳':'segmentation crosses the name/verb boundary in 马昂纳有妊女弟 (Ma Ang offered his pregnant younger sister)'}

def save(fig,name):
    fig.savefig(FIGURES/(name+'.png'),dpi=300,bbox_inches='tight',facecolor='white')
    fig.savefig(FIGURES/(name+'.pdf'),bbox_inches='tight',facecolor='white')
    plt.close(fig)

def setup():
    bundled_font = ROOT/'assets/fonts/NotoSerifCJKsc-Regular.otf'
    if bundled_font.exists():
        font_manager.fontManager.addfont(str(bundled_font))
    available={f.name for f in font_manager.fontManager.ttflist}
    if 'Noto Serif CJK SC' not in available:
        # Register user-installed fonts even when Matplotlib's cache predates them.
        for path in (Path.home()/'.local/share/fonts').rglob('NotoSerifCJKsc-*.otf'):
            font_manager.fontManager.addfont(str(path))
        available={f.name for f in font_manager.fontManager.ttflist}
    assert 'Noto Serif CJK SC' in available
    plt.rcParams.update({'font.family':['Noto Serif CJK SC','DejaVu Serif'],'font.size':10,'axes.titlesize':12,
        'axes.labelsize':10,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.6,
        'xtick.labelsize':9,'ytick.labelsize':9,'legend.frameon':False,'pdf.fonttype':42,'savefig.dpi':300})

def fig1(freq):
    f=freq[freq.dimension=='composition_modern_only']; x=np.arange(6)
    fig,axes=plt.subplots(3,1,figsize=(11,9),sharex=True,layout='constrained')
    for ax,terms,title in zip(axes,[['女兄','女弟'],['姊','妹','姐','姊妹','姐妹'],['兄弟','昆弟']],
        ['(a) 女兄 and 女弟','(b) 姊, 妹, 姐 and sister compounds','(c) 兄弟 and 昆弟']):
        for color,w in zip(COLORS,terms):
            a=f[f.term==w].set_index('period').reindex(PERIODS)
            ax.plot(x,a.per_100k.to_numpy(float),'-o',label=w,color=color,lw=1.6,ms=4)
            ax.fill_between(x,a.ci_low.to_numpy(float),a.ci_high.to_numpy(float),color=color,alpha=.13,lw=0)
        ax.set(ylabel='Occurrences / 100,000 CJK chars',ylim=(0,None)); ax.set_title(title,loc='left',pad=8)
        ax.grid(axis='y',alpha=.2); ax.legend(ncol=len(terms),loc='upper right',bbox_to_anchor=(1,1.18))
    axes[-1].set_xticks(x,LABELS,rotation=13,ha='right'); axes[-1].set_xlabel('Composition period; P6 = aligned modern translations only')
    fig.get_layout_engine().set(h_pad=.15)
    save(fig,'fig1_diachronic_frequency')

def fig2(freq):
    f=freq[freq.dimension=='composition_period_x_genre']
    fig,axes=plt.subplots(2,1,figsize=(11,8),layout='constrained')
    for ax,terms,title in zip(axes,[['女兄','女弟'],['姊','姐','妹']],['(a) 女兄 + 女弟','(b) 姊 + 姐 + 妹']):
        a=np.full((5,6),np.nan)
        for i,g in enumerate(GENRES):
            for j,p in enumerate(PERIODS):
                cell=f[(f.genre==g)&(f.period==p)&f.term.isin(terms)]
                if len(cell): a[i,j]=cell['count'].sum()/cell.denominator_cjk.iloc[0]*1e5
        cmap=plt.colormaps['cividis'].copy(); cmap.set_bad('#e9e9e9')
        im=ax.imshow(np.ma.masked_invalid(np.maximum(a,.01)),aspect='auto',cmap=cmap,norm=LogNorm(vmin=.01,vmax=1000))
        for i in range(5):
            for j in range(6):
                val=a[i,j]; s='—' if np.isnan(val) else f'{val:.1f}' if val>=.1 else f'{val:.2f}'
                ax.text(j,i,s,ha='center',va='center',fontsize=9,color='white' if not np.isnan(val) and val<3 else 'black')
        ax.set_yticks(range(5),GSHORT); ax.set_xticks(range(6),LABELS,rotation=12,ha='right'); ax.set_title(title,loc='left')
        fig.colorbar(im,ax=ax,label='Occurrences / 100,000 CJK chars (log color scale)',pad=.02,shrink=.9)
    save(fig,'fig2_genre_bifurcation')

def fig3():
    df=pd.read_csv(RESULTS/'collocations_historical_h5.csv')
    fig,axes=plt.subplots(1,3,figsize=(15,5.8),layout='constrained')
    unknown=[]
    for ax,target in zip(axes,['女兄/女弟','姊妹/姐妹','兄弟']):
        top=df[(df.target==target)&(df.p_adj<.05)].sort_values('log_dice',ascending=False).head(10).iloc[::-1]
        y=np.arange(len(top)); ax.barh(y,top.log_dice,color=COLORS[0],alpha=.78,height=.65)
        labels=[]
        for word in top.collocate:
            gloss=GLOSS.get(word)
            if gloss is None: unknown.append(word)
            labels.append(word+('  '+gloss if gloss else ''))
        ax.set_yticks(y,labels,fontsize=9); ax.set_xlabel('logDice (bars)'); ax.set_title(target)
        ax.set_xlim(left=min(0,top.log_dice.min()-.5)); ax.grid(axis='x',alpha=.18)
        twin=ax.twiny(); twin.scatter(top.ll,y,color=COLORS[1],marker='D',s=22,zorder=5)
        twin.set_xlabel('G² log-likelihood (diamonds)',fontsize=9,color=COLORS[1]); twin.tick_params(axis='x',labelsize=8,colors=COLORS[1])
    dump(RESULTS/'figure_collocate_gloss_audit.json',{'untranslated_top_collocates':sorted(set(unknown)),'glosses':GLOSS,'context_verified_notes':GLOSS_NOTES})
    assert not unknown, ('Add verified English glosses for top collocates',sorted(set(unknown)))
    fig.suptitle('Historical corpus · ±5-token windows · BH FDR < 0.05',fontsize=13)
    save(fig,'fig3_collocation_profiles')

def fig4():
    axis=pd.read_csv(RESULTS/'word2vec_axis_summary.csv'); coords=pd.read_csv(RESULTS/'word2vec_pca.csv')
    fig,axes=plt.subplots(1,2,figsize=(13,5.6),layout='constrained')
    terms=['兄弟','女兄女弟','女兄','姊','妹','姐']
    model_name='pooled_full_5'
    display={'女兄女弟':'女兄/女弟'}
    ax=axes[0]
    for i,(color,w) in enumerate(zip(COLORS,terms)):
        a=axis[(axis.model==model_name)&(axis.term==w)].set_index('period').reindex(PERIODS[:5])
        x=np.arange(5)+(i-(len(terms)-1)/2)*.025
        ax.errorbar(x,a.gender_axis_mean,yerr=a.gender_axis_std,marker='o',lw=1.3,ms=4,capsize=2,label=display.get(w,w),color=color)
    ax.axhline(0,lw=.8,color='#777777',ls='--'); ax.set_xticks(range(5),['P1','P2','P3','P4','P5'])
    ax.set(title='(a) Gender semantic axis',xlabel='Composition period',ylabel='cos(female centroid) − cos(male centroid)')
    ax.legend(ncol=3,loc='upper center',bbox_to_anchor=(.5,-.16)); ax.grid(alpha=.15)
    ax=axes[1]; ends=[]
    for color,w in zip(COLORS,terms):
        a=coords[(coords.model==model_name)&(coords.term==w)].copy(); a['order']=a.period.map({p:i for i,p in enumerate(PERIODS)})
        a=a.sort_values('order'); ax.plot(a.pc1,a.pc2,'-',color=color,lw=1,alpha=.7)
        for r in a.itertuples(): ax.scatter(r.pc1,r.pc2,s=16+9*r.order,color=color,alpha=.8,edgecolors='white',linewidth=.4)
        if len(a):
            r=a.iloc[-1]; ends.append((float(r.pc1),float(r.pc2),display.get(w,w),color))
    # Repel endpoint labels vertically in data coordinates, with leader lines.
    selected=coords[coords.model==model_name]
    span=max(selected.pc2.max()-selected.pc2.min(),.1); xspan=max(selected.pc1.max()-selected.pc1.min(),.1); positions=[]
    for x,y,w,color in sorted(ends,key=lambda a:a[1]):
        ly=max(y,positions[-1]+span*.075 if positions else y); positions.append(ly)
        ax.annotate(w,(x,y),xytext=(x+xspan*.08,ly),color=color,fontsize=10,arrowprops={'arrowstyle':'-','lw':.5,'color':color})
    ax.margins(.32); ax.set(title='(b) Temporal kinship space (PCA)',xlabel='Principal component 1',ylabel='Principal component 2')
    ax.grid(alpha=.15)
    fig.suptitle('Temporal referencing Word2Vec · full proportional corpus · minimum count 3',fontsize=13)
    fig.supxlabel('Error bars: sample SD across three seeds; pooled P3 has six source occurrences',fontsize=9)
    save(fig,'fig4_word2vec_semantic_shift')

def verify_and_summarize():
    manifest=pd.read_csv(DATA/'corpus_manifest.csv'); corpus=json.loads((RESULTS/'corpus_stats.json').read_text())
    assert (manifest.char_count_cjk>0).all()
    for dim in ['genre','subject_period','work_title']:
        corpus['by_'+dim]=manifest.groupby(dim).char_count_cjk.agg(['sum','count']).to_dict('index')
    strata=manifest.groupby(['composition_period','subject_period','genre']).agg(documents=('doc_id','count'),cjk_characters=('char_count_cjk','sum')).reset_index()
    strata.to_csv(RESULTS/'corpus_strata.csv',index=False)
    corpus['strata']=strata.to_dict('records')
    work=pd.read_csv(RESULTS/'work_selection.csv')
    kept=manifest[manifest.source_repo=='garychowcmu/daizhigev20'].groupby('work_title').agg(actual_documents=('doc_id','count'),retained_cjk=('char_count_cjk','sum'))
    work=work.drop(columns=['actual_documents','retained_cjk'],errors='ignore').merge(kept,on='work_title',how='left')
    work.to_csv(RESULTS/'work_selection.csv',index=False)
    observed=pd.read_csv(RESULTS/'frequency_by_document.csv').merge(manifest[['doc_id','work_title','source_repo']],on='doc_id')
    observed=observed[observed.source_repo=='garychowcmu/daizhigev20'].groupby('work_title')[['女兄','女弟']].sum()
    retention=[]; excluded=[]
    historical=manifest[manifest.source_repo=='garychowcmu/daizhigev20'].drop_duplicates('work_title').set_index('work_title')
    for row in work.to_dict('records'):
        for term,column in [('女兄','raw_exact_nv_xiong'),('女弟','raw_exact_nv_di')]:
            raw_count=int(row[column]); processed_count=int(observed.loc[row['work_title'],term])
            bracketed=0
            if raw_count>processed_count:
                src=historical.loc[row['work_title']]; raw=read_raw(ROOT/src.raw_path)
                spans=list(re.finditer(r'【[^】]*】|\[[^\]]*\]',raw))
                for hit in re.finditer(re.escape(term),raw):
                    enclosing=next((x for x in spans if x.start()<=hit.start()<x.end()),None)
                    if enclosing:
                        bracketed+=1
                        excluded.append({'work_title':row['work_title'],'term':term,'raw_path':src.raw_path,'sha256':src.sha256,
                            'raw_character_start':enclosing.start(),'raw_character_end':enclosing.end(),
                            'passage_verbatim':enclosing.group(),'verbatim_verified':True,'exclusion_reason':'bracketed_annotation_removed'})
                assert bracketed==raw_count-processed_count,(row['work_title'],term,'unexplained preprocessing loss')
            retention.append({'work_title':row['work_title'],'period':row['composition_period'],'term':term,
                'raw_exact_count':raw_count,'processed_clause_count':processed_count,'removed_during_preprocessing':raw_count-processed_count,
                'removed_bracketed_annotation_count':bracketed})
    pd.DataFrame(retention).to_csv(RESULTS/'rare_term_retention_audit.csv',index=False)
    dump(RESULTS/'preprocessing_excluded_rare_passages.json',excluded)
    corpus['historical_processed_exact_counts']={w:int(observed[w].sum()) for w in ['女兄','女弟']}
    assert manifest.char_count_cjk.sum()==corpus['total_cjk'] and len(manifest)==corpus['documents']
    assert corpus['total_cjk']>1_000_000 and len(manifest)>=300 and corpus['modern_translation_cjk']>=500000
    assert manifest.doc_id.is_unique
    assert (pd.read_csv(RESULTS/'tokenization_exact_audit.csv').difference==0).all()
    csvrows={}
    for p in list(RESULTS.glob('*.csv'))+list(DATA.glob('*.csv'))+list((DATA/'kwic_samples').glob('*.csv')):
        n=sum(len(x) for x in pd.read_csv(p,chunksize=100000)); assert n>0,p; csvrows[str(p.relative_to(ROOT))]=n
    for folder,dirs,files in os.walk(DATA):
        # Submission ZIP volumes are checked by restore_dataset.py.
        if Path(folder) == DATA/'archives':
            continue
        for name in files:
            p=Path(folder)/name; size=p.stat().st_size
            assert 0<size<20_000_000,(p,size)
    # Verify source hashes, processed derivations, passage literal offsets.
    raw_manifest=pd.read_csv(DATA/'raw_download_manifest.csv')
    import hashlib
    def verify_raw(r):
        b=(ROOT/r['raw_path']).read_bytes(); assert sha(b)==r['sha256']
        assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==r['git_blob_sha']
        return True
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=16) as pool:
        assert all(pool.map(verify_raw,raw_manifest.to_dict('records')))
    expected=raw_manifest.set_index('raw_path')
    for r in manifest.to_dict('records'):
        assert r['sha256']==expected.loc[r['raw_path'],'sha256']
        assert r['git_blob_sha']==expected.loc[r['raw_path'],'git_blob_sha']
    assert (manifest.loc[manifest.composition_period==PERIODS[5],'genre']==GENRES[4]).all()
    assert all(p.stat().st_size<18_000_000 for p in (DATA/'processed').glob('*.jsonl'))
    passages=json.loads((RESULTS/'verified_primary_passages.json').read_text())
    for r in passages:
        raw=read_raw(ROOT/r['raw_path'])
        assert raw[r['raw_character_start']:r['raw_character_end']]==r['passage_verbatim']
    for r in excluded:
        assert read_raw(ROOT/r['raw_path'])[r['raw_character_start']:r['raw_character_end']]==r['passage_verbatim']
    required={'尔雅','说文解字','释名','仪礼','孟子','史记','前汉书','后汉书','三国志','晋书','宋书','世说新语','旧唐书','新唐书','能改斋漫录','朱子语类','明史','清史稿','红楼梦','儒林外史'}
    assert required.issubset({r['work_title'] for r in passages})
    assert any('弥子之妻与子路之妻，兄弟也' in r['passage_verbatim'] for r in passages)
    assert any('近世多以女兄为姐' in r['passage_verbatim'] for r in passages)
    coverage=json.loads((RESULTS/'primary_passage_coverage.json').read_text())
    assert coverage['extraction_code_sha256']==sha((ROOT/'code/02_frequency_and_kwic.py').read_bytes())
    parallel_raw_cache={}; verified_pair_count=0
    for p in sorted((DATA/'processed').glob('parallel_*.jsonl')):
        with p.open(encoding='utf-8') as stream:
            for line in stream:
                pair=json.loads(line); verified_pair_count+=1
                for side in ['source','target']:
                    path=pair[side+'_raw_path']
                    if path not in parallel_raw_cache: parallel_raw_cache[path]=read_raw(ROOT/path)
                    assert parallel_raw_cache[path][pair[side+'_raw_character_start']:pair[side+'_raw_character_end']]==pair[side+'_verbatim']
    assert verified_pair_count==corpus['aligned_pairs']
    del parallel_raw_cache
    from PIL import Image
    figstats=[]
    for stem in ['fig1_diachronic_frequency','fig2_genre_bifurcation','fig3_collocation_profiles']:
        png=FIGURES/(stem+'.png'); pdf=FIGURES/(stem+'.pdf')
        with Image.open(png) as img:
            assert min(img.size)>1400
            figstats.append({'file':str(png.relative_to(ROOT)),'pixels':list(img.size),'dpi':list(img.info.get('dpi',[])),'sha256':sha(png.read_bytes())})
        assert pdf.read_bytes().startswith(b'%PDF')
    freq=json.loads((RESULTS/'frequency_summary.json').read_text()); coll=json.loads((RESULTS/'collocation_highlights.json').read_text())
    parallel=json.loads((RESULTS/'parallel_translation_stats.json').read_text())
    assert not json.loads((RESULTS/'figure_collocate_gloss_audit.json').read_text())['untranslated_top_collocates']
    dump(RESULTS/'analysis_summary.json',{'corpus':corpus,'frequency':freq,'collocation_highlights':coll,
        'collocation_sensitivity':json.loads((RESULTS/'collocation_sensitivity.json').read_text()),'parallel_translation':parallel,
        'primary_passages':passages,'verification':{'all_csv_rows':csvrows,'figures':figstats,'unarchived_data_files_under_20MB':True,'raw_hashes_verified':True,
            'passage_offsets_verified':True,'token_audit_mismatches':0,
            'p6_modern_comparison_only':True,'git_blob_hashes_verified':True,'processed_shards_under_18MB':True,
            'parallel_pair_offsets_verified':verified_pair_count,
            'table_sha256':{path:sha((ROOT/path).read_bytes()) for path in csvrows}},
        'software':{'python':sys_version(),'packages':package_versions(),'normalization':'opencc t2s; 姊 protected'},
        'source_files':[{ 'path':str(p.relative_to(ROOT)),'sha256':sha(p.read_bytes())} for p in sorted((ROOT/'code').glob('*.py'))]})
    dump(RESULTS/'key_statistics.json',{
        'corpus':{k:corpus[k] for k in ['total_cjk','historical_cjk','raw_historical_cjk','raw_historical_exact_counts','historical_processed_exact_counts','modern_translation_cjk','documents','works','by_composition','aligned_pairs','parallel_books','qingshigao']},
        'frequencies':[r for r in freq['rows'] if r['dimension']=='composition_modern_only' and r['term'] in ['女兄','女弟','姊','妹','姐','姊妹','姐妹','兄弟','昆弟']],
        'historical_top_collocates':{t:v[:5] for t,v in coll['historical'].items()},
        'parallel_translation':parallel,
        'primary_passages':{'count':len(passages),'works':sorted(set(r['work_title'] for r in passages)),'all_offsets_verified':True},
        'figures':figstats,'pipeline_verification_passed':True})
    print('VERIFIED',len(manifest),'documents;',corpus['total_cjk'],'CJK;',len(csvrows),'nonempty CSVs; 3 PNG/PDF pairs',flush=True)

def sys_version():
    import sys
    return sys.version

def package_versions():
    from importlib.metadata import version
    return {name:version(name) for name in ['qhchina','jieba','opencc-python-reimplemented','numpy','pandas','matplotlib','scipy','scikit-learn','pillow','requests']}

def main():
    # Refresh primary-source selection with the current extraction code before
    # final literal-offset verification (frequency/token outputs are unchanged).
    import runpy
    extract=runpy.run_path(str(ROOT/'code/02_frequency_and_kwic.py'),run_name='primary_passage_functions')['extract_passages']
    extract(list(docs()))
    setup(); freq=pd.read_csv(RESULTS/'frequencies.csv')
    fig1(freq); fig2(freq); fig3(); verify_and_summarize()

if __name__=='__main__': main()
