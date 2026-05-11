# gis-sagae — 寒河江市AEDオープンデータの座標比較

寒河江市のAEDオープンデータについて、4つの座標源を距離（メートル）で比較したもの。

## 比較対象

| 略号 | 出典 | 取得方法 |
|------|------|----------|
| OD   | オープンデータ | CSV内の `緯度` / `経度` カラム |
| GSI  | 国土地理院 | Address Search API でジオコーディング |
| CSIS | 東大空間情報科学研究センター | Simple Geocoder API でジオコーディング |
| GM   | Google Maps | 手動取得した座標 |

距離計算は WGS84 楕円体上の geodesic（Karney アルゴリズム / `geopy.distance.geodesic`）。

## 公開マップ

👉 **https://takubon0202.github.io/gis-sagae/**

GitHub Pages で `index.html` を配信。各地点ごとに4色のマーカーと距離ラベル（破線）を表示。右上のレイヤコントロールで OpenStreetMap ↔ 地理院地図 を切り替え可能。

## 結果サマリー（3地点）

| NO | 施設 | OD-GSI/CSIS | OD-GM | GSI-GM | GSI=CSIS |
|----|------|:--:|:--:|:--:|:--:|
| 1 | 寒河江市役所 | 116.96 m | **68.06 m** | 59.06 m | ✓ 0.00 m |
| 2 | ハートフルセンター | 69.73 m | **20.33 m** | 53.82 m | ✓ 0.00 m |
| 3 | フローラ・SAGAE | 48.90 m | **15.28 m** | 37.45 m | ✓ 0.00 m |

- **OD-GM が最も近い**：オープンデータと Google Maps はいずれも実位置に近い
- **GSI と CSIS は3地点すべて完全一致**：同じ位置参照情報を参照しているため
- **OD と GSI/CSIS は数十〜百m離れる**：オープンデータは建物実位置、GSI/CSIS は街区代表点

## ファイル一覧

| ファイル | 内容 |
|---------|------|
| `index.html` | 公開マップ（= `comparison_map.html`） |
| `comparison_map.html` | 距離可視化マップ |
| `comparison_result.csv` | 比較結果 |
| `062065_aed.csv` | 入力データ（UTF-8 BOM付き） |
| `compare_geocoding.py` | 距離計算スクリプト |
| `make_map.py` | 地図生成スクリプト |
| `csis_test_input.csv` | CSIS手動検証用の最小CSV |

## 再現方法

```bash
python3 -m pip install --user pandas geopy folium
python3 compare_geocoding.py 062065_aed.csv -o comparison_result.csv
python3 make_map.py comparison_result.csv -o comparison_map.html
```
