#!/bin/sh
# Rebuild data/jma_daily_seasonal_extension.csv: JMA daily mean temperature for the eight
# focus stations in the months around the Feb-Mar files (November, December, January, April, May).
# prepare_seasonal_weather.py and build_jma_weather_table.py read it.
#
# These are the commands used on 2026-10-03, in the same order. The fetch script appends and
# skips station-months it already has, so the run can be resumed.
# Downloads about 88,000 station-days from JMA at one request per second.
set -e
cd "$(dirname "$0")/.."
SITES=Kagoshima,Fukuoka,Kyoto,Nagano,Yamagata,Aomori,Asahikawa,Wakkanai
export JMA_OUTPUT=data/jma_daily_seasonal_extension.csv

JMA_START_YEAR=1952 JMA_END_YEAR=1952 JMA_MONTHS=11 JMA_SITES=Kyoto python3 scripts/fetch_jma_daily_streaming.py
JMA_START_YEAR=1953 JMA_END_YEAR=2024 JMA_MONTHS=1,4,5 JMA_SITES=$SITES python3 scripts/fetch_jma_daily_streaming.py
JMA_START_YEAR=1952 JMA_END_YEAR=2023 JMA_MONTHS=11,12 JMA_SITES=$SITES python3 scripts/fetch_jma_daily_streaming.py
