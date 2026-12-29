#!/bin/bash
# Ночные цены поставщиков. Запускать в Cloud Shell после того, как владелец создал в Lockbox секрет alipo-suppliers
# с ключами RS_LOGIN, RS_PASSWORD и/или DEKOMO_TOKEN (значения вводит только он). Скрипт значения не читает и не печатает.
set -e
D=$(cd "$(dirname "$0")" && pwd); N=alipo-prices; S=alipo-suppliers; RAW=https://raw.githubusercontent.com/nezabudka-studio/alipo/main
SA=$(yc iam service-account get alipo-robot --format json | jq -r .id)
J=$(yc lockbox secret get $S --format json); ID=$(jq -r .id <<<"$J"); V=$(jq -r .current_version.id <<<"$J"); K=$(jq -r '.current_version.payload_entry_keys[]' <<<"$J"); echo "ключи в секрете:" $K
yc lockbox secret add-access-binding --id $ID --role lockbox.payloadViewer --subject serviceAccount:$SA >/dev/null
A=(); for k in RS_LOGIN RS_PASSWORD DEKOMO_TOKEN; do grep -qx $k <<<"$K" && A+=(--secret "environment-variable=$k,id=$ID,version-id=$V,key=$k"); done
for f in dekomo.json.gz rs.json.gz; do curl -sf -o /tmp/$f $RAW/$f; yc storage s3 cp /tmp/$f s3://alipo-robot/$f >/dev/null; done
yc serverless function get $N >/dev/null 2>&1 || yc serverless function create $N --description "Ночные цены и остатки Русского Света и Dekomo" >/dev/null
yc serverless function add-access-binding $N --role functions.functionInvoker --subject serviceAccount:$SA >/dev/null
rm -rf /tmp/fp && mkdir /tmp/fp && cp "$D/index.py" /tmp/fp/
yc serverless function version create --function-name $N --runtime python312 --entrypoint index.handler --memory 1024m --execution-timeout 3600s --source-path /tmp/fp --service-account-id $SA "${A[@]}" --format json | jq -c '{id,status}'
T() { yc serverless trigger get $1 >/dev/null 2>&1 || yc serverless trigger create timer --name $1 --cron-expression "$2" --payload $3 --invoke-function-name $N --invoke-function-service-account-id $SA --format json | jq -c '{name,status}'; }
grep -qx DEKOMO_TOKEN <<<"$K" && T alipo-prices-dk '30 23 ? * * *' dk  # 02:30 по Москве
grep -qx RS_LOGIN <<<"$K" && T alipo-prices-rs '30 1 ? * * *' rs       # 04:30 по Москве
echo READY
