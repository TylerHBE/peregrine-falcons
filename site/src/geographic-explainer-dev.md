---
title: Geographic Observation Explainer
toc: false
---

# Geographic explainer development page

This page and the main report now use the **same shared component**. You can continue to test the map and narrative here without changing the rest of the report.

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
```

```js
display(geographicExplorer({...geographicResources, Inputs, html, invalidation}));
```

This demonstration uses monthly observations and a fixed 5° explanatory grid. The team's modeling pipeline uses a different time unit and spatial resolution.
