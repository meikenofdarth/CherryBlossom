# JMA bulk download: daily mean temperature for the 64 new Somei-yoshino stations

Page: https://www.data.jma.go.jp/risk/obsdl/index.php (過去の気象データ・ダウンロード).
The page asks users not to use automated tools, so these downloads are done by hand. There are 6 downloads, about 11 stations each. One station takes about 7.6% of the per-download cap, so each batch uses about 80%.

## Set once (kept between downloads)

1. **項目を選ぶ** (choose items): データの種類 = **日別値** (daily, the default). Tab 気温: tick **日平均気温** (daily mean temperature).
2. **期間を選ぶ** (choose period): select **特定の期間を複数年分、表示する** (a specific period over several years).
   - From **11月1日** to **5月31日**.
   - Years **1952** to **2023**. The year is the start year, so this gives the seasons Nov 1952–May 1953 through Nov 2023–May 2024.
3. **表示オプションを選ぶ** (display options): leave the defaults.
   - 利用上注意が必要なデータを表示させる (show data that needs care in use).
   - 観測環境などの変化以前のデータを表示させる (show data from before changes in observing conditions).
   - ダウンロードデータはすべて数値で格納 (store all downloaded data as numbers).
   - These defaults give the quality and homogeneity columns the reader needs.

## For each batch

1. **地点を選ぶ** (choose stations): click the area on the map, then tick the station. Click 他の都道府県を選ぶ (choose another prefecture) to go back to the map.
2. Check the meter at the top right. It should be about 80% and must stay under 100%.
3. Click **CSVファイルをダウンロード** (download CSV). Rename the file `batchN.csv` and move it to `data/raw/jma_obsdl/`.
4. Click **すべての選択済みの地点をクリア** (clear all selected stations). The items and period stay set. Then do the next batch.

| Batch | Area on map: stations |
|---|---|
| 1 | 石狩: 札幌 · 胆振: 室蘭 · 渡島: 函館 · 檜山: 江差 · 青森: 八戸 · 岩手: 盛岡, 宮古 · 宮城: 仙台 · 山形: 新庄, 酒田 · 福島: 福島 |
| 2 | 福島: 白河, 小名浜 · 茨城: 水戸 · 栃木: 宇都宮 · 群馬: 前橋 · 埼玉: 熊谷 · 東京: 東京, 大島, 三宅島, 八丈島 · 千葉: 銚子 |
| 3 | 千葉: 館山 · 神奈川: 横浜 · 長野: 松本, 飯田 · 山梨: 甲府 · 静岡: 浜松 · 愛知: 名古屋 · 岐阜: 高山, 岐阜 · 三重: 津, 尾鷲 |
| 4 | 新潟: 相川, 新潟, 高田 · 富山: 富山 · 石川: 輪島, 金沢 · 福井: 敦賀 · 滋賀: 彦根 · 京都: 舞鶴 · 兵庫: 豊岡, 洲本 |
| 5 | 和歌山: 和歌山, 潮岬 · 岡山: 岡山 · 広島: 広島 · 島根: 西郷, 浜田 · 鳥取: 米子, 鳥取 · 徳島: 徳島 · 香川: 高松 |
| 6 | 愛媛: 松山, 宇和島 · 山口: 下関 · 長崎: 厳原, 長崎, 福江 · 佐賀: 佐賀 · 熊本: 熊本 · 宮崎: 延岡 · 鹿児島: 種子島 |

The same list, with English names and JMA codes, is in `data/jma_obsdl_batches.csv`.

Some stations appear twice on the map: the main station and an AMeDS point with the same name. Pick the main station; its icons on the right include the weather symbols, not just temperature and rain. Tokyo is the one in central Tokyo, not 東京(江戸川臨海).

## Then

```
python3 scripts/read_jma_obsdl.py data/raw/jma_obsdl/*.csv
```

This writes `data/jma_daily_full_network_obsdl.csv`. It then prints:

- any missing stations;
- the quality-code counts;
- the number of seasons per station;
- the number of stations with a homogeneity break;
- a day-by-day comparison with the 123 station-months already fetched page by page.
