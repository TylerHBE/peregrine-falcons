---
title: Predictive Analysis of Bird Migratory Patterns
toc: false
---

<!-- The original report body and SVG placeholders are preserved below.
     Framework generates <html>, <head>, and <main> for this page.
     Real Plot/D3 visualizations can be inserted where .viz placeholders appear. -->
```js
import {seasonalLatitudePlot} from "./components/seasonal-latitude.js";

const seasonalLatitudeData = await FileAttachment(
  "./data/seasonal_latitude_summary.csv"
).csv({typed: true});

const q1PreprocessedInputs = await FileAttachment(
  "./data/q1_preprocessed_inputs.png"
).url();

const q2PreprocessedInputs = await FileAttachment(
  "./data/q2_preprocessed_inputs.png"
).url();

const q3PreprocessedInputs = await FileAttachment(
  "./data/q3_preprocessed_inputs.png"
).url();

```

<div class="pf-report">
<header class="nav-shell">
  <nav class="wrap" aria-label="Main navigation">
    <a class="brand" href="#top">Peregrine Falcons <span style="color:#9aa69b">/</span> Data Science</a>
    <div class="nav-links">
      <a href="#introduction">Introduction</a>
      <a href="#exploration">Exploration</a>
      <a href="#eda">EDA</a>
      <a href="#preprocessing">Preprocessing</a>
      <a href="#model-structure">Model design</a>
      <a href="#questions">Predictive questions</a>
      <a href="#decisions">Decisions</a>
      <a href="#discussion">Conclusions</a>
    </div>
  </nav>
</header>
<header class="hero wrap" id="top">
  <div class="eyebrow">Data science · Final project</div>
  <h1>Predictive analysis of bird migratory patterns</h1>
  <!-- <p class="hero-note">Understanding where birds move, when they travel, and which environmental signals may help explain their migration.</p> -->
  <div class="hero-meta">
    <div><span class="meta-label">Team</span><div class="meta-value">Peregrine Falcons</div></div>
    <div><span class="meta-label">Members</span><div class="meta-value"><a href="mailto:tylerhickersonbe@gmail.com">Tyler Hickerson</a> · <a href="mailto:adriansancheza7@gmail.com">Adrian Sanchez</a> · <a href="mailto:MaxSchleuning@gmail.com">Max Schleuning</a></div></div>
    <div><span class="meta-label">Focus areas</span><div class="meta-value placeholder">[Tyler: Model Training] · [Adrian: Visualization] · [Max: Model Preparation]</div></div>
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
        <p>Bird migration connects ecosystems across continents. Understanding its timing and geography can help researchers investigate how species respond to seasonal cycles, changing habitats, and environmental conditions. This project uses eBird observations as the working foundation for testing whether historical, seasonal, and eventually environmental signals can predict geographic patterns in reported Sandhill Crane observations.</p>
        <h4>What is the ebird dataset?</h4>
        <p>The eBird dataset is a massive, open-access global collection of bird observations—well over one billion records—crowdsourced from birders and managed by the Cornell Lab of Ornithology.</p>
      </div>
    </div>
  </div>
</section>
<section id="exploration">
  <div class="wrap">
    <div class="section-head">
      <div class="section-index">02 / Exploration</div>
      <div><h2>Explore the Datasets.</h2></div>
    </div>
    <div class="dataset-list">
      <details class="dataset" name="dataset-explorer">
        <summary>
          <span class="dataset-no">DATASET I</span>
          <span class="dataset-title">Bird observations</span>
          <span class="dataset-brief">The eBird Basic Dataset contains bird-observation records with species, dates, locations, and reported counts.</span>
          <span class="toggle" aria-hidden="true">⌄</span>
        </summary>
        <div class="dataset-preview">
        </div>
        <div class="dataset-expanded">
          <div class="expanded-block"><h4>About the dataset</h4><p>The <a href="https://www.birds.cornell.edu/landtrust/download-ebird-data">eBird Basic Dataset</a>, maintained by the Cornell Lab of Ornithology, compiles bird observations submitted through eBird. Records include species, date, location, and reported-count information. The dataset describes reported sightings; observation density varies with observer participation and survey effort, so it is not a population census.</p></div>
        </div>
      </details>
      <details class="dataset" name="dataset-explorer">
        <summary>
          <span class="dataset-no">DATASET II</span>
          <span class="dataset-title">Temperature and climate — ERA5</span>
          <span class="dataset-brief">ERA5 provides global historical weather estimates, including monthly 2 m air temperature.</span>
          <span class="toggle" aria-hidden="true">⌄</span>
        </summary>
        <div class="dataset-preview">
        </div>
        <div class="dataset-expanded">
          <div class="expanded-block"><h4>About the dataset</h4><p><a href="https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels-monthly-means">ERA5 monthly averaged data</a> is a global atmospheric reanalysis produced by ECMWF through the Copernicus Climate Change Service. It combines observations with a numerical weather model to estimate historical atmospheric conditions. The project file contains monthly 2 m air temperature on a 0.25° global grid in kelvin, from January 1940 through November 2026; October and November 2026 are preliminary ERA5T values. These are reanalysis estimates, not direct measurements at every grid cell.</p></div>
        </div>
      </details>
      <details class="dataset" name="dataset-explorer">
        <summary>
          <span class="dataset-no">DATASET III</span>
          <span class="dataset-title">Carbon dioxide — JMA</span>
          <span class="dataset-brief">JMA’s Global CO₂ Distribution product provides monthly, global estimates of atmospheric carbon dioxide.</span>
          <span class="toggle" aria-hidden="true">⌄</span>
        </summary>
        <div class="dataset-preview">
        </div>
        <div class="dataset-expanded">
          <div class="expanded-block"><h4>About the dataset</h4><p>The <a href="https://www.data.jma.go.jp/ghg/kanshi/co2data/co2_mapdata_e.html">Japan Meteorological Agency’s Global CO₂ Distribution</a> product uses an atmospheric inversion system and observations from a worldwide monitoring network to estimate global CO₂ patterns. The project’s combined file contains monthly surface CO₂ in parts per million (ppm) from January 1985 through December 2024 on a global 2° grid. These gridded values are observation-constrained model estimates; each grid cell is not an independent air sample.</p></div>
        </div>
      </details>
    </div>
  </div>
</section>
<section id="eda">
  <div class="wrap">
    <div class="section-head">
      <div class="section-index">03 / Exploratory analysis</div>
      <div><h2>What the data reveals before modeling.</h2><p class="section-intro">This is the evidence that shaped the questions, feature engineering, and evaluation design. Keep only EDA that changed the team’s understanding or plan.</p></div>
    </div>
    <div class="purpose-grid">
      <div class="section-index">EDA record</div>
      <div class="purpose-copy">
        <h3 class="subhead">From observations to a predictable target</h3>
        <p>The existing seasonal-latitude summary shows that reported Sandhill Crane locations tend to be farther north in summer than winter. The next EDA steps should establish how observations are distributed across geographic cells, whether the pattern holds across years, and how bin size alters the apparent signal. These checks are descriptive; they are not evidence of individual migration routes or population abundance.</p>
      </div>
    </div>
    <div class="eda-figures">
      <figure class="viz" style="margin:0" aria-labelledby="seasonal-latitude-heading">
        <div class="viz-label" id="seasonal-latitude-heading">Figure 1 · Seasonal latitude of Sandhill Crane observations</div>
        ${resize((width) => seasonalLatitudePlot(seasonalLatitudeData, {width}))}
        <figcaption class="viz-caption" style="font-size:13px;line-height:1.65">The dark line shows the median of each month's ten yearly median latitudes (2015–2024). The pale band represents the middle 50% of those yearly medians (Q1–Q3), <strong>not a confidence interval</strong>. The analysis uses all valid reported locations, not individually tracked migration paths.</figcaption>
      </figure>
      <figure class="viz" style="margin:0" aria-labelledby="geographic-distribution-heading">
        <div class="viz-label" id="geographic-distribution-heading">Figure 2 · Geographic distribution of observations</div>
        <svg viewBox="0 0 760 230" role="img" aria-label="Placeholder map for geographic distribution of bird observations"><rect x="0" y="0" width="760" height="230" fill="#edf2eb"/><g stroke="#d9e2d7" stroke-width="1"><path d="M0 57H760M0 115H760M0 173H760M190 0V230M380 0V230M570 0V230"/></g><path d="M90 64 L150 43 225 54 280 36 340 55 385 89 365 123 315 132 275 168 220 155 170 176 130 137 93 124Z" fill="#d6e2d3" stroke="#aabca8" stroke-width="2"/><g fill="#55775d" opacity=".85"><circle cx="164" cy="95" r="5"/><circle cx="205" cy="113" r="4"/><circle cx="252" cy="85" r="6"/><circle cx="286" cy="126" r="4"/><circle cx="322" cy="100" r="5"/><circle cx="236" cy="145" r="3"/></g><text x="405" y="110" fill="#78877a" font-size="13">Replace with an interactive map or spatial plot</text></svg>
        <figcaption class="viz-caption">Use the same target definition and spatial extent as the models. Add month/year controls only if they reveal a useful seasonal or geographic pattern, and explain how reporting concentration limits interpretation.</figcaption>
      </figure>
    </div>
    <div class="planning-grid">
      <article class="plan-card"><span class="plan-kicker">Planned figure 3</span><h3>Spatial-resolution comparison</h3><p>Compare 2°, 5°, and 10° cells (or the final resolutions). This makes the aggregation choice visible before it becomes a modeling feature.</p><p class="placeholder">[Show the same time window at each tested resolution and identify the resolution used for each question.]</p></article>
      <article class="plan-card"><span class="plan-kicker">EDA table</span><h3>Coverage and data quality</h3><p>Summarize records by year, month, region, and missingness; add environmental-source coverage only after its join is complete.</p><p class="placeholder">[Add counts before/after filtering, unmatched join rows, missingness, and the action taken for each issue.]</p></article>
      <article class="plan-card"><span class="plan-kicker">Modeling bridge</span><h3>What the models must predict</h3><p>Use the figures above to specify the geographic target, time unit, and resolution before modeling begins.</p><p class="placeholder">[State which EDA finding determines the selected target representation and which remaining uncertainties become limitations.]</p></article>
    </div>
  </div>
</section>
<section id="preprocessing">
  <div class="wrap">
    <div class="section-head">
      <div class="section-index">04 / Preprocessing</div>
      <div><h2>Preparing comparable weekly maps.</h2><p class="section-intro">We align reported bird observations and environmental estimates on a shared weekly, global grid before building inputs for each question.</p></div>
    </div>
    <div class="purpose-grid">
      <div class="section-index">Shared methods</div>
      <div class="purpose-copy">
        <p>We check eBird observation dates and coordinate bounds, audit duplicate identifiers, and count each valid observation record once, including <code>X</code> records. We group records into Monday–Sunday weeks and count them in global 2° latitude/longitude cells. Weeks with no reports are treated as missing reporting periods, not zero-count weeks.</p>
        <p>ERA5 and JMA provide monthly maps. We align each environmental grid to the shared global 2° grid using area-weighted overlap. For each week, we combine the monthly maps it overlaps, weighting each map by the number of days in that week that fall within the month. ERA5 temperature is converted from kelvin to Celsius.</p>
        <p>We use the ISO calendar to label weeks and years. Weeks run Monday through Sunday; week 1 contains the year’s first Thursday. Near New Year, the ISO year can differ from the calendar year.</p>
        <p>The data range begins in 2000. We randomly assign 80% of eligible weeks to training and 20% to a final test set using seed 42. Scaling parameters are fitted using training data only. The final test set is held out from fitting and preprocessing-condition selection.</p>
      </div>
    </div>
    <div class="preprocess-figures">
      <figure class="viz preprocess-figure" aria-labelledby="preprocess-workflow-heading">
        <div class="viz-label" id="preprocess-workflow-heading">Figure · From source records to weekly model inputs</div>
        <div class="source-flow" aria-label="Three data sources and their weekly preparation steps">
          <div class="flow-lane"><strong>eBird records</strong><span>Check dates, coordinates and duplicate IDs</span><span class="flow-arrow" aria-hidden="true">↓</span><span>Count records by Monday–Sunday week and 2° cell</span></div>
          <div class="flow-lane"><strong>JMA monthly CO₂</strong><span>Align to the global 2° grid by area overlap</span><span class="flow-arrow" aria-hidden="true">↓</span><span>Weight monthly maps by days in each week</span></div>
          <div class="flow-lane"><strong>ERA5 monthly temperature</strong><span>Convert K to °C and align by area overlap</span><span class="flow-arrow" aria-hidden="true">↓</span><span>Weight monthly maps by days in each week</span></div>
        </div>
        <div class="flow-connector" aria-hidden="true">↓</div>
        <div class="flow-stage"><strong>Match by week and grid cell</strong><span>Use previous-week bird counts with current-week environmental maps; the current-week bird map is the target.</span></div>
        <div class="flow-connector" aria-hidden="true">↓</div>
        <div class="flow-split"><div><strong>80% training weeks</strong><span>Fit CO₂, temperature and ISO-year scalers here.</span></div><div><strong>20% final test weeks</strong><span>Apply the training-fitted parameters; keep targets in raw counts.</span></div></div>
        <div class="flow-stage flow-output"><strong>Question-specific model inputs</strong><span>Previous birds · selected environment · x/y grid position · target-week calendar</span></div>
        <figcaption class="viz-caption">Eligible weeks start in 2000; assignment uses the same seeded random 80/20 split (seed 42). The diagram shows preparation order, not model performance.</figcaption>
      </figure>
      <figure class="viz preprocess-figure" aria-labelledby="preprocess-channels-heading">
        <div class="viz-label" id="preprocess-channels-heading">Figure · Inputs across the three questions</div>
        <div class="table-wrap preprocess-matrix-wrap"><table class="preprocess-matrix"><thead><tr><th scope="col">Question</th><th scope="col">c0 · Previous birds</th><th scope="col">c1 · CO₂</th><th scope="col">c2 · Temperature</th><th scope="col">c3/c4 · x, y</th><th scope="col">Calendar (separate)</th></tr></thead><tbody>
          <tr><th scope="row">Q1 · CO₂</th><td><span class="input-pill bird">Raw counts</span></td><td><span class="input-pill environment">Min–max</span></td><td><span class="input-pill unused">Zero</span></td><td><span class="input-pill position">Fixed −1 to 1</span></td><td><span class="input-pill calendar">On</span></td></tr>
          <tr><th scope="row">Q2 · Temperature</th><td><span class="input-pill bird">Raw counts</span></td><td><span class="input-pill unused">Zero</span></td><td><span class="input-pill environment">Standardized</span></td><td><span class="input-pill position">Fixed −1 to 1</span></td><td><span class="input-pill calendar">On</span></td></tr>
          <tr><th scope="row">Q3 · Previous birds</th><td><span class="input-pill bird">Raw counts</span></td><td><span class="input-pill unused">Zero</span></td><td><span class="input-pill unused">Zero</span></td><td><span class="input-pill position">Fixed −1 to 1</span></td><td><span class="input-pill calendar">On</span></td></tr>
        </tbody></table></div>
        <figcaption class="viz-caption">Each map has the same five-channel layout; unused environmental channels contain zeros. Calendar is a separate input: training-standardized ISO year plus fixed sine and cosine encodings of target ISO week. All questions predict the current-week bird-count map.</figcaption>
      </figure>
    </div>
  </div>
</section>
<section id="model-structure">
  <div class="wrap">
    <div class="section-head">
      <div class="section-index">05 / Model structure</div>
      <div><h2>From a route to a map of observations.</h2><p class="section-intro">Before choosing a network, we had to decide what “predicting migration” should mean when our source data consists of sightings rather than tracked journeys.</p></div>
    </div>
    <div class="purpose-grid">
      <div class="section-index">Choosing a target</div>
      <div class="purpose-copy">
        <h3 class="subhead">Why consider a vector?</h3>
        <p>One tempting first step is to calculate the center of all sightings in one week, calculate it again the next week, and draw an arrow between the two centers. The arrow's direction would summarize where observations shifted, while its length would summarize how far. That compact description could work when a population moves as one coherent group.</p>
        <h3 class="subhead">What if the population does not move as one?</h3>
        <p>Imagine two subpopulations moving in opposite directions, with one group larger than the other. A single average vector would be pulled toward the larger group's movement; the smaller group's movement could disappear, or the two movements could partly cancel. The result would describe neither group's actual pattern well. A single point or vector loses the very spatial structure we want to predict.</p>
        <h3 class="subhead">Could we predict every bird's route?</h3>
        <p>That would require observations linked to individual birds over time. eBird records sightings, not continuous tracks of identified birds, so the necessary trajectories are not available in this dataset. We could try to infer groups by clustering sightings, but then we would need to keep each cluster's identity stable as groups split, merge, or overlap. That creates a difficult tracking problem before prediction even begins.</p>
        <h3 class="subhead">A heatmap keeps multiple groups visible</h3>
        <p>Instead, we place observations into geographic cells and record how many reports fall in each one. Separate concentrations can appear in separate parts of the map at the same time, and the grid keeps the input and target dimensions fixed from week to week. The model predicts this spatial field rather than a route for any one bird.</p>
        <div class="callout">A predicted heatmap describes reported observation patterns. It is not an individual migration path or a direct census of bird populations.</div>
      </div>
    </div>
  </div>
</section>
<section id="model-selection">
  <div class="wrap">
    <div class="section-head">
      <div class="section-index">06 / Model selection</div>
      <div><h2>Choose a model that can read a map.</h2><p class="section-intro">Once the target was a heatmap, the next question was how to map a large set of spatial inputs to a large set of spatial outputs.</p></div>
    </div>
    <div class="purpose-grid">
      <div class="section-index">Why neural networks?</div>
      <div class="purpose-copy">
        <p>A heatmap is not a short list of measurements: it contains a value for every geographic cell, and the value in one place may depend on patterns elsewhere. Neural networks provide a flexible way to learn these relationships from examples. Image models offered a useful analogy because both images and heatmaps are arranged on a grid.</p>
      </div>
    </div>
    <div class="planning-grid">
      <article class="plan-card"><span class="plan-kicker">Deep / dense network</span><h3>Let every cell inform every other cell</h3><p>After the grid is flattened, dense layers can learn broad relationships between distant locations and additional features. The trade-off is that flattening removes explicit neighborhood structure, and a dense layer over tens of thousands of values can require many parameters. This makes the dense model a useful contrast, but its size must be considered.</p></article>
      <article class="plan-card"><span class="plan-kicker">Convolutional network</span><h3>Learn patterns in nearby cells</h3><p>Convolutional filters look at local neighborhoods and reuse the same weights across the map. This matches the fact that nearby cells may form meaningful spatial patterns and avoids learning a separate set of weights for every location. Encoder–decoder layers and skip connections help combine broad context with fine map detail.</p></article>
      <article class="plan-card"><span class="plan-kicker">Model comparison</span><h3>Treat architecture as a hypothesis</h3><p>Dense networks can represent broad interactions; convolutional networks encode a stronger assumption about local spatial structure. Neither is automatically better for these observations. We compare them using the same species, target period, temporal split, and metrics, then report the evidence and let it speak for itself.</p></article>
    </div>
  </div>
</section>
<section id="model-preparation">
  <div class="wrap">
    <div class="section-head">
      <div class="section-index">07 / Model preparation</div>
      <div><h2>Turn sightings into aligned examples.</h2><p class="section-intro">The preparation choices determine what one training example represents, how locations line up, and which historical records are eligible.</p></div>
    </div>
    <div class="planning-grid">
      <article class="plan-card"><span class="plan-kicker">1 · Time and target</span><h3>Pair this week with last week</h3><p>For the current multichannel models, eBird records are grouped into ISO weeks (Monday through Sunday) and mapped to cells. The previous week's bird map is an input; the current week's map is the target. Weekly aggregation preserves more timing detail and yields more examples than monthly aggregation, which led us to pick it over months as our training rows are already quite limited. Weeks without reports are kept as gaps rather than silently filled with zero maps; the preparation uses a continuous overlap and drops its first week to form lagged pairs.</p></article>
      <article class="plan-card"><span class="plan-kicker">2 · Spatial grids</span><h3>Dynamic cell bins</h3><p>It's important to use a dynamic number of bins as otherwise they can be stretched in unpredictable ways. Some of our models split based on convenient latitude and longitude boundaries, while others use population distributions to determine an appropriate cell size.</p></article>
      <article class="plan-card"><span class="plan-kicker">3 · Inputs and coverage</span><h3>Maintaining data quality</h3><p>Q1 adds monthly JMA surface CO₂; Q2 adds monthly ERA5 2 m temperature, converted from Kelvin to Celsius. For each weekly example, monthly environmental maps are day-weighted by the number of days each month overlaps the week; these are weekly aggregates of monthly estimates, not weekly observations. Environmental scaling is fitted on training weeks and cells only. eBird coverage and data quality vary over time, so the project has used 2000 as a cutoff so as to maintain data quality. Finally, a cell count represents observation records, not the number of individual birds.</p></article>
    </div>
  </div>
</section>
<section id="model-training">
  <div class="wrap">
    <div class="section-head">
      <div class="section-index">08 / Model training</div>
      <div><h2>Test whether the learned pattern travels forward.</h2><p class="section-intro">A model can appear successful if future information leaks into training, so the split and preprocessing are part of the model design—not afterthoughts.</p></div>
    </div>
    <div class="planning-grid">
      <article class="plan-card"><span class="plan-kicker">Implementation</span><h3>Learn a map-to-map relationship</h3><p>Keras builds and trains the dense and convolutional networks. In the weekly multichannel models, each example combines spatial inputs—including the previous bird heatmap and the selected environmental features—and predicts a 16,200-cell map of raw observation-record counts. The loss is mean squared error; MAE and RMSE provide interpretable cell-level summaries.</p></article>
      <article class="plan-card"><span class="plan-kicker">Validation</span><h3>Choose settings before the final test</h3><p>The revised Q1–Q3 preprocessing modules use seeded random 80/20 week splits on data from 2000 onward. Scalers are fitted on training weeks only. Earlier GPU preprocessing sweeps used full-history chronological splits; their selected recipes have not yet been re-evaluated on this revised protocol, so results from the different split designs are not directly comparable.</p></article>
      <article class="plan-card"><span class="plan-kicker">Interpretation</span><h3>Compare against persistence</h3><p>A simple benchmark predicts that this week's map will match the previous week's map. The neural network is useful only if it improves on that baseline under the same test conditions. Because the environmental inputs are monthly values assigned to their corresponding weeks, these runs are conditional predictions—not advance weather or climate forecasts—and predictive association alone does not show that CO₂ or temperature caused a change in bird movement.</p></article>
    </div>
  </div>
</section>
<section id="questions">
  <div class="wrap">
    <div class="section-head">
      <div class="section-index">09 / Modeling</div>
      <div><h2>Predictive questions.</h2></div>
    </div>
    <details class="question" name="question-explorer">
      <summary class="question-summary"><div class="question-title"><span class="q-number">Q 01</span><div><h3>Can CO₂ levels help predict where Sandhill Crane observations will be reported?</h3><p>We predict the weekly geographic distribution of reported eBird observation records for Sandhill Cranes using current-week CO₂, the previous week’s bird observations, and calendar inputs.</p></div></div><span class="question-toggle" aria-hidden="true">⌄</span></summary>
      <div class="q-grid">
        <div class="q-block"><h4>1 — Question</h4><p>Can current-week atmospheric CO₂ estimates, together with the previous week’s reported bird distribution and calendar information, help predict where Sandhill Crane observations will be reported? The model predicts reported records rather than the true number of birds or population abundance.</p></div>
        <div class="q-block"><h4>2 — Design</h4><p><strong>Data:</strong> Sandhill Crane records from eBird and monthly surface CO₂ estimates from JMA, represented as weekly maps on a shared global 2° grid.<br><strong>Target:</strong> Current-week eBird observation-record counts in each grid cell.<br><strong>Features:</strong> Previous-week eBird counts, current-week CO₂, fixed grid coordinates, and target-week calendar inputs.<br><strong>Selected preprocessing:</strong> <code>c0-raw__c1-minmax__calendar-on</code>. Bird counts remain raw. CO₂ is min–max scaled using training weeks only. Calendar inputs are ISO year standardized using training weeks, plus fixed sine and cosine encodings of ISO week.<br><strong>Split:</strong> Random 80/20 week split (seed 42), using weeks from 2000 onward.<br><strong>Selection note:</strong> This recipe ranked best in an earlier GPU study on the longer time range; it has not been re-evaluated with the revised 2000-onward random split.</p></div>
        <div class="q-block full"><h4>3 — Approaches tried</h4><p class="placeholder">[Describe every model, feature set, target definition, data subset, and alternate dataset tried. Include discarded approaches and why they were dropped.]</p>
          <div class="table-wrap"><table><thead><tr><th>Approach</th><th>Target / features</th><th>Test metric 1</th><th>Test metric 2</th><th>Decision</th></tr></thead><tbody><tr><td>Baseline</td><td class="placeholder">[Definition]</td><td>—</td><td>—</td><td>Reference</td></tr><tr><td>Model A</td><td class="placeholder">[Feature set]</td><td>—</td><td>—</td><td class="placeholder">[Keep / drop]</td></tr><tr><td>Model B</td><td class="placeholder">[Feature set]</td><td>—</td><td>—</td><td class="placeholder">[Keep / drop]</td></tr></tbody></table></div>
          <p class="small-note">Table 1. Comparison of all approaches on the same held-out test data. Replace metric labels and values with the actual evaluation results.</p>
        </div>
        <div class="q-block"><h4>4 — Implementation</h4><p>The selected model receives the previous week’s bird-count map without scaling, the current week’s JMA CO₂ map scaled to the training range, and calendar inputs for the target week. Figure 3 shows one illustrative input week and the training-distribution transformations; the figure describes preprocessing and does not report validation or test performance.</p>
          <figure class="viz" style="margin:18px 0 0" aria-labelledby="q1-preprocessed-inputs-heading">
            <div class="viz-label" id="q1-preprocessed-inputs-heading">Figure 3 · Q1 selected model inputs and preprocessing</div>
            ${html`<img src="${q1PreprocessedInputs}" alt="Previous-week eBird observation counts and current-week JMA CO₂ shown as global maps, with CO₂ before and after min-max scaling, training-distribution histograms, and target-week calendar-input distributions." style="display:block;width:100%;height:auto">`}
            <figcaption class="viz-caption">Maps show one illustrative target week from the post-2000 training set. Histograms summarize training weeks. The bird map remains in raw record counts; CO₂ min–max parameters and ISO-year standardization are fitted on training weeks only. Calendar sine and cosine values are fixed encodings. This is a preprocessing illustration, not an evaluation result.</figcaption>
          </figure>
        </div>
        <div class="q-block"><h4>5 — Results</h4><p class="placeholder">[Report performance and compare it directly with the baseline. Refer to every figure and table by number in the text.]</p><div class="viz" style="min-height:135px"><div class="viz-label">Figure 4 · Model performance</div><svg viewBox="0 0 500 90" role="img" aria-label="Placeholder model performance chart"><g fill="#dce6d9"><rect x="100" y="10" width="330" height="14" rx="2"/><rect x="100" y="39" width="330" height="14" rx="2"/><rect x="100" y="68" width="330" height="14" rx="2"/></g><g fill="#668269"><rect x="100" y="10" width="190" height="14" rx="2"/><rect x="100" y="39" width="250" height="14" rx="2"/><rect x="100" y="68" width="220" height="14" rx="2"/></g><g fill="#68766b" font-size="10"><text x="0" y="21">Baseline</text><text x="0" y="50">Model A</text><text x="0" y="79">Model B</text></g></svg><div class="viz-caption">Illustrative placeholder — insert the actual metric and chart.</div></div></div>
        <div class="q-block full"><h4>6 — Interpretation and limitations</h4><p class="placeholder">[Explain what the results do and do not establish; which assumptions are supported, contradicted, or untestable; what could make the results wrong; and what you would try next.]</p></div>
      </div>
    </details>
    <details class="question" name="question-explorer">
      <summary class="question-summary"><div class="question-title"><span class="q-number">Q 02</span><div><h3>Can current-week temperature help predict the geographic distribution of reported Sandhill Crane observations?</h3><p>We predict weekly eBird observation-record counts across the global grid using current-week ERA5 temperature, the previous week’s bird observations, and calendar inputs.</p></div></div><span class="question-toggle" aria-hidden="true">⌄</span></summary>
      <div class="q-grid">
        <div class="q-block"><h4>1 — Question</h4><p>Can current-week 2 m air temperature estimates, together with the previous week’s reported bird distribution and calendar information, help predict where Sandhill Crane observations will be reported? The target is reported observation records, not total birds or population abundance.</p></div>
        <div class="q-block"><h4>2 — Design</h4><p><strong>Data:</strong> Sandhill Crane records from eBird and monthly ERA5 2 m air-temperature estimates, represented as weekly maps on a shared global 2° grid.<br><strong>Target:</strong> Current-week eBird observation-record counts in each grid cell.<br><strong>Features:</strong> Previous-week eBird counts, current-week ERA5 temperature, fixed grid coordinates, and target-week calendar inputs.<br><strong>Selected preprocessing:</strong> <code>c0-raw__c2-standard__calendar-on</code>. Bird counts remain raw. Temperature in °C is standardized using the training-week mean and population standard deviation. Calendar inputs are ISO year standardized using training weeks, plus fixed sine and cosine encodings of ISO week.<br><strong>Split:</strong> Random 80/20 week split (seed 42), using weeks from 2000 onward.<br><strong>Selection note:</strong> This recipe ranked best in an earlier GPU study; it has not been re-evaluated with the revised post-2000 random split.</p></div>
        <div class="q-block full"><h4>3 — Approaches tried</h4><p class="placeholder">[Document all model families, feature sets, target definitions, subsets, and alternate data sources, including approaches that were dropped.]</p><aside class="report-checklist"><strong>Candidate sources</strong><span>EPA AirData, Global Forest Watch, and PRISM climate data were considered for this question. Leave them here (or in the appendix) if they were not used; move each confirmed source to the Data section with complete provenance and preparation details.</span></aside><div class="table-wrap"><table><thead><tr><th>Approach</th><th>Target / features</th><th>Test metric 1</th><th>Test metric 2</th><th>Decision</th></tr></thead><tbody><tr><td>Baseline</td><td class="placeholder">[Definition]</td><td>—</td><td>—</td><td>Reference</td></tr><tr><td>Model A</td><td class="placeholder">[Feature set]</td><td>—</td><td>—</td><td class="placeholder">[Keep / drop]</td></tr><tr><td>Model B</td><td class="placeholder">[Feature set]</td><td>—</td><td>—</td><td class="placeholder">[Keep / drop]</td></tr></tbody></table></div><p class="small-note">Table 2. Comparison of approaches on the same held-out test data.</p></div>
        <div class="q-block"><h4>4 — Implementation</h4><p>The selected model receives the previous week’s bird-count map without scaling, the current week’s ERA5 temperature map in °C after training-fitted standardization, and calendar inputs for the target week. The figure shows one illustrative input week and the training-distribution transformations; it describes preprocessing and does not report validation or test performance.</p>
          <figure class="viz" style="margin:18px 0 0" aria-labelledby="q2-preprocessed-inputs-heading">
            <div class="viz-label" id="q2-preprocessed-inputs-heading">Q2 · Selected model inputs and preprocessing</div>
            ${html`<img src="${q2PreprocessedInputs}" alt="Previous-week eBird observation counts and current-week ERA5 temperature shown as global maps, with temperature before and after standardization, training-distribution histograms, and target-week calendar-input distributions." style="display:block;width:100%;height:auto">`}
            <figcaption class="viz-caption">Maps show one illustrative target week from the post-2000 training set. Histograms summarize training weeks. The bird map remains in raw record counts; the temperature mean and standard deviation and ISO-year standardization are fitted on training weeks only. Calendar sine and cosine values are fixed encodings. This is a preprocessing illustration, not an evaluation result.</figcaption>
          </figure>
        </div>
        <div class="q-block"><h4>5 — Results</h4><p class="placeholder">[Present the results, compare to baseline, and reference figures and tables by number.]</p><div class="viz"><div class="viz-label">Figure 5 · Results visualization</div><svg viewBox="0 0 500 115" role="img" aria-label="Placeholder results plot"><path d="M35 8V95H485" fill="none" stroke="#aebcaf"/><path d="M35 78 C110 72 145 47 210 59 S320 29 375 38 S445 19 485 15" fill="none" stroke="#55775d" stroke-width="3"/><path d="M35 65 C110 65 145 63 210 62 S320 62 375 61 S445 61 485 60" fill="none" stroke="#a0ae9e" stroke-width="2" stroke-dasharray="5 5"/></svg><div class="viz-caption">Illustrative placeholder — replace with a measured result.</div></div></div>
        <div class="q-block full"><h4>6 — Interpretation and limitations</h4><p class="placeholder">[Interpret the findings, discuss assumptions and uncertainty, identify limitations, and describe the next experiment.]</p></div>
      </div>
    </details>
    <details class="question" name="question-explorer">
      <summary class="question-summary"><div class="question-title"><span class="q-number">Q 03</span><div><h3>Can the previous week’s geographic distribution predict this week’s distribution?</h3><p>We predict weekly eBird observation-record counts across the global grid from the previous week’s bird observations and target-week calendar inputs.</p></div></div><span class="question-toggle" aria-hidden="true">⌄</span></summary>
      <div class="q-grid">
        <div class="q-block"><h4>1 — Question</h4><p>For Sandhill Cranes on the global 2° grid, can the previous week’s reported observation distribution and calendar information predict the current week’s distribution? The target is reported observation-record counts, not total birds or population abundance.</p></div>
        <div class="q-block"><h4>2 — Design</h4><p><strong>Data:</strong> Sandhill Crane eBird observation records aggregated into consecutive Monday–Sunday weekly maps.<br><strong>Target:</strong> Current-week eBird observation-record counts in each grid cell.<br><strong>Features:</strong> Previous-week eBird counts, fixed grid coordinates, and target-week calendar inputs. Q3 does not use CO₂ or temperature.<br><strong>Selected preprocessing:</strong> <code>c0-raw__calendar-on</code>. Bird counts remain raw. Calendar inputs are ISO year standardized using training weeks, plus fixed sine and cosine encodings of ISO week.<br><strong>Split:</strong> Random 80/20 week split (seed 42), using weeks from 2000 onward.<br><strong>Selection note:</strong> This recipe was selected in an earlier weekly GPU study; it has not been re-evaluated with the revised post-2000 random split.<br><strong>Metric:</strong> RMSE between predicted and observed weekly count maps, in reported records per cell; lower values indicate smaller errors.</p></div>
        <div class="q-block full"><h4>3 — Approaches tried</h4><p>Compare the planned K-nearest-neighbors baseline, a time-based neural-network approach if it runs end-to-end, and a version that adds human or environmental features. Include simpler alternatives if the grid representation or model family changes.</p><div class="table-wrap"><table><thead><tr><th>Approach</th><th>Target / features</th><th>Test metric 1</th><th>Test metric 2</th><th>Decision</th></tr></thead><tbody><tr><td>Persistence baseline</td><td class="placeholder">[Copy / seasonal average definition]</td><td>—</td><td>—</td><td>Reference</td></tr><tr><td>KNN</td><td class="placeholder">[Lagged grid, k, weighting]</td><td>—</td><td>—</td><td class="placeholder">[Keep / drop]</td></tr><tr><td>Time-based model</td><td class="placeholder">[Architecture / features]</td><td>—</td><td>—</td><td class="placeholder">[Keep / drop]</td></tr><tr><td>Context-enhanced model</td><td class="placeholder">[Lagged grid + approved contextual features]</td><td>—</td><td>—</td><td class="placeholder">[Keep / drop]</td></tr></tbody></table></div><p class="small-note">Table 3. Evaluate every alternative on the same held-out months. Keep failed or discarded approaches visible with a brief reason.</p></div>
        <div class="q-block"><h4>4 — Implementation</h4><p>The selected model receives the previous week’s bird-count map unchanged and the target week’s calendar inputs. No environmental maps are included. The figure compares an illustrative raw bird map with the identical map supplied to the model, alongside training-distribution summaries; it describes preprocessing and does not report validation or test performance.</p>
          <figure class="viz" style="margin:18px 0 0" aria-labelledby="q3-preprocessed-inputs-heading">
            <div class="viz-label" id="q3-preprocessed-inputs-heading">Q3 · Selected model inputs and preprocessing</div>
            ${html`<img src="${q3PreprocessedInputs}" alt="Paired global maps show the previous-week raw eBird observations and the unchanged bird map passed to the model, with a raw-count training histogram and target-week calendar-input distributions." style="display:block;width:100%;height:auto">`}
            <figcaption class="viz-caption">The paired maps show the same illustrative previous-week input from the post-2000 training set on a shared color scale. Histograms summarize training weeks. Bird inputs remain in raw reported-record counts; only ISO year is standardized using training weeks. Week sine and cosine values are fixed encodings. This is a preprocessing illustration, not an evaluation result.</figcaption>
          </figure>
        </div>
        <div class="q-block"><h4>5 — Results</h4><p class="placeholder">[Report the final held-out performance beside the baseline and point out where prediction error is concentrated.]</p><div class="viz"><div class="viz-label">Figure 6 · Observed versus predicted distribution</div><svg viewBox="0 0 500 115" role="img" aria-label="Placeholder for observed and predicted geographic distribution comparison"><g fill="#dce6d9"><rect x="18" y="20" width="190" height="76" rx="2"/><rect x="292" y="20" width="190" height="76" rx="2"/></g><g fill="#668269" opacity=".75"><circle cx="73" cy="63" r="20"/><circle cx="138" cy="48" r="12"/><circle cx="352" cy="61" r="18"/><circle cx="419" cy="51" r="13"/></g><g fill="#68766b" font-size="11"><text x="18" y="13">Observed holdout month</text><text x="292" y="13">Predicted holdout month</text><text x="219" y="62">vs.</text></g></svg><div class="viz-caption">Replace with same-scale maps or heatmaps; include a residual map if it makes error locations clearer.</div></div></div>
        <div class="q-block full"><h4>6 — Interpretation and limitations</h4><p class="placeholder">[Explain whether persistence predicts the next month better than the chosen baseline. Discuss observation effort, grid resolution, sparse cells, unseen-year generalization, and why apparent similarity may not represent bird movement.]</p></div>
      </div>
    </details>
    <details class="question" name="question-explorer">
      <summary class="question-summary"><div class="question-title"><span class="q-number">Q 04</span><div><h3 class="placeholder">[Final team-defined predictive question]</h3><p>Four questions are required for a three-person team. Use this slot for a question that is genuinely distinct from Q01–Q03, not merely another model for the same question.</p></div></div><span class="question-toggle" aria-hidden="true">⌄</span></summary>
      <div class="q-grid">
        <div class="q-block"><h4>1 — Question</h4><p class="placeholder">[State the exact predictive question, why it matters, and how it changed (or did not change) from the execution plan. A possible direction to evaluate: whether a model generalizes to an unseen year or geographic region.]</p></div>
        <div class="q-block"><h4>2 — Design</h4><p><strong>Data:</strong> <span class="placeholder">[Sources and final analytical subset.]</span><br><strong>Target:</strong> <span class="placeholder">[Operational definition.]</span><br><strong>Features:</strong> <span class="placeholder">[Predictors permitted at prediction time.]</span><br><strong>Baseline:</strong> <span class="placeholder">[Simple comparator.]</span><br><strong>Split:</strong> <span class="placeholder">[Split matched to intended generalization.]</span><br><strong>Metrics:</strong> <span class="placeholder">[Metrics and rationale.]</span></p></div>
        <div class="q-block full"><h4>3 — Approaches tried</h4><p class="placeholder">[List every reasonable approach tried, including alternate feature sets, target definitions, sources, spatial resolutions, and models that did not work. Explain each decision rather than pasting training logs.]</p><div class="table-wrap"><table><thead><tr><th>Approach</th><th>Target / features</th><th>Test metric 1</th><th>Test metric 2</th><th>Decision</th></tr></thead><tbody><tr><td>Baseline</td><td class="placeholder">[Definition]</td><td>—</td><td>—</td><td>Reference</td></tr><tr><td>Model A</td><td class="placeholder">[Feature set]</td><td>—</td><td>—</td><td class="placeholder">[Keep / drop]</td></tr><tr><td>Model B</td><td class="placeholder">[Feature set]</td><td>—</td><td>—</td><td class="placeholder">[Keep / drop]</td></tr></tbody></table></div><p class="small-note">Table 4. Give every approach the same evaluation opportunity before selecting a final one.</p></div>
        <div class="q-block"><h4>4 — Implementation</h4><p class="placeholder">[Document feature timing, preprocessing fit on training data only, missingness strategy, class or count imbalance, hyperparameter selection, and all safeguards against test leakage.]</p></div>
        <div class="q-block"><h4>5 — Results</h4><p class="placeholder">[Compare the result to baseline, refer to the result figure and table by number, and identify the conditions under which errors were greatest.]</p><div class="viz"><div class="viz-label">Figure 7 · Seasonal similarity or generalization result</div><svg viewBox="0 0 500 115" role="img" aria-label="Placeholder for a time-series or generalization result visualization"><path d="M38 15V96H480" fill="none" stroke="#aebcaf"/><path d="M38 79 C88 71 126 38 173 50 S256 24 307 42 S403 69 480 23" fill="none" stroke="#55775d" stroke-width="3"/><path d="M38 64 C110 64 156 63 217 63 S374 63 480 62" fill="none" stroke="#a0ae9e" stroke-width="2" stroke-dasharray="5 5"/><text x="38" y="110" fill="#68766b" font-size="10">Holdout time or region</text></svg><div class="viz-caption">Use this space for the result that best communicates Q04: a time series, calibration plot, map, or error comparison.</div></div></div>
        <div class="q-block full"><h4>6 — Interpretation and limitations</h4><p class="placeholder">[State what the evidence supports, contradicts, or cannot test. Name assumptions, plausible failure modes, and the next experiment the team would run.]</p></div>
      </div>
    </details>
    <div class="purpose-grid" style="margin-top:30px">
      <div class="section-index">Validation</div>
      <div class="purpose-copy">
        <h3 class="subhead">How we compare predictions</h3>
        <p>Across the questions, root mean squared error (RMSE) compares each predicted weekly bird-observation heatmap with the observed target map in reported records per cell per week. Lower RMSE means predictions are closer on average; because errors are squared before averaging, larger misses contribute more. These targets represent reported observations, not estimated population abundance.</p>
        <p>Earlier GPU preprocessing sweeps ranked recipes by pooled validation mean squared error (MSE). For the same pooled cell-level errors, RMSE is the square root of MSE and therefore preserves its ranking. Those sweeps used earlier full-history chronological splits. Their selected recipes are starting conditions for the revised post-2000 random-split studies, not evidence that they are still the best recipes under that split.</p>
      </div>
    </div>
  </div>
</section>
<section id="decisions">
  <div class="wrap">
    <div class="section-head">
      <div class="section-index">10 / Reflection</div>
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
      <p class="small-note">Table 5. Project-level decisions and retrospective evaluation.</p>
    </div>
    <p class="placeholder" style="margin-top:22px;color:var(--muted);font-size:13px">[Add any important decisions not captured above. Be explicit about suggestions made by AI tools, how they were verified, and which decisions remained the team's responsibility.]</p>
  </div>
</section>
<section id="discussion">
  <div class="wrap">
    <div class="section-head">
      <div class="section-index">11 / Conclusions</div>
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
<section id="appendix">
  <div class="wrap">
    <div class="section-head">
      <div class="section-index">12 / Appendix</div>
      <div><h2>OPTIONAL APPENDIX</h2><p class="section-intro">Keep supporting material accessible without interrupting the main report. The final reader should never need raw notebook output to understand the analysis.</p></div>
    </div>
    <div class="planning-grid">
      <article class="plan-card"><span class="plan-kicker">Appendix A</span><h3>Data dictionary and sources</h3><p class="placeholder">[Link or add definitions, units, valid ranges, transformations, the exact source URLs, and the final dataset schema.]</p></article>
      <article class="plan-card"><span class="plan-kicker">Appendix B</span><h3>Dropped approaches</h3><p class="placeholder">[Document additional attempted models or feature sets that would make the main report too long, including why each was not retained.]</p></article>
      <article class="plan-card"><span class="plan-kicker">Delivery checklist</span><h3>Website and code package</h3><p class="placeholder">[Before submission: verify every figure/table number and link; replace illustrative graphics with actual results; open the exported site; provide the live URL and a ZIP; include runnable analysis code, data where required, and a README with run order and libraries.]</p></article>
    </div>
  </div>
</section>
</div>
<footer>
  <div class="wrap footer-inner"><span>PEREGRINE FALCONS · DATA SCIENCE PROJECT</span><span>Predictive analysis of bird migratory patterns</span></div>
</footer>
</div>
