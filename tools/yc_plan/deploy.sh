#!/bin/bash
# База проектов с доски /plan/: YDB serverless (потолок 1 ГБ и 100 RU/с, чтобы не было неожиданных трат) и открытая функция. Запускать в Cloud Shell, повторный запуск безопасен.
set -e
D=$(cd "$(dirname "$0")" && pwd); N=alipo-plan; B=alipo
SA=$(yc iam service-account get alipo-robot --format json | jq -r .id)
yc ydb database get $B >/dev/null 2>&1 || yc ydb database create $B --serverless --sls-storage-size 1GB --sls-enable-throttling-rcu --sls-throttling-rcu 100 --description "Проекты клиентов с доски" >/dev/null
yc ydb database update $B --sls-enable-throttling-rcu --sls-throttling-rcu 100 >/dev/null
for i in $(seq 30); do J=$(yc ydb database get $B --format json); [ "$(jq -r .status <<<"$J")" = RUNNING ] && break; sleep 4; done
API=$(jq -r .document_api_endpoint <<<"$J"); jq -c '{name,status,serverless_database}' <<<"$J"
yc ydb database add-access-binding $B --role ydb.editor --subject serviceAccount:$SA >/dev/null  # только эта база
C() { curl -s "$API" -H "Authorization: Bearer $(yc iam create-token)" -H "X-Amz-Target: DynamoDB_20120810.$1" -H 'Content-Type: application/x-amz-json-1.0' -d "$2"; }
C DescribeTable '{"TableName":"plans"}' | grep -q '"TableName"' || C CreateTable '{"TableName":"plans","BillingMode":"PAY_PER_REQUEST","AttributeDefinitions":[{"AttributeName":"id","AttributeType":"S"}],"KeySchema":[{"AttributeName":"id","KeyType":"HASH"}]}' | cut -c1-200
echo; yc serverless function get $N >/dev/null 2>&1 || yc serverless function create $N --description "Сохранение проектов с доски" >/dev/null
yc serverless function allow-unauthenticated-invoke $N >/dev/null
rm -rf /tmp/fl && mkdir /tmp/fl && cp "$D/index.py" /tmp/fl/
yc serverless function version create --function-name $N --runtime python312 --entrypoint index.handler --memory 128m --execution-timeout 30s --source-path /tmp/fl --service-account-id $SA --environment "DOC_API=$API" --format json | jq -c '{id,status}'
yc serverless function get $N --format json | jq -r .http_invoke_url
echo READY
