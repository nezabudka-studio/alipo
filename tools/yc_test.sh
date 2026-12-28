#!/bin/bash
# Тестовая копия сайта с Dekomo: http://alipo-test.website.yandexcloud.net (закрыта от поисковиков). Запускать в Cloud Shell.
set -e
B=alipo-test; U=http://$B.website.yandexcloud.net; cd /tmp; rm -rf /tmp/dk
git clone -q --depth 1 -b dekomo-test --filter=blob:none --no-checkout https://github.com/nezabudka-studio/alipo /tmp/dk; cd /tmp/dk
git sparse-checkout set --no-cone '/*' '!/img/' '/img/ABRX_*/'; git checkout -q dekomo-test
yc storage bucket get $B >/dev/null 2>&1 || yc storage bucket create --name $B --max-size 1073741824 --public-read >/dev/null
echo '{"index":"index.html","error":"404.html","routingRules":[{"condition":{"keyPrefixEquals":"img/"},"redirect":{"protocol":"https","hostName":"img.alipo.ru.website.yandexcloud.net","replaceKeyPrefixWith":"","httpRedirectCode":"302"}}]}' > /tmp/w.json
yc storage bucket update --name $B --website-settings-from-file /tmp/w.json >/dev/null
export YC_TOKEN=$(yc iam create-token)
: > tools/metrika.html
python3 tools/build_pages.py $U | tail -1
sed -i "s#https://alipo.ru/img/#$U/img/#g" index.html
printf 'User-agent: *\nDisallow: /\n' > robots.txt; rm -f yandex_*.html sitemap.xml yml.xml google.xml
yc storage s3 cp --recursive img/ s3://img.alipo.ru/ --cache-control 'public, max-age=2592000' >/dev/null; echo photos ok
SITE_BUCKET=$B python3 tools/yc_deploy.py; echo READY $U
