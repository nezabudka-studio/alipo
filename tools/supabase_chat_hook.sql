-- Включить приём ответов из Telegram: один раз после supabase_chat.sql. Публичный ключ сайта нужен, чтобы запрос прошёл шлюз Supabase.
-- После этого tg_find_chat() (getUpdates) перестаёт работать, номер чата уже сохранён в Vault.
select net.http_post(url := 'https://api.telegram.org/bot' || (select decrypted_secret from vault.decrypted_secrets where name = 'tg_token') || '/setWebhook',
  body := jsonb_build_object('url', 'https://ucefqsigbgfuyxumoqzm.supabase.co/rest/v1/rpc/tg_hook?apikey=sb_publishable_n_jEOwCOyAB9h5lOgCtJzw_gyKL7oBj',
    'secret_token', (select decrypted_secret from vault.decrypted_secrets where name = 'tg_hook'), 'allowed_updates', '["message"]'::jsonb, 'max_connections', 5),
  headers := '{"Content-Type":"application/json"}'::jsonb, timeout_milliseconds := 20000) as запрос;
