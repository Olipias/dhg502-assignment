"""Record-level prefix audit; original files remain immutable."""
import argparse
import importlib.metadata
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
import pandas as pd
from opencc import OpenCC
from scipy.stats import beta, binomtest, chi2, fisher_exact, false_discovery_control
from common import DATA, ROOT, RESULTS, PERIODS, GENRES, BOUNDARY
from common import PROTECTED_TOKENS, cjk_count, clauses, docs, dump, sha, token_records

OUT = RESULTS / 'prefix_contrast'
FORMS = ['女兄', '女弟', '男兄', '男弟', '女兄弟', '男兄弟']
AUDIT_TERMS = FORMS + ['男姊', '男妹', '男哥', '女哥']
ALL_TERMS = AUDIT_TERMS + ['姊', '姐', '妹', '兄弟']
CONVERTER = OpenCC('t2s')
NV_DI_FALSE_ORDINALS = {
    59: '长女 + 弟史: daughter followed by personal name',
    115: '孝女 + 弟强仁: filial daughter and younger brother',
    179: '女 + 弟兄三人: female siblings, not younger-sister lexeme',
    180: '儿女 + 弟妹: children and younger siblings',
    196: '妻女 + 弟侄: wife/daughters and brothers/nephews',
    259: '母女 + 弟兄: mother/daughters and brothers',
    260: '父女 + 弟兄: father/daughters and brothers',
}
NV_XIONG_ANCHORS = {
    1: ('general_lexicographic', '姊 = 女兄'),
    2: ('unclear', '宋本作女兄: editorial variant, not narrative ego'),
    3: ('male', '萧瑀'), 4: ('male', '长孙诠'), 5: ('male', '损'),
    6: ('male', '李光进/光颜'), 7: ('female', '婢自述'),
    8: ('male', '从政'), 9: ('female', '崔绘妻卢氏'), 10: ('female', '卢惟清妻徐氏'),
    11: ('male', '张易之/张昌宗'), 12: ('male', '珦'), 13: ('male', '方义'),
    14: ('general_lexicographic', '女兄/姐 usage definition'),
    15: ('male', '黻'), 16: ('female', '孙知县妻; plural sisters'),
    17: ('male', '陈府子/陈相公'), 18: ('male', '明道/程颢'),
    19: ('female', '许氏; plural sisters'), 20: ('male', '恺'),
    21: ('male', '南楮'), 22: ('male', '费英东'), 23: ('male', '太祖'),
    24: ('male', '阿灵阿'), 25: ('male', '罗卜藏丹津'), 26: ('male', '缉营'),
    27: ('male', '瑂'), 28: ('male', '士毅'), 29: ('male', '运槐'), 30: ('male', '黄调鼎'),
    31: ('female', '宗爱; widow says 未亡人'), 32: ('female', '程季玉'),
    33: ('male', '凤全'), 34: ('male', '问晞'), 35: ('male', '阿玉奇'),
    36: ('male', '罗卜藏衮布阿喇布坦'), 37: ('female', '女 + 兄弟大郎/三郎; false boundary'),
}


def normalized(text):
    return CONVERTER.convert(text.replace('姊', 'KINSHIPZITOKEN')).replace('KINSHIPZITOKEN', '姊')


def write_csv(name, rows):
    frame = pd.DataFrame(rows)
    frame.to_csv(OUT / name, index=False, encoding='utf-8-sig')
    return frame


def interval(count, exposure):
    low = 0.0 if not count else float(chi2.ppf(.025, 2 * count) / 2)
    high = float(chi2.ppf(.975, 2 * (count + 1)) / 2)
    return low / exposure * 1e5, high / exposure * 1e5


def exact_fraction(successes, total):
    return dict(successes=successes, total=total, fraction=successes / total if total else None,
                ci_low=(float(beta.ppf(.025, successes, total - successes + 1)) if successes else 0.0) if total else None,
                ci_high=(float(beta.ppf(.975, successes + 1, total - successes)) if successes < total else 1.0) if total else None,
                interval='exact Clopper-Pearson 95%')


def binomial_comparison(first, second):
    result = exact_fraction(first, first + second)
    result.update(p_value_two_sided=float(binomtest(first, first + second, .5).pvalue),
                  rate_ratio_equal_exposures=first / second if second else None,
                  rate_ratio_upper_unbounded=second == 0,
                  rate_ratio_ci_low=result['ci_low'] / (1 - result['ci_low']),
                  rate_ratio_ci_high=result['ci_high'] / (1 - result['ci_high']) if result['ci_high'] < 1 else None)
    return result


def classification(term, text, start, title='', ordinal=None):
    before, after = text[:start], text[start + len(term):]
    vicinity = normalized(text[max(0, start - 100):start + len(term) + 120])
    result = dict(is_true_kinship=True, classification='true_kinship', anchor_gender='unclear',
                  anchor_evidence='', intertextual_lineage='', verification_basis='local-clause rule; anchor not inferred')
    if term == '男兄':
        result.update(is_true_kinship=False, classification='false_positive_proper_name_boundary' if '夷男兄子' in vicinity else 'unresolved_requires_review', anchor_evidence='夷男 + 兄子咄摩支')
    elif term == '男弟':
        if before.endswith('孙') and after.startswith('女'):
            result.update(is_true_kinship=False, classification='false_positive_compound_boundary', anchor_evidence='孙男 + 弟女')
        elif before.endswith('路惠') or '路惠男弟弟' in vicinity:
            result.update(is_true_kinship=False, classification='false_positive_proper_name_boundary', anchor_evidence='路惠男 + 弟弟')
        elif '子夫' in vicinity or title in ['史记', '前汉书', '汉书']:
            result.update(classification='true_kinship_female_anchor', anchor_gender='female', anchor_evidence='卫子夫', intertextual_lineage='Wei_Zifu_Shiji_to_Qian_Hanshu')
        elif '娥亲' in vicinity:
            result.update(classification='true_kinship_female_anchor', anchor_gender='female', anchor_evidence='赵娥亲', intertextual_lineage='Zhao_Eqin_Sanguozhi_Pei_commentary')
        elif '卑弥' in vicinity or (title == '梁书' and after.startswith('佐治国')):
            result.update(classification='true_kinship_female_anchor', anchor_gender='female', anchor_evidence='卑弥呼', intertextual_lineage='Himiko_Sanguozhi_to_Liangshu_to_Suishu')
        else:
            result.update(is_true_kinship=False, classification='unresolved_requires_review')
    elif term == '男兄弟':
        result.update(is_true_kinship=False, classification='unresolved_requires_review')
    elif term in ['女兄', '女兄弟']:
        if '是女兄弟大郎' in vicinity or '妻子儿女兄弟' in vicinity or '邓猛女兄' in vicinity:
            result.update(is_true_kinship=False, classification='false_positive_boundary', anchor_evidence='女 belongs to daughter/name constituent')
        elif term == '女兄弟' or after.startswith('弟'):
            result['classification'] = 'true_nv_xiongdi_plural' if term == '女兄' else 'true_kinship_sisters_plural'
        else:
            result['classification'] = 'true_standalone_nv_xiong'
        if ordinal is not None and term == '女兄':
            gender, evidence = NV_XIONG_ANCHORS[ordinal]
            result.update(anchor_gender=gender, anchor_evidence=evidence, verification_basis='100% historical contexts inspected; explicit ordinal manifest')
        elif '女兄也' in vicinity or '女兄为姐' in vicinity:
            result.update(anchor_gender='general_lexicographic', anchor_evidence='lexicographic definition')
    elif term == '女弟':
        result['classification'] = 'true_nv_di'
        if ordinal in NV_DI_FALSE_ORDINALS:
            result.update(is_true_kinship=False, classification='false_positive_cross_boundary', anchor_evidence=NV_DI_FALSE_ORDINALS[ordinal])
        elif after.startswith('子') and not (after.startswith('子夫') or ('私通' in after[:8] and title in ['前汉书', '汉书'])):
            result.update(is_true_kinship=False, classification='false_positive_nv_dizi', anchor_evidence='女弟子 = female disciple/performer')
        elif before.endswith(('长', '大')) and after.startswith('史'):
            result.update(is_true_kinship=False, classification='false_positive_cross_boundary', anchor_evidence='长女 + 弟史')
        elif before.endswith(('孝', '母', '父', '儿', '妻')) and after.startswith(('兄', '妹', '侄', '强仁')):
            result.update(is_true_kinship=False, classification='false_positive_cross_boundary', anchor_evidence='女 belongs to preceding constituent')
        elif after.startswith('兄三人'):
            result.update(is_true_kinship=False, classification='false_positive_cross_boundary', anchor_evidence='女 + 弟兄三人')
        if '女弟子私通' in vicinity and result['is_true_kinship']:
            result['anchor_evidence'] = 'corrupt 子 reading; subsequent 则 identifies sister, not disciple'
        if ordinal is not None:
            result['verification_basis'] = '100% historical boundary contexts inspected; ego gender NOT exhaustively identified'
    elif term in ['男姊', '男妹', '男哥', '女哥']:
        result.update(is_true_kinship=False, classification='unresolved_requires_review')
    return result


def group_keys(metadata):
    return [('composition_period', metadata['composition_period'], ''), ('subject_period', metadata['subject_period'], ''),
            ('composition_period_x_genre', metadata['composition_period'], metadata['genre']), ('genre', 'all', metadata['genre'])]


def load_cleaned():
    metadata, by_path, hits = {}, defaultdict(list), []
    counts, exposures, ordinals, totals = defaultdict(Counter), Counter(), Counter(), Counter()
    for document in docs():
        text = document.pop('text')
        metadata[document['doc_id']] = document
        by_path[document['raw_path'].replace('\\', '/')].append(document)
        totals['all_cjk'] += document['char_count_cjk']
        historical = document['composition_period'] != PERIODS[5]
        totals['historical_cjk' if historical else 'modern_cjk'] += document['char_count_cjk']
        for key in group_keys(document):
            exposures[key] += document['char_count_cjk']
            counts[('cleaned_main_text',) + key].update({term: text.count(term) for term in ALL_TERMS})
        for term in AUDIT_TERMS:
            for match in re.finditer(term, text):
                ordinal = None
                if historical and term in ['女兄', '女弟']:
                    ordinals[term] += 1
                    ordinal = ordinals[term]
                label = classification(term, text, match.start(), document['work_title'], ordinal)
                record = {key: document[key] for key in ['doc_id', 'work_title', 'chapter_title', 'composition_period', 'subject_period', 'genre', 'raw_path', 'sha256']}
                boundaries = list(BOUNDARY.finditer(text, max(0, match.start() - 500), min(len(text), match.end() + 500)))
                left = max([boundary.end() for boundary in boundaries if boundary.end() <= match.start()] + [0])
                right = min([boundary.start() for boundary in boundaries if boundary.start() >= match.end()] + [len(text)])
                record.update(term=term, cleaned_offset=match.start(), historical_ordinal=ordinal,
                              cleaned_context=text[max(0, match.start() - 60):match.end() + 60], clause=text[left:right],
                              in_cleaned_main_text=True, clause_tokens_exact=[], **label)
                hits.append(record)
                if record['is_true_kinship'] and not (term == '女兄' and record['classification'] == 'true_nv_xiongdi_plural'):
                    for key in group_keys(document):
                        counts[('verified_true_kinship',) + key][term] += 1
    assert ordinals == {'女兄': 37, '女弟': 260}, ordinals
    assert totals == {'all_cjk': 60298912, 'historical_cjk': 37144775, 'modern_cjk': 23154137}, totals
    return metadata, by_path, hits, counts, exposures, totals


def raw_audit(metadata, by_path, cleaned_hits, counts):
    hit_lookup = defaultdict(list)
    for hit in cleaned_hits:
        hit_lookup[(hit['doc_id'], hit['term'])].append(hit)
    records, raw_exposures, inventory = [], Counter(), []
    aliases = {'汉书': '前汉书', '左传': '春秋左传'}
    by_title = {row['work_title']: row for row in metadata.values() if row['composition_period'] != PERIODS[5]}
    all_raw = sorted(path for folder in (DATA / 'raw').glob('P[1-6]*') for path in folder.rglob('*') if path.is_file())
    linked = set()
    for path in all_raw:
        content = path.read_bytes()
        raw = content.decode('utf-8-sig')
        relative = path.relative_to(ROOT).as_posix()
        entries = by_path.get(relative, [])
        modern = relative.startswith('data/raw/' + PERIODS[5])
        role = ('parallel_source' if path.name == 'source.txt' else 'parallel_target' if path.name == 'target.txt' else 'source_metadata') if modern else 'historical_raw'
        parallel_parts = path.relative_to(DATA / 'raw' / PERIODS[5] / 'parallel').parts if modern else ()
        parallel_title = parallel_parts[0] if modern else ''
        fallback = entries[0] if entries else by_title.get(aliases.get(parallel_title, parallel_title), {})
        if entries:
            for key in group_keys(entries[0]):
                raw_exposures[key] += cjk_count(raw)
                counts[('raw_substring',) + key].update({term: raw.count(term) for term in ALL_TERMS})
        digest = sha(content)
        if entries:
            assert digest == entries[0]['sha256'], relative
        inventory.append({'raw_path': relative, 'sha256': digest, 'bytes': len(content), 'role': role, 'cjk': cjk_count(raw)})
        spans = [(row['raw_start'], row['raw_end']) for row in entries] or [(0, len(raw))]
        brackets = [(start + match.start(), start + match.end()) for start, end in spans
                    for match in re.finditer(r'【[^】]*】|\[[^\]]*\]', raw[start:end])]
        cursor = Counter()
        for term in AUDIT_TERMS:
            for match in re.finditer(term, raw):
                document = next((row for row in entries if row['raw_start'] <= match.start() < row['raw_end']), None)
                in_bracket = any(start <= match.start() < end for start, end in brackets)
                cleaned = None
                if document and not in_bracket:
                    key = (document['doc_id'], term)
                    candidates = hit_lookup[key]
                    position = cursor[key]
                    if position < len(candidates):
                        cleaned = candidates[position]
                        cursor[key] += 1
                        linked.add((document['doc_id'], term, cleaned['cleaned_offset']))
                meta = document or fallback
                title = meta.get('work_title', path.stem if not modern else parallel_title)
                label = classification(term, raw, match.start(), title)
                if cleaned:
                    label = {key: cleaned[key] for key in label}
                record = dict(term=term, raw_path=relative, sha256=digest, work_title=title,
                              chapter_title='/'.join(parallel_parts[1:-1]) if modern else meta.get('chapter_title', path.stem),
                              composition_period=PERIODS[5] if modern else meta.get('composition_period', path.parent.name),
                              subject_period=meta.get('subject_period', 'unknown'), genre=GENRES[4] if modern else meta.get('genre', 'unknown'),
                              raw_offset=match.start(), offset_unit='zero-based Unicode code points in immutable UTF-8-sig decoded raw',
                              verbatim_context=raw[max(0, match.start() - 60):match.end() + 60],
                              in_bracketed_commentary=in_bracket, in_cleaned_main_text=cleaned is not None,
                              tokenized_as_single_token=False, raw_role=role, doc_id=document['doc_id'] if document else '', **label)
                if cleaned:
                    record.update(cleaned_offset=cleaned['cleaned_offset'], historical_ordinal=cleaned['historical_ordinal'])
                    cleaned.update(raw_offset=match.start(), verbatim_context=record['verbatim_context'], in_bracketed_commentary=False, raw_role=role)
                records.append(record)
    missing = [hit for hit in cleaned_hits if (hit['doc_id'], hit['term'], hit['cleaned_offset']) not in linked]
    assert not missing, [(hit['term'], hit['doc_id']) for hit in missing]
    return records, raw_exposures, inventory


def audit_tokens(cleaned_hits, raw_records, counts):
    by_document = defaultdict(list)
    for hit in cleaned_hits:
        by_document[hit['doc_id']].append(hit)
    corpus, total_documents, total_sentences = [], 0, 0
    for record in token_records():
        total_documents += 1
        sentence_tokens = record['sentences']
        total_sentences += len(sentence_tokens)
        token_counts = Counter(word for sentence in sentence_tokens for word in sentence if word in ALL_TERMS)
        for key in group_keys(record):
            counts[('pre_tokenizer_token',) + key].update(token_counts)
        document_hits = by_document.get(record['doc_id'], [])
        term_positions = defaultdict(list)
        for sentence_index, sentence in enumerate(sentence_tokens):
            for token_index, word in enumerate(sentence):
                if word in AUDIT_TERMS:
                    term_positions[word].append((sentence_index, token_index))
        replacements = {}
        for hit in document_hits:
            if hit['term'] not in PROTECTED_TOKENS:
                hit['tokenized_as_single_token'] = False
                continue
            position = next((position for position in term_positions[hit['term']] if position not in replacements), None)
            if position is None:
                hit['tokenized_as_single_token'] = False
                continue
            sentence_index, token_index = position
            sentence = sentence_tokens[sentence_index]
            hit.update(tokenized_as_single_token=True, token_sentence_index=sentence_index, token_index=token_index,
                       clause_tokens_exact=sentence.copy(), window_left=sentence[max(0, token_index - 5):token_index],
                       window_right=sentence[token_index + 1:token_index + 6])
            hit['window_tokens'] = hit['window_left'] + hit['window_right']
            valid = hit['is_true_kinship'] and not (hit['term'] == '女兄' and hit['classification'] == 'true_nv_xiongdi_plural')
            replacements[position] = hit['term'] if valid else '__EXCLUDED_' + hit['term'] + '__'
        if record['composition_period'] != PERIODS[5]:
            for sentence_index, sentence in enumerate(sentence_tokens):
                corpus.append([sys.intern(replacements.get((sentence_index, token_index), word)) for token_index, word in enumerate(sentence)])
    lookup = {(hit['doc_id'], hit['term'], hit['cleaned_offset']): hit for hit in cleaned_hits}
    for record in raw_records:
        hit = lookup.get((record['doc_id'], record['term'], record.get('cleaned_offset', -1)))
        if hit:
            record['tokenized_as_single_token'] = hit['tokenized_as_single_token']
    return corpus, {'token_documents': total_documents, 'token_sentences': total_sentences}


def matrix_rows(counts, exposures, raw_exposures):
    rows = []
    for stage in ['raw_substring', 'cleaned_main_text', 'pre_tokenizer_token', 'verified_true_kinship']:
        denominators = raw_exposures if stage == 'raw_substring' else exposures
        for key, exposure in sorted(denominators.items()):
            dimension, period, genre = key
            for term in ALL_TERMS:
                if stage == 'verified_true_kinship' and term not in AUDIT_TERMS:
                    continue
                count = counts[(stage,) + key][term]
                low, high = interval(count, exposure)
                rows.append(dict(stage=stage, dimension=dimension, period=period, genre=genre, term=term,
                                 count=count, denominator_cjk=exposure, per_100k=count / exposure * 1e5, ci_low=low, ci_high=high))
    return rows


def parallel_audit():
    terms = ['男兄', '男弟', '男兄弟', '女兄弟', '女兄', '女弟', '姊', '妹', '兄弟']
    patterns = {'elder_sister': r'姐姐|(?<!姐)姐(?!妹|姐)', 'younger_sister': r'妹妹|(?<!妹)妹(?!妹)',
                'sisters': r'姐妹|姊妹', 'brothers': r'兄弟|哥哥|弟弟', 'retained_prefix': r'女兄|女弟|男兄|男弟'}
    denominator, cells, raw_denominator, examples, doubtful = Counter(), Counter(), Counter(), [], []
    pair_count = 0
    for path in sorted((DATA / 'processed').glob('parallel_*.jsonl')):
        for line in path.open(encoding='utf-8'):
            record = json.loads(line)
            pair_count += 1
            source, target = record['source'], record['target']
            for term in terms:
                matches = list(re.finditer(term, source))
                if not matches:
                    continue
                raw_denominator[term] += 1
                verdicts = [classification(term, source, match.start(), record['work_title']) for match in matches]
                valid = any(verdict['is_true_kinship'] and not (term == '女兄' and verdict['classification'] == 'true_nv_xiongdi_plural') for verdict in verdicts)
                categories = [category for category, pattern in patterns.items() if re.search(pattern, target)]
                if valid:
                    denominator[term] += 1
                    for category in categories or ['no_listed_rendering']:
                        cells[(term, category)] += 1
                if term in ['男兄', '男弟', '男兄弟', '女兄', '女兄弟'] or not valid:
                    examples.append(record | {'classical_term': term, 'source_verdicts': verdicts, 'source_verified': valid,
                                              'matched_modern_categories': categories, 'analysis_unit': 'aligned sentence; categories nonexclusive'})
                if term == '女弟' and (not valid or any(source[match.end():].startswith(('子', '兄', '妹', '侄', '史')) for match in matches)):
                    doubtful.append(record | {'source_verdicts': verdicts, 'source_verified': valid})
    assert pair_count == 809138, pair_count
    rows = []
    for term in terms:
        for category in list(patterns) + ['no_listed_rendering']:
            count, total = cells[(term, category)], denominator[term]
            rows.append(dict(classical_term=term, modern_category=category, aligned_sentence_count=count,
                             source_term_sentence_count=total, raw_source_term_sentence_count=raw_denominator[term],
                             fraction_of_source_sentences=count / total if total else 0.0, denominator_zero=total == 0))
    write_csv('parallel_translation_contrast.csv', rows)
    output = {'pair_count': pair_count, 'source_sentence_denominators': dict(denominator),
              'raw_source_sentence_denominators': dict(raw_denominator), 'cells': rows, 'verbatim_rare_pairs': examples,
              'nv_di_suspicious_source_pairs': doubtful,
              'method': 'Sentence-level rendering-category cooccurrence, NOT lexical word alignment; categories can sum above 100%. Dedicated terms retain compound occurrences.'}
    dump(OUT / 'parallel_translation_contrast.json', output)
    return output


def calculate_statistics(cleaned_hits, raw_records, totals):
    historical = [hit for hit in cleaned_hits if hit['composition_period'] != PERIODS[5]]
    verified = Counter(hit['term'] for hit in historical if hit['is_true_kinship'] and not (hit['term'] == '女兄' and hit['classification'] == 'true_nv_xiongdi_plural'))
    female_count, male_count = verified['女兄'] + verified['女弟'], verified['男兄'] + verified['男弟']
    commentary = [hit for hit in raw_records if hit['raw_role'] == 'historical_raw' and hit['in_bracketed_commentary'] and hit['is_true_kinship']]
    commentary_counts = Counter(hit['term'] for hit in commentary)
    table = [[verified['女兄'], verified['女弟']], [verified['男兄'], verified['男弟']]]
    statistic, probability = fisher_exact(table)
    standalone = [hit for hit in historical if hit['term'] == '女兄' and hit['classification'] == 'true_standalone_nv_xiong']
    anchors = Counter(hit['anchor_gender'] for hit in standalone)
    anchor_table = [[6, 0], [anchors['female'], anchors['male']]]
    anchor_fisher = fisher_exact(anchor_table)
    precision = {}
    for term in ['男兄', '男弟', '女兄', '女弟']:
        hits = [hit for hit in historical if hit['term'] == term and hit['tokenized_as_single_token']]
        successes = sum(hit['is_true_kinship'] and not (term == '女兄' and hit['classification'] == 'true_nv_xiongdi_plural') for hit in hits)
        precision[term] = exact_fraction(successes, len(hits))
    return dict(
        corpus=dict(totals), verified_main_text_counts={term: verified[term] for term in AUDIT_TERMS},
        raw_historical_counts={term: sum(hit['term'] == term and hit['raw_role'] == 'historical_raw' for hit in raw_records) for term in AUDIT_TERMS},
        cleaned_historical_counts={term: sum(hit['term'] == term for hit in historical) for term in AUDIT_TERMS}, commentary_verified_counts=dict(commentary_counts),
        female_vs_male_main_text=binomial_comparison(female_count, male_count),
        narrative_only_sensitivity={'excluded_nv_xiong_metalinguistic_mentions': 3,
                                   'female_vs_male': binomial_comparison(female_count - 3, male_count)},
        female_vs_male_including_commentary=binomial_comparison(female_count + commentary_counts['女兄'] + commentary_counts['女弟'], male_count + commentary_counts['男兄'] + commentary_counts['男弟']),
        male_archetype_sensitivity={
            'main_text_archetypes': 2, 'including_commentary_archetypes': 3,
            'male_only_deduplicated_main': binomial_comparison(female_count, 2),
            'male_only_deduplicated_including_commentary': binomial_comparison(female_count + commentary_counts['女兄'] + commentary_counts['女弟'], 3),
            'caveat': 'Only male archetypes collapsed; female narratives NOT lineage-deduplicated. NOT a fully independent-archetype test.'},
        seniority_fisher={'table_rows_female_male_columns_elder_younger': table, 'odds_ratio': float(statistic) if math.isfinite(statistic) else None, 'odds_ratio_unbounded': math.isinf(statistic), 'p_value_two_sided': float(probability)},
        female_seniority=binomial_comparison(verified['女弟'], verified['女兄']),
        male_seniority=binomial_comparison(verified['男弟'], verified['男兄']), protected_token_precision=precision,
        standalone_nv_xiong_anchors=dict(anchors),
        anchor_fisher={'table_rows_male_di_female_elder_columns_female_male_ego': anchor_table,
                      'odds_ratio': None, 'odds_ratio_unbounded': math.isinf(float(anchor_fisher.statistic)),
                      'p_value_two_sided': float(anchor_fisher.pvalue),
                      'excluded_general_or_unclear': len(standalone) - anchors['female'] - anchors['male'],
                      'female_share_all_standalone': exact_fraction(anchors['female'], len(standalone)),
                      'female_share_sexed_egos': exact_fraction(anchors['female'], anchors['female'] + anchors['male'])},
        female_boundary_categories={term: dict(Counter(hit['classification'] for hit in historical if hit['term'] == term)) for term in ['女兄', '女弟']},
        evidence_limits=[
            '37 女兄/260 女弟 historical cleaned contexts 100% boundary-inspected; five raw 女弟 commentary occurrences separately classified.',
            '女兄 includes two lexicographic mentions and one editorial textual variant; all three lack sexed narrative ego.',
            '女弟 anchor_gender deliberately unclear without independent identification; no exhaustive gender claim.',
            'Garwood intervals condition on exposure and ignore work/lineage dependence.',
            'P6 is modern translation, NOT independent modern prose; parallel source not added to exposure.',
            'Literal 邓猛女兄 absent from this raw/cleaned corpus; no invented exclusion.',
            'Single-token counts use original stored longest-match shards, not new segmentation.',
            'Dedicated 姊+姐+妹 is a sum of substring counts: compounds can contribute to multiple dedicated terms.'])


def exact_collocation_tests(table, sample_tokens):
    if not len(table):
        return table
    table = table.copy()
    table['qhchina_p_value'] = table['p_value']
    table['qhchina_adjusted_p_value'] = table['adjusted_p_value']
    margins, probabilities = [], []
    for row in table.itertuples():
        context_tokens = round(row.exp_local * sample_tokens / row.obs_global)
        expected = context_tokens * row.obs_global / sample_tokens
        assert math.isclose(expected, row.exp_local, rel_tol=1e-10, abs_tol=1e-12)
        observed = int(row.obs_local)
        other_local = context_tokens - observed
        other_global = int(row.obs_global) - observed
        neither = sample_tokens - observed - other_local - other_global
        assert min(observed, other_local, other_global, neither) >= 0
        probabilities.append(float(fisher_exact([[observed, other_local], [other_global, neither]], alternative='greater').pvalue))
        margins.append((observed, other_local, other_global, neither, context_tokens, sample_tokens))
    assert len({margin[4] for margin in margins}) == 1
    for index, column in enumerate(['contingency_a', 'contingency_b', 'contingency_c', 'contingency_d', 'context_tokens', 'sample_tokens']):
        table[column] = [margin[index] for margin in margins]
    table['p_value'] = probabilities
    table['adjusted_p_value'] = false_discovery_control(probabilities, method='bh')
    table['p_value_backend'] = 'scipy Fisher exact survival-tail; original qhchina values retained separately'
    return table


def collocations(corpus, cleaned_hits, raw_records):
    import qhchina
    from common import tokenizer, tokenize
    assert importlib.metadata.version('qhchina') == '0.2.7'
    stops = Path(__file__).with_name('stopwords_classical.txt').read_text(encoding='utf-8').split()
    assert len(stops) == 57, len(stops)
    arguments = dict(method='window', horizon=5, measures=['mi', 'log_dice', 'log_likelihood'],
                     correction='fdr_bh', alternative='greater', max_sentence_length=None)
    total_tokens = sum(len(sentence) for sentence in corpus)
    target_counts = Counter(word for sentence in corpus for word in sentence if word in ['女兄', '女弟', '男弟'])
    female = qhchina.find_collocates(corpus, ['女兄', '女弟'], pooled=True,
                                    filters={'min_obs_local': 3, 'stopwords': stops}, **arguments)
    female = exact_collocation_tests(female, total_tokens - target_counts['女兄'] - target_counts['女弟'])
    female['target'] = '女兄/女弟'
    female['p_adj'], female['pmi'], female['signed_g2'] = female['adjusted_p_value'], female['mi'], female['log_likelihood']
    female['significant_fdr05'] = female['p_adj'] < .05
    female = female.sort_values('log_dice', ascending=False)
    female.to_csv(OUT / 'collocations_verified_female_prefix.csv', index=False, encoding='utf-8-sig')
    frames, threshold_summary = [], []
    for minimum in [1, 2, 3]:
        table = qhchina.find_collocates(corpus, '男弟', filters={'min_obs_local': minimum, 'stopwords': stops}, **arguments)
        table = exact_collocation_tests(table, total_tokens - target_counts['男弟'])
        if len(table):
            table['min_count'], table['p_adj'] = minimum, table['adjusted_p_value']
            table['signed_g2'], table['pmi'] = table['log_likelihood'], table['mi']
            frames.append(table)
        threshold_summary.append({'min_count': minimum, 'rows': len(table), 'fdr05_rows': int((table['adjusted_p_value'] < .05).sum()) if len(table) else 0})
    male = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=['target', 'collocate', 'min_count'])
    male.to_csv(OUT / 'collocations_male_di_sparsity.csv', index=False, encoding='utf-8-sig')
    contexts = [hit.copy() for hit in cleaned_hits if hit['term'] == '男弟' and hit['is_true_kinship'] and hit['composition_period'] != PERIODS[5]]
    tok = tokenizer()
    for record in raw_records:
        if record['term'] == '男弟' and record['raw_role'] == 'historical_raw' and record['is_true_kinship'] and record['in_bracketed_commentary']:
            raw = (ROOT / record['raw_path']).read_bytes().decode('utf-8-sig')
            start = raw.rfind('【', 0, record['raw_offset'])
            end = raw.find('】', record['raw_offset']) + 1
            assert start >= 0 and end > record['raw_offset']
            context = normalized(raw[start:end])
            clause = next(clause for clause in clauses(context) if '男弟' in clause)
            tokens = tokenize(clause, tok)
            index = tokens.index('男弟')
            contexts.append(record | {'clause': clause, 'clause_tokens_exact': tokens,
                                      'window_left': tokens[max(0, index - 5):index], 'window_right': tokens[index + 1:index + 6],
                                      'window_tokens': tokens[max(0, index - 5):index] + tokens[index + 1:index + 6]})
    assert len(contexts) == 6
    naive = [hit for hit in cleaned_hits if hit['term'] == '男兄' and hit['composition_period'] != PERIODS[5]]
    lineage_tokens = defaultdict(Counter)
    for context in contexts:
        if not context['in_bracketed_commentary']:
            lineage_tokens[context['intertextual_lineage']].update(set(context['window_tokens']))
    support = {word: {'main_text_windows_by_lineage': {lineage: counter[word] for lineage, counter in lineage_tokens.items()},
                      'distinct_lineages': sum(bool(counter[word]) for counter in lineage_tokens.values())}
               for word in sorted({word for counter in lineage_tokens.values() for word in counter})}
    dump(OUT / 'male_di_contexts.json', {
        'verified_contexts': contexts, 'threshold_sensitivity': threshold_summary, 'lineage_support': support,
        'naive_male_elder_false_contexts': naive, 'verified_male_elder_tokens': 0,
        'male_elder_collocation_status': 'undefined: zero verified tokens',
        'protocol': {'qhchina': '0.2.7', 'window': [-5, 5], 'clause_local': True, 'stopwords': stops,
                     'stopwords_sha256': sha(Path(__file__).with_name('stopwords_classical.txt').read_bytes()),
                     'p_test': 'one-sided Fisher greater', 'adjustment': 'BH within target/min-count family',
                     'numerical_repair': 'qhchina 0.2.7 upper-tail cancellation can produce zero p; exact SciPy Fisher + BH recomputed from identical integer contingency tables, preserving package values.',
                     'historical_total_tokens': total_tokens, 'verified_target_tokens': dict(target_counts),
                     'background': 'all historical token sentences; invalid target tokens masked, positions retained',
                     'commentary': 'excluded from corpus; sixth verified example separately tokenized'},
        'sparsity_caveat': 'Five main-text observations represent two archetypes; three Himiko passages are intertextually dependent.'})
    return {'threshold_sensitivity': threshold_summary, 'female_collocate_rows': len(female),
            'female_fdr05_rows': int(female['significant_fdr05'].sum()),
            'top_ten': female[female['significant_fdr05']].head(10).to_dict('records')}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--audit-only', action='store_true')
    arguments = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    print('Loading cleaned corpus', flush=True)
    metadata, by_path, cleaned_hits, counts, exposures, totals = load_cleaned()
    print('Scanning every immutable raw file', flush=True)
    raw_records, raw_exposures, inventory = raw_audit(metadata, by_path, cleaned_hits, counts)
    print('Auditing all original token shards', flush=True)
    corpus, token_scan = audit_tokens(cleaned_hits, raw_records, counts)
    selected = [record for record in raw_records if record['term'] not in ['女兄', '女弟']]
    payload = {'raw_occurrences': selected, 'cleaned_occurrences': [hit for hit in cleaned_hits if hit['term'] not in ['女兄', '女弟']],
               'raw_inventory': inventory, 'token_scan': token_scan,
               'zero_hit_terms': [term for term in AUDIT_TERMS if not any(record['term'] == term for record in raw_records)],
               'offset_contract': 'zero-based Unicode code points; SHA256 immutable original bytes; raw_role separates parallel sources/modern targets'}
    dump(OUT / 'exhaustive_male_and_compound_audit.json', payload)
    write_csv('exhaustive_male_and_compound_audit.csv', selected)
    for term, stem in [('女兄', 'nv_xiong_exhaustive_audit'), ('女弟', 'nv_di_boundary_audit')]:
        records = [record for record in raw_records if record['term'] == term]
        cleaned = [hit for hit in cleaned_hits if hit['term'] == term]
        dump(OUT / (stem + '.json'), {'term': term, 'raw_occurrences': records, 'cleaned_occurrences': cleaned,
                                     'historical_boundary_coverage': '100% context-verified with explicit per-hit classifications',
                                     'anchor_gender_coverage': '100% historical 女兄; 女弟 not exhaustively gender-identified'})
        write_csv(stem + '.csv', records)
    suspicious = [hit for hit in cleaned_hits if hit['term'] == '女弟' and hit['composition_period'] != PERIODS[5] and
                  (not hit['is_true_kinship'] or '女弟子' in hit['cleaned_context'])]
    dump(OUT / 'nv_di_suspicious_contexts.json', suspicious)
    for hit in suspicious:
        print('BOUNDARY', hit['historical_ordinal'], hit['classification'], hit['cleaned_context'], flush=True)
    write_csv('markedness_matrix.csv', matrix_rows(counts, exposures, raw_exposures))
    summary = calculate_statistics(cleaned_hits, raw_records, totals)
    parallel = parallel_audit()
    summary['parallel'] = {key: parallel[key] for key in ['pair_count', 'source_sentence_denominators', 'raw_source_sentence_denominators', 'method']}
    summary['audit_record_counts'] = {'all_raw_files': len(inventory), 'all_raw_occurrences': len(raw_records), 'all_cleaned_occurrences': len(cleaned_hits)}
    summary['versions'] = {name: importlib.metadata.version(name) for name in ['scipy', 'pandas', 'numpy', 'qhchina']}
    if not arguments.audit_only:
        print('Running qhchina verified-target collocations', flush=True)
        summary['collocations'] = collocations(corpus, cleaned_hits, raw_records)
    summary['script_sha256'] = sha(Path(__file__).read_bytes())
    dump(OUT / 'summary_statistics.json', summary)
    print(json.dumps(summary, ensure_ascii=False, allow_nan=False, indent=2), flush=True)


if __name__ == '__main__':
    main()
