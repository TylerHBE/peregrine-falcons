# Peregrine Falcons - DATA 3301 final report site

This Observable Framework site is the group’s final-report presentation for
the predictive analysis of bird migratory patterns.

## Run locally

Requires Node.js 18 or later.

```bash
npm install
npm run dev
```

Open the local address printed by Observable. To produce the static site for
submission or deployment, run:

```bash
npm run build
```

The generated site is written to `dist/`. Do not edit files in `dist/` by
hand; edit the source files below and rebuild.

## Project files

| Path | Purpose |
| --- | --- |
| `src/index.md` | Main final report: introduction, data, EDA, four predictive-question workspaces, reflection, conclusions, and appendix. |
| `src/styles.css` | Report layout and responsive styling. |
| `src/components/seasonal-latitude.js` | Observable Plot component for the seasonal-latitude figure. |
| `src/data/seasonal_latitude_summary.csv` | Summary data used by the existing seasonal-latitude figure. |
| `observablehq.config.js` | Observable Framework configuration. |

## Completing the report

Replace every bracketed placeholder with checked, final project evidence.
For each predictive question, retain the baseline, every approach tried,
held-out evaluation results, and a plain-language interpretation of the
limitations. Use only final data sources that are documented with an exact URL,
access date, and source citation. Add the data dictionary and any long
descriptions of discarded approaches in the appendix.

Before submitting, run `npm run build`, open the resulting site, and check that
every table and figure is numbered, referenced in the text, and based on actual
results rather than an illustrative placeholder. Include this site, the
analysis code, needed data, and the project README in the final submission
package.
