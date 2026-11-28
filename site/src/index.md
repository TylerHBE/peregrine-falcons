---
title: Predictive Analysis of Bird Migratory Patterns
toc: false
---

<!-- The original report body and SVG placeholders are preserved below.
     Framework generates <html>, <head>, and <main> for this page.
     Real Plot/D3 visualizations can be inserted where .viz placeholders appear. -->

<div class="pf-report">
<header class="nav-shell">
  <nav class="wrap" aria-label="Main navigation">
    <a class="brand" href="#top">Peregrine Falcons <span style="color:#9aa69b">/</span> Data Science</a>
    <div class="nav-links">
      <a href="#introduction">Introduction</a>
      <a href="#exploration">Exploration</a>
      <a href="#questions">Predictive questions</a>
      <a href="#decisions">Decisions</a>
      <a href="#discussion">Conclusions</a>
    </div>
  </nav>
</header>
<header class="hero wrap" id="top">
  <div class="eyebrow">Data science · Final project</div>
  <h1>Predictive analysis of bird migratory patterns</h1>
  <p class="hero-note">Understanding where birds move, when they travel, and which environmental signals may help explain their migration.</p>
  <div class="hero-meta">
    <div><span class="meta-label">Class team</span><div class="meta-value">Peregrine Falcons</div></div>
    <div><span class="meta-label">Team members</span><div class="meta-value"><a href="mailto:tylerhickersonbe@gmail.com">Tyler Hickerson</a> · <a href="mailto:adriansancheza7@gmail.com">Adrian Sanchez</a> · <a href="mailto:MaxSchleuning@gmail.com">Max Schleuning</a></div></div>
    <div><span class="meta-label">Project</span><div class="meta-value">Predictive data science</div></div>
  </div>
</header>
<div class="report-body">
<section id="introduction">
  <div class="wrap">
    <div class="section-head">
      <div class="section-index">01 / Introduction</div>
      <div><h2>Following movement across time and place.</h2><p class="section-intro">An introduction to the problem, the data, and the questions guiding our analysis.</p></div>
    </div>
    <div class="purpose-grid">
      <div class="section-index">Purpose</div>
      <div class="purpose-copy">
        <h3 class="subhead">Why study migration?</h3>
        <p>Bird migration connects ecosystems across continents. Understanding its timing and geography can help researchers investigate how species respond to seasonal cycles, changing habitats, and environmental conditions. This project explores whether historical observations and environmental measurements can be used to identify and predict patterns in bird movement.</p>
        <p class="placeholder">[Add a short description of the project motivation, intended audience, and the specific contribution of this analysis.]</p>
      </div>
    </div>
  </div>
</section>
<section id="exploration">
  <div class="wrap">
    <div class="section-head">
      <div class="section-index">02 / Exploration</div>
      <div><h2>Understanding the data.</h2><p class="section-intro">Explore the datasets that form the foundation of the project. Select a dataset to reveal its collection details, preparation, additional figures, and early observations.</p></div>
    </div>
    <div class="dataset-list">
      <details class="dataset" name="dataset-explorer" open>
        <summary>
          <span class="dataset-no">DATA 01</span>
          <span class="dataset-title">Bird observations</span>
          <span class="dataset-brief">eBird observations provide species, dates, locations, counts, and survey information that can be used to examine migration over time.</span>
          <span class="toggle" aria-hidden="true">+</span>
        </summary>
        <div class="dataset-preview">
          <p>Our primary source of bird occurrence data is the eBird dataset. Each observation can connect a species to a location and date, creating a foundation for mapping seasonal distributions and estimating movement. Observation effort and geographic reporting bias must be considered when interpreting patterns.</p>
          <div class="viz">
            <div class="viz-label">Exploratory visualization · Example seasonal observations</div>
            <svg viewBox="0 0 520 155" role="img" aria-label="Illustrative seasonal observation trend">
              <g stroke="#d3ddd1" stroke-width="1"><path d="M35 20H500M35 58H500M35 96H500M35 134H500"/></g>
              <path d="M35 134 L35 108 C80 103 90 80 125 83 S185 110 220 82 S275 36 315 49 S380 92 415 61 S465 35 500 24 L500 134Z" fill="#dce8dc"/>
              <path d="M35 108 C80 103 90 80 125 83 S185 110 220 82 S275 36 315 49 S380 92 415 61 S465 35 500 24" fill="none" stroke="#466c54" stroke-width="3" stroke-linecap="round"/>
              <g fill="#466c54"><circle cx="125" cy="83" r="3.5"/><circle cx="220" cy="82" r="3.5"/><circle cx="315" cy="49" r="3.5"/><circle cx="415" cy="61" r="3.5"/></g>
              <g fill="#68766b" font-size="10"><text x="35" y="150">Jan</text><text x="145" y="150">Apr</text><text x="260" y="150">Jul</text><text x="375" y="150">Oct</text><text x="478" y="150">Dec</text></g>
            </svg>
            <div class="viz-caption">Illustrative placeholder only — replace with an actual plot from the project data.</div>
          </div>
        </div>
        <div class="dataset-expanded">
          <div class="expanded-block"><h4>Source and collection</h4><p>eBird is a global citizen-science program that aggregates bird checklists submitted by observers. Records may include observation date, latitude, longitude, species, count, protocol, duration, distance, and checklist completeness. <span class="placeholder">[Add the exact download/version, date range, geographic coverage, and record count used.]</span></p></div>
          <div class="expanded-block"><h4>Preparation and cleaning</h4><p class="placeholder">[Describe filtering, coordinate validation, duplicate handling, date parsing, species selection, aggregation, missing-value treatment, and any effort-related adjustments.]</p></div>
          <div class="expanded-block wide-viz"><h4>Geographic distribution</h4><div class="viz"><div class="viz-label">Figure 1 · Observation locations</div><svg viewBox="0 0 760 230" role="img" aria-label="Placeholder map visualization"><rect x="0" y="0" width="760" height="230" fill="#edf2eb"/><g stroke="#d9e2d7" stroke-width="1"><path d="M0 57H760M0 115H760M0 173H760M190 0V230M380 0V230M570 0V230"/></g><path d="M90 64 L150 43 225 54 280 36 340 55 385 89 365 123 315 132 275 168 220 155 170 176 130 137 93 124Z" fill="#d6e2d3" stroke="#aabca8" stroke-width="2"/><g fill="#55775d" opacity=".85"><circle cx="164" cy="95" r="5"/><circle cx="205" cy="113" r="4"/><circle cx="252" cy="85" r="6"/><circle cx="286" cy="126" r="4"/><circle cx="322" cy="100" r="5"/><circle cx="236" cy="145" r="3"/></g><text x="405" y="110" fill="#78877a" font-size="13">Replace with an interactive map or spatial plot</text></svg></div></div>
          <div class="expanded-block"><h4>Initial observations</h4><p class="placeholder">[Summarize notable seasonal, spatial, or species-level patterns. Distinguish observations in the data from explanations that still need to be tested.]</p></div>
        </div>
      </details>
      <details class="dataset" name="dataset-explorer">
        <summary>
          <span class="dataset-no">DATA 02</span>
          <span class="dataset-title">Environmental context</span>
          <span class="dataset-brief">Supporting environmental measurements can provide context for changes in observed bird distributions and migration timing.</span>
          <span class="toggle" aria-hidden="true">+</span>
        </summary>
        <div class="dataset-preview">
          <p>This section is reserved for the environmental dataset or datasets joined to bird observations. Candidate variables may include temperature, precipitation, vegetation, or atmospheric measurements. The final description should identify the actual source and explain the spatial and temporal resolution of the data.</p>
          <div class="viz">
            <div class="viz-label">Exploratory visualization · Example environmental trend</div>
            <svg viewBox="0 0 520 155" role="img" aria-label="Illustrative environmental trend">
              <g stroke="#d3ddd1" stroke-width="1"><path d="M35 20H500M35 58H500M35 96H500M35 134H500"/></g>
              <path d="M35 134 L35 96 C75 88 93 73 130 82 S195 108 225 88 S280 54 315 65 S370 79 410 47 S465 54 500 30 L500 134Z" fill="#dce8dc"/>
              <path d="M35 96 C75 88 93 73 130 82 S195 108 225 88 S280 54 315 65 S370 79 410 47 S465 54 500 30" fill="none" stroke="#758b69" stroke-width="3" stroke-linecap="round"/>
              <g fill="#68766b" font-size="10"><text x="35" y="150">Jan</text><text x="145" y="150">Apr</text><text x="260" y="150">Jul</text><text x="375" y="150">Oct</text><text x="478" y="150">Dec</text></g>
            </svg>
            <div class="viz-caption">Illustrative placeholder only — replace with the selected environmental variable.</div>
          </div>
        </div>
        <div class="dataset-expanded">
          <div class="expanded-block"><h4>Source and collection</h4><p class="placeholder">[Add dataset name, provider, download link, date range, spatial coverage, units, and number of records.]</p></div>
          <div class="expanded-block"><h4>Preparation and alignment</h4><p class="placeholder">[Explain how environmental measurements were aligned with bird observations in space and time, including interpolation or aggregation choices.]</p></div>
          <div class="expanded-block wide-viz"><h4>Coverage and missingness</h4><div class="viz"><div class="viz-label">Figure 2 · Coverage summary</div><svg viewBox="0 0 760 180" role="img" aria-label="Placeholder coverage chart"><g fill="#dce6d9"><rect x="35" y="28" width="680" height="24" rx="3"/><rect x="35" y="77" width="510" height="24" rx="3"/><rect x="35" y="126" width="590" height="24" rx="3"/></g><g fill="#69856c"><rect x="35" y="28" width="440" height="24" rx="3"/><rect x="35" y="77" width="335" height="24" rx="3"/><rect x="35" y="126" width="395" height="24" rx="3"/></g><g fill="#647267" font-size="11"><text x="35" y="18">Variable A</text><text x="35" y="67">Variable B</text><text x="35" y="116">Variable C</text></g></svg></div></div>
          <div class="expanded-block"><h4>Initial observations</h4><p class="placeholder">[Describe trends, coverage gaps, potential confounders, and whether the dataset is suitable for the predictive questions.]</p></div>
        </div>
      </details>
    </div>
    <p class="small-note" style="margin-top:18px">Dataset 02 is a placeholder for the supporting environmental source(s); update its title and contents to match the final data inventory.</p>
  </div>
</section>
<section id="questions">
  <div class="wrap">
    <div class="section-head">
      <div class="section-index">03 / Modeling</div>
      <div><h2>Predictive questions.</h2><p class="section-intro">Each question is documented as a complete modeling investigation, from its motivation and design through comparative results and limitations.</p></div>
    </div>
    <article class="question">
      <div class="question-title"><span class="q-number">Q 01</span><div><h3>Can we predict when a species will appear in a given region?</h3><p class="placeholder">[Replace with the final research question and explain its ecological or practical importance. State how it differs from the Project Execution Plan, if it changed.]</p></div></div>
      <div class="q-grid">
        <div class="q-block"><h4>1 — Question</h4><p>We investigate whether historical observations and seasonal or environmental signals can predict the timing of a species' presence in a region. This could help characterize recurring migration windows. <span class="placeholder">[Add the final rationale and project-plan comparison.]</span></p></div>
        <div class="q-block"><h4>2 — Design</h4><p><strong>Data:</strong> <span class="placeholder">[Datasets and filtered population.]</span><br><strong>Target:</strong> <span class="placeholder">[Presence/absence, arrival date, or another explicit definition.]</span><br><strong>Features:</strong> <span class="placeholder">[Calendar, location, historical observations, environmental variables.]</span><br><strong>Baseline:</strong> <span class="placeholder">[Simple seasonal or prevalence-based predictor.]</span><br><strong>Split:</strong> <span class="placeholder">[Random / time / place / source split and rationale.]</span><br><strong>Metrics:</strong> <span class="placeholder">[Metrics and why they suit the target.]</span></p></div>
        <div class="q-block full"><h4>3 — Approaches tried</h4><p class="placeholder">[Describe every model, feature set, target definition, data subset, and alternate dataset tried. Include discarded approaches and why they were dropped.]</p>
          <div class="table-wrap"><table><thead><tr><th>Approach</th><th>Target / features</th><th>Test metric 1</th><th>Test metric 2</th><th>Decision</th></tr></thead><tbody><tr><td>Baseline</td><td class="placeholder">[Definition]</td><td>—</td><td>—</td><td>Reference</td></tr><tr><td>Model A</td><td class="placeholder">[Feature set]</td><td>—</td><td>—</td><td class="placeholder">[Keep / drop]</td></tr><tr><td>Model B</td><td class="placeholder">[Feature set]</td><td>—</td><td>—</td><td class="placeholder">[Keep / drop]</td></tr></tbody></table></div>
          <p class="small-note">Table 1. Comparison of all approaches on the same held-out test data. Replace metric labels and values with the actual evaluation results.</p>
        </div>
        <div class="q-block"><h4>4 — Implementation</h4><p class="placeholder">[Document preprocessing, hyperparameter search, cross-validation, leakage prevention, class imbalance, missing values, software, and reproducibility details.]</p></div>
        <div class="q-block"><h4>5 — Results</h4><p class="placeholder">[Report performance and compare it directly with the baseline. Refer to every figure and table by number in the text.]</p><div class="viz" style="min-height:135px"><div class="viz-label">Figure 3 · Model performance</div><svg viewBox="0 0 500 90" role="img" aria-label="Placeholder model performance chart"><g fill="#dce6d9"><rect x="100" y="10" width="330" height="14" rx="2"/><rect x="100" y="39" width="330" height="14" rx="2"/><rect x="100" y="68" width="330" height="14" rx="2"/></g><g fill="#668269"><rect x="100" y="10" width="190" height="14" rx="2"/><rect x="100" y="39" width="250" height="14" rx="2"/><rect x="100" y="68" width="220" height="14" rx="2"/></g><g fill="#68766b" font-size="10"><text x="0" y="21">Baseline</text><text x="0" y="50">Model A</text><text x="0" y="79">Model B</text></g></svg><div class="viz-caption">Illustrative placeholder — insert the actual metric and chart.</div></div></div>
        <div class="q-block full"><h4>6 — Interpretation and limitations</h4><p class="placeholder">[Explain what the results do and do not establish; which assumptions are supported, contradicted, or untestable; what could make the results wrong; and what you would try next.]</p></div>
      </div>
    </article>
    <article class="question">
      <div class="question-title"><span class="q-number">Q 02</span><div><h3>Can environmental conditions help explain or predict migration patterns?</h3><p class="placeholder">[Replace this example with the team's second final predictive question, or duplicate this structure for additional questions.]</p></div></div>
      <div class="q-grid">
        <div class="q-block"><h4>1 — Question</h4><p class="placeholder">[State the question, why it matters, and whether it changed since the Project Execution Plan.]</p></div>
        <div class="q-block"><h4>2 — Design</h4><p><strong>Data:</strong> <span class="placeholder">[Sources and subset.]</span><br><strong>Target:</strong> <span class="placeholder">[Target variable.]</span><br><strong>Features:</strong> <span class="placeholder">[Predictor variables.]</span><br><strong>Baseline:</strong> <span class="placeholder">[Baseline.]</span><br><strong>Split:</strong> <span class="placeholder">[Split strategy and rationale.]</span><br><strong>Metrics:</strong> <span class="placeholder">[Evaluation metrics and rationale.]</span></p></div>
        <div class="q-block full"><h4>3 — Approaches tried</h4><p class="placeholder">[Document all model families, feature sets, target definitions, subsets, and alternate data sources, including approaches that were dropped.]</p><div class="table-wrap"><table><thead><tr><th>Approach</th><th>Target / features</th><th>Test metric 1</th><th>Test metric 2</th><th>Decision</th></tr></thead><tbody><tr><td>Baseline</td><td class="placeholder">[Definition]</td><td>—</td><td>—</td><td>Reference</td></tr><tr><td>Model A</td><td class="placeholder">[Feature set]</td><td>—</td><td>—</td><td class="placeholder">[Keep / drop]</td></tr><tr><td>Model B</td><td class="placeholder">[Feature set]</td><td>—</td><td>—</td><td class="placeholder">[Keep / drop]</td></tr></tbody></table></div><p class="small-note">Table 2. Comparison of approaches on the same held-out test data.</p></div>
        <div class="q-block"><h4>4 — Implementation</h4><p class="placeholder">[Explain implementation details, hyperparameter search, leakage prevention, class imbalance, and missing-value handling.]</p></div>
        <div class="q-block"><h4>5 — Results</h4><p class="placeholder">[Present the results, compare to baseline, and reference figures and tables by number.]</p><div class="viz"><div class="viz-label">Figure 4 · Results visualization</div><svg viewBox="0 0 500 115" role="img" aria-label="Placeholder results plot"><path d="M35 8V95H485" fill="none" stroke="#aebcaf"/><path d="M35 78 C110 72 145 47 210 59 S320 29 375 38 S445 19 485 15" fill="none" stroke="#55775d" stroke-width="3"/><path d="M35 65 C110 65 145 63 210 62 S320 62 375 61 S445 61 485 60" fill="none" stroke="#a0ae9e" stroke-width="2" stroke-dasharray="5 5"/></svg><div class="viz-caption">Illustrative placeholder — replace with a measured result.</div></div></div>
        <div class="q-block full"><h4>6 — Interpretation and limitations</h4><p class="placeholder">[Interpret the findings, discuss assumptions and uncertainty, identify limitations, and describe the next experiment.]</p></div>
      </div>
    </article>
  </div>
</section>
<section id="decisions">
  <div class="wrap">
    <div class="section-head">
      <div class="section-index">04 / Reflection</div>
      <div><h2>Decisions and reflection.</h2><p class="section-intro">A transparent record of the choices that shaped the project, the alternatives considered, and what we would change with hindsight.</p></div>
    </div>
    <div class="table-wrap decision-table">
      <table>
        <thead><tr><th>Decision</th><th>Alternatives considered</th><th>Why we chose it</th><th>Would we choose it again?</th></tr></thead>
        <tbody>
          <tr><td>Data sources</td><td class="placeholder">[Other bird / environmental datasets]</td><td class="placeholder">[Coverage, relevance, accessibility, quality]</td><td class="placeholder">[Yes / no, and why]</td></tr>
          <tr><td>Data joining</td><td class="placeholder">[Spatial join, temporal join, aggregation, other]</td><td class="placeholder">[Reasoning and trade-offs]</td><td class="placeholder">[Reflection]</td></tr>
          <tr><td>Target definition</td><td class="placeholder">[Alternative target formulations]</td><td class="placeholder">[Interpretability and feasibility]</td><td class="placeholder">[Reflection]</td></tr>
          <tr><td>Train/test split</td><td class="placeholder">[Random, temporal, geographic, source-based]</td><td class="placeholder">[How it matches intended generalization]</td><td class="placeholder">[Reflection]</td></tr>
          <tr><td>Evaluation</td><td class="placeholder">[Alternative metrics and baselines]</td><td class="placeholder">[Why these metrics fit]</td><td class="placeholder">[Reflection]</td></tr>
          <tr><td>AI-assisted decisions</td><td class="placeholder">[Suggestions made by an AI tool]</td><td class="placeholder">[How the team independently checked them]</td><td class="placeholder">[What was useful or misleading]</td></tr>
        </tbody>
      </table>
      <p class="small-note">Table 3. Project-level decisions and retrospective evaluation.</p>
    </div>
    <p class="placeholder" style="margin-top:22px;color:var(--muted);font-size:13px">[Add any important decisions not captured above. Be explicit about suggestions made by AI tools, how they were verified, and which decisions remained the team's responsibility.]</p>
  </div>
</section>
<section id="discussion">
  <div class="wrap">
    <div class="section-head">
      <div class="section-index">05 / Conclusions</div>
      <div><h2>Discussion and conclusions.</h2><p class="section-intro">Bringing the individual predictive questions together into one account of what the project has taught us.</p></div>
    </div>
    <div class="conclusion-grid">
      <div class="section-index">Synthesis</div>
      <div class="conclusion-copy">
        <h3 class="subhead">What do the findings say together?</h3>
        <p class="placeholder">[Explain the common theme connecting the predictive questions. Synthesize the results rather than repeating each model's performance. Describe what the findings collectively suggest about bird migration and the role of environmental or seasonal signals.]</p>
        <div class="callout">“A useful prediction is not just accurate — it is clear about where, when, and why it may fail.”</div>
        <h3 class="subhead">Using these models responsibly</h3>
        <p class="placeholder">[State what you would tell someone who wants to use the models, including appropriate use cases, geographic and temporal limits, uncertainty, and cautions about observational bias.]</p>
        <h3 class="subhead" style="margin-top:34px">What we learned</h3>
        <p class="placeholder">[Reflect on what the team learned about predictive data science: data quality, target definition, leakage, evaluation, iteration, uncertainty, and communicating results.]</p>
      </div>
    </div>
  </div>
</section>
</div>
<footer>
  <div class="wrap footer-inner"><span>PEREGRINE FALCONS · DATA SCIENCE PROJECT</span><span>Predictive analysis of bird migratory patterns</span></div>
</footer>
</div>
