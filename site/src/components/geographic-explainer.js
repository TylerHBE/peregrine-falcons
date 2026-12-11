
import * as Plot from "npm:@observablehq/plot";

export const GRID_SIZE = 5;

export const REGIONS = {
  "North America": {
    minLon: -170, maxLon: -50,
    minLat: 20, maxLat: 75
  },
  "Global": {
    minLon: -180, maxLon: 180,
    minLat: -90, maxLat: 90
  }
};

const northAmericaDomain = {
  type: "MultiPoint",
  coordinates: [
    [-170, 20], [-50, 20],
    [-50, 75], [-170, 75]
  ]
};

function coordinateInRange(value, min, max, includeMaximum = false) {
  return value >= min && (value < max || (includeMaximum && value === max));
}

// Grid-count rows store the lower-left corner of each five-degree cell. Raw
// observations at the global maximum longitude/latitude belong to the final
// cell, rather than being dropped at the edge of the map.
function binCoordinate(value, min, max) {
  const numericValue = Number(value);
  if (!Number.isFinite(numericValue)) return null;

  const lastCellStart = max - GRID_SIZE;
  const cellStart = Math.floor(numericValue / GRID_SIZE) * GRID_SIZE;
  return Math.max(min, Math.min(lastCellStart, cellStart));
}

export function cellKey(cell) {
  return cell ? `${cell.lat_bin}:${cell.lon_bin}` : null;
}

export function inRegion(d, region, isGrid = false) {
  const bounds = REGIONS[region];
  const lon = Number(isGrid ? d.lon_bin : d.longitude);
  const lat = Number(isGrid ? d.lat_bin : d.latitude);

  if (!Number.isFinite(lon) || !Number.isFinite(lat)) return false;

  return (
    coordinateInRange(
      lon,
      bounds.minLon,
      bounds.maxLon,
      !isGrid && region === "Global"
    ) &&
    coordinateInRange(
      lat,
      bounds.minLat,
      bounds.maxLat,
      !isGrid && region === "Global"
    )
  );
}

// Derive a raw observation's cell with the same boundary convention used for
// aggregation. Keeping the selected cell derived from the selected record
// prevents the narrative and map from ever pointing at different places.
export function cellForObservation(observation, region) {
  if (!observation || !inRegion(observation, region)) return null;

  const bounds = REGIONS[region];
  const lat_bin = binCoordinate(
    observation.latitude,
    bounds.minLat,
    bounds.maxLat
  );
  const lon_bin = binCoordinate(
    observation.longitude,
    bounds.minLon,
    bounds.maxLon
  );

  if (lat_bin === null || lon_bin === null) return null;
  return {lat_bin, lon_bin};
}

// Aggregate the same rows that supply the bird marks in stages 1 and 2.
// Keeping this transformation here prevents Stage 3 from silently switching
// data sources and makes the one-record/one-cell validation straightforward.
export function aggregateSampleCounts(observations, region) {
  const counts = new Map();

  for (const observation of observations) {
    const cell = cellForObservation(observation, region);
    if (!cell) continue;

    const key = cellKey(cell);
    const aggregate = counts.get(key) ?? {
      ...cell,
      records: 0
    };
    aggregate.records += 1;
    counts.set(key, aggregate);
  }

  return Array.from(counts.values());
}

// A fixed scale within each data scope makes month-to-month comparisons less
// misleading. The sample scale uses the same per-month, per-cell distribution
// as the complete-data scale, but is calculated from the bounded sample.
export function monthlySampleColorCap(observations, quantile = 0.98) {
  const periodCells = new Map();

  for (const observation of observations) {
    if (!inRegion(observation, "Global")) continue;
    const latBin = binCoordinate(observation.latitude, -90, 90);
    const lonBin = binCoordinate(observation.longitude, -180, 180);
    if (latBin === null || lonBin === null) continue;

    const key = [
      observation.year,
      observation.month,
      latBin,
      lonBin
    ].join(":");
    periodCells.set(key, (periodCells.get(key) ?? 0) + 1);
  }

  const values = Array.from(periodCells.values()).sort((a, b) => a - b);
  if (!values.length) return 1;
  return Math.max(1, values[Math.floor((values.length - 1) * quantile)]);
}

// Convert one 5-degree geographic cell into a GeoJSON polygon.
// Clockwise exterior ring for D3's spherical geometry convention.
function cellFeature(lat, lon, records = 0) {
  return {
    type: "Feature",
    properties: {
      lat_bin: lat,
      lon_bin: lon,
      records
    },
    geometry: {
      type: "Polygon",
      coordinates: [[
        [lon, lat],
        [lon, lat + GRID_SIZE],
        [lon + GRID_SIZE, lat + GRID_SIZE],
        [lon + GRID_SIZE, lat],
        [lon, lat]
      ]]
    }
  };
}

function buildCellFeatures(counts, bounds) {
  const lookup = new Map(
    counts.map(d => [
      `${d.lat_bin}:${d.lon_bin}`,
      d.records
    ])
  );

  const cells = [];

  for (
    let lat = bounds.minLat;
    lat < bounds.maxLat;
    lat += GRID_SIZE
  ) {
    for (
      let lon = bounds.minLon;
      lon < bounds.maxLon;
      lon += GRID_SIZE
    ) {
      const records = lookup.get(`${lat}:${lon}`) ?? 0;
      cells.push(cellFeature(lat, lon, records));
    }
  }

  return cells;
}

export function geographicExplainerPlot(
  counts,
  observations,
  {
    width = 800,
    region = "North America",
    stage = "Observations",
    countScope = "sample",
    birdHref,
    land,
    borders,
    colorCap = 1,
    highlightColor = "#B85B36",
    selectedObservation = null,
    selectedCell = null
  } = {}
) {
  const bounds = REGIONS[region];
  const w = Math.min(width, 900);

  const cells = buildCellFeatures(counts, bounds);
  const occupiedCells = cells.filter(
    d => d.properties.records > 0
  );
  const selectedCellFeature = selectedCell &&
    inRegion(selectedCell, region, true)
    ? cellFeature(selectedCell.lat_bin, selectedCell.lon_bin)
    : null;
  const scopeLabel = countScope === "complete"
    ? "complete qualifying observation records"
    : "sampled observation records";

  const stageDescriptions = {
    "Observations":
      "A basemap showing the sampled individual bird observation " +
      "records in the selected month and region.",
    "Geographic binning":
      "A basemap showing the same sampled individual bird observation " +
      "records over a five-degree geographic grid.",
    "Distribution":
      "A basemap showing five-degree geographic cells colored by the " +
      `number of ${scopeLabel} in the selected month and region.`
  };

  const projection = region === "Global"
    ? "equal-earth"
    : {
        type: "equirectangular",
        domain: northAmericaDomain,
        inset: 12
      };

  const marks = [
    Plot.graticule({
      stroke: "#d9e3db",
      strokeWidth: 0.5
    }),

    Plot.geo(land, {
      fill: "#e3ebe2",
      stroke: "#91a996",
      strokeWidth: 0.6
    })
  ];

  // Step 2 and Step 3: geographic cell boundaries.
  if (stage !== "Observations") {
    marks.push(
      Plot.geo(cells, {
        fill: "none",
        stroke: "#709078",
        strokeOpacity: stage === "Distribution" ? 0.35 : 0.7,
        strokeWidth: 0.5
      })
    );
  }

  // Step 3: either sample-derived or complete-data geographic counts.
  if (stage === "Distribution") {
    marks.push(
      Plot.geo(occupiedCells, {
        fill: d => Math.min(
          d.properties.records,
          colorCap
        ),
        stroke: "#4a7455",
        strokeOpacity: 0.55,
        strokeWidth: 0.35,
        tip: true,
        title: d => {
          const p = d.properties;
          return (
            `${p.records.toLocaleString()} ${scopeLabel}\n` +
            `Latitude: ${p.lat_bin}° to ${p.lat_bin + GRID_SIZE}°\n` +
            `Longitude: ${p.lon_bin}° to ${p.lon_bin + GRID_SIZE}°`
          );
        }
      })
    );
  }

  // Draw borders over the colored cells for geographic context.
  marks.push(
    Plot.geo(borders, {
      fill: "none",
      stroke: "#829b8b",
      strokeOpacity: 0.75,
      strokeWidth: 0.45
    })
  );

  // Stages 1 and 2 use the same sample. Only Stage 1 emphasizes the
  // selected bird; Stage 2 emphasizes its CELL, not the bird symbol.
  if (stage !== "Distribution") {
    if (stage === "Observations" && selectedObservation) {
      marks.push(
        Plot.dot([selectedObservation], {
          x: "longitude",
          y: "latitude",
          r: 12,
          fill: "#ffffff",
          fillOpacity: 0.98,
          stroke: highlightColor,
          strokeWidth: 3
        })
      );
    }

    marks.push(
      Plot.image(observations, {
        x: "longitude",
        y: "latitude",
        src: () => birdHref,
        width: 14,
        height: 14,
        // When following an example, reduce overplotting around the chosen bird.
        opacity: stage === "Observations" && selectedObservation ? 0.42 : 1,
        title: d => {
          const date = d.date instanceof Date
            ? d.date.toISOString().slice(0, 10)
            : String(d.date ?? "Unknown");
          return (
            `Observation date: ${date}\n` +
            `Reported individual count: ${d.reported_count ?? "Unknown"}\n` +
            `Latitude: ${d.latitude}\n` +
            `Longitude: ${d.longitude}`
          );
        }
      })
    );

    // Repaint the selected bird last so neighboring marks cannot hide it.
    if (stage === "Observations" && selectedObservation) {
      marks.push(
        Plot.image([selectedObservation], {
          x: "longitude",
          y: "latitude",
          src: () => birdHref,
          width: 17,
          height: 17
        })
      );
    }
  }

  // A pale under-stroke maintains contrast over both unfilled grids and the
  // filled green heatmap. The rust outline identifies only the selected cell.
  if (stage !== "Observations" && selectedCellFeature) {
    marks.push(
      Plot.geo([selectedCellFeature], {
        fill: "none",
        stroke: "#ffffff",
        strokeWidth: 5
      }),
      Plot.geo([selectedCellFeature], {
        fill: "none",
        stroke: highlightColor,
        strokeWidth: 2.7
      })
    );
  }

  if (region === "Global") {
    marks.push(
      Plot.sphere({
        fill: "none",
        stroke: "#afc2b4",
        strokeWidth: 0.8
      })
    );
  }

  return Plot.plot({
    width: w,
    height: region === "Global"
      ? Math.min(480, Math.max(270, Math.round(w * 0.54)))
      : Math.min(520, Math.max(310, Math.round(w * 0.60))),

    projection,

    margin: 10,

    ariaLabel:
      `${stage} — Sandhill Crane observation geography`,

    ariaDescription:
      stageDescriptions[stage] +
      (selectedCellFeature
        ? " The selected example's geographic cell is outlined."
        : "") +
      " It does not estimate true bird population.",

    color: {
      type: "sqrt",
      domain: [0, colorCap],
      range: ["#c9dfc6", "#17593d"],
      legend: stage === "Distribution",
      label: `${countScope === "complete" ? "Complete-data" : "Sample-derived"} records per cell (color capped)`
    },

    style: {
      background: "transparent",
      color: "#365a45",
      fontFamily: "system-ui, sans-serif",
      display: "block",
      margin: "0 auto"
    },

    marks
  });
}
