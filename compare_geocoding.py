#!/usr/bin/env python3
"""寒河江市AEDオープンデータの4座標源（OD / GSI / CSIS / GM）距離比較スクリプト."""

import argparse
import csv
import json
import sys
import time
import xml.etree.ElementTree as ET
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pandas as pd
from geopy.distance import geodesic

GOOGLE_MAPS_COORDS = {
    # NO: (latitude, longitude)
    1: (38.380997450900395, 140.27651704758546),
    2: (38.382855956539224, 140.2772648431558),
    3: (38.37635351736486, 140.2759823513035),
}

GSI_ENDPOINT = "https://msearch.gsi.go.jp/address-search/AddressSearch"
CSIS_ENDPOINT = "https://geocode.csis.u-tokyo.ac.jp/cgi-bin/simple_geocode.cgi"
USER_AGENT = "compare_geocoding/1.0 (educational use)"


def geocode_gsi(address: str, retries: int = 3):
    url = GSI_ENDPOINT + "?" + urlencode({"q": address})
    for i in range(retries):
        try:
            req = Request(url, headers={"User-Agent": USER_AGENT})
            with urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            if not data:
                return None
            lon, lat = data[0]["geometry"]["coordinates"]
            return (lat, lon)
        except Exception as e:
            if i == retries - 1:
                raise
            time.sleep(2)


def geocode_csis(address: str):
    url = CSIS_ENDPOINT + "?" + urlencode({"charset": "UTF8", "addr": address})
    req = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(req, timeout=30) as resp:
        body = resp.read().decode("utf-8")
    root = ET.fromstring(body)
    cand = root.find("candidate")
    if cand is None:
        return None
    lat = float(cand.findtext("latitude"))
    lon = float(cand.findtext("longitude"))
    return (lat, lon)


def safe_distance_m(p1, p2):
    if p1 is None or p2 is None:
        return None
    return geodesic(p1, p2).meters


def main():
    parser = argparse.ArgumentParser(description="OD/GSI/CSIS/GM の4座標源比較（寒河江市AED）")
    parser.add_argument("csv_path", help="入力CSV（UTF-8 BOM付き）のパス")
    parser.add_argument("-o", "--output", default="comparison_result.csv",
                        help="出力CSVのパス（UTF-8 BOM付き）")
    parser.add_argument("--limit", type=int, default=None,
                        help="先頭N件のみ処理")
    parser.add_argument("--only", type=int, nargs="+", default=None,
                        help="指定したNOのみ処理（例: --only 1 5 10）")
    args = parser.parse_args()

    df = pd.read_csv(args.csv_path, encoding="utf-8-sig", dtype=str)
    df["NO"] = df["NO"].astype(int)
    df["緯度"] = df["緯度"].astype(str).str.strip().astype(float)
    df["経度"] = df["経度"].astype(str).str.strip().astype(float)

    if args.only:
        df = df[df["NO"].isin(args.only)]
    elif args.limit:
        df = df.head(args.limit)

    rows = []
    for _, row in df.iterrows():
        no = int(row["NO"])
        name = row["名称"]
        address = row["住所"]
        od = (row["緯度"], row["経度"])

        print(f"[{no}] {name} / {address}")
        print(f"  OD  : {od}")

        try:
            gsi = geocode_gsi(address)
            print(f"  GSI : {gsi}")
        except Exception as e:
            print(f"  GSI : ERROR ({e})", file=sys.stderr)
            gsi = None
        time.sleep(1)

        try:
            csis = geocode_csis(address)
            print(f"  CSIS: {csis}")
        except Exception as e:
            print(f"  CSIS: ERROR ({e})", file=sys.stderr)
            csis = None
        time.sleep(1)

        gm = GOOGLE_MAPS_COORDS.get(no)
        print(f"  GM  : {gm}")

        distances = {
            "OD-GSI":   safe_distance_m(od, gsi),
            "OD-CSIS":  safe_distance_m(od, csis),
            "OD-GM":    safe_distance_m(od, gm),
            "GSI-CSIS": safe_distance_m(gsi, csis),
            "GSI-GM":   safe_distance_m(gsi, gm),
            "CSIS-GM":  safe_distance_m(csis, gm),
        }

        def fmt(v):
            return f"{v:.2f}" if v is not None else "N/A"
        print("  距離: " + " / ".join(
            f"{k}={fmt(v)} m" for k, v in distances.items()))

        rows.append({
            "NO": no,
            "名称": name,
            "住所": address,
            "OD_緯度": od[0], "OD_経度": od[1],
            "GSI_緯度": gsi[0] if gsi else None,
            "GSI_経度": gsi[1] if gsi else None,
            "CSIS_緯度": csis[0] if csis else None,
            "CSIS_経度": csis[1] if csis else None,
            "GM_緯度": gm[0] if gm else None,
            "GM_経度": gm[1] if gm else None,
            "距離_OD-GSI_m": distances["OD-GSI"],
            "距離_OD-CSIS_m": distances["OD-CSIS"],
            "距離_OD-GM_m": distances["OD-GM"],
            "距離_GSI-CSIS_m": distances["GSI-CSIS"],
            "距離_GSI-GM_m": distances["GSI-GM"],
            "距離_CSIS-GM_m": distances["CSIS-GM"],
        })

    out = pd.DataFrame(rows, columns=[
        "NO", "名称", "住所",
        "OD_緯度", "OD_経度",
        "GSI_緯度", "GSI_経度",
        "CSIS_緯度", "CSIS_経度",
        "GM_緯度", "GM_経度",
        "距離_OD-GSI_m", "距離_OD-CSIS_m", "距離_OD-GM_m",
        "距離_GSI-CSIS_m", "距離_GSI-GM_m", "距離_CSIS-GM_m",
    ])
    out.to_csv(args.output, index=False, encoding="utf-8-sig",
               quoting=csv.QUOTE_MINIMAL)
    print(f"\n出力: {args.output}（{len(out)}件）")


if __name__ == "__main__":
    main()
