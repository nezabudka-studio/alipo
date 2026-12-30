#!/bin/bash
# Новая версия функции поиска alipo-search (живой сайт). Запускать в Cloud Shell; прежняя версия остаётся, откат: yc serverless function version set-tag --id <старая> --tag '$latest'
set -e
D=$(cd "$(dirname "$0")" && pwd); N=alipo-search
yc serverless function version list --function-name $N --format json | jq -c '.[0]|{id,environment,resources,execution_timeout,concurrency}'
U=$(yc serverless function version list --function-name $N --format json | jq -r '.[0].environment.DB_URL')
rm -rf /tmp/fs && mkdir /tmp/fs && cp "$D/index.py" /tmp/fs/
yc serverless function version create --function-name $N --runtime python312 --entrypoint index.handler --memory 512m --execution-timeout 20s --concurrency 4 --environment "DB_URL=$U" --source-path /tmp/fs --format json | jq -c '{id,status}'
echo READY
