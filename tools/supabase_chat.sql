-- Чат на сайте alipo.ru с ответами из Telegram (30.12.2026).
-- Покупатель пишет в окошко на сайте -> chat_send -> база -> бот присылает сообщение владельцу.
-- Владелец нажимает в Telegram «Ответить» на это сообщение -> tg_hook -> база -> chat_poll показывает ответ на сайте.
-- Токен бота и номер чата берутся из Vault (tg_token, tg_chat), в этом файле и на сайте их нет.
create extension if not exists pg_net;
create table if not exists public.chat_threads (
  id uuid primary key default gen_random_uuid(),              -- знает только браузер покупателя, по нему он видит переписку
  no bigint generated always as identity unique,              -- короткий номер для Telegram
  created_at timestamptz not null default now(), last_at timestamptz not null default now(), page text);
create table if not exists public.chat_messages (
  id bigint generated always as identity primary key, thread uuid not null references public.chat_threads(id) on delete cascade,
  who text not null check (who in ('c','m')), body text not null, created_at timestamptz not null default now(), tg_update bigint unique);
create index if not exists chat_messages_t on public.chat_messages(thread, id);
create index if not exists chat_messages_c on public.chat_messages(created_at);
alter table public.chat_threads enable row level security;    -- правил нет: напрямую с сайта таблицы не читаются
alter table public.chat_messages enable row level security;
revoke all on public.chat_threads, public.chat_messages from anon, authenticated;

create or replace function public.chat_send(p_text text, p_thread uuid default null, p_page text default null) returns jsonb
language plpgsql security definer set search_path = public, extensions as $$
declare t public.chat_threads; m bigint; tok text; chat text; pg text;
begin
  p_text := btrim(p_text); if p_text is null or p_text = '' or length(p_text) > 2000 then raise exception 'chat: text' using errcode = '22023'; end if;
  pg := left(regexp_replace(coalesce(p_page,''), '[?#].*$', ''), 200); if pg !~ '^/[A-Za-z0-9/_.-]*$' then pg := null; end if;
  if (select count(*) from chat_messages where who = 'c' and created_at > now() - interval '10 minutes') >= 60
     or (select count(*) from chat_messages where who = 'c' and created_at > now() - interval '1 day') >= 1000 then raise exception 'chat: busy' using errcode = 'P0001'; end if;
  if p_thread is not null then select * into t from chat_threads where id = p_thread; end if;
  if t.id is null then insert into chat_threads(page) values (pg) returning * into t;
  elsif (select count(*) from chat_messages where thread = t.id and who = 'c' and created_at > now() - interval '1 minute') >= 10 then raise exception 'chat: slow' using errcode = 'P0001'; end if;
  insert into chat_messages(thread, who, body) values (t.id, 'c', p_text) returning id into m;
  update chat_threads set last_at = now(), page = coalesce(pg, page) where id = t.id;
  select decrypted_secret into tok from vault.decrypted_secrets where name = 'tg_token';
  select decrypted_secret into chat from vault.decrypted_secrets where name = 'tg_chat';
  if tok is not null and chat is not null then
    perform net.http_post(url := 'https://api.telegram.org/bot' || tok || '/sendMessage',
      body := jsonb_build_object('chat_id', chat, 'disable_web_page_preview', true,
        'text', 'Чат №' || t.no || ' с сайта alipo.ru' || E'\n\n' || p_text || E'\n\n' || coalesce('Страница: https://alipo.ru' || pg || E'\n', '') || 'Чтобы ответить, нажмите на это сообщение и выберите «Ответить».'),
      headers := '{"Content-Type":"application/json"}'::jsonb, timeout_milliseconds := 20000);
  end if;
  return jsonb_build_object('thread', t.id, 'id', m);
end $$;

create or replace function public.chat_poll(p_thread uuid, p_after bigint default 0) returns jsonb
language sql stable security definer set search_path = public as $$
  select coalesce(jsonb_agg(jsonb_build_object('id', id, 'who', who, 'text', body, 'at', created_at) order by id), '[]'::jsonb)
  from (select * from chat_messages where thread = p_thread and id > coalesce(p_after, 0) order by id limit 200) x
$$;

-- Сюда Telegram присылает ответы владельца. Чужие запросы отсекаются секретом из заголовка (Vault: tg_hook) и номером чата.
create or replace function public.tg_hook(jsonb) returns jsonb
language plpgsql security definer set search_path = public, extensions as $$
declare msg jsonb := $1->'message'; sec text; chat text; n bigint; t uuid; txt text; ok int;
begin
  select decrypted_secret into sec from vault.decrypted_secrets where name = 'tg_hook';
  if sec is null or coalesce(current_setting('request.headers', true)::jsonb->>'x-telegram-bot-api-secret-token', '') <> sec then return '{}'::jsonb; end if;
  select decrypted_secret into chat from vault.decrypted_secrets where name = 'tg_chat';
  if msg is null or msg->'chat'->>'id' is distinct from chat then return '{}'::jsonb; end if;
  if left(coalesce(msg->>'text',''), 1) = '/' then return '{}'::jsonb; end if;
  n := substring(msg->'reply_to_message'->>'text' from '^Чат №([0-9]{1,15}) ')::bigint; txt := btrim(msg->>'text');
  if n is not null then select id into t from chat_threads where no = n; end if;
  if t is null then return jsonb_build_object('method','sendMessage','chat_id',chat,'text','Не понял, кому ответить. Нажмите на сообщение покупателя, выберите «Ответить» и напишите текст.'); end if;
  if coalesce(txt,'') = '' then return jsonb_build_object('method','sendMessage','chat_id',chat,'text','На сайт можно отправить только текст. Фото и голосовые покупатель не увидит.'); end if;
  insert into chat_messages(thread, who, body, tg_update) values (t, 'm', left(txt, 4000), ($1->>'update_id')::bigint) on conflict (tg_update) do nothing;
  get diagnostics ok = row_count; if ok = 0 then return '{}'::jsonb; end if;
  update chat_threads set last_at = now() where id = t;
  return jsonb_build_object('method','sendMessage','chat_id',chat,'text','Ответ отправлен в чат №' || n || '.','disable_notification',true);
end $$;
revoke all on function public.chat_send(text, uuid, text), public.chat_poll(uuid, bigint), public.tg_hook(jsonb) from public;
grant execute on function public.chat_send(text, uuid, text), public.chat_poll(uuid, bigint), public.tg_hook(jsonb) to anon;

-- Секрет для Telegram создаёт сама база, его никто не видит
do $$ begin if not exists (select 1 from vault.secrets where name = 'tg_hook') then perform vault.create_secret(replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', ''), 'tg_hook', 'Чат сайта: секрет вебхука Telegram'); end if; end $$;
notify pgrst, 'reload schema';
