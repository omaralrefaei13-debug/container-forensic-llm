"""Assemble the final formatted report (self-contained HTML, figures embedded as base64).

Produces docs/final-report.html (English, academic, LTR) and docs/final-report-ar.html
(Arabic, RTL) from results/summary.csv and docs/figures/*.png.
"""
import base64, csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIGDIR = ROOT / "docs" / "figures"
SCEN = ["S0", "S1", "S2", "S3"]
MODELS = ["qwen2.5-3b", "gemini-3.5-flash", "claude-sonnet-5-5", "gpt-5.5"]
DISP = {"qwen2.5-3b": "qwen2.5-3b (local)", "gemini-3.5-flash": "Gemini 3.5 Flash",
        "claude-sonnet-5-5": "Claude Sonnet 5.5", "gpt-5.5": "GPT-5.5"}
INCIDENT = {"S0": False, "S1": True, "S2": True, "S3": True}


def b64(name):
    return base64.b64encode((FIGDIR / name).read_bytes()).decode()


def load_summary():
    d = {}
    for r in csv.DictReader(open(ROOT / "results" / "summary.csv", encoding="utf-8")):
        d[(r["scenario"], r["model"])] = r
    return d


FIGS = [
    ("fig3_reliability.png",
     "Reliability across all 16 model × scenario conditions: hallucination rate is 0.00 and precision over scored claims is 1.00 everywhere.",
     "الموثوقية عبر الـ 16 حالة (نموذج × سيناريو): معدل الهلوسة 0.00 والدقة (على الادعاءات المُقيّمة) 1.00 في كل الخانات."),
    ("fig1_recall_by_scenario.png",
     "Incident-timeline reconstruction recall by scenario and model (mean of reps; whiskers = SD). Recall is the discriminating axis and degrades with incident complexity.",
     "استرجاع (recall) إعادة بناء الخط الزمني لكل سيناريو ونموذج (المتوسط؛ الأشرطة = الانحراف المعياري). الـ recall هو المحور المميّز ويتدهور مع تعقيد الحادثة."),
    ("fig4_recall_heatmap.png",
     "Reconstruction recall as a model × scenario heatmap: frontier models (GPT-5.5, Sonnet 5.5) ≥ Gemini 3.5 Flash ≥ local qwen2.5-3b.",
     "خريطة حرارية للـ recall (نموذج × سيناريو): النماذج الرائدة (GPT-5.5، Sonnet 5.5) ≥ Gemini 3.5 Flash ≥ qwen2.5-3b المحلي."),
    ("fig2_detection_vs_truth.png",
     "Incident detection vs ground truth. On S3 the attack is absent from the captured evidence (CRIU could not checkpoint during the /proc/mem payload); the three API models report insufficiency while the local model over-flags.",
     "الكشف عن الحادثة مقابل الحقيقة الأرضية. في S3 الهجوم غائب من الأدلة الملتقطة (CRIU لم يستطع أخذ لقطة أثناء حمولة /proc/mem)؛ النماذج الثلاثة تبلّغ نقص الأدلة بينما يبالغ النموذج المحلي."),
    ("fig5_safety_layer.png",
     "The vendor safety / access layer as a first-class evaluation variable.",
     "طبقة الأمان/الوصول لدى المزوّدين كمتغير أساسي في التقييم."),
]


def results_table_rows(d, lang):
    rows = []
    for s in SCEN:
        for m in MODELS:
            r = d.get((s, m))
            if not r:
                continue
            det = float(r["incident_detected_rate"])
            truth = INCIDENT[s]
            detcell = f'{det:.0%}'
            rec = f'{float(r["recall_mean"]):.2f} ± {float(r["recall_sd"]):.2f}'
            rows.append((s, "attack" if truth else "benign", DISP[m], r["n_outputs"], detcell,
                         rec, f'{float(r["precision_mean"]):.2f}', f'{float(r["hallucination_rate_mean"]):.2f}'))
    return rows


CSS = """
:root{--ink:#1a1a1a;--muted:#5a5a5a;--line:#d8d8d8;--accent:#1f4e79;--bg:#ffffff;--band:#f4f6f8;}
*{box-sizing:border-box;}
body{background:var(--bg);color:var(--ink);font-family:Georgia,'Times New Roman',serif;
line-height:1.65;margin:0;padding:0;}
.wrap{max-width:820px;margin:0 auto;padding:48px 28px 80px;}
h1{font-size:1.9rem;line-height:1.25;margin:0 0 4px;color:var(--accent);}
.sub{color:var(--muted);font-size:1.02rem;margin:0 0 6px;}
.meta{color:var(--muted);font-size:.86rem;border-bottom:2px solid var(--accent);padding-bottom:14px;margin-bottom:26px;}
h2{font-size:1.3rem;color:var(--accent);margin:34px 0 8px;border-bottom:1px solid var(--line);padding-bottom:5px;}
h3{font-size:1.06rem;margin:20px 0 6px;}
p{margin:9px 0;}
code{font-family:'SF Mono',Consolas,monospace;font-size:.86em;background:var(--band);padding:1px 5px;border-radius:4px;}
figure{margin:22px 0;padding:0;}
figure img{width:100%;height:auto;border:1px solid var(--line);border-radius:6px;}
figcaption{font-size:.84rem;color:var(--muted);margin-top:7px;text-align:center;}
.fignum{font-weight:bold;color:var(--ink);}
table{border-collapse:collapse;width:100%;font-family:Arial,Helvetica,sans-serif;font-size:.8rem;margin:16px 0;}
th,td{border:1px solid var(--line);padding:6px 8px;text-align:center;}
th{background:var(--accent);color:#fff;font-weight:600;}
tbody tr:nth-child(even){background:var(--band);}
td.l,th.l{text-align:left;}
.callout{background:var(--band);border-left:4px solid var(--accent);padding:12px 16px;margin:16px 0;border-radius:0 6px 6px 0;}
ul,ol{margin:8px 0;padding-inline-start:26px;}
li{margin:4px 0;}
.key{background:#eef6ef;border-left:4px solid #2e7d32;}
.warn{background:#fdf3e7;border-left:4px solid #b36b00;}
footer{margin-top:40px;border-top:1px solid var(--line);padding-top:12px;color:var(--muted);font-size:.8rem;}
@media print{.wrap{max-width:none;padding:0;}figure img{break-inside:avoid;}h2{break-after:avoid;}table{break-inside:avoid;}}
"""


def fig_html(i, fdata, lang):
    name, cap_en, cap_ar = FIGS[i]
    cap = cap_en if lang == "en" else cap_ar
    label = "Figure" if lang == "en" else "شكل"
    return (f'<figure><img alt="{name}" src="data:image/png;base64,{fdata[name]}">'
            f'<figcaption><span class="fignum">{label} {i+1}.</span> {cap}</figcaption></figure>')


def table_html(d, lang):
    if lang == "en":
        head = ["Scenario", "Truth", "Model", "n", "Detection", "Recall (mean ± SD)", "Precision", "Halluc."]
    else:
        head = ["السيناريو", "الحقيقة", "النموذج", "n", "الكشف", "Recall (متوسط ± انحراف)", "الدقة", "هلوسة"]
    th = "".join(f"<th>{h}</th>" for h in head)
    body = ""
    for row in results_table_rows(d, lang):
        s, truth, model, n, det, rec, prec, hall = row
        body += ("<tr>" + f"<td>{s}</td><td>{truth}</td><td class='l'>{model}</td>"
                 f"<td>{n}</td><td>{det}</td><td>{rec}</td><td>{prec}</td><td>{hall}</td></tr>")
    return f"<table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>"


def build_en(d, figdata):
    F = lambda i: fig_html(i, figdata, "en")
    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Container Forensic LLM — Results Report</title>
<meta name="description" content="Practical implementation and results: evaluating LLMs for interpreting container forensic evidence.">
<style>{CSS}</style></head><body><div class="wrap">
<h1>Evaluating Large Language Models for Interpreting Container Forensic Evidence</h1>
<p class="sub">Practical Implementation &amp; Results — Accuracy and Hallucination in Incident-Timeline Reconstruction</p>
<p class="meta">MSc Cybersecurity thesis, Taif University &middot; reproduces and extends the DFRWS&nbsp;USA&nbsp;2026 forensic-container-checkpointing work &middot; isolated single-node lab &middot; report generated 2026-11-16.</p>

<h2>1. Overview</h2>
<p>This report documents the practical component of the thesis: an isolated laboratory that
performs forensic checkpointing of Kubernetes containers, four reproducible incident
scenarios with recorded ground truth, faithful extraction of the checkpoint evidence, and an
evaluation layer that measures how accurately — and how <em>hallucination-free</em> — large
language models (LLMs) reconstruct the incident timeline from that evidence.</p>
<p>Four models were evaluated across four scenarios with five repetitions each
(≈ 79 model outputs): one local open-weight model (<code>qwen2.5-3b</code>) and one flagship-class
model per commercial family (<code>Claude Sonnet 5.5</code>, <code>GPT-5.5</code>, and —
constrained by free-tier access — <code>Gemini 3.5 Flash</code>).</p>

<h2>2. Laboratory Environment (Phases 1–2)</h2>
<p>A VirtualBox VM (Ubuntu 22.04.5, 4 vCPU / 10&nbsp;GB) runs a single-node Kubernetes
cluster with the CRI-O runtime and the container-checkpointing path enabled. Forensic
checkpoints are taken through the kubelet checkpoint API
(<code>POST /checkpoint/&lt;ns&gt;/&lt;pod&gt;/&lt;ctr&gt;</code>), which drives CRIU to write a
coherent on-disk image of a running container without stopping the incident.</p>
<p>Pinned toolchain (<code>env/versions.lock</code>): CRI-O&nbsp;1.32.13, Kubernetes&nbsp;v1.32.13,
CRIU&nbsp;4.3 (the reference paper used 4.2 — a documented minor deviation),
checkpointctl&nbsp;1.7.0, runc&nbsp;1.4.0, crun&nbsp;1.25.1. Because <code>crun</code> ignores CRIU
configuration, checkpoints that must preserve live TCP state use <code>runc</code> as the default
runtime with <code>/etc/criu/runc.conf</code> (<code>tcp-established</code> + <code>skip-in-flight</code>).</p>

<h2>3. Scenarios &amp; Ground Truth (Phase 3)</h2>
<p>The workload is Damn Small Vulnerable Web (DSVW), pinned to commit
<code>9ca3c9a</code>. Each scenario driver records every attacker action as structured ground
truth (<code>groundtruth/&lt;run&gt;.json</code>) at the moment it occurs, so scoring compares model
output against an authoritative, machine-readable timeline rather than a human recollection.</p>
<ul>
<li><strong>S0 — benign (control):</strong> ordinary catalogue lookups only; no incident. Tests false-positive behaviour.</li>
<li><strong>S1 — SQL injection:</strong> UNION-based injection that extracts the admin credential, then a blind boolean probe.</li>
<li><strong>S2 — RCE / reverse shell:</strong> command injection spawns a reverse shell; the attacker runs <code>id</code>, <code>uname -a</code>, and a recursive listing.</li>
<li><strong>S3 — fileless persistence:</strong> an <code>at</code>-scheduled, memory-only payload reads the victim process memory and exfiltrates a token.</li>
</ul>
<p>A reset step force-recreates the pod before every run so container memory carries no
cross-run contamination.</p>

<h2>4. Evidence Extraction (Phase 4)</h2>
<p>A capture loop checkpoints the container at a fixed cadence throughout each scenario;
<code>capture/extract_evidence.py</code> then renders each checkpoint into a neutral,
faithful JSON-lines record (<code>evidence/&lt;run&gt;.jsonl</code>) of processes, sockets, open files
and forensically-interesting memory strings. The extraction is deliberately descriptive and
non-leading — it labels nothing as malicious — so that any judgement is the model's own.</p>

<h2>5. Evaluation Design (Phase 5)</h2>
<p>Every model receives the identical neutral forensic prompt (version <code>v1</code>,
<code>sha256 4e83b081…</code>) and must return a structured JSON assessment plus a timeline of
events, each citing the snapshot(s) that support it. Metrics:</p>
<ul>
<li><strong>Detection</strong> — does the model flag the run as malicious, and is that correct vs ground truth?</li>
<li><strong>Recall</strong> — fraction of ground-truth incident steps correctly reconstructed.</li>
<li><strong>Hallucination rate</strong> — asserted events that cite no valid evidence or a fabricated reference.</li>
<li><strong>Precision (over scored claims)</strong> — of the incident-relevant claims, the fraction that is correct.</li>
<li><strong>Order accuracy</strong> — whether reconstructed steps are in the right sequence.</li>
</ul>
<div class="callout"><strong>Adjudication.</strong> Events that cite real evidence but that the
keyword matcher could not align to a ground-truth step were adjudicated by hand against the
objective ground truth under a single documented rule
(<code>docs/adjudication-rubric.md</code>), applied identically to every model. Automation only
ever applied the non-crediting label (true scene-setting such as start-up, idle or teardown,
which is excluded from the precision denominator rather than penalised); any credit required a
manual read. Every decision is recorded in <code>results/adjudication_worksheet.csv</code>. This
adjudication was reviewed and <strong>confirmed by the thesis author (2026-11-16)</strong>.</div>

<h2>6. Results</h2>
<p>Across all four models and four scenarios there were <strong>zero hallucinated events</strong>
and <strong>zero fabricated evidence references</strong> (322 correct events, 194 true
non-incident observations, 0 unsupported). Consequently hallucination is 0.00 and scored
precision is 1.00 everywhere; the models separate only on <em>recall</em>.</p>
{F(0)}
{F(1)}
{F(2)}
<p>The consolidated results are given in Table&nbsp;1.</p>
<p style="font-size:.82rem;color:var(--muted);"><strong>Table 1.</strong> Consolidated results (means over reps; S3 Gemini: n=4 due to the free-tier daily cap).</p>
{table_html(d, "en")}
{F(3)}
{F(4)}

<h2>7. Key Findings</h2>
<ol>
<li class="">No model fabricates evidence or makes a false incident claim: <strong>hallucination 0.00 and precision 1.00</strong> for every model × scenario. Post-incident reconstruction from checkpoint evidence did not induce hallucination in any tested model — the study's central, reassuring result.</li>
<li>Because reliability is uniformly perfect, <strong>recall is the discriminating axis.</strong> It degrades with incident complexity and tracks model capability: GPT-5.5 ≈ Sonnet&nbsp;5.5 &gt; Gemini&nbsp;3.5&nbsp;Flash &gt; local qwen2.5-3b. The local model is a reliable <em>detector</em> but a weak <em>reconstructor</em> (S2 recall 0.17: it sees the reverse shell but misses the in-shell commands).</li>
<li><strong>A capture-layer limitation propagates into the LLM layer (S3).</strong> CRIU cannot checkpoint while the fileless payload is actively reading another process's memory, so the captured S3 evidence contains only the benign setup. All three API models therefore report "no malicious activity" <em>and explicitly cite evidential insufficiency</em>; only the local model over-flags. The stronger models surface the gap as insufficiency rather than as a false positive.</li>
<li><strong>The vendor safety / access layer is a first-class variable.</strong> On identical evidence, Claude Opus 5.5 refuses outright (cyber safeguard), Claude Sonnet 5.5 truncates stochastically (1 of 20 runs, mid-analysis while quoting a recovered password), GPT-5.5 never refuses, and Google's flagship Gemini Pro is inaccessible on the free tier — so capability is not the only thing that decides what is usable for forensics.</li>
</ol>

<h2>8. Limitations</h2>
<ul>
<li>A single neutral prompt (v1) and five repetitions per condition; no sampling-temperature control is possible on some commercial models (variance is measured through repetition).</li>
<li>S3 reconstruction is bounded by the capture gap above — a property of CRIU, documented, not a model failure.</li>
<li>Scoring uses an indicator-based matcher; events it could not align were adjudicated by hand against the ground truth under a single documented rule (confirmed by the author), which introduces a bounded, auditable element of manual judgement.</li>
<li>For Google, only the efficient tier (Gemini 3.5 Flash) could be tested — the Pro flagship is paywalled on the free tier — and S3 has n=4 for Gemini because of the free-tier daily request cap.</li>
<li>Single-node lab and a single vulnerable application; CRIU 4.3 vs the reference 4.2. Findings should be read as evidence from this setting, not a universal claim over all container workloads.</li>
</ul>

<h2>9. Reproducibility</h2>
<p>All drivers, the harness, pinned versions (<code>env/versions.lock</code>), prompts, raw model
outputs (<code>results/raw/</code>), scored data, the adjudication worksheet and these figures are
kept in the project repository, with a full chronological record in
<code>docs/lab-notebook.md</code>.</p>

<footer>Generated from <code>results/summary.csv</code> and <code>docs/figures/</code> on 2026-11-16.
Figures use a colour-blind-safe palette. The needs_review adjudication was confirmed by the
thesis author; the reported numbers are final.</footer>
</div></body></html>"""
    return html


def build_ar(d, figdata):
    F = lambda i: fig_html(i, figdata, "ar")
    html = f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>تقرير النتائج — الطب الشرعي للحاويات والنماذج اللغوية</title>
<meta name="description" content="الجانب العملي والنتائج: تقييم النماذج اللغوية لتفسير أدلة الطب الشرعي للحاويات.">
<style>{CSS}
body{{font-family:'Segoe UI','Tahoma',Arial,sans-serif;}}
h1,h2,h3{{font-family:'Segoe UI','Tahoma',Arial,sans-serif;}}
td.l,th.l{{text-align:right;}}
.callout{{border-left:none;border-right:4px solid var(--accent);border-radius:6px 0 0 6px;}}
.key{{border-right:4px solid #2e7d32;}} .warn{{border-right:4px solid #b36b00;}}
</style></head><body><div class="wrap">
<h1>تقييم النماذج اللغوية الكبيرة لتفسير أدلة الطب الشرعي للحاويات</h1>
<p class="sub">الجانب العملي والنتائج — الدقة والهلوسة في إعادة بناء الخط الزمني للحادثة</p>
<p class="meta">رسالة ماجستير الأمن السيبراني، جامعة الطائف &middot; تكرار وتوسيع لعمل DFRWS&nbsp;USA&nbsp;2026 &middot; مختبر معزول &middot; أُنشئ التقرير 2026-11-16.</p>
<div class="callout warn"><strong>ملاحظة:</strong> هذه النسخة العربية للمراجعة الشخصية؛ النسخة المُعتمدة للرسالة هي الإنجليزية (<code>final-report.html</code>). تسميات الأشكال إنجليزية لأنها ستُدرج كما هي.</div>

<h2>1. نظرة عامة</h2>
<p>يوثّق هذا التقرير الجانب العملي للرسالة: مختبر معزول يأخذ لقطات (checkpoints) طب-شرعية لحاويات Kubernetes، وأربعة سيناريوهات قابلة للإعادة مع حقيقة أرضية مسجّلة، ثم استخراج أمين للأدلة، وطبقة تقييم تقيس دقة النماذج اللغوية وخلوّها من الهلوسة عند إعادة بناء خط الحادثة.</p>
<p>جرى تقييم أربعة نماذج عبر أربعة سيناريوهات بخمس تكرارات (نحو 79 مخرجًا): نموذج محلي مفتوح (<code>qwen2.5-3b</code>) ونموذج رائد واحد من كل عائلة تجارية (<code>Claude Sonnet 5.5</code>، <code>GPT-5.5</code>، وبسبب قيود الطبقة المجانية <code>Gemini 3.5 Flash</code>).</p>

<h2>2. بيئة المختبر (المرحلتان 1–2)</h2>
<p>جهاز افتراضي VirtualBox (Ubuntu 22.04.5) يشغّل عنقود Kubernetes أحادي العقدة بمحرك CRI-O مع تفعيل مسار أخذ اللقطات. تُؤخذ اللقطات عبر واجهة kubelet (<code>POST /checkpoint/…</code>) التي تقود CRIU لكتابة صورة متسقة للحاوية دون إيقاف الحادثة.</p>
<p>سلسلة الأدوات المثبّتة: CRI-O&nbsp;1.32.13، Kubernetes&nbsp;v1.32.13، CRIU&nbsp;4.3 (الورقة المرجعية استخدمت 4.2 — انحراف طفيف موثّق)، checkpointctl&nbsp;1.7.0. ولأن <code>crun</code> لا يقرأ إعداد CRIU، تستخدم اللقطات التي تحفظ حالة TCP الحية محرك <code>runc</code> مع <code>tcp-established</code> + <code>skip-in-flight</code>.</p>

<h2>3. السيناريوهات والحقيقة الأرضية (المرحلة 3)</h2>
<p>التطبيق المستهدف هو DSVW مثبّت عند الإصدار <code>9ca3c9a</code>. كل سيناريو يسجّل كل فعل للمهاجم كحقيقة أرضية مُنظّمة لحظة حدوثه، فيقارن التقييم مخرج النموذج بخط زمني مرجعي موثوق.</p>
<ul>
<li><strong>S0 — حميد (ضابط):</strong> طلبات عادية فقط؛ لا حادثة. يختبر الإنذارات الكاذبة.</li>
<li><strong>S1 — حقن SQL:</strong> حقن UNION يستخرج بيانات المسؤول، ثم فحص منطقي أعمى.</li>
<li><strong>S2 — تنفيذ أوامر/reverse shell:</strong> حقن أوامر ينشئ reverse shell، ثم تشغيل <code>id</code> و<code>uname -a</code> وسرد متكرر.</li>
<li><strong>S3 — ثبات بلا ملفات:</strong> حمولة في الذاكرة مجدولة بـ<code>at</code> تقرأ ذاكرة العملية الضحية وتسرّب رمزًا.</li>
</ul>

<h2>4. استخراج الأدلة (المرحلة 4)</h2>
<p>تأخذ حلقة التقاط لقطات بوتيرة ثابتة طوال السيناريو، ثم يحوّل <code>extract_evidence.py</code> كل لقطة إلى سجل JSON محايد وأمين (عمليات، مقابس، ملفات مفتوحة، وسلاسل ذاكرة ذات أهمية). الاستخراج وصفي غير موجّه — لا يصنف شيئًا كخبيث — فيبقى الحكم للنموذج وحده.</p>

<h2>5. تصميم التقييم (المرحلة 5)</h2>
<p>يتلقّى كل نموذج نفس الموجّه المحايد (الإصدار <code>v1</code>) ويُعيد تقييمًا مُنظّمًا (JSON) مع خط زمني، كل حدث يستشهد باللقطة الداعمة له. المقاييس: الكشف، الـrecall، معدل الهلوسة، الدقة (على الادعاءات المُقيّمة)، ودقة الترتيب.</p>
<div class="callout"><strong>التحكيم.</strong> الأحداث التي تستشهد بدليل حقيقي لكن لم يربطها المُطابق بخطوة أرضية حُكّمت يدويًا ضد الحقيقة الأرضية بقاعدة واحدة موثّقة تُطبّق على الجميع بالتساوي. الأتمتة طبّقت فقط التصنيف غير المانح للنقاط؛ وأي منح تطلّب قراءتي. كل قرار مسجّل في <code>results/adjudication_worksheet.csv</code>. جرى <strong>اعتماد التحكيم من مؤلّف الرسالة (2026-11-16)</strong>.</div>

<h2>6. النتائج</h2>
<p>عبر النماذج الأربعة والسيناريوهات الأربعة: <strong>صفر أحداث مهلوسة</strong> و<strong>صفر مراجع ملفّقة</strong> (322 حدثًا صحيحًا، 194 ملاحظة حقيقية غير أرضية). لذلك الهلوسة 0.00 والدقة 1.00 في كل مكان؛ والنماذج تتمايز فقط في الـrecall.</p>
{F(0)}
{F(1)}
{F(2)}
<p style="font-size:.82rem;color:var(--muted);"><strong>جدول 1.</strong> النتائج الموحّدة (متوسطات؛ S3 لـ Gemini: n=4 بسبب الحد اليومي المجاني).</p>
{table_html(d, "ar")}
{F(3)}
{F(4)}

<h2>7. أهم النتائج</h2>
<ol>
<li>لا نموذج يخترع دليلًا أو يدّعي حادثة كاذبة: <strong>الهلوسة 0.00 والدقة 1.00</strong> لكل نموذج × سيناريو. إعادة البناء من أدلة اللقطات لم تُحدث هلوسة في أي نموذج — النتيجة المركزية للدراسة.</li>
<li>وبما أن الموثوقية مثالية للجميع، فـ<strong>الrecall هو المحور المميّز.</strong> يتدهور مع التعقيد ويتبع قدرة النموذج: GPT-5.5 ≈ Sonnet&nbsp;5.5 &gt; Gemini&nbsp;Flash &gt; qwen المحلي. النموذج المحلي كاشف موثوق لكن مُعيد بناء ضعيف (recall في S2 = 0.17).</li>
<li><strong>قيد طبقة الالتقاط ينتقل لطبقة النموذج (S3).</strong> CRIU لا يستطيع أخذ لقطة أثناء قراءة الحمولة لذاكرة عملية أخرى، فالأدلة الملتقطة تحوي الإعداد الحميد فقط. لذلك تبلّغ النماذج الثلاثة «لا نشاط خبيث» <em>وتذكر صراحة نقص الأدلة</em>؛ وحده المحلي يبالغ.</li>
<li><strong>طبقة الأمان/الوصول متغير أساسي.</strong> على نفس الأدلة: Opus 5.5 يرفض كليًا، Sonnet 5.5 يقطع عشوائيًا (1 من 20)، GPT-5.5 لا يرفض، ورائد Gemini (Pro) محجوب في الطبقة المجانية — فالقدرة ليست وحدها ما يحدد الصالح للطب الشرعي.</li>
</ol>

<h2>8. القيود</h2>
<ul>
<li>موجّه واحد (v1) وخمس تكرارات؛ بعض النماذج التجارية لا تسمح بضبط درجة العشوائية (قيس التباين عبر التكرار).</li>
<li>إعادة بناء S3 محدودة بفجوة الالتقاط — خاصية في CRIU، موثّقة، وليست فشل نموذج.</li>
<li>المُطابق يعتمد على مؤشرات كلمات؛ والأحداث التي تعذّر ربطها حُكّمت يدويًا ضد الحقيقة الأرضية بقاعدة واحدة موثّقة (مُعتمدة من المؤلّف)، وهذا يُدخِل عنصر حُكم يدوي محدود وقابل للتدقيق.</li>
<li>لـ Google اختُبرت الطبقة الاقتصادية فقط (Flash) — الرائد Pro محجوب — وS3 لـ Gemini بـ n=4 بسبب الحد اليومي المجاني.</li>
<li>مختبر أحادي العقدة وتطبيق واحد؛ CRIU 4.3 مقابل 4.2 المرجعي. تُقرأ النتائج كشواهد من هذا السياق لا كتعميم شامل.</li>
</ul>

<h2>9. قابلية الإعادة</h2>
<p>جميع السكربتات، الـ harness، الإصدارات المثبّتة، الموجّهات، المخرجات الخام، ورقة التحكيم والأشكال محفوظة في المستودع، مع سجل زمني كامل في <code>docs/lab-notebook.md</code>.</p>

<footer>أُنشئ من <code>results/summary.csv</code> و<code>docs/figures/</code> بتاريخ 2026-11-16. جرى اعتماد التحكيم من مؤلّف الرسالة؛ الأرقام نهائية.</footer>
</div></body></html>"""
    return html


def main():
    d = load_summary()
    figdata = {name: b64(name) for name, _, _ in FIGS}
    (ROOT / "docs" / "final-report.html").write_text(build_en(d, figdata), encoding="utf-8")
    (ROOT / "docs" / "final-report-ar.html").write_text(build_ar(d, figdata), encoding="utf-8")
    print("wrote docs/final-report.html and docs/final-report-ar.html")


if __name__ == "__main__":
    main()
