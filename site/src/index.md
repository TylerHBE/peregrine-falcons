---
title: Predictive Analysis of Bird Migratory Patterns
toc: false
---

```js
import {geographicExplorer} from "./components/geographic-explorer-article.js";
import * as topojson from "npm:topojson-client";

const geographicGrid = await FileAttachment("./data/grid_counts.csv").csv({typed: true});
const geographicSamples = await FileAttachment("./data/observation_sample.csv").csv({typed: true});

const geographicAtlas = await fetch(
  import.meta.resolve("npm:world-atlas@2/countries-110m.json")
).then(response => {
  if (!response.ok) throw new Error("Could not load geographic land outlines");
  return response.json();
});

const geographicResources = {
  grid: geographicGrid,
  samples: geographicSamples,
  land: topojson.feature(geographicAtlas, geographicAtlas.objects.land),
  borders: topojson.mesh(
    geographicAtlas,
    geographicAtlas.objects.countries,
    (a, b) => a !== b
  ),
  birdHref: FileAttachment("./assets/bird.svg").href,
  playHref: FileAttachment("./assets/play-button.svg").href,
  pauseHref: FileAttachment("./assets/pause-button.svg").href
};

const co2PreprocessedInputs = await FileAttachment(
  "./data/q1_preprocessed_inputs.png"
).url();

const temperaturePreprocessedInputs = await FileAttachment(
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
      <div><h2>Our Datasets.</h2></div>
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
      <div><h2>What the data reveals before modeling.</h2><p class="section-intro">Now to understand our main dataset and what the "observations" represent.</p></div>
    </div>
    <h3 class="subhead">Understanding the Data Behind Our Predictions</h3>
    <!-- The geographic explainer is intentionally a separate, reusable component.
         Its data and JS logic live outside this report's long HTML body. -->
    <div class="eda-interactive-explainer">
      ${geographicExplorer({...geographicResources, Inputs, html, invalidation})}
    </div>
    <p class="small-note" style="margin-top:18px;line-height:1.65">
      <strong>How this relates to our models:</strong> This exploratory explanation
      summarizes Sandhill Crane observation records by calendar month in fixed 5° cells.
      The team's modeling preparation instead uses weekly observations on a global 2° grid.
      The interactive 5° map illustrates geographic aggregation, not the exact model input.
    </p>
    <p class="small-note" style="margin-top:18px;line-height:1.65">
    <strong>Why use a sample?</strong> To keep individual observations readable, we display up to 120 sampled records per year and month. The first three explanatory views use this sample, while the complete-data option displays geographic counts calculated from all qualifying records.
    </p>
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
          <tr><th scope="row">Q1 · Temperature</th><td><span class="input-pill bird">Raw counts</span></td><td><span class="input-pill unused">Zero</span></td><td><span class="input-pill environment">Standardized</span></td><td><span class="input-pill position">Fixed −1 to 1</span></td><td><span class="input-pill calendar">On</span></td></tr>
          <tr><th scope="row">Q2 · CO₂</th><td><span class="input-pill bird">Raw counts</span></td><td><span class="input-pill environment">Min–max</span></td><td><span class="input-pill unused">Zero</span></td><td><span class="input-pill position">Fixed −1 to 1</span></td><td><span class="input-pill calendar">On</span></td></tr>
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
      <article class="plan-card"><span class="plan-kicker">3 · Inputs and coverage</span><h3>Maintaining data quality</h3><p>Q1 adds monthly ERA5 2 m temperature, converted from Kelvin to Celsius; Q2 adds monthly JMA surface CO₂. For each weekly example, monthly environmental maps are day-weighted by the number of days each month overlaps the week; these are weekly aggregates of monthly estimates, not weekly observations. Environmental scaling is fitted on training weeks and cells only. eBird coverage and data quality vary over time, so the project has used 2000 as a cutoff. Finally, a cell count represents observation records, not the number of individual birds.</p></article>
    </div>
    <div>
      <img class="image" src = "images/visualization.png" alt="Line chart of observations vs time. The graph shows the observations skyrocketing shortly after the 2000s">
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
      <summary class="question-summary"><div class="question-title"><span class="q-number">Q 01</span><div><h3>Can current-week temperature help predict where Sandhill Crane observations will be reported?</h3><p>We predict weekly eBird observation-record counts using current-week ERA5 temperature, the previous week’s bird observations, and target-week calendar inputs.</p></div></div><span class="question-toggle" aria-hidden="true">⌄</span></summary>
      <div class="q-grid">
        <div class="q-block"><h4>1 — Question</h4><p>Can weekly ERA5 2 m temperature estimates, together with the previous week’s reported bird distribution and target-week calendar information, help predict where Sandhill Crane observations will be reported? The target is reported eBird records, not total birds or population abundance.</p></div>
        <div class="q-block"><h4>2 — Design</h4><p><strong>Data:</strong> eBird observations and monthly ERA5 2 m temperature, converted from Kelvin to Celsius and represented as weekly maps on a shared global 2° grid.<br><strong>Target:</strong> Current-week eBird observation-record counts in each grid cell.<br><strong>Features:</strong> Previous-week bird counts, current-week temperature, fixed x/y coordinates, and a separate target-week calendar vector.<br><strong>Baseline:</strong> Persistence, which uses the previous week’s map as this week’s prediction.<br><strong>Evaluation:</strong> RMSE and MAE on the reported held-out test set; the shared report describes the current protocol as a random 80/20 split of weeks from 2000 onward with seed 42.</p></div>
        <div class="q-block full"><h4>3 — Approaches tried</h4>
          <div class="table-wrap"><table><thead><tr><th>Approach</th><th>Target / features</th><th>RMSE</th><th>MAE</th><th>Decision</th></tr></thead><tbody><tr><td>Persistence baseline</td><td>Previous-week observation map</td><td>8.0967</td><td>0.3084</td><td>Reference</td></tr><tr><td>Deep network</td><td>Previous-week map + temperature</td><td>6.7316</td><td>0.1739</td><td>Best of reported models</td></tr><tr><td>Convolutional network</td><td>Previous-week map + temperature</td><td>15.4682</td><td>0.4078</td><td>Not selected</td></tr></tbody></table></div>
          <p class="small-note">Table 1. Reported held-out results; lower RMSE and MAE indicate smaller errors.</p>
        </div>
        <div class="q-block"><h4>4 — Implementation</h4><p>The selected preprocessing recipe is <code>c0-raw__c2-standard__calendar-on</code>: the model receives the previous week’s bird-count map unchanged, the current week’s ERA5 temperature in °C standardized with training data, fixed x/y coordinate channels, and a separate target-week calendar vector (training-standardized ISO year plus fixed sine/cosine encodings of ISO week). Targets remain raw observation-record counts. This recipe was selected in an earlier GPU study and has not been re-ranked on the revised post-2000 random split.</p>
          <figure class="viz" style="margin:18px 0 0" aria-labelledby="q1-temperature-preprocessed-inputs-heading">
            <div class="viz-label" id="q1-temperature-preprocessed-inputs-heading">Figure 3 · Q1 temperature inputs and preprocessing</div>
            ${html`<img src="${temperaturePreprocessedInputs}" alt="Previous-week eBird observation counts and current-week ERA5 temperature shown as global maps, with temperature before and after standardization, training-distribution histograms, and target-week calendar-input distributions." style="display:block;width:100%;height:auto">`}
            <figcaption class="viz-caption">Maps show one illustrative target week from the post-2000 training set. Histograms summarize training weeks. The bird map remains in raw record counts; the temperature mean and standard deviation and ISO-year standardization are fitted on training weeks only. Calendar sine and cosine values are fixed encodings. This is a preprocessing illustration, not an evaluation result.</figcaption>
          </figure>
        </div>
        <div class="q-block full"><h4>5 — Interpretation and limitations</h4><p>Among the reported runs, the deep network has lower RMSE and MAE than persistence, while the convolutional network performs worse on both metrics. This comparison shows that these model runs differ in predictive accuracy; it does not isolate temperature’s contribution unless the models, split, and all other inputs are held constant.</p></div>
      </div>
    </details>
    <details class="question" name="question-explorer">
      <summary class="question-summary"><div class="question-title"><span class="q-number">Q 02</span><div><h3>Can current-week CO₂ help predict where Sandhill Crane observations will be reported?</h3><p>We predict weekly eBird observation-record counts using current-week JMA CO₂, the previous week’s bird observations, and target-week calendar inputs.</p></div></div><span class="question-toggle" aria-hidden="true">⌄</span></summary>
      <div class="q-grid">
        <div class="q-block"><h4>1 — Question</h4><p>Can weekly JMA surface CO₂ estimates, together with the previous week’s reported bird distribution and target-week calendar information, help predict where Sandhill Crane observations will be reported? The target is reported eBird records, not total birds or population abundance.</p></div>
        <div class="q-block"><h4>2 — Design</h4><p><strong>Data:</strong> eBird observations and monthly JMA surface CO₂, represented as weekly maps on a shared global 2° grid.<br><strong>Target:</strong> Current-week eBird observation-record counts in each grid cell.<br><strong>Features:</strong> Previous-week bird counts, current-week CO₂, fixed x/y coordinates, and a separate target-week calendar vector.<br><strong>Baseline:</strong> Persistence, which uses the previous week’s map as this week’s prediction.<br><strong>Evaluation:</strong> RMSE and MAE on the reported held-out test set; the shared report describes the current protocol as a random 80/20 split of weeks from 2000 onward with seed 42.</p></div>
        <div class="q-block full"><h4>3 — Approaches tried</h4>
          <div class="table-wrap"><table><thead><tr><th>Approach</th><th>Target / features</th><th>RMSE</th><th>MAE</th><th>Decision</th></tr></thead><tbody><tr><td>Persistence baseline</td><td>Previous-week observation map</td><td>8.0967</td><td>0.3084</td><td>Reference</td></tr><tr><td>Convolutional network</td><td>Previous-week map + CO₂</td><td>2.7469</td><td>0.0446</td><td>Best reported errors</td></tr></tbody></table></div>
          <p class="small-note">Table 2. Reported held-out results; lower RMSE and MAE indicate smaller errors.</p>
        </div>
        <div class="q-block"><h4>4 — Implementation</h4><p>The selected preprocessing recipe is <code>c0-raw__c1-minmax__calendar-on</code>: the model receives the previous week’s bird-count map unchanged, the current week’s JMA CO₂ map min–max scaled using training data, fixed x/y coordinate channels, and a separate target-week calendar vector (training-standardized ISO year plus fixed sine/cosine encodings of ISO week). Targets remain raw observation-record counts. This recipe was selected in an earlier GPU study and has not been re-ranked on the revised post-2000 random split.</p>
          <figure class="viz" style="margin:18px 0 0" aria-labelledby="q2-co2-preprocessed-inputs-heading">
            <div class="viz-label" id="q2-co2-preprocessed-inputs-heading">Figure 4 · Q2 CO₂ inputs and preprocessing</div>
            ${html`<img src="${co2PreprocessedInputs}" alt="Previous-week eBird observation counts and current-week JMA CO₂ shown as global maps, with CO₂ before and after min-max scaling, training-distribution histograms, and target-week calendar-input distributions." style="display:block;width:100%;height:auto">`}
            <figcaption class="viz-caption">Maps show one illustrative target week from the post-2000 training set. Histograms summarize training weeks. The bird map remains in raw record counts; CO₂ min–max parameters and ISO-year standardization are fitted on training weeks only. Calendar sine and cosine values are fixed encodings. This is a preprocessing illustration, not an evaluation result.</figcaption>
          </figure>
        </div>
        <div class="q-block full"><h4>5 — Interpretation and limitations</h4><p>The reported convolutional model has lower RMSE and MAE than the persistence baseline. This is evidence of lower error for this model and evaluation run, but it does not by itself show that CO₂ caused or independently explains the predicted distribution; that requires a matched comparison with the same architecture and split with CO₂ removed.</p></div>
      </div>
    </details>
    <details class="question" name="question-explorer">
      <summary class="question-summary"><div class="question-title"><span class="q-number">Q 03</span><div><h3>Can the previous week’s geographic distribution predict this week’s distribution?</h3><p>We predict weekly eBird observation-record counts across the global grid from the previous week’s bird observations and target-week calendar inputs.</p></div></div><span class="question-toggle" aria-hidden="true">⌄</span></summary>
      <div class="q-grid">
        <div class="q-block"><h4>1 — Question</h4><p>Can the previous week’s eBird observation map and target-week calendar information predict where Sandhill Crane observations will be reported this week? The target is reported observation records rather than the number of individual birds.</p></div>
        <div class="q-block"><h4>2 — Design</h4><p><strong>Data:</strong> eBird weekly observation records from 2000 onward on a fixed global 2° grid.<br><strong>Target:</strong> Current-week reported observation-record count in each grid cell.<br><strong>Features:</strong> Previous-week bird counts, fixed x/y coordinates, and a separate target-week calendar vector; neither CO₂ nor temperature is used.<br><strong>Baseline:</strong> Persistence, which copies the previous week’s map.<br><strong>Split:</strong> Random 80/20 split of eligible weeks using seed 42; calendar scaling is fitted on training weeks only.<br><strong>Metrics:</strong> RMSE and MAE on the reported held-out test set.</p></div>
        <div class="q-block full"><h4>3 — Approaches tried</h4>
          <div class="table-wrap"><table><thead><tr><th>Approach</th><th>Target / features</th><th>RMSE</th><th>MAE</th><th>Decision</th></tr></thead><tbody><tr><td>Persistence baseline</td><td>Previous-week observation map</td><td>8.0967</td><td>0.3084</td><td>Reference</td></tr><tr><td>Deep network</td><td>Previous-week map + calendar</td><td>7.1639</td><td>0.3406</td><td>Mixed: lower RMSE, higher MAE</td></tr></tbody></table></div>
          <p class="small-note">Table 3. Reported held-out results; lower RMSE and MAE indicate smaller errors.</p>
        </div>
        <div class="q-block"><h4>4 — Implementation</h4><p>Our selected preprocessing condition is <code>c0-raw__calendar-on</code>. Each example uses a float32 global map with the previous week’s raw eBird counts in channel 0, zero-filled unused CO₂ and temperature channels, and fixed x/y coordinate channels. A separate calendar input contains training-standardized ISO year and fixed sine/cosine encodings of target ISO week. The current week’s target remains raw counts in Tyler’s x-major 16,200-cell order; missing reporting weeks are not filled with zero, and lag pairs do not cross gaps. The preparation module uses a random 80/20 split after 2000 with seed 42.</p>
          <figure class="viz" style="margin:18px 0 0" aria-labelledby="q3-previous-week-inputs-heading">
            <div class="viz-label" id="q3-previous-week-inputs-heading">Figure 5 · Q3 previous-week inputs and preprocessing</div>
            ${html`<img src="${q3PreprocessedInputs}" alt="Previous-week raw eBird observation map and the unchanged bird map supplied to the model, with count and calendar input summaries." style="display:block;width:100%;height:auto">`}
            <figcaption class="viz-caption">Bird-count inputs are unchanged from raw reported records. ISO year is standardized using training weeks; the seasonal sine and cosine features are fixed. This figure illustrates preprocessing, not model performance.</figcaption>
          </figure>
          <p class="small-note">The repository’s existing Q3 dense-network training code applies log1p to previous-week counts and, when early stopping is enabled, monitors the held-out test set. Therefore the scores in Table 3 should not yet be described as an evaluation of this raw-count preprocessing condition; a matched run with validation separate from test is needed.</p>
        </div>
        <div class="q-block full"><h4>5 — Interpretation and limitations</h4><p>The reported deep network has lower RMSE but higher MAE than persistence. The two metrics therefore give a mixed comparison; the result does not support saying the network is uniformly better. It predicts reported sightings, and its score should be interpreted with the implementation and test-set caveat above.</p></div>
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
          <tr><td>Data sources</td><td>eBird alone, plus global environmental products including CAMS and JMA for CO₂ and ERA5 for temperature.</td><td>Used eBird reports as the target, ERA5 monthly 2 m temperature for Q1, and JMA monthly surface CO₂ for Q2. JMA was more manageable to download and combine than the very large CAMS files.</td><td>Yes, with clear labels that eBird is reported sightings and ERA5/JMA grids are estimates.</td></tr>
          <tr><td>Weekly maps and alignment</td><td>Monthly versus weekly observations; nearest-cell assignment versus area-weighted regridding.</td><td>Count valid eBird records by ISO week on a shared global 2° grid. Regrid environmental data by geographic overlap and day-weight monthly maps into each week. This keeps more time steps than monthly targets while acknowledging the environmental sources remain monthly.</td><td>Yes, but preserve missing reporting weeks as gaps and avoid implying weekly environmental measurements.</td></tr>
          <tr><td>Target definition</td><td>Population abundance or individual movement versus reported-record maps.</td><td>Predict current-week eBird observation-record counts by cell, including valid X records; do not sum the number of birds reported. This matches the source data.</td><td>Yes. Call the target reported observations, never a population census.</td></tr>
          <tr><td>Preprocessing choices</td><td>Raw inputs, standardization, min–max scaling, L2 normalization, and log1p bird-count variants.</td><td>Selected Q1 temperature: <code>c0-raw__c2-standard__calendar-on</code>; Q2 CO₂: <code>c0-raw__c1-minmax__calendar-on</code>; Q3 previous-week maps: <code>c0-raw__calendar-on</code>. Keep targets in raw counts and fit numeric scalers on training weeks.</td><td>Keep the methods modular, but re-evaluate the selected recipes under the final split before treating them as optimal; the earlier GPU rankings used a different time range and split.</td></tr>
          <tr><td>Train/test split</td><td>Chronological holdout versus random week assignment.</td><td>After reviewing the increase in reporting volume over time, the group chose a random 80/20 split with seed 42 on data from 2000 onward so both subsets represent the observed period.</td><td>For within-period interpolation, yes. Adjacent weeks can land in both sets, so this does not establish performance on future years; use a time-blocked test for that goal.</td></tr>
          <tr><td>Evaluation</td><td>RMSE alone versus MAE and a persistence baseline.</td><td>Report RMSE and MAE in observation-record units and compare with copying the previous week’s map. The baseline tests whether a model adds predictive value beyond persistence.</td><td>Yes, while reading both metrics because they can disagree, as they do for the current Q3 results.</td></tr>
          <tr><td>AI-assisted work</td><td>Use AI suggestions directly versus checking them against project evidence.</td><td>AI assisted with code, diagnostics, and explanations. The team checked implementation details against dataset documentation, Tyler’s code, and GPU outputs; the group made the final data and split decisions.</td><td>Use it as a coding and writing aid, with human review of data assumptions and conclusions.</td></tr>
        </tbody>
      </table>
      <p class="small-note">Table 4. Project-level decisions and retrospective evaluation.</p>
    </div>
    <div class="purpose-grid" style="margin-top:34px">
      <div class="section-index">Visualization</div>
      <div class="purpose-copy">
        <h3 class="subhead">Visualization design and reflection</h3>
        <p>We designed an interactive geographic visualization to help readers understand the data behind our predictive models, rather than simply presenting model results. The explanatory narrative moves from individual Sandhill Crane observation records, to geographic binning, to aggregated distributions. Readers can explore records by year, month, and geographic extent while seeing how the same observations are assigned to fixed 5° geographic cells. This makes clear that eBird reports are sightings, not direct estimates of bird population.</p>
        <p>We prepared the data in Google Colab, validating and aggregating observations into fixed cells and producing reproducible samples for display. We then developed the visualization with Observable Framework, Observable Plot, D3.js, JavaScript, and CSS on a separate development page before integrating it into the Exploratory Analysis section. We refined the visual encodings, sampling, color scales, and accessible interactions based on peer and AI feedback, aiming for an intuitive map that does not imply more certainty than the data supports.</p>
        <p>Optional observation and cell highlighting lets readers trace how individual records contribute to a geographic aggregate. The visualization gives readers a clearer account of the dataset and its transformations while emphasizing the limits of sighting data.</p>
      </div>
    </div>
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
        <p>Across all three questions, the shared challenge is predicting where eBird reports will appear from week to week. The previous week’s map provides a useful reference. The reported CO₂ model has lower errors than persistence; for temperature, the deep network improves on persistence while the convolutional network performs worse. In Q3, the previous-week-only network lowers RMSE but has higher MAE. Table 5 collects the reported comparisons. Together, these findings suggest that weekly reporting patterns contain predictive structure, but they do not yet show that temperature or CO₂ adds reliable information beyond the previous distribution. The models predict reported sightings, not bird movement or population change.</p>
        <p>These comparisons are preliminary. The environmental recipes were selected in earlier GPU studies using a different time range and split. The Q3 dense-network code also applies a log transform to bird inputs and can use the held-out test set for early stopping, so its reported score does not cleanly evaluate the raw-count preprocessing condition described here. Matched runs with consistent inputs, validation separate from test, and an environmental-feature ablation are needed before drawing stronger conclusions.</p>
        <div class="table-wrap">
          <table>
            <thead><tr><th scope="col">Question</th><th scope="col">Model</th><th scope="col">Inputs</th><th scope="col">RMSE<br>(records/cell/week)</th><th scope="col">MAE<br>(records/cell/week)</th></tr></thead>
            <tbody>
              <tr><th scope="row">Q1 · Temperature</th><td>Persistence baseline</td><td>Previous-week map</td><td>8.0967</td><td>0.3084</td></tr>
              <tr><th scope="row">Q1 · Temperature</th><td>Deep network</td><td>Previous-week map + temperature</td><td>6.7316</td><td>0.1739</td></tr>
              <tr><th scope="row">Q1 · Temperature</th><td>Convolutional network</td><td>Previous-week map + temperature</td><td>15.4682</td><td>0.4078</td></tr>
              <tr><th scope="row">Q2 · CO₂</th><td>Persistence baseline</td><td>Previous-week map</td><td>8.0967</td><td>0.3084</td></tr>
              <tr><th scope="row">Q2 · CO₂</th><td>Convolutional network</td><td>Previous-week map + CO₂</td><td>2.7469</td><td>0.0446</td></tr>
              <tr><th scope="row">Q3 · Previous week</th><td>Persistence baseline</td><td>Previous-week map</td><td>8.0967</td><td>0.3084</td></tr>
              <tr><th scope="row">Q3 · Previous week</th><td>Deep network</td><td>Previous-week map + calendar</td><td>7.1639</td><td>0.3406</td></tr>
            </tbody>
          </table>
          <p class="small-note">Table 5. Model metrics as currently reported for each question. Lower values indicate smaller errors. Comparisons are within each question; differences across questions do not isolate the effect of a single input because model architectures and evaluation details vary. Q3 has the test-set and input-transformation caveat described above.</p>
        </div>
        <div class="callout">“A useful prediction is not just accurate — it is clear about where, when, and why it may fail.”</div>
        <h3 class="subhead">Using these models responsibly</h3>
        <p>These models are best treated as exploratory tools for studying broad weekly patterns in reported Sandhill Crane observations. They should not be used as a census, an individual-bird migration tracker, or evidence that an environmental variable caused a change. eBird reports depend on where and when people observe; the 2° grid also smooths local detail, and the temperature and CO₂ inputs are monthly estimates aggregated into weeks.</p>
        <p>The random 80/20 split measures performance on withheld weeks from the same post-2000 period, not on future years. Results apply to the data, species, and evaluation runs described here. Before operational use, the models need a clean held-out evaluation with a time-based split, matched baselines, and uncertainty checks across years and regions.</p>
        <h3 class="subhead" style="margin-top:34px">What we learned</h3>
        <p>This project showed us that predictive modeling starts with defining exactly what the data can support. We chose reported records as the target because eBird does not track every bird or every individual journey. Combining sources also required choices about week boundaries, spatial grids, missing reporting weeks, and how to scale highly uneven inputs; those decisions shape what the model can learn.</p>
        <p>We also learned to judge a complex model against a simple persistence baseline, to examine more than one error metric, and to fit preprocessing only on training data. A random split can answer whether a model predicts held-out weeks drawn from the same period, but not whether it forecasts later years. Finally, a strong score is not enough on its own: we must verify that the reported run used the intended inputs and split before interpreting what it says.</p>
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
