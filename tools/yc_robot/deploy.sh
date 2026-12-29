#!/bin/bash
# Разворачивает робота в Yandex Cloud. Запускать в Cloud Shell: bash /tmp/a/tools/yc_robot/deploy.sh [init]
#   без init — только новая версия кода; init — ещё аккаунт, бакет, рабочая копия сайта и таймеры (существующее не пересоздаётся)
set -e
D=$(cd "$(dirname "$0")" && pwd); F=b1gj9u0np58fuq40mff5; N=alipo-robot; REF=${GH_REF:-main}
if [ "$1" = init ]; then
  yc iam service-account get $N >/dev/null 2>&1 || yc iam service-account create $N --description "Робот магазина: пишет файлы сайта в хранилище" >/dev/null
  SA=$(yc iam service-account get $N --format json | jq -r .id)
  yc resource-manager folder add-access-binding --id "$F" --role storage.editor --subject serviceAccount:$SA >/dev/null
  yc storage bucket get $N >/dev/null 2>&1 || yc storage bucket create --name $N --max-size 1073741824 >/dev/null
  yc serverless function get $N >/dev/null 2>&1 || yc serverless function create $N --description "Цены W&W, сборка и выкладка alipo.ru" >/dev/null
  yc serverless function add-access-binding $N --role functions.functionInvoker --subject serviceAccount:$SA >/dev/null
  rm -rf /tmp/rs /tmp/state.zip; git clone -q --depth 1 --filter=blob:none --no-checkout -b $REF https://github.com/nezabudka-studio/alipo /tmp/rs
  cd /tmp/rs; git sparse-checkout set --no-cone '/*' '!/img/' '!/.github/' '!/p/' '!/c/' '!/podborki/' '!/stati/'; git checkout -q $REF
  YC_TOKEN=$(yc iam create-token) PYTHONPATH=$D python3 - <<'P'
import json, os, subprocess, sys, zipfile
sys.dont_write_bytecode = True
import index as R
L = [x.split(None, 3) for x in subprocess.check_output(['git', '-c', 'core.quotepath=off', 'ls-tree', '-r', 'HEAD'], text=True).splitlines()]
seen = {p: s for _, _, s, p in L if ('/' not in p or p.startswith('tools/')) and not p.startswith(R.GEN) and p not in R.SELF}
with zipfile.ZipFile('/tmp/state.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    n = 0
    for a, ds, fs in os.walk('.'):
        if a == '.': ds[:] = [d for d in ds if d != '.git']
        for f in fs: p = os.path.join(a, f); z.write(p, os.path.relpath(p, '.')); n += 1
t = os.environ['YC_TOKEN']
R.s3('PUT', R.SRC, 'state.zip', t, open('/tmp/state.zip', 'rb').read()); R.s3('PUT', R.SRC, 'seen.json', t, json.dumps(seen).encode())
print('рабочая копия:', n, 'файлов,', os.path.getsize('/tmp/state.zip') // 2**20, 'МБ; исходников', len(seen))
P
  cd "$D"
fi
SA=$(yc iam service-account get $N --format json | jq -r .id)
rm -rf /tmp/fn && mkdir /tmp/fn && cp "$D/index.py" /tmp/fn/
yc serverless function version create --function-name $N --runtime python312 --entrypoint index.handler --memory 4096m --execution-timeout 3600s --mount type=ephemeral-disk,mount-point=work,size=5GB --environment GH_REF=$REF,WORK=/function/storage/work --source-path /tmp/fn --service-account-id $SA --format json | jq -c '{id,status}'
if [ "$1" = init ]; then
  T() { yc serverless trigger get $1 >/dev/null 2>&1 || yc serverless trigger create timer --name $1 --cron-expression "$2" --payload $3 --invoke-function-name $N --invoke-function-service-account-id $SA --format json | jq -c '{name,status}'; }
  T alipo-stock '5 4 ? * * *' stock   # 07:05 по Москве
  T alipo-sync '10,40 * ? * * *' sync
fi
echo READY
