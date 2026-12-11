import {
  aggregateSampleCounts,
  cellForObservation,
  cellKey,
  geographicExplainerPlot,
  inRegion,
  monthlySampleColorCap
} from "./geographic-explainer.js";

/**
 * Shared geographic explanatory article used by the development page and
 * the final report. File attachments, DOM helpers, and Observable's
 * invalidation promise are provided by the calling Framework page.
 */
export function geographicExplorer({
  grid,
  samples,
  land,
  borders,
  birdHref,
  playHref,
  pauseHref,
  Inputs,
  html,
  invalidation
}) {
  const years = Array.from(
    {length: Math.max(...grid.map(d => d.year)) -
             Math.min(...grid.map(d => d.year)) + 1},
    (_, i) => Math.min(...grid.map(d => d.year)) + i
  );

  const monthNames = [
    "January", "February", "March", "April",
    "May", "June", "July", "August",
    "September", "October", "November", "December"
  ];
  const sortedCounts = grid
    .map(d => d.records)
    .sort((a, b) => a - b);

  const completeColorCap = Math.max(
    1,
    sortedCounts[
      Math.floor((sortedCounts.length - 1) * 0.98)
    ]
  );
  const sampleColorCap = monthlySampleColorCap(samples);
  const highlightColor = "#B7410E";

  // The CSV has no record ID. A row's original source position is therefore
  // paired with its fields, giving every record a local, reproducible identity
  // even when two observations share coordinates or all visible fields.
  const sourceOrder = new Map(samples.map((d, index) => [d, index]));

  function observationKey(d) {
    return [
      d.year,
      d.month,
      d.date instanceof Date ? d.date.toISOString().slice(0, 10) : d.date,
      d.latitude,
      d.longitude,
      d.reported_count,
      sourceOrder.get(d)
    ].join("|");
  }

  // Select one representative observation per occupied cell. Prefer examples
  // that demonstrate grouping (at least two records per cell), but cycle across
  // different geographic regions instead of stepping through a dense cluster.
  function observationExamples(
    observations,
    region,
    aggregateCounts = aggregateSampleCounts(observations, region)
  ) {
    const countsByCell = new Map(
      aggregateCounts.map(d => [cellKey(d), d.records])
    );
    const duplicates = new Map();
    for (const observation of observations) {
      const position = `${observation.latitude}:${observation.longitude}`;
      duplicates.set(position, (duplicates.get(position) ?? 0) + 1);
    }

    const bestByCell = new Map();
    for (const observation of observations) {
      const cell = cellForObservation(observation, region);
      if (!cell) continue;
      const entry = {
        observation,
        key: observationKey(observation),
        cell,
        cellRecords: countsByCell.get(cellKey(cell)) ?? 0,
        coordinateRecords: duplicates.get(
          `${observation.latitude}:${observation.longitude}`
        ) ?? 0
      };
      const key = cellKey(cell);
      const current = bestByCell.get(key);
      if (!current ||
          entry.coordinateRecords < current.coordinateRecords ||
          (entry.coordinateRecords === current.coordinateRecords &&
           entry.key.localeCompare(current.key, undefined, {numeric: true}) < 0)) {
        bestByCell.set(key, entry);
      }
    }

    const candidates = Array.from(bestByCell.values());
    if (!candidates.length) return [];

    // The initial example should illustrate aggregation without an extremely
    // crowded cluster. Stable keys break ties reproducibly.
    candidates.sort((a, b) => {
      const aSingle = a.cellRecords < 2 ? 1 : 0;
      const bSingle = b.cellRecords < 2 ? 1 : 0;
      if (aSingle !== bSingle) return aSingle - bSingle;
      if (a.coordinateRecords !== b.coordinateRecords) {
        return a.coordinateRecords - b.coordinateRecords;
      }
      if (a.cellRecords !== b.cellRecords) {
        return Math.abs(a.cellRecords - 4) - Math.abs(b.cellRecords - 4);
      }
      return a.key.localeCompare(b.key, undefined, {numeric: true});
    });

    function geographicSeparation(a, b) {
      const latA = Number(a.observation.latitude) * Math.PI / 180;
      const latB = Number(b.observation.latitude) * Math.PI / 180;
      const lonDelta = (
        Number(b.observation.longitude) - Number(a.observation.longitude)
      ) * Math.PI / 180;
      const cosAngle = Math.sin(latA) * Math.sin(latB) +
        Math.cos(latA) * Math.cos(latB) * Math.cos(lonDelta);
      return Math.acos(Math.max(-1, Math.min(1, cosAngle)));
    }

    const sequence = [candidates.shift()];
    while (candidates.length) {
      const current = sequence[sequence.length - 1];
      let chosen = 0;
      let greatestDistance = -1;
      for (let i = 0; i < candidates.length; i++) {
        const distance = geographicSeparation(current, candidates[i]);
        if (distance > greatestDistance + 1e-12) {
          greatestDistance = distance;
          chosen = i;
        }
      }
      sequence.push(candidates.splice(chosen, 1)[0]);
    }
    return sequence;
  }

  function displayDate(value) {
    return value instanceof Date
      ? value.toISOString().slice(0, 10)
      : String(value ?? "Unknown");
  }

  function displayCoordinate(value) {
    const coordinate = Number(value);
    return Number.isFinite(coordinate) ? `${coordinate.toFixed(4)}°` : "Unknown";
  }

  function displayReportedCount(value) {
    const text = String(value ?? "").trim();
    const numeric = Number(text);
    return !text || /^x$/i.test(text) || !Number.isFinite(numeric)
      ? "Unknown"
      : numeric.toLocaleString();
  }

  function cellBounds(cell) {
    return {
      latitude: `${cell.lat_bin}° to ${cell.lat_bin + 5}°`,
      longitude: `${cell.lon_bin}° to ${cell.lon_bin + 5}°`
    };
  }

    const yearControl = Inputs.range(
      [years[0], years[years.length - 1]],
      {
        label: "Year",
        step: 1,
        value: years.includes(2025) ? 2025 : years[years.length - 1]
      }
    );
    const monthControl = Inputs.range([1, 12], {
      label: "Month",
      step: 1,
      value: 7
    });
    const explorer = html`<section class="geographic-article">
      <header class="geographic-article-header">
        <h2 class="geographic-intro">
           eBird observations provide the primary bird data we analyze. 
           Explore how individual Sandhill Crane observations can be transformed into a geographic distribution.
        </h2>
      </header>
      <section class="geographic-explorer">
      <aside class="geographic-narrative" aria-label="Narrative stages">
        <ol class="geographic-narrative-stages">
          <li class="geographic-narrative-stage" data-stage="Observations">
            <h2>01. What is an observation?</h2>
            <p>
              In the eBird data, an observation may include a numeric count 
              of birds or an "X" (which, in this visualization, is "unknown"),
               indicating that the species was reported but the number of 
               individuals is unknown.
            </p>
            <p>
              Things to consider <br>
              1. A change in the number of reported observations is not
               evidence, by itself, of population change.
              <br>
              2. There are other factors that play in reports, such as 
              weather and human observation activity.
              <br>
              3. A species that is not reported or not in the dataset 
              does not necessarily mean the species is absent due to the nature of the data.
            </p>
            
            <button class="geographic-stage-button" type="button"
              data-stage="Observations" aria-pressed="true">
              Explore observations
            </button>
            <button class="geographic-example-toggle" type="button"
              data-stage="Observations" aria-pressed="false">
              Follow an example observation
            </button>
            <div class="geographic-example-details" data-detail-stage="Observations"
              aria-live="polite" hidden></div>
          </li>
          <li class="geographic-narrative-stage" data-stage="Geographic binning">
            <h2>02. How are observations grouped?</h2>
            <p>
              To compare locations, we divide the map into geographic cells. 
              Each observation is assigned to a cell based on its coordinates.
              Darker cells contain more reported records.
            </p>
            <button class="geographic-stage-button" type="button"
              data-stage="Geographic binning" aria-pressed="false">
              Reveal the geographic grid
            </button>
            <button class="geographic-example-toggle" type="button"
              data-stage="Geographic binning" aria-pressed="false">
              Follow an example observation
            </button>
            <div class="geographic-example-details" data-detail-stage="Geographic binning"
              aria-live="polite" hidden></div>
          </li>
          <li class="geographic-narrative-stage" data-stage="Distribution">
            <h2>03. What does the geographic distribution reveal?</h2>
            <p>Color summarizes observation records within each cell. 
            These geographic summaries can help identify spatial patterns 
            and provide structured data for predictive models.</p>
            <button class="geographic-stage-button" type="button"
              data-stage="Distribution" aria-pressed="false">
              Explore the distribution
            </button>
            <button class="geographic-example-toggle" type="button"
              data-stage="Distribution" aria-pressed="false">
              Follow an example observation
            </button>
            <div class="geographic-example-details" data-detail-stage="Distribution"
              aria-live="polite" hidden></div>
            <div class="geographic-scope-controls" hidden
              aria-label="Distribution data scope">
              <span>Data scope</span>
              <button type="button" data-scope="sample" aria-pressed="true">
                Sampled records
              </button>
              <button type="button" data-scope="complete" aria-pressed="false">
                Explore the complete dataset
              </button>
            </div>
          </li>
        </ol>
      </aside>
      <section class="geographic-map-panel" aria-label="Geographic visualization">
        <div class="geographic-explorer-controls" aria-label="Temporal map controls">
          <div class="geographic-slider-control">
            ${yearControl}
            <button class="geographic-playback-button" type="button"
              aria-label="Play year" aria-pressed="false">
              <img src=${playHref} alt="">
            </button>
          </div>
          <div class="geographic-slider-control">
            ${monthControl}
            <button class="geographic-playback-button" type="button"
              aria-label="Play month" aria-pressed="false">
              <img src=${playHref} alt="">
            </button>
          </div>
        </div>
        <p class="geographic-selected-period"></p>
        <p class="geographic-data-summary"></p>
        <div class="geographic-map"></div>
        <fieldset class="geographic-extent-footer">
        
          <label class="geographic-extent-choice">
            <input type="radio" name="geographic-extent" value="North America" checked>
            <span>North America</span>
          </label>
          <label class="geographic-extent-choice">
            <input type="radio" name="geographic-extent" value="Global">
            <span>Global</span>
          </label>
        </fieldset>
        <p class="viz-caption geographic-distribution-caption" hidden></p>
      </section>
      </section>
    </section>`;

    const [yearButton, monthButton] = explorer.querySelectorAll(
      ".geographic-playback-button"
    );
    const map = explorer.querySelector(".geographic-map");
    const period = explorer.querySelector(".geographic-selected-period");
    const dataSummary = explorer.querySelector(".geographic-data-summary");
    const caption = explorer.querySelector(".geographic-distribution-caption");
    const narrativeStages = explorer.querySelectorAll(
      ".geographic-narrative-stage"
    );
    const stageButtons = explorer.querySelectorAll(
      ".geographic-stage-button"
    );
    const scopeControls = explorer.querySelector(
      ".geographic-scope-controls"
    );
    const scopeButtons = explorer.querySelectorAll(
      ".geographic-scope-controls button"
    );
    const extentOptions = explorer.querySelectorAll(
      'input[name="geographic-extent"]'
    );
    const exampleToggles = explorer.querySelectorAll(".geographic-example-toggle");
    const detailPanels = new Map(
      Array.from(
        explorer.querySelectorAll(".geographic-example-details")
      ).map(panel => [panel.dataset.detailStage, panel])
    );
    // This is the shared representation state: narrative buttons and the map
    // always read and update the same stage, scope, and selected example.
    let representationState = {
      stage: "Observations",
      countScope: "sample",
      exampleActive: false,
      selectedObservationKey: null
    };
    let playing = null;
    let timer = null;

    function state() {
      return {
        region: explorer.querySelector(
          'input[name="geographic-extent"]:checked'
        )?.value ?? "North America",
        year: Number(yearControl.value),
        month: Number(monthControl.value),
        ...representationState
      };
    }

    function setRepresentation(stage, countScope = "sample") {
      representationState = {...representationState, stage, countScope};
      render();
    }

    function updateNarrativeState(sampleTotal) {
      const {stage, countScope, exampleActive} = representationState;
      for (const item of narrativeStages) {
        item.classList.toggle("is-active", item.dataset.stage === stage);
      }
      for (const [detailStage, panel] of detailPanels) {
        panel.hidden = detailStage !== stage || !exampleActive;
      }
      for (const button of stageButtons) {
        button.setAttribute(
          "aria-pressed",
          String(button.dataset.stage === stage)
        );
      }
      for (const button of exampleToggles) {
        const activeHere = exampleActive && button.dataset.stage === stage;
        button.textContent = activeHere
          ? "Hide example"
          : "View a sample";
        button.setAttribute("aria-pressed", String(activeHere));
        button.disabled = sampleTotal === 0 && !activeHere;
      }
      scopeControls.hidden = stage !== "Distribution";
      for (const button of scopeButtons) {
        button.setAttribute(
          "aria-pressed",
          String(button.dataset.scope === countScope)
        );
      }
    }

    function fillDetails(panel, entries, explanation = null, action = null) {
      const doc = explorer.ownerDocument;
      const list = doc.createElement("dl");
      list.className = "geographic-example-list";
      for (const [label, value] of entries) {
          const term = doc.createElement("dt");
          term.textContent = label;
          const definition = doc.createElement("dd");
          definition.textContent = value;
          list.append(term, definition);
      }
      panel.replaceChildren(list);
      if (explanation) {
          const note = doc.createElement("p");
          note.className = "geographic-example-note";
          note.textContent = explanation;
          panel.append(note);
      }
      if (action) panel.append(action);
      }

    function fillEmptyDetails(panel) {
      const document = explorer.ownerDocument;
      const message = document.createElement("p");
      message.className = "geographic-example-empty";
      message.textContent =
        "No sampled observation records are available for this period and " +
        "geographic extent. Change the year, month, or extent to see an example.";
      panel.replaceChildren(message);
    }

    function updateExampleDetails(
      selectedExample,
      exampleCount,
      sampleCounts,
      activeCounts,
      countScope
    ) {
      // Keep the article clean until the reader explicitly follows an example.
      if (!representationState.exampleActive) {
        for (const panel of detailPanels.values()) panel.replaceChildren();
        return;
      }
      if (!selectedExample) {
        for (const panel of detailPanels.values()) fillEmptyDetails(panel);
        return;
      }

      const {observation, cell} = selectedExample;
      const bounds = cellBounds(cell);
      const key = cellKey(cell);
      const sampled = sampleCounts.find(d => cellKey(d) === key)?.records ?? 0;
      const active = activeCounts.find(d => cellKey(d) === key)?.records ?? 0;

      const another = explorer.ownerDocument.createElement("button");
      another.className = "geographic-next-observation";
      another.type = "button";
      another.textContent = "Explore another location";
      another.addEventListener("click", showAnotherObservation);

      fillDetails(
        detailPanels.get("Observations"),
        [
          ["Date", displayDate(observation.date)],
          ["Coordinates", `${displayCoordinate(observation.latitude)} latitude, ` +
            `${displayCoordinate(observation.longitude)} longitude`],
          ["Birds reported", displayReportedCount(observation.reported_count)]
        ],
        "One symbol represents a record, which may report multiple birds.",
        exampleCount > 1 ? another : null
      );

      fillDetails(
        detailPanels.get("Geographic binning"),
        [
          ["Latitude", bounds.latitude],
          ["Longitude", bounds.longitude],
          ["Sampled records in cell", sampled.toLocaleString()]
        ],
      );

      fillDetails(
        detailPanels.get("Distribution"),
        [
          ["Latitude", bounds.latitude],
          ["Longitude", bounds.longitude],
          [countScope === "complete" ? "All records in cell" : "Sampled records in cell",
            active.toLocaleString()]
        ]
      );
    }

    function setExampleActive(active, requestedStage = representationState.stage) {
      const wasDistribution = representationState.stage === "Distribution";
      representationState = {
        ...representationState,
        stage: requestedStage,
        countScope: requestedStage === "Distribution" && wasDistribution
          ? representationState.countScope
          : "sample",
        exampleActive: active,
        selectedObservationKey: active
          ? representationState.selectedObservationKey : null
      };
      render();
    }

    function chooseSelectedExample(examples) {
      if (!representationState.exampleActive) return null;
      const selectedExample = examples.find(
        example => example.key === representationState.selectedObservationKey
      ) ?? examples[0] ?? null;
      const selectedObservationKey = selectedExample?.key ?? null;
      if (selectedObservationKey !== representationState.selectedObservationKey) {
        representationState = {...representationState, selectedObservationKey};
      }
      return selectedExample;
    }

    function updatePlaybackButtons() {
      for (const [unit, button] of [
        ["year", yearButton],
        ["month", monthButton]
      ]) {
        const isPlaying = playing === unit;
        button.setAttribute("aria-pressed", String(isPlaying));
        button.setAttribute(
          "aria-label",
          `${isPlaying ? "Pause" : "Play"} ${unit}`
        );
        button.querySelector("img").src = isPlaying ? pauseHref : playHref;
      }
    }

    function render() {
      const {region, year, month, stage, countScope} = state();
      const selectedCompleteCounts = grid.filter(
        d =>
          d.year === year &&
          d.month === month &&
          inRegion(d, region, true)
      );
      const selectedSamples = samples.filter(
        d =>
          d.year === year &&
          d.month === month &&
          inRegion(d, region)
      );
      const sampleCounts = aggregateSampleCounts(selectedSamples, region);
      // Geographically spaced examples are only needed on demand. Avoid
      // sorting candidate cells on every frame of year/month playback.
      const examples = representationState.exampleActive
        ? observationExamples(selectedSamples, region, sampleCounts)
        : [];
      const selectedExample = chooseSelectedExample(examples);
      const sampleTotal = selectedSamples.length;
      const completeTotal = selectedCompleteCounts.reduce(
        (sum, d) => sum + d.records,
        0
      );
      const activeCounts = countScope === "complete"
        ? selectedCompleteCounts
        : sampleCounts;
      const activeColorCap = countScope === "complete"
        ? completeColorCap
        : sampleColorCap;
      const width = Math.max(
        280,
        Math.min(900, map.clientWidth || 720)
      );

      period.textContent =
        `${region} · ${monthNames[month - 1]} ${year}`;
      dataSummary.textContent = sampleTotal
        ? `Sampled records displayed: ${sampleTotal.toLocaleString()} · ` +
          `Total qualifying observation records: ${completeTotal.toLocaleString()}`
        : "No sampled records are available for this period and geographic extent.";
      updateExampleDetails(
        selectedExample,
        examples.length,
        sampleCounts,
        activeCounts,
        countScope
      );
      updateNarrativeState(sampleTotal);
      caption.hidden = stage !== "Distribution";
      if (!caption.hidden) {
        const scopeText = countScope === "complete"
          ? "complete-data cell counts"
          : "sample-derived cell counts";
        const activeTotal = activeCounts.reduce(
          (sum, d) => sum + d.records,
          0
        );
        caption.textContent =
          `Showing ${scopeText}: ${activeTotal.toLocaleString()} records ` +
          "across the visible cells.";
      }
      map.replaceChildren(geographicExplainerPlot(
        activeCounts,
        selectedSamples,
        {
          width,
          region,
          stage,
          countScope,
          birdHref,
          land,
          borders,
          colorCap: activeColorCap,
          highlightColor,
          selectedObservation: stage === "Observations"
            ? selectedExample?.observation ?? null : null,
          selectedCell: selectedExample?.cell ?? null
        }
      ));
    }

    function showAnotherObservation() {
      const {region, year, month} = state();
      const selectedSamples = samples.filter(
        d =>
          d.year === year &&
          d.month === month &&
          inRegion(d, region)
      );
      const examples = observationExamples(selectedSamples, region);
      if (examples.length < 2) return;

      const currentIndex = examples.findIndex(
        example => example.key === representationState.selectedObservationKey
      );
      const nextIndex = currentIndex < 0
        ? 0
        : (currentIndex + 1) % examples.length;
      representationState = {
        ...representationState,
        selectedObservationKey: examples[nextIndex].key
      };
      render();
    }

    function stopPlayback() {
      clearInterval(timer);
      timer = null;
      playing = null;
      updatePlaybackButtons();
    }

    function advance(unit) {
      const input = unit === "year" ? yearControl : monthControl;
      const min = unit === "year" ? years[0] : 1;
      const max = unit === "year" ? years[years.length - 1] : 12;
      const current = Number(input.value);
      input.value = current === max ? min : current + 1;
      input.dispatchEvent(new Event("input", {bubbles: true}));
    }

    function togglePlayback(unit) {
      if (playing === unit) {
        stopPlayback();
        return;
      }
      stopPlayback();
      playing = unit;
      timer = setInterval(() => advance(unit), 500);
      updatePlaybackButtons();
    }

    for (const control of [yearControl, monthControl]) {
      control.addEventListener("input", render);
    }
    for (const radio of extentOptions) {
      radio.addEventListener("change", render);
    }
    for (const button of exampleToggles) {
      button.addEventListener("click", () => {
        const requestedStage = button.dataset.stage;
        const activeHere = representationState.exampleActive &&
          representationState.stage === requestedStage;
        setExampleActive(!activeHere, requestedStage);
      });
    }
    for (const button of stageButtons) {
      button.addEventListener("click", () => {
        setRepresentation(button.dataset.stage, "sample");
      });
    }
    for (const button of scopeButtons) {
      button.addEventListener("click", () => {
        setRepresentation("Distribution", button.dataset.scope);
      });
    }
    yearButton.addEventListener("click", () => togglePlayback("year"));
    monthButton.addEventListener("click", () => togglePlayback("month"));
    const browserWindow = typeof window === "undefined" ? null : window;
    const resizeMap = () => render();
    browserWindow?.addEventListener("resize", resizeMap);
    invalidation.then(() => {
      stopPlayback();
      browserWindow?.removeEventListener("resize", resizeMap);
    });
    updatePlaybackButtons();
    render();
    return explorer;
}
