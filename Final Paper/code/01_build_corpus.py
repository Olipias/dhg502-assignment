import concurrent.futures, html, re, json, time
from urllib.parse import quote
import requests
from opencc import OpenCC
from common import *

# All chapters of the fixed work list are retained before lexical counting.
# Subject period is the dominant historical setting, not a chapter-level date.
SPECS = [
('仪礼','儒藏/礼经',0,0,0,'佚名'),('礼记','儒藏/礼经',0,0,0,'戴圣等'),
('春秋左传','儒藏/春秋',0,0,0,'左丘明（传统归属）'),('春秋公羊传','儒藏/春秋',0,0,0,'公羊高（传统归属）'),
('春秋谷梁传','儒藏/春秋',0,0,0,'谷梁赤（传统归属）'),('孟子','儒藏/四书',0,0,0,'孟轲及门人'),
('尔雅','儒藏/小学',0,0,0,'佚名'),('说文解字','儒藏/小学',0,0,0,'许慎'),('释名','儒藏/小学',0,0,0,'刘熙'),
('列女传','史藏/传记',0,0,2,'刘向'),('史记','史藏/正史',0,0,1,'司马迁'),('前汉书','史藏/正史',0,0,1,'班固等'),
('论衡','子藏/诸子',0,0,2,'王充'),('吴越春秋','史藏/别史',0,0,2,'赵晔'),('风俗通义','子藏/笔记',0,0,2,'应劭'),
('三国志','史藏/正史',1,1,1,'陈寿'),('后汉书','史藏/正史',1,0,1,'范晔等'),('宋书','史藏/正史',1,1,1,'沈约'),
('南齐书','史藏/正史',1,1,1,'萧子显'),('魏书','史藏/正史',1,1,1,'魏收'),('世说新语','子藏/笔记',1,1,2,'刘义庆等'),
('搜神记','子藏/小说',1,1,2,'干宝'),('颜氏家训','儒藏/修身治家',1,1,2,'颜之推'),('洛阳伽蓝记','史藏/地理',1,1,2,'杨衒之'),
('晋书','史藏/正史',2,1,1,'房玄龄等'),('梁书','史藏/正史',2,1,1,'姚思廉'),('北齐书','史藏/正史',2,1,1,'李百药'),
('周书','史藏/正史',2,1,1,'令狐德棻等'),('隋书','史藏/正史',2,2,1,'魏徵等'),('南史','史藏/正史',2,1,1,'李延寿'),
('北史','史藏/正史',2,1,1,'李延寿'),('旧唐书','史藏/正史',2,2,1,'刘昫等'),('酉阳杂俎','子藏/笔记',2,2,2,'段成式'),
('朝野佥载','子藏/笔记',2,2,2,'张鷟'),('大唐新语','子藏/笔记',2,2,2,'刘肃'),
('新唐书','史藏/正史',3,2,1,'欧阳修、宋祁等'),('新五代史','史藏/正史',3,2,1,'欧阳修'),
('资治通鉴','史藏/编年',3,2,1,'司马光等'),('宋史','史藏/正史',3,3,1,'脱脱等'),
('太平广记','子藏/笔记',3,2,2,'李昉等'),('梦溪笔谈','子藏/笔记',3,3,2,'沈括'),('容斋随笔','子藏/笔记',3,3,2,'洪迈'),
('能改斋漫录','子藏/笔记',3,3,2,'吴曾'),('夷坚志','子藏/笔记',3,3,2,'洪迈'),('朱子语类','儒藏/语录',3,3,3,'朱熹；黎靖德编'),
('元史','史藏/正史',4,3,1,'宋濂等'),('明史','史藏/正史',4,4,1,'张廷玉等'),
('清史稿','史藏/正史',4,4,1,'赵尔巽等（1928年刊，清代正史体）'),
('日知录','子藏/笔记',4,4,2,'顾炎武'),('聊斋志异','子藏/小说',4,4,2,'蒲松龄'),('阅微草堂笔记','子藏/笔记',4,4,2,'纪昀'),
('水浒传','集藏/小说',4,4,3,'施耐庵（传统归属）'),('西游记','集藏/小说',4,4,3,'吴承恩（传统归属）'),
('三国演义','集藏/小说',4,1,3,'罗贯中'),('儒林外史','集藏/小说',4,4,3,'吴敬梓'),('红楼梦','集藏/小说',4,4,3,'曹雪芹、高鹗等')]

CC = OpenCC('t2s')
EXPECTED_BLOBS={}
def normalize(s):
    # Protect lexemes explicitly against any converter dictionary changes.
    s=s.replace('姊','KINSHIPZITOKEN'); s=CC.convert(s).replace('KINSHIPZITOKEN','姊')
    return s

def clean(s):
    s=html.unescape(s)
    s=re.sub(r'<[^>\n]{0,150}>','',s)
    s=re.sub(r'https?://\S+','',s)
    s=re.sub(r'【[^】]*】|\[[^\]]*\]','\n',s)
    s=re.sub(r'编号\s*[:：]\s*\d+','',s)
    lines=[]
    for line in s.splitlines():
        if re.search(r'www\.|电子书|电子版|下载地址|版权声明|四库全书总目|钦定四库全书',line): continue
        if re.fullmatch(r'\s*[\d０-９]+\s*',line): continue
        lines.append(line.strip())
    return normalize('\n'.join(x for x in lines if x))

def download(task):
    repo,path,local=task
    url=f'https://raw.githubusercontent.com/{repo}/'+('master/' if repo.startswith('gary') else 'main/')+quote(path,safe='/')
    for attempt in range(5):
        try:
            if local.exists():
                b=local.read_bytes()
            else: b=None
            if b is None:
                r=requests.get(url,timeout=(15,80)); r.raise_for_status(); b=r.content
            assert 0<len(b)<20_000_000
            b.decode('utf-8-sig',errors='strict')
            local.parent.mkdir(parents=True,exist_ok=True)
            expected=EXPECTED_BLOBS.get((repo,path))
            if expected: assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==expected
            if not local.exists():
                temp=local.with_suffix(local.suffix+'.part'); temp.write_bytes(b); temp.replace(local)
            return {'source_repo':repo,'source_url':url,'raw_path':str(local.relative_to(ROOT)),'sha256':sha(b),'git_blob_sha':expected,'bytes':len(b)}
        except Exception:
            if attempt==4: raise
            time.sleep(attempt+1)

def chapters(raw,title):
    # Recognize only short standalone headings. TOC-only segments are discarded.
    heading=re.compile(r'^\s*(?:[○●◎]?\s*(?:(?:[\u4e00-\u9fff]{0,10})?卷[第一二三四五六七八九十百千万零〇上下中\d]+|第[一二三四五六七八九十百千万零〇\d]+[回卷篇章]|释[\u4e00-\u9fff]{1,4}第[一二三四五六七八九十百\d]+|[上下][篇卷]|[\u4e00-\u9fff]{1,12}第[一二三四五六七八九十百]+))[^。！？；]{0,55}\s*$')
    lines=raw.splitlines(keepends=True); starts=[]; pos=0
    last_radical=None
    for line in lines:
        stripped=line.strip()
        if len(stripped)<100: stripped=normalize(stripped)
        stripped=stripped.strip('《》')
        radical=re.match(r'编号\s*[:：]\s*\d+\s+(\S+部)\s',line)
        canonical=(len(stripped)<75 and (heading.match(stripped) or
            (title=='礼记' and stripped.startswith('礼记') and len(stripped)>2) or
            (title in ['春秋左传','春秋公羊传','春秋谷梁传'] and re.match(r'◇?[隐桓庄闵僖文宣成襄昭定哀]公(?:元|[一二三四五六七八九十]+)年$',stripped))))
        if title=='说文解字' and radical:
            if radical.group(1)!=last_radical:
                starts.append((pos,radical.group(1))); last_radical=radical.group(1)
        elif canonical: starts.append((pos,line.strip()))
        pos+=len(line)
    if not starts: starts=[(0,title+' / 全文')]
    elif starts[0][0]>0: starts.insert(0,(0,title+' / 序'))
    out=[]
    for i,(start,h) in enumerate(starts):
        end=starts[i+1][0] if i+1<len(starts) else len(raw)
        segment=raw[start:end]
        # Keep short chapters too: no length-based sampling or lexical selection.
        if not cjk_count(segment): continue
        # Large unmarked texts are split at original paragraph boundaries; record as blocks.
        if cjk_count(segment)>35000:
            offset=start; buf=''; part=1
            for line in segment.splitlines(keepends=True):
                if cjk_count(buf)+cjk_count(line)>22000 and buf:
                    out.append((h+f' / 原段落块{part}',offset,offset+len(buf),buf,'paragraph_block')); offset+=len(buf); buf=''; part+=1
                buf+=line
            if buf: out.append((h+f' / 原段落块{part}',offset,offset+len(buf),buf,'paragraph_block'))
        else: out.append((h,start,end,segment,'chapter_or_juan'))
    return out

def main():
    for x in ['raw','raw_ocr_originals','processed','kwic_samples']: (DATA/x).mkdir(parents=True,exist_ok=True)
    RESULTS.mkdir(exist_ok=True); FIGURES.mkdir(exist_ok=True)
    for repo,branch,name in [('garychowcmu/daizhigev20','master','daizhige'),('NiuTrans/Classical-Modern','main','parallel')]:
        cache=DATA/f'source_tree_{name}.json'
        if not cache.exists():
            r=requests.get(f'https://api.github.com/repos/{repo}/git/trees/{branch}?recursive=1',timeout=180); r.raise_for_status()
            assert len(r.content)<20_000_000; cache.write_bytes(r.content)
    tree=json.loads((DATA/'source_tree_daizhige.json').read_text())['tree']
    for repo,name in [('garychowcmu/daizhigev20','daizhige'),('NiuTrans/Classical-Modern','parallel')]:
        for x in json.loads((DATA/f'source_tree_{name}.json').read_text())['tree']:
            if x['type']=='blob': EXPECTED_BLOBS[(repo,x['path'])]=x['sha']
    files={x['path']:x for x in tree if x['type']=='blob'}
    specs=[]; missing=[]
    for title,folder,p,s,g,a in SPECS:
        path=folder+'/'+title+'.txt'
        if path not in files:
            candidates=[x for x in files if x.endswith('/'+title+'.txt')]
            if not candidates:
                missing.append({'title':title,'requested_path':path}); continue
            path=sorted(candidates)[0]
        assert files[path]['size']<20_000_000
        specs.append(dict(work_title=title,path=path,composition_period=PERIODS[p],subject_period=PERIODS[s],genre=GENRES[g],author_compiler=a))
    old_qing=DATA/'raw'/PERIODS[5]/'清史稿.txt'
    new_qing=DATA/'raw'/PERIODS[4]/'清史稿.txt'
    if old_qing.exists():
        blob=old_qing.read_bytes()
        assert hashlib.sha1(b'blob '+str(len(blob)).encode()+b'\0'+blob).hexdigest()==files['史藏/正史/清史稿.txt']['sha']
        new_qing.parent.mkdir(parents=True,exist_ok=True)
        if new_qing.exists():
            assert new_qing.read_bytes()==blob
            old_qing.unlink()
        else: old_qing.replace(new_qing)
    tasks=[('garychowcmu/daizhigev20',x['path'],DATA/'raw'/x['composition_period']/(x['work_title']+'.txt')) for x in specs]
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex: downloads=list(ex.map(download,tasks))
    license_src=download(('NiuTrans/Classical-Modern','LICENSE',DATA/'raw'/'source_licenses'/'NiuTrans_LICENSE.txt'))
    downloads.append(license_src)
    records=[]; workstats=[]
    for i,(spec,src) in enumerate(zip(specs,downloads[:len(specs)])):
        blob=(ROOT/src['raw_path']).read_bytes()
        assert hashlib.sha1(b'blob '+str(len(blob)).encode()+b'\0'+blob).hexdigest()==files[spec['path']]['sha']
        raw=read_raw(ROOT/src['raw_path']); chunks=chapters(raw,spec['work_title'])
        assert chunks, ('no parsed chapters',spec['work_title'])
        # Every parsed chapter/block is retained; no per-work character cap.
        cleaned=[clean(x[3]) for x in chunks]
        total=sum(cjk_count(x) for x in cleaned)
        inds=list(range(len(chunks)))
        for j in inds:
            title,start,end,original,granularity=chunks[j]; text=cleaned[j]
            if not cjk_count(text): continue
            r={k:v for k,v in spec.items() if k!='path'}
            r.update({**src,'doc_id':f'D{i+1:03d}_{j+1:04d}','chapter_title':normalize(title),'text':text,
                'raw_start':start,'raw_end':end,'document_granularity':granularity,'char_count_cjk':cjk_count(text),
                'sentence_count':len(clauses(text)),'ocr_origin':False,'original_file_path':''})
            records.append(r)
        workstats.append({**spec,'available_chapters':len(chunks),'selected_chapters':len(inds),'available_cjk':total,
            'raw_cjk':cjk_count(raw),'publication_year':1928 if spec['work_title']=='清史稿' else None,
            'raw_exact_nv_xiong':raw.count('女兄'),'raw_exact_nv_di':raw.count('女弟'),
            'raw_script_sample_characters':min(len(raw),10000),'raw_script_sample_changed_characters':sum(a!=b for a,b in zip(raw[:10000],normalize(raw[:10000])))})
        print(spec['work_title'],len(chunks),len(inds),total,flush=True)
    # Full aligned books, not term-selected sentence pairs. Tree is truncated only
    # after 双语数据; verify that all selected books' paths are present.
    pt=json.loads((DATA/'source_tree_parallel.json').read_text())['tree']
    aliases={'前汉书':'汉书','春秋左传':'左传'}
    selected=sorted({aliases.get(x['work_title'],x['work_title']) for x in specs}|{'论语'})
    sources=sorted(x['path'] for x in pt if x['path'].startswith('双语数据/') and x['path'].endswith('/source.txt') and x['path'].split('/')[1] in selected)
    ptmap={x['path']:x for x in pt if x['type']=='blob'}
    parallel_tasks=[]
    for p in sources:
        for name in ['source.txt','target.txt','数据来源.txt']:
            q=p.rsplit('/',1)[0]+'/'+name
            assert q in ptmap,(q,'missing aligned companion')
            assert ptmap[q]['size']<20_000_000
            parallel_tasks.append(('NiuTrans/Classical-Modern',q,DATA/'raw'/PERIODS[5]/'parallel'/Path(q).relative_to('双语数据')))
    print('PARALLEL',len(sources),'chapters',len(set(p.split('/')[1] for p in sources)),'books',flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as ex: aligned_downloads=list(ex.map(download,parallel_tasks))
    ptmap={x['path']:x for x in pt if x['type']=='blob'}
    for (_,path,local),src in zip(parallel_tasks,aligned_downloads):
        # download() already verified the bytes; check its recorded tree identity.
        # Stage 05 independently re-reads and re-verifies all raw files.
        assert src['git_blob_sha']==ptmap[path]['sha']
    downloads+=aligned_downloads
    pairs=[]; align_checks=[]
    for k,p in enumerate(sources):
        local=DATA/'raw'/PERIODS[5]/'parallel'/Path(p).relative_to('双语数据')
        araw=read_raw(local); braw=read_raw(local.with_name('target.txt'))
        a=araw.splitlines(); b=braw.splitlines()
        aoffset=[]; boffset=[]
        for lines,offsets in [(araw.splitlines(keepends=True),aoffset),(braw.splitlines(keepends=True),boffset)]:
            cursor=0
            for item in lines: offsets.append(cursor); cursor+=len(item)
        assert len(a)==len(b),(p,len(a),len(b))
        align_checks.append({'path':p,'source_lines':len(a),'target_lines':len(b)})
        title=p.split('/')[1]; chapter='/'.join(p.split('/')[2:-1]); docid=f'M{k+1:04d}'
        for line,(x,y) in enumerate(zip(a,b),1):
            if not x.strip() or not y.strip(): continue
            pairs.append({'pair_id':docid+f'_{line:05d}','doc_id':docid,'work_title':title,'chapter_title':chapter,'line_number':line,
                'source_verbatim':x,'target_verbatim':y,'source':clean(x),'target':clean(y),
                'source_raw_path':str(local.relative_to(ROOT)),'target_raw_path':str(local.with_name('target.txt').relative_to(ROOT)),
                'source_raw_character_start':aoffset[line-1],'source_raw_character_end':aoffset[line-1]+len(x),
                'target_raw_character_start':boffset[line-1],'target_raw_character_end':boffset[line-1]+len(y),
                'source_url':'https://raw.githubusercontent.com/NiuTrans/Classical-Modern/main/'+quote(p,safe='/'),
                'target_url':'https://raw.githubusercontent.com/NiuTrans/Classical-Modern/main/'+quote(p.replace('/source.txt','/target.txt'),safe='/')})
        text=clean('\n'.join(b)); src=aligned_downloads[k*3+1]
        records.append({**src,'doc_id':docid,'work_title':title+'（现代译文）','chapter_title':chapter,'author_compiler':'NiuTrans 汇编；译者未在语料中统一署名',
            'composition_period':PERIODS[5],'subject_period':next((x['subject_period'] for x in specs if aliases.get(x['work_title'],x['work_title'])==title),PERIODS[0]),
            'genre':GENRES[4],'text':text,'char_count_cjk':cjk_count(text),'sentence_count':len(clauses(text)),
            'raw_start':0,'raw_end':len(braw),'document_granularity':'aligned_chapter','ocr_origin':False,'original_file_path':''})
        if (k+1)%100==0: print('ALIGNED',k+1,'/',len(sources),'pairs',len(pairs),flush=True)
    write_shards(records,'docs',max_bytes=8_000_000); write_shards(pairs,'parallel',max_bytes=8_000_000)
    cols='doc_id work_title chapter_title author_compiler composition_period subject_period genre char_count_cjk sentence_count source_repo source_url raw_path sha256 git_blob_sha raw_start raw_end ocr_origin original_file_path'.split()
    pd.DataFrame(records)[cols].to_csv(DATA/'corpus_manifest.csv',index=False)
    pd.DataFrame(downloads).to_csv(DATA/'raw_download_manifest.csv',index=False)
    pd.DataFrame(workstats).to_csv(RESULTS/'work_selection.csv',index=False)
    stats={'total_cjk':sum(x['char_count_cjk'] for x in records),'documents':len(records),'works':len(specs),'aligned_pairs':len(pairs),
        'modern_translation_cjk':sum(x['char_count_cjk'] for x in records if x['genre']==GENRES[4]),
        'by_composition':pd.DataFrame(records).groupby('composition_period')['char_count_cjk'].agg(['sum','count']).to_dict('index'),
        'historical_cjk':sum(x['char_count_cjk'] for x in records if x['composition_period']!=PERIODS[5]),
        'raw_historical_cjk':sum(x['raw_cjk'] for x in workstats),
        'raw_historical_exact_counts':{'女兄':sum(x['raw_exact_nv_xiong'] for x in workstats),'女弟':sum(x['raw_exact_nv_di'] for x in workstats)},
        'source_trees':{name:{'sha256':sha((DATA/f'source_tree_{name}.json').read_bytes()),'tree_sha':json.loads((DATA/f'source_tree_{name}.json').read_text())['sha'],
            'truncated':json.loads((DATA/f'source_tree_{name}.json').read_text()).get('truncated',False)} for name in ['daizhige','parallel']},
        'parallel_books':sorted(set(p.split('/')[1] for p in sources)),
        'qingshigao':{'publication_year':1928,'analysis_period':PERIODS[4],'genre':GENRES[1],'author_compiler':'赵尔巽等（1928年刊，清代正史体）','period_assignment_basis':'Qing dynastic-history style; actual 1928 publication retained explicitly'},
        'missing_titles':missing,'alignment_checks':align_checks,'selection_rule':'all 56 works; all chapters/juan and paragraph blocks; no character cap, chapter sampling, or keyword selection; only empty cleaned units omitted',
        'normalization':'OpenCC t2s with explicit 姊 protection; raw immutable UTF-8; punctuation retained before clause splitting',
        'limitations':['Modern comparison consists of translations, not independently authored modern prose.','Subject dates are dominant work-level settings, including mixed-period compilations.','Received editions can contain later annotations; original-work dates do not date every textual layer.','Qingshigao was published in 1928 and is assigned to P5 by Qing historiographic style, rather than literal publication chronology.','Repository availability does not resolve separate modern translation rights; source-attribution files are preserved.','Unmarked long units use original-paragraph blocks, identified in processed metadata.']}
    assert all(x['genre']==GENRES[4] for x in records if x['composition_period']==PERIODS[5])
    assert stats['total_cjk']>1_000_000 and stats['documents']>=300 and stats['modern_translation_cjk']>=500000
    assert normalize('姊姊姐姐')=='姊姊姐姐'
    dump(RESULTS/'corpus_stats.json',stats)
    print(json.dumps({k:v for k,v in stats.items() if k not in ['alignment_checks','limitations']},ensure_ascii=False),flush=True)

if __name__=='__main__': main()
