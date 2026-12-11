"""
    heatmap_tools.py

    This module provides utility functions for creating heatmaps and generating HTML comparisons
    of prediction and ground truth heatmaps.
"""

import pandas as pd
import numpy as np
import folium
import branca.colormap as cm

def create_bins(series, std_dev_split):
    """
    Create bins for a given pandas Series based on its standard deviation.
        
    :param series: A pandas Series for which to create bins.
    :param std_dev_split: The number of splits to use per standard deviation.

    :return: A numpy array containing the bin edges.
        This is used for turning the latitude and longitude into a hashmap 
        for the deep network.
    """
    minimum = series.min()
    maximum = series.max()
    std = series.std()

    # Edge case where all values are the same, create a small range around that value
    if minimum == maximum:
        padding = max(abs(minimum) * 0.001, 0.001)
        return np.linspace(
            minimum - padding,
            maximum + padding,
            11
        )

    # Calculate the step size based on standard deviation and the specified split
    step = std / std_dev_split

    if not np.isfinite(step) or step <= 0:
        step = (maximum - minimum) / std_dev_split

    num_bins = max(
        1,
        int(np.ceil((maximum - minimum) / step))
    )

    return np.linspace(
        minimum,
        np.nextafter(maximum, np.inf),
        num_bins + 1
    )

def long_hashmap(species_name, df, std_dev_split):
    """
    Create a long hashmap for the specified species from the provided DataFrame.

    :param df: A pandas DataFrame containing the data.
    :param std_dev_split: The number of splits to use per standard deviation for binning

    :return: A tuple containing two pandas DataFrames:
        - heatmap_df: A DataFrame containing the counts of observations per bin.
        - coordinate_df: A DataFrame containing the geographic boundaries and centers of each bin.

    Why create a long hashmap when we're transforming the data to a wide format
    for the deep network anyway? The long hashmap is useful for visualizing the data 
    and understanding the distribution of observations across different geographic 
    bins. Most heatmap visualizations require data in a long format
    """

    species = df[
        df['SCIENTIFIC NAME'] == species_name
    ]

    species = species.dropna(
        subset=['OBSERVATION DATE', 'LATITUDE', 'LONGITUDE']
    )

    species = species[
        species['LATITUDE'].between(-90, 90) &
        species['LONGITUDE'].between(-180, 180)
    ].copy()

    if species.empty:
        raise ValueError(f"No valid observations for {species_name}")

    iso_dates = species['OBSERVATION DATE'].dt.isocalendar()
    species['year'] = iso_dates['year'].astype(int)
    species['week'] = iso_dates['week'].astype(int)

    # Generate bin boundaries
    lng_edges = create_bins(
        species['LONGITUDE'], std_dev_split
    )
    lat_edges = create_bins(
        species['LATITUDE'], std_dev_split
    )

    # Assign integer indices instead of interval labels
    species['x'] = pd.cut(
        species['LONGITUDE'],
        bins=lng_edges,
        labels=False,
        include_lowest=True
    )

    species['y'] = pd.cut(
        species['LATITUDE'],
        bins=lat_edges,
        labels=False,
        include_lowest=True
    )

    species = species.dropna(subset=['x', 'y']).copy()

    species['x'] = species['x'].astype(int)
    species['y'] = species['y'].astype(int)

    # Abstracted heatmap dataframe
    heatmap_df = (
        species.groupby(
            ['x', 'y', 'year', 'week'],
            observed=True
        )
        .size()
        .reset_index(name='count')
    )

    # Build geographic lookup table
    # Every possible x/y combination is represented.
    coordinate_df = pd.MultiIndex.from_product(
        [
            range(len(lng_edges) - 1),
            range(len(lat_edges) - 1)
        ],
        names=['x', 'y']
    ).to_frame(index=False)

    # Translate integer indices into geographic boundaries
    coordinate_df['lng_min'] = coordinate_df['x'].map(
        lambda x: lng_edges[x]
    )

    coordinate_df['lng_max'] = coordinate_df['x'].map(
        lambda x: lng_edges[x + 1]
    )

    coordinate_df['lat_min'] = coordinate_df['y'].map(
        lambda y: lat_edges[y]
    )

    coordinate_df['lat_max'] = coordinate_df['y'].map(
        lambda y: lat_edges[y + 1]
    )

    # Geographic center of each bin
    coordinate_df['lat'] = (
        coordinate_df['lat_min'] +
        coordinate_df['lat_max']
    ) / 2

    coordinate_df['lng'] = (
        coordinate_df['lng_min'] +
        coordinate_df['lng_max']
    ) / 2

    return heatmap_df, coordinate_df

def generate_wide(long_heatmap_df, coordinate_df):
    """
    Generate a wide-format DataFrame from the long-format heatmap DataFrame.

    :param long_heatmap_df: A pandas DataFrame in long format containing the heatmap data.
    :param coordinate_df: A pandas DataFrame containing the geographic boundaries and centers of each bin

    :return: A pandas DataFrame in wide format suitable for deep network input.
    """

    wide_heatmap_df = long_heatmap_df.pivot_table(
        index=['year', 'week'],
        columns=['x', 'y'],
        values='count',
        aggfunc='sum',
        fill_value=0
    )

    coordinate_index = pd.MultiIndex.from_frame(
        coordinate_df[['x', 'y']]
    )
    wide_heatmap_df = wide_heatmap_df.reindex(
        columns=coordinate_index,
        fill_value=0
    )

    wide_heatmap_df.columns = [
        f"{i}" for i in range(len(coordinate_df))
    ]

    wide_heatmap_df = wide_heatmap_df.reset_index()

    return wide_heatmap_df

def display_map(display_df, file_name="index.html"):

  # Initialize map
  center_lat = display_df['lat'].mean()
  center_lng = display_df['lng'].mean()

  m = folium.Map(
      location=[center_lat, center_lng],
      zoom_start=4,
      tiles=(
          "https://server.arcgisonline.com/ArcGIS/rest/services/"
          "Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}"
      ),
      attr="Tiles © Esri",
      control_scale=True
  )

  # Color scale
  max_count = display_df['Count'].max()

  colormap = cm.LinearColormap(
      colors=[
          '#ffffcc',
          '#ffeda0',
          '#feb24c',
          '#fd8d3c',
          '#f03b20',
          '#bd0026'
      ],
      vmin=0,
      vmax=max_count
  )

  colormap.caption = 'Observation count'
  colormap.add_to(m)

  # Draw rectangles using translated geographic boundaries
  for _, row in display_df.iterrows():

      folium.Rectangle(
          bounds=[
              [row['lat_min'], row['lng_min']],
              [row['lat_max'], row['lng_max']]
          ],
          color=None,
          fill=True,
          fill_color=colormap(row['Count']),
          fill_opacity=0.75,
          tooltip=(
              f"Grid: ({row['x']}, {row['y']})<br>"
              f"Observations: {row['Count']}<br>"
              f"Latitude: {row['lat']:.4f}<br>"
              f"Longitude: {row['lng']:.4f}"
          )
      ).add_to(m)

  # Fit map to geographic boundaries
  m.fit_bounds([
      [
          display_df['lat_min'].min(),
          display_df['lng_min'].min()
      ],
      [
          display_df['lat_max'].max(),
          display_df['lng_max'].max()
      ]
  ])

  # Export
  return m.get_root().render()