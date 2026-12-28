#!/bin/bash
# Тестовая копия сайта: http://alipo-test.website.yandexcloud.net (закрыта от поисковиков), поиск — функция alipo-search. Запускать в Cloud Shell.
#   bash yc_test.sh [img]   img — выложить и фото из ветки
set -e
B=alipo-test; U=http://$B.website.yandexcloud.net; cd /tmp
if [ -d /tmp/dk/.git ]; then cd /tmp/dk; git checkout -q -f .; git clean -qfd; git pull -q --ff-only; else
  git clone -q --depth 1 -b dekomo-test --filter=blob:none --no-checkout https://github.com/nezabudka-studio/alipo /tmp/dk; cd /tmp/dk
  git sparse-checkout set --no-cone '/*' '!/img/' '/img/ABRX_*/'; git checkout -q dekomo-test; fi
yc storage bucket get $B >/dev/null 2>&1 || yc storage bucket create --name $B --max-size 5368709120 --public-read >/dev/null
echo '{"index":"index.html","error":"404.html","routingRules":[{"condition":{"keyPrefixEquals":"img/"},"redirect":{"protocol":"PROTOCOL_HTTP","hostname":"img.alipo.ru.website.yandexcloud.net","replaceKeyPrefixWith":"","httpRedirectCode":"302"}}]}' > /tmp/w.json
yc storage bucket update --name $B --website-settings-from-file /tmp/w.json >/dev/null
yc serverless function get alipo-search >/dev/null 2>&1 || yc serverless function create alipo-search --description "Поиск и фильтры магазина, только чтение" >/dev/null
FN=$(yc serverless function get alipo-search --format json | jq -r .id)
export YC_TOKEN=$(yc iam create-token)
: > tools/metrika.html
sed -i "s#@@API@@#https://functions.yandexcloud.net/$FN#" index.html
python3 tools/build_pages.py $U | tail -2
printf 'User-agent: *\nDisallow: /\n' > robots.txt; rm -f yandex_*.html sitemap.xml yml.xml google.xml
[ "$1" = img ] && yc storage s3 cp --recursive img/ s3://img.alipo.ru/ --cache-control 'public, max-age=2592000' >/dev/null && echo photos ok
SITE_BUCKET=$B python3 tools/yc_deploy.py --delete
rm -rf /tmp/fs && mkdir /tmp/fs && cp tools/yc_search/index.py /tmp/fs/
yc serverless function version create --function-name alipo-search --runtime python312 --entrypoint index.handler --memory 512m --execution-timeout 20s --concurrency 4 --environment DB_URL=https://storage.yandexcloud.net/$B/search.db.gz --source-path /tmp/fs --format json | jq -c '{id,status}'
yc serverless function allow-unauthenticated-invoke alipo-search >/dev/null
echo READY $U $FN
