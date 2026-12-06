"""Publication-quality figures using isolated prefix-contrast audit outputs."""
import importlib.util
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap, LogNorm
import numpy as np
import pandas as pd
from PIL import Image
from common import ROOT, RESULTS, FIGURES, PERIODS, GENRES, dump, sha

OUT = RESULTS / 'prefix_contrast'
COLORS = ['#0072B2', '#D55E00', '#009E73', '#CC79A7', '#E69F00', '#56B4E9', '#555555']
LABELS = ['P1\nPre-Qin–Han', 'P2\nWei–Jin / N–S', 'P3\nSui–Tang', 'P4\nSong–Yuan', 'P5\nMing–Qing', 'P6\nModern translations']
GSHORT = ['Classics / ritual', 'Official histories', 'Biji / anecdotes', 'Vernacular / yulu', 'Modern translations']
GLOSS = {
    '同产': 'same mother', '同母': 'same mother', '妻': 'wife', '女': 'woman / daughter',
    '嫁': 'marry out', '娶': 'take a wife', '姊': 'elder sister', '妹': 'younger sister',
    '兄': 'elder brother', '弟': 'younger brother', '父': 'father', '母': 'mother',
    '子': 'child / son', '妇': 'woman / wife', '妾': 'concubine', '姑': 'paternal aunt',
    '夫': 'husband', '嫂': 'brother’s wife', '甥': 'nephew', '舅': 'maternal uncle',
    '亲': 'kin / close', '长': 'elder / senior', '少': 'younger', '女兄': 'elder sister',
    '女弟': 'younger sister', '兄弟': 'brothers / siblings', '姊妹': 'sisters', '姐妹': 'sisters',
    '宗': 'lineage', '族': 'clan', '婚': 'marriage', '姻': 'marital connection',
    '适': 'marry / go to', '生': 'give birth / born', '男': 'male / son',
    '公主': 'princess', '皇后': 'empress', '皇帝': 'emperor', '王': 'king / prince',
    '夫人': 'lady / wife', '娣': 'younger sister / co-wife', '媵': 'accompanying bride',
    '园': 'Yuan (Li Yuan)', '园中': 'in the garden', '妊': 'pregnant',
    '扬古': 'Buyanggu [name fragment]', '昂纳': 'Ang + offered [boundary]',
    '李夫人': 'Lady Li', '妻之': 'his wife / marry him', '归': 'marry / return',
}


def setup():
    font = ROOT / 'assets/fonts/NotoSerifCJKsc-Regular.otf'
    if font.exists():
        font_manager.fontManager.addfont(str(font))
    available = {entry.name for entry in font_manager.fontManager.ttflist}
    assert 'Noto Serif CJK SC' in available
    plt.rcParams.update({'font.family': ['Noto Serif CJK SC', 'DejaVu Serif'], 'font.size': 10,
                         'axes.titlesize': 12, 'axes.labelsize': 10, 'axes.spines.top': False,
                         'axes.spines.right': False, 'axes.linewidth': .6, 'xtick.labelsize': 9,
                         'ytick.labelsize': 9, 'legend.frameon': False, 'pdf.fonttype': 42, 'savefig.dpi': 300})


def save(figure, name):
    paths = []
    for extension in ['png', 'pdf']:
        destination = FIGURES / (name + '.' + extension)
        figure.savefig(destination, dpi=300, bbox_inches='tight', facecolor='white')
        paths.append(destination)
    plt.close(figure)
    with Image.open(paths[0]) as image:
        dimensions = list(image.size)
    return {'name': name, 'paths': [str(path.relative_to(ROOT)) for path in paths],
            'png_dimensions': dimensions, 'png_dpi': 300, 'sha256': {path.suffix: sha(path.read_bytes()) for path in paths}}


def figure_one(matrix, summary):
    figure, axes = plt.subplots(2, 1, figsize=(12, 10.2), layout='constrained', gridspec_kw={'height_ratios': [1.15, 1]})
    axis = axes[0]
    terms = ['女弟', '女兄', '女兄弟', '男弟', '男兄', '男兄弟']
    descriptions = ['younger sister', 'elder sister', 'sisters', 'younger brother', 'elder brother', 'brothers']
    raw = [summary['raw_historical_counts'].get(term, 0) for term in terms]
    verified = [summary['verified_main_text_counts'].get(term, 0) for term in terms]
    positions = np.arange(len(terms))
    axis.barh(positions - .17, raw, .30, label='Raw historical substring', color=COLORS[5], alpha=.9)
    axis.barh(positions + .17, verified, .30, label='Verified main-text lexeme', color=COLORS[0])
    for position, raw_count, true_count in zip(positions, raw, verified):
        axis.text(raw_count + 2, position - .17, str(raw_count), va='center', fontsize=9)
        axis.text(true_count + 2, position + .17, str(true_count), va='center', fontsize=9)
    notes = [
        '11 disciple/performer + 7 boundary; 5 notes excluded',
        '5 plural + 1 boundary removed; 3 metalinguistic kept',
        '1 daughter + brothers boundary removed',
        '1 boundary removed; 1 Pei note excluded',
        '夷男 + 兄子: 1 name boundary, 0 true',
        'Absent in every raw/cleaned/tokenized layer',
    ]
    for position, note in zip(positions, notes):
        axis.text(285, position, note, va='center', fontsize=8.7, color=COLORS[6])
    axis.set_yticks(positions, [term + '  ' + gloss for term, gloss in zip(terms, descriptions)])
    axis.invert_yaxis()
    axis.set_xlim(0, 540)
    axis.set_xticks([0, 50, 100, 150, 200, 250])
    axis.set_xlabel('Occurrences; historical main-text exposure = 37,144,775 CJK characters')
    axis.set_title('(a) Raw counts are not verified kinship counts', loc='left', pad=35)
    axis.legend(loc='lower left', bbox_to_anchor=(0, 1.015), ncol=2)
    axis.grid(axis='x', alpha=.12)
    axis.set_axisbelow(True)
    axis = axes[1]
    subset = matrix[(matrix.stage == 'verified_true_kinship') & (matrix.dimension == 'composition_period')]
    for term, color, offset in zip(['女弟', '女兄', '男弟'], COLORS[:3], [-.10, 0, .10]):
        rows = subset[subset.term == term].set_index('period').reindex(PERIODS)
        values = rows.per_100k.to_numpy(float)
        errors = np.vstack([values - rows.ci_low.to_numpy(float), rows.ci_high.to_numpy(float) - values])
        axis.errorbar(np.arange(6) + offset, values, yerr=errors, fmt='o-', ms=4.5, capsize=3,
                      linewidth=1.4, color=color, label=term)
    axis.set_xticks(np.arange(6), LABELS)
    axis.set_ylim(bottom=0)
    axis.set_ylabel('Verified occurrences / 100,000 CJK')
    axis.set_title('(b) Composition-period frequencies and exact 95% Garwood intervals', loc='left', pad=12)
    axis.legend(loc='upper right', ncol=3)
    axis.grid(axis='y', alpha=.15)
    axis.axvline(4.5, ls=':', color=COLORS[6], alpha=.5)
    figure.get_layout_engine().set(h_pad=.2)
    return save(figure, 'contrast_fig1_markedness_matrix')


def figure_two(matrix, parallel):
    figure, axes = plt.subplots(2, 1, figsize=(12.6, 12.4), layout='constrained', gridspec_kw={'height_ratios': [1.25, 1]})
    axis = axes[0]
    values = np.zeros((10, 6))
    present = np.zeros_like(values, dtype=bool)
    labels = []
    for family_index, (stage, terms, family_label) in enumerate([
        ('verified_true_kinship', ['女兄', '女弟'], 'Verified 女兄+女弟'),
        ('cleaned_main_text', ['姊', '姐', '妹'], 'Dedicated 姊+姐+妹')]):
        for genre_index, genre in enumerate(GENRES):
            row_index = family_index * 5 + genre_index
            labels.append(family_label + ' | ' + GSHORT[genre_index])
            for period_index, period in enumerate(PERIODS):
                cell = matrix[(matrix.stage == stage) & (matrix.dimension == 'composition_period_x_genre') &
                              (matrix.genre == genre) & (matrix.period == period) & matrix.term.isin(terms)]
                if len(cell):
                    present[row_index, period_index] = True
                    values[row_index, period_index] = cell['count'].sum() / cell.denominator_cjk.iloc[0] * 1e5
    cmap = LinearSegmentedColormap.from_list('okabe_blue', ['#f4f8fb', COLORS[5], COLORS[0]])
    cmap.set_bad('#eeeeee')
    displayed = np.ma.masked_where(~present, np.maximum(values, .01))
    image = axis.imshow(displayed, cmap=cmap, norm=LogNorm(vmin=.01, vmax=max(100, values.max())), aspect='auto')
    for row in range(10):
        for column in range(6):
            value = values[row, column]
            text = '—' if not present[row, column] else f'{value:.2f}' if value < 1 else f'{value:.1f}'
            if row == 1 and column < 3:
                text += '\n男弟 n=' + str([2, 1, 2][column])
            axis.text(column, row, text, ha='center', va='center', fontsize=8.3,
                      color='white' if value > 10 else '#222222')
    axis.axhline(4.5, color='white', lw=3)
    axis.set_yticks(range(10), labels, fontsize=9)
    axis.set_xticks(range(6), LABELS)
    axis.set_title('(a) Genre and period: prefix lexemes versus dedicated sister terms', loc='left', pad=15)
    figure.colorbar(image, ax=axis, pad=.015, fraction=.025, label='Occurrences / 100,000 CJK (log color)')
    axis = axes[1]
    terms = ['男弟', '女兄', '女弟', '姊', '妹', '兄弟']
    categories = ['elder_sister', 'younger_sister', 'sisters', 'brothers', 'retained_prefix']
    cells = pd.DataFrame(parallel['cells'])
    values = np.array([[float(cells[(cells.classical_term == term) & (cells.modern_category == category)].fraction_of_source_sentences.iloc[0]) * 100
                        for category in categories] for term in terms])
    image = axis.imshow(values, cmap=LinearSegmentedColormap.from_list('okabe_orange', ['#fffaf3', COLORS[4], COLORS[1]]), vmin=0, vmax=100, aspect='auto')
    for row in range(len(terms)):
        for column in range(len(categories)):
            axis.text(column, row, f'{values[row, column]:.1f}%', ha='center', va='center', fontsize=10,
                      color='white' if values[row, column] > 65 else '#222222')
    labels = []
    for term in terms:
        raw = parallel['raw_source_sentence_denominators'].get(term, 0)
        verified = parallel['source_sentence_denominators'].get(term, 0)
        labels.append(f'{term} (n={verified})' if raw == verified else f'{term} (raw {raw} → verified {verified})')
    axis.set_yticks(range(6), labels)
    axis.set_xticks(range(5), ['Elder sister', 'Younger sister', 'Sisters', 'Brothers', 'Retained prefix'])
    axis.set_title('(b) Classical–modern aligned sentences: 809,138 pairs', loc='left', pad=15)
    axis.set_xlabel('Sentence-level rendering-category cooccurrence; nonexclusive, not lexical word alignment', labelpad=12)
    figure.colorbar(image, ax=axis, pad=.015, fraction=.025, label='Source sentences (%)')
    figure.get_layout_engine().set(h_pad=.25)
    return save(figure, 'contrast_fig2_genre_and_parallel')


def figure_three(summary):
    collocates = pd.read_csv(OUT / 'collocations_verified_female_prefix.csv')
    top = collocates[collocates.p_adj < .05].sort_values('log_dice', ascending=False).head(10).iloc[::-1]
    source = importlib.util.spec_from_file_location('original_figure_style', Path(__file__).with_name('05_generate_figures.py'))
    original = importlib.util.module_from_spec(source)
    source.loader.exec_module(original)
    glosses = original.GLOSS | GLOSS
    missing = [word for word in top.collocate if word not in glosses]
    assert not missing, 'Missing manually verified glosses: ' + repr(missing)
    figure, axes = plt.subplots(1, 2, figsize=(17.2, 8.0), layout='constrained', gridspec_kw={'width_ratios': [1, 1.7]})
    axis = axes[0]
    positions = np.arange(len(top))
    axis.barh(positions, top.log_dice, color=COLORS[0], alpha=.82, height=.64)
    axis.set_yticks(positions, [word + '  ' + glosses[word] for word in top.collocate], fontsize=9)
    axis.set_xlabel('logDice (blue bars)')
    axis.set_title('(a) Verified 女兄/女弟: top ten collocates', loc='left', pad=38)
    axis.grid(axis='x', alpha=.15)
    axis.set_axisbelow(True)
    twin = axis.twiny()
    twin.scatter(top.signed_g2, positions, marker='D', color=COLORS[1], s=35, edgecolors='white', linewidths=.5, zorder=3)
    twin.set_xlabel('Signed G² (orange diamonds)', labelpad=9)
    twin.spines['top'].set_visible(True)
    axis.text(0, -.12, '±5 tokens; 57 stopwords; count ≥ 3; one-sided Fisher + BH FDR < .05',
              transform=axis.transAxes, fontsize=8.4, va='top', wrap=True)
    axis = axes[1]
    axis.set_xlim(-.2, 5.3)
    axis.set_ylim(-.95, 7.0)
    axis.axis('off')
    axis.set_title('(b) Six verified 男弟 passages, three female-anchor archetypes', loc='left', pad=20)
    bands = [(0, 1.65, 'P1  Pre-Qin–Han'), (1.7, 3.15, 'P2  Wei–Jin / N–S'), (3.2, 5.1, 'P3  Sui–Tang')]
    for left, right, label in bands:
        axis.fill_between([left, right], [1.65, 1.65], [6.7, 6.7], color=COLORS[0], alpha=.04)
        axis.text((left + right) / 2, 6.7, label, ha='center', fontsize=9, color=COLORS[6])
    groups = [
        (5.6, 'Wei Zifu  卫子夫', [(0.35, '史记\nShiji'), (1.28, '前汉书\nQian Hanshu')], COLORS[0]),
        (4.15, "Zhao E’qin  赵娥亲", [(2.33, '三国志 裴注\nSanguozhi · Pei note')], COLORS[3]),
        (2.65, 'Queen Himiko  卑弥呼', [(2.13, '三国志\nSanguozhi'), (3.65, '梁书\nLiangshu'), (4.72, '隋书\nSuishu')], COLORS[2]),
    ]
    for height, label, nodes, color in groups:
        axis.text(.1, height + .45, label, fontsize=11, color=color, fontweight='bold')
        for left, right in zip(nodes, nodes[1:]):
            axis.annotate('', xy=(right[0] - .09, height), xytext=(left[0] + .09, height),
                          arrowprops={'arrowstyle': '->', 'lw': 1.5, 'color': color})
        for position, title in nodes:
            axis.scatter(position, height, s=82, color=color, edgecolor='white', zorder=3)
            axis.text(position, height - .23, title, ha='center', va='top', fontsize=9)
    axis.text(.1, 1.35, 'Excluded cross-boundary strings (not kinship lexemes)', color=COLORS[1], fontsize=10, fontweight='bold')
    exclusions = [
        ('旧唐书', '夷男 + 兄子咄摩支', '男兄'),
        ('红楼梦', '孙男 + 弟女', '男弟'),
        ('资治通鉴 · modern target', '路惠男 + 弟弟', '男弟'),
    ]
    for height, (title, phrase, term) in zip([.95, .53, .11], exclusions):
        axis.scatter(.13, height, marker='x', s=35, color=COLORS[1])
        axis.text(.3, height, title + '   ' + phrase + '   [' + term + ']', va='center', fontsize=9)
    anchor = summary['anchor_fisher']
    axis.text(.1, -.45, 'All 6 男弟 anchors: female. Main text = 5; Pei commentary = 1.\n'
              + '女兄 sexed egos: 5 female / 23 male; 3 general/unclear excluded.\n'
              + f"Exact two-sided anchor Fisher p = {anchor['p_value_two_sided']:.4g}; copying limits independence.",
              fontsize=8.5, va='top', color=COLORS[6])
    figure.get_layout_engine().set(w_pad=.12, h_pad=.18)
    receipt = save(figure, 'contrast_fig3_collocation_and_anchors')
    dump(OUT / 'figure_collocate_gloss_audit.json', [{'token': word, 'english_gloss': glosses[word],
                                                    'evidence': 'inherited inspected 05 glossary plus context-checked contrast glossary'} for word in top.collocate])
    return receipt


def validate_audits(summary):
    from scipy.stats import false_discovery_control
    audit_names = ['exhaustive_male_and_compound_audit', 'nv_xiong_exhaustive_audit', 'nv_di_boundary_audit']
    raw_records, cleaned_records = [], []
    for name in audit_names:
        payload = json.loads((OUT / (name + '.json')).read_text(encoding='utf-8'))
        raw_records.extend(payload['raw_occurrences'])
        cleaned_records.extend(payload['cleaned_occurrences'])
    required = ['raw_path', 'sha256', 'work_title', 'chapter_title', 'composition_period', 'subject_period', 'genre',
                'raw_offset', 'verbatim_context', 'in_bracketed_commentary', 'in_cleaned_main_text',
                'tokenized_as_single_token', 'is_true_kinship', 'classification', 'anchor_gender', 'intertextual_lineage']
    cache = {}
    identities = set()
    for record in raw_records:
        assert all(key in record for key in required)
        relative = record['raw_path']
        if relative not in cache:
            content = (ROOT / relative).read_bytes()
            cache[relative] = (content.decode('utf-8-sig'), sha(content))
        raw, digest = cache[relative]
        assert digest == record['sha256']
        offset, term = record['raw_offset'], record['term']
        assert raw[offset:offset + len(term)] == term
        assert raw[max(0, offset - 60):offset + len(term) + 60] == record['verbatim_context']
        identity = (relative, term, offset)
        assert identity not in identities
        identities.add(identity)
    for path in OUT.glob('*.csv'):
        frame = pd.read_csv(path, keep_default_na=False)
        numeric = frame.select_dtypes(include='number')
        assert np.isfinite(numeric.to_numpy(float)).all(), path
    for name in ['collocations_verified_female_prefix.csv', 'collocations_male_di_sparsity.csv']:
        table = pd.read_csv(OUT / name)
        groups = table.groupby('min_count') if 'min_count' in table else [(3, table)]
        for minimum, group in groups:
            assert (group.p_value > 0).all()
            adjusted = false_discovery_control(group.p_value.to_numpy(float), method='bh')
            assert np.allclose(adjusted, group.adjusted_p_value, rtol=1e-10, atol=1e-15)
    assert summary['script_sha256'] == sha(Path(__file__).with_name('06_male_female_prefix_contrast.py').read_bytes())
    return {'raw_occurrences_rechecked': len(raw_records), 'cleaned_occurrences': len(cleaned_records),
            'distinct_raw_files_sha256_rechecked': len(cache), 'required_provenance_fields': required,
            'csv_nonfinite_numeric_values': 0, 'canonical_collocation_zero_p_values': 0,
            'bh_recomputation': 'passed', 'audit_script_identity': 'passed'}


def main():
    setup()
    matrix = pd.read_csv(OUT / 'markedness_matrix.csv', keep_default_na=False)
    summary = json.loads((OUT / 'summary_statistics.json').read_text(encoding='utf-8'))
    parallel = json.loads((OUT / 'parallel_translation_contrast.json').read_text(encoding='utf-8'))
    for column in ['count', 'denominator_cjk', 'per_100k', 'ci_low', 'ci_high']:
        assert np.isfinite(matrix[column].to_numpy(float)).all(), column
    outputs = [figure_one(matrix, summary), figure_two(matrix, parallel), figure_three(summary)]
    audit_validation = validate_audits(summary)
    dump(OUT / 'figure_validation.json', {'figures': outputs, 'missing_glosses': [], 'nonfinite_numeric_values': 0,
                                         'audit_validation': audit_validation,
                                         'script_sha256': sha(Path(__file__).read_bytes()),
                                         'font': 'Noto Serif CJK SC + DejaVu Serif', 'palette': COLORS})
    print(json.dumps(outputs, indent=2))


if __name__ == '__main__':
    main()
