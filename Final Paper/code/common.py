from pathlib import Path
import json, re, hashlib, os, random
from collections import Counter
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA, RESULTS, FIGURES = ROOT/'data', ROOT/'results', ROOT/'figures'
PERIODS = ['P1_PreQin_Han','P2_WeiJin_Nanbeichao','P3_Sui_Tang_FiveDyn','P4_Song_Yuan','P5_Ming_Qing','P6_Modern_Comparison']
GENRES = ['classics_ritual_philology','official_historiography','biji_anecdotes_prose','vernacular_fiction_yulu','modern_comparison']
TERMS = ['女兄','女弟','姊','姐','妹','姊妹','姐妹','兄弟','昆弟','兄','弟']
ATOMIC = '女兄 女弟 女昆弟 兄弟 姊妹 姐妹 昆弟 同母弟 同产 男兄 男弟 从兄 从弟 族兄 族弟 表兄 表弟 宗兄 宗弟 义兄 义弟 妻兄 妻弟 外兄 外弟 长兄 长姊 长姐 大姊 小妹 姐姐 妹妹 哥哥 弟弟 妯娌'.split()
ANCHOR_F = '女 母 妻 妇 嫁 娶 妾 姑 姊 妹'.split()
ANCHOR_M = '男 父 子 君 臣 将 兵 军 公 侯 宗 族'.split()
CJK = re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff\U00020000-\U0002fa1f]')
BOUNDARY = re.compile(r'[。！？；：，、,.!?;:\u201c\u201d「」『』（）()【】\[\]《》〈〉\n\r]+')
PROTECTED_TOKENS = frozenset(ATOMIC + TERMS)
TOKEN_PATTERN = re.compile('(' + '|'.join(map(re.escape, sorted(PROTECTED_TOKENS, key=lambda x: (-len(x), x)))) + ')')

def dump(path, obj):
    path = Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')

def cjk_count(s): return len(CJK.findall(s))
def clauses(s): return [x.strip() for x in BOUNDARY.split(s) if cjk_count(x)]
def sha(b): return hashlib.sha256(b).hexdigest()
def read_raw(path): return Path(path).read_bytes().decode('utf-8-sig')
def docs():
    for p in sorted((DATA/'processed').glob('docs_*.jsonl')):
        with p.open(encoding='utf-8') as f:
            for line in f: yield json.loads(line)

def tokenizer():
    import jieba
    t = jieba.Tokenizer(); t.initialize()
    for x in ATOMIC + TERMS + ANCHOR_F + ANCHOR_M: t.add_word(x, freq=10**12)
    return t

def tokenize(s, tok):
    # Longest-match protection gives exact clause-local matches even when jieba
    # would otherwise combine or split a lexeme. No punctuation is deleted first.
    out=[]
    for part in TOKEN_PATTERN.split(s):
        if not part: continue
        if part in PROTECTED_TOKENS: out.append(part)
        else: out.extend(x for x in tok.cut(part,HMM=False) if CJK.fullmatch(x) or (x and all(CJK.fullmatch(c) for c in x)))
    return out

def token_files(): return sorted((DATA/'processed').glob('tokens_*.jsonl'))
def token_records():
    for p in token_files():
        with p.open(encoding='utf-8') as f:
            for line in f: yield json.loads(line)

class Sentences:
    def __init__(self, group='historical', pooled=False): self.group,self.pooled=group,pooled
    def __iter__(self):
        for r in token_records():
            p,g=r['composition_period'],r['genre']
            ok = (self.group=='all' or self.group==p or
                (self.group=='historical' and p!=PERIODS[5]) or
                (self.group=='Early' and p in PERIODS[:2]) or
                (self.group=='Middle' and p in PERIODS[2:4]) or
                (self.group=='P5_Official' and p==PERIODS[4] and g=='official_historiography') or
                (self.group=='P5_Vernacular' and p==PERIODS[4] and g=='vernacular_fiction_yulu'))
            if ok:
                for s in r['sentences']:
                    yield [('女兄/女弟' if w in ['女兄','女弟'] else w) for w in s] if self.pooled else s

def write_shards(records, prefix, max_bytes=8_000_000):
    folder=DATA/'processed'; folder.mkdir(parents=True,exist_ok=True)
    for old in folder.glob(prefix+'_*.jsonl'): old.unlink()
    stream=None; size=0; n=0
    try:
        for r in records:
            line=json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n'; b=len(line.encode())
            assert b<max_bytes, (prefix,b)
            if stream is None or size+b>max_bytes:
                if stream: stream.close()
                n+=1; stream=(folder/f'{prefix}_{n:03d}.jsonl').open('w',encoding='utf-8'); size=0
            stream.write(line); size+=b
    finally:
        if stream: stream.close()
