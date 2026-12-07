import * as Plot from "npm:@observablehq/plot";

const monthNames = [
  "Jan", "Feb", "Mar", "Apr", "May", "Jun",
  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"
];

/**
 * Seasonal median of yearly monthly median observation latitudes.
 * The shaded band is the across-year IQR, not a confidence interval.
 * Expects month, median_latitude, q1_latitude, q3_latitude, n_years.
 */
export function seasonalLatitudePlot(data, {width = 650} = {}) {
  const rows = [...data]
    .map((d) => ({
      month: Number(d.month),
      median_latitude: Number(d.median_latitude),
      q1_latitude: Number(d.q1_latitude),
      q3_latitude: Number(d.q3_latitude),
      n_years: Number(d.n_years)
    }))
    .filter((d) => Number.isFinite(d.month) &&
      Number.isFinite(d.median_latitude) &&
      Number.isFinite(d.q1_latitude) &&
      Number.isFinite(d.q3_latitude))
    .sort((a, b) => a.month - b.month);

  // Fixed month ticks avoid automatic omission of January on wider screens.
  // On narrow screens, keep January and December plus intermediate months.
  const ticks = width >= 530
    ? Array.from({length: 12}, (_, i) => i + 1)
    : [1, 3, 5, 7, 9, 12];

  const low = Math.floor(Math.min(...rows.map((d) => d.q1_latitude)) - 0.5);
  const high = Math.ceil(Math.max(...rows.map((d) => d.q3_latitude)) + 0.5);

  return Plot.plot({
    width,
    height: 320,
    marginLeft: 72,
    marginRight: 18,
    marginBottom: 38,
    ariaLabel: "Seasonal median latitude of Sandhill Crane sightings",
    ariaDescription: "Months run from January to December. The dark line shows " +
      "the median of the yearly monthly median latitudes, 2015 through 2024. " +
      "The shaded region shows the interquartile range across those years, " +
      "not a confidence interval. The summary is also available as CSV.",
    style: {
      background: "transparent",
      color: "#284837",
      fontFamily: "Inter, system-ui, sans-serif",
      fontSize: "12.5px"
    },
    x: {
      domain: [1, 12],
      ticks,
      tickFormat: (month) => monthNames[Math.round(month) - 1] ?? "",
      label: null,
      line: true
    },
    y: {
      domain: [low, high],
      zero: false,
      grid: true,
      label: "Median latitude (\u00b0N)",
      tickFormat: (value) => `${value}\u00b0`
    },
    marks: [
      Plot.areaY(rows, {
        x: "month",
        y1: "q1_latitude",
        y2: "q3_latitude",
        fill: "#9eb5a3",
        fillOpacity: 0.38,
        ariaDescription: "Interquartile range of yearly monthly medians"
      }),
      Plot.lineY(rows, {
        x: "month",
        y: "median_latitude",
        stroke: "#284837",
        strokeWidth: 3,
        ariaDescription: "Median of yearly monthly median latitudes"
      }),
      Plot.dot(rows, {
        x: "month",
        y: "median_latitude",
        fill: "#284837",
        r: 4.25,
        title: (d) =>
          `${monthNames[d.month - 1]}: ${d.median_latitude.toFixed(2)}\u00b0N\n` +
          `Q1: ${d.q1_latitude.toFixed(2)}\u00b0N\n` +
          `Q3: ${d.q3_latitude.toFixed(2)}\u00b0N\n` +
          `Years: ${d.n_years}`
      })
    ]
  });
}
