#!/usr/bin/env python3
"""comparison_result.csv の4座標源を地図にプロットして距離を可視化する."""

import argparse

import folium
import pandas as pd
from folium.features import DivIcon
from geopy.distance import geodesic

SOURCE_STYLE = {
    "OD":   {"color": "#1f77b4", "label": "OD（オープンデータ）"},
    "GSI":  {"color": "#ff7f0e", "label": "GSI（国土地理院）"},
    "CSIS": {"color": "#9467bd", "label": "CSIS（東大空間情報科学研究センター）"},
    "GM":   {"color": "#2ca02c", "label": "GM（Google Maps）"},
}

SOURCE_COLUMNS = [
    ("OD",   "OD_緯度",   "OD_経度"),
    ("GSI",  "GSI_緯度",  "GSI_経度"),
    ("CSIS", "CSIS_緯度", "CSIS_経度"),
    ("GM",   "GM_緯度",   "GM_経度"),
]


def add_marker(fmap, lat, lon, source, name, address):
    style = SOURCE_STYLE[source]
    popup = folium.Popup(
        f"<b>{name}</b><br>{address}<br>"
        f"<b>{style['label']}</b><br>{lat:.6f}, {lon:.6f}",
        max_width=300,
    )
    folium.CircleMarker(
        location=[lat, lon],
        radius=8,
        color=style["color"],
        weight=2,
        fill=True,
        fill_color=style["color"],
        fill_opacity=0.85,
        popup=popup,
        tooltip=f"{source}: {name}",
    ).add_to(fmap)


def add_distance_line(fmap, p1, p2, color):
    distance_m = geodesic(p1, p2).meters
    mid_lat = (p1[0] + p2[0]) / 2
    mid_lon = (p1[1] + p2[1]) / 2
    folium.PolyLine(
        locations=[p1, p2],
        color=color,
        weight=2,
        opacity=0.7,
        dash_array="5, 5",
        tooltip=f"{distance_m:.1f} m",
    ).add_to(fmap)
    folium.Marker(
        location=[mid_lat, mid_lon],
        icon=DivIcon(
            icon_size=(80, 20),
            icon_anchor=(40, 10),
            html=(
                f'<div style="font-size:11px;font-weight:bold;'
                f'color:#222;background:rgba(255,255,255,0.85);'
                f'padding:1px 4px;border-radius:3px;'
                f'border:1px solid {color};text-align:center;">'
                f"{distance_m:.1f} m</div>"
            ),
        ),
    ).add_to(fmap)


LEGEND_HTML = """
<div style="
    position: fixed; bottom: 30px; left: 30px; z-index: 9999;
    background: white; padding: 10px 14px; border: 1px solid #888;
    border-radius: 6px; font-size: 13px; line-height: 1.6;
    box-shadow: 0 2px 6px rgba(0,0,0,0.2);">
    <b>座標源</b><br>
    <span style="color:#1f77b4;">●</span> OD（オープンデータ）<br>
    <span style="color:#ff7f0e;">●</span> GSI（国土地理院）<br>
    <span style="color:#9467bd;">●</span> CSIS（東大）<br>
    <span style="color:#2ca02c;">●</span> GM（Google Maps）<br>
    <hr style="margin:4px 0;">
    破線 = 同一地点の座標間距離（m）
</div>
"""


def main():
    parser = argparse.ArgumentParser(description="4座標源の距離を地図で可視化")
    parser.add_argument("input_csv", nargs="?", default="comparison_result.csv",
                        help="compare_geocoding.py が出力したCSV")
    parser.add_argument("-o", "--output", default="comparison_map.html",
                        help="出力HTML")
    args = parser.parse_args()

    df = pd.read_csv(args.input_csv, encoding="utf-8-sig")

    pts = []
    for _, row in df.iterrows():
        for src, lat_col, lon_col in SOURCE_COLUMNS:
            if lat_col not in row or lon_col not in row:
                continue
            lat, lon = row[lat_col], row[lon_col]
            if pd.notna(lat) and pd.notna(lon):
                pts.append((lat, lon))

    if not pts:
        raise SystemExit("プロット可能な座標が1点もありません。")

    center_lat = sum(p[0] for p in pts) / len(pts)
    center_lon = sum(p[1] for p in pts) / len(pts)

    fmap = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=18,
        tiles="OpenStreetMap",
    )
    folium.TileLayer(
        tiles="https://cyberjapandata.gsi.go.jp/xyz/std/{z}/{x}/{y}.png",
        attr="国土地理院",
        name="地理院地図",
    ).add_to(fmap)

    for _, row in df.iterrows():
        name = row["名称"]
        address = row["住所"]
        coords = {}
        for src, lat_col, lon_col in SOURCE_COLUMNS:
            if lat_col not in row or lon_col not in row:
                continue
            lat, lon = row[lat_col], row[lon_col]
            if pd.notna(lat) and pd.notna(lon):
                coords[src] = (lat, lon)
                add_marker(fmap, lat, lon, src, name, address)

        pairs = [
            ("OD",   "GSI",  "#7f7f7f"),
            ("OD",   "CSIS", "#7f7f7f"),
            ("OD",   "GM",   "#7f7f7f"),
            ("GSI",  "CSIS", "#7f7f7f"),
            ("GSI",  "GM",   "#7f7f7f"),
            ("CSIS", "GM",   "#7f7f7f"),
        ]
        for a, b, color in pairs:
            if a in coords and b in coords:
                add_distance_line(fmap, coords[a], coords[b], color)

    folium.LayerControl().add_to(fmap)
    fmap.get_root().html.add_child(folium.Element(LEGEND_HTML))

    fmap.save(args.output)
    print(f"出力: {args.output}")


if __name__ == "__main__":
    main()
