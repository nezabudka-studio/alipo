-- Выбор времени доставки после оплаты (22.12.2026). Правила: ближайший день — послезавтра (МСК),
-- Москва: 10-12, 12-14, 14-16, 16-18; Московская область: 10-14, 14-18. Пересекающиеся промежутки занимают
-- друг друга: одновременно не больше delivery_capacity() заказов.
alter table public.orders add column if not exists token uuid not null default gen_random_uuid();
alter table public.orders add column if not exists admin_token uuid not null default gen_random_uuid();
alter table public.orders add column if not exists paid_at timestamptz;
alter table public.orders add column if not exists delivery_date date;
alter table public.orders add column if not exists delivery_slot text;
create unique index if not exists orders_token_i on public.orders(token);
create unique index if not exists orders_admin_token_i on public.orders(admin_token);
create index if not exists orders_delivery_i on public.orders(delivery_date, delivery_slot);
-- сайт может заполнять только данные заказа, но не «оплачен» и не ссылки
revoke insert, truncate, references, trigger on public.orders from anon, authenticated;
grant insert (order_no, total, items_text, customer, items) on public.orders to anon;

create or replace function public.delivery_capacity() returns int language sql immutable as $$ select 1 $$;
create or replace function public.delivery_slots() returns text[] language sql immutable as $$ select array['10:00–12:00','12:00–14:00','14:00–16:00','16:00–18:00'] $$;
create or replace function public.slots_for(c jsonb) returns text[] language sql immutable set search_path to 'public' as $$
  select case when c->>'Доставка' like '%Московской области%' then array['10:00–14:00','14:00–18:00'] else public.delivery_slots() end $$;
-- сколько других заказов пересекается по времени с промежутком s в день day
create or replace function public.slot_load(day date, s text, me bigint) returns bigint language sql stable security definer set search_path to 'public' as $$
  select count(*) from public.orders b where b.delivery_date = day and b.id <> me
    and split_part(b.delivery_slot,'–',1)::time < split_part(s,'–',2)::time and split_part(s,'–',1)::time < split_part(b.delivery_slot,'–',2)::time $$;
create or replace function public.delivery_first() returns date language sql stable as $$ select (now() at time zone 'Europe/Moscow')::date + 2 $$;
-- праздники и официальные переносы: в эти дни доставки нет. 2026 — пост. № 1466, 2027 — № 1187 от 17.09.2026.
-- 2028 — ст. 112 ТК РФ; переносы Правительства на 2028 добавить осенью 2027. Конец списка — 31.12.2028.
create table if not exists public.delivery_holidays(d date primary key);
alter table public.delivery_holidays enable row level security;
revoke all on public.delivery_holidays from anon, authenticated;
insert into public.delivery_holidays(d) select unnest(array[
 '2026-12-31',
 '2027-01-01','2027-01-02','2027-01-03','2027-01-04','2027-01-05','2027-01-06','2027-01-07','2027-01-08',
 '2027-02-22','2027-02-23','2027-03-08','2027-05-01','2027-05-03','2027-05-09','2027-05-10','2027-06-12','2027-06-14','2027-11-04','2027-11-05','2027-12-31',
 '2028-01-01','2028-01-02','2028-01-03','2028-01-04','2028-01-05','2028-01-06','2028-01-07','2028-01-08',
 '2028-02-23','2028-03-08','2028-05-01','2028-05-09','2028-06-12','2028-11-04','2028-11-06']::date[]) on conflict do nothing;
-- 14 ближайших дней доставки без праздников
create or replace function public.delivery_days() returns setof date language sql stable security definer set search_path to 'public' as $$
  select x.day from (select public.delivery_first() + g as day from generate_series(0,60) g) x
  where not exists (select 1 from public.delivery_holidays h where h.d = x.day) order by 1 limit 14 $$;
create or replace function public.h(s text) returns text language sql immutable as $$ select replace(replace(replace(replace(coalesce(s,''),'&','&amp;'),'<','&lt;'),'>','&gt;'),'"','&quot;') $$;
create or replace function public.is_courier(c jsonb) returns boolean language sql immutable as $$ select coalesce(c->>'Доставка','') not like 'Транспортная%' $$;

create or replace function public.send_mail(addr text, subj text, body_html text, reply text) returns void
language plpgsql security definer set search_path to 'public','extensions' as $$
declare k text := public.secret('resend_key');
begin
  if k is null or addr is null or addr not like '%@%' then return; end if;
  perform net.http_post(url := 'https://api.resend.com/emails',
    headers := jsonb_build_object('Authorization','Bearer '||k,'Content-Type','application/json'),
    body := jsonb_build_object('from','ALIPO <zakaz@alipo.ru>','to',jsonb_build_array(addr),'reply_to',reply,'subject',subj,'html',body_html));
end $$;
create or replace function public.send_tg(msg text) returns void
language plpgsql security definer set search_path to 'public','extensions' as $$
declare t text := public.secret('tg_token'); c text := public.secret('tg_chat');
begin
  if t is null or c is null then return; end if;
  perform net.http_post(url := 'https://api.telegram.org/bot'||t||'/sendMessage',
    headers := '{"Content-Type":"application/json"}'::jsonb,
    body := jsonb_build_object('chat_id',c,'text',left(msg,4000),'disable_web_page_preview',true));
end $$;

-- покупатель: состояние заказа и свободное время на 14 дней
create or replace function public.delivery_info(t uuid) returns json
language plpgsql stable security definer set search_path to 'public' as $$
declare o public.orders; d json;
begin
  select * into o from public.orders where token = t;
  if not found then return json_build_object('error','not_found'); end if;
  if o.paid_at is not null and public.is_courier(o.customer) then
    select json_agg(json_build_object('d',x.day,'free',(
      select coalesce(json_agg(s.v order by s.i),'[]'::json) from unnest(public.slots_for(o.customer)) with ordinality s(v,i)
      where public.slot_load(x.day, s.v, o.id) < public.delivery_capacity())) order by x.day)
    into d from public.delivery_days() x(day);
  end if;
  return json_build_object('no',o.order_no,'total',o.total,'paid',o.paid_at is not null,'courier',public.is_courier(o.customer),
    'address',o.customer->>'Адрес доставки','date',o.delivery_date,'slot',o.delivery_slot,
    'locked',o.delivery_date is not null and o.delivery_date < public.delivery_first(),'slots',public.slots_for(o.customer),'days',d);
end $$;

create or replace function public.delivery_book(t uuid, d date, s text) returns json
language plpgsql security definer set search_path to 'public' as $$
declare o public.orders; w text; was text;
begin
  perform pg_advisory_xact_lock(710001);
  select * into o from public.orders where token = t for update;
  if not found then return json_build_object('error','not_found'); end if;
  if o.paid_at is null then return json_build_object('error','not_paid'); end if;
  if not public.is_courier(o.customer) then return json_build_object('error','not_courier'); end if;
  if o.delivery_date is not null and o.delivery_date < public.delivery_first() then return json_build_object('error','locked'); end if;
  if d is null or s is null or d not in (select public.delivery_days()) or not (s = any(public.slots_for(o.customer))) then
    return json_build_object('error','bad_slot'); end if;
  if o.delivery_date = d and o.delivery_slot = s then return json_build_object('ok',true); end if;
  if public.slot_load(d, s, o.id) >= public.delivery_capacity() then
    return json_build_object('error','busy'); end if;
  update public.orders set delivery_date = d, delivery_slot = s where id = o.id;
  w := to_char(d,'DD.MM.YYYY')||', '||s;
  was := case when o.delivery_date is not null then ' (было: '||to_char(o.delivery_date,'DD.MM.YYYY')||', '||o.delivery_slot||')' else '' end;
  perform public.send_tg('🚚 Доставка заказа '||o.order_no||': '||w||was||E'\n'||coalesce(o.customer->>'Адрес доставки','')||E'\n'||coalesce(o.customer->>'Телефон',''));
  perform public.send_mail('arisplus.rus@gmail.com','Доставка заказа '||o.order_no||': '||w,
    '<p>Покупатель выбрал время доставки заказа <b>'||public.h(o.order_no)||'</b>: <b>'||w||'</b>'||was||'</p><p>Адрес: '||public.h(o.customer->>'Адрес доставки')||'<br>Телефон: '||public.h(o.customer->>'Телефон')||'</p>','info@alipo.ru');
  perform public.send_mail(o.customer->>'E-mail','Доставка заказа '||o.order_no||': '||w,
    '<p>Здравствуйте!</p><p>Доставка заказа <b>'||public.h(o.order_no)||'</b> назначена на <b>'||w||'</b>.</p><p>Адрес: '||public.h(o.customer->>'Адрес доставки')||
    '</p><p>Изменить время можно по <a href="https://alipo.ru/time.html#t='||o.token||'">этой ссылке</a>, но не позднее чем за два дня до доставки.</p><p>ALIPO · alipo.ru · info@alipo.ru</p>','info@alipo.ru');
  return json_build_object('ok',true);
end $$;

-- владелец: заказ по служебной ссылке и отметка об оплате
create or replace function public.pay_info(a uuid) returns json
language sql stable security definer set search_path to 'public' as $$
  select coalesce((select json_build_object('no',order_no,'total',total,'paid',paid_at is not null,'courier',public.is_courier(customer),
    'name',customer->>'Имя / организация','email',customer->>'E-mail','items',items_text,'date',delivery_date,'slot',delivery_slot)
    from public.orders where admin_token = a), json_build_object('error','not_found')) $$;
create or replace function public.pay_confirm(a uuid) returns json
language plpgsql security definer set search_path to 'public' as $$
declare o public.orders;
begin
  update public.orders set paid_at = now(), status = 'paid' where admin_token = a and paid_at is null returning * into o;
  if not found then
    if exists (select 1 from public.orders where admin_token = a) then return json_build_object('ok',true,'already',true); end if;
    return json_build_object('error','not_found');
  end if;
  perform public.send_mail(o.customer->>'E-mail','Заказ '||o.order_no||' оплачен'||case when public.is_courier(o.customer) then ' — выберите время доставки' else '' end,
    '<p>Здравствуйте!</p><p>Мы получили оплату заказа <b>'||public.h(o.order_no)||'</b>.</p>'||
    case when public.is_courier(o.customer) then '<p><a href="https://alipo.ru/time.html#t='||o.token||'" style="display:inline-block;background:#007F7A;color:#fff;padding:12px 22px;border-radius:8px;text-decoration:none">Выбрать время доставки</a></p><p>Ближайший день доставки — послезавтра, промежутки: '||array_to_string(public.slots_for(o.customer),', ')||'. В праздничные дни доставки нет.</p>'
    else '<p>Вы выбрали отправку транспортной компанией. Когда передадим груз перевозчику, пришлём данные отправления.</p>' end||'<p>ALIPO · alipo.ru · info@alipo.ru</p>','info@alipo.ru');
  return json_build_object('ok',true);
end $$;

revoke all on function public.delivery_capacity(), public.delivery_slots(), public.slots_for(jsonb), public.slot_load(date,text,bigint), public.delivery_first(), public.delivery_days(), public.h(text), public.is_courier(jsonb),
  public.send_mail(text,text,text,text), public.send_tg(text), public.orders_notify(),
  public.delivery_info(uuid), public.delivery_book(uuid,date,text), public.pay_info(uuid), public.pay_confirm(uuid) from public, anon, authenticated;
grant execute on function public.delivery_info(uuid), public.delivery_book(uuid,date,text), public.pay_info(uuid), public.pay_confirm(uuid) to anon;

-- уведомления о новом заказе: владельцу добавлена служебная ссылка «Отметить оплату»
create or replace function public.orders_notify() returns trigger
language plpgsql security definer set search_path to 'public','extensions' as $$
declare sum_txt text := translate(to_char(new.total,'FM999G999G999'),',',' ')||' ₽'; cust_txt text; email text := nullif(new.customer->>'E-mail','—');
  adm text := 'https://alipo.ru/time.html#a='||new.admin_token; pre text := '<pre style="font:14px/1.5 sans-serif;white-space:pre-wrap">';
begin
  select string_agg(key||': '||value, E'\n') into cust_txt from jsonb_each_text(new.customer);
  perform public.send_mail('arisplus.rus@gmail.com','Заказ '||new.order_no||' с сайта alipo.ru — '||sum_txt,
    '<h2>Заказ '||public.h(new.order_no)||' — '||sum_txt||'</h2>'||pre||public.h(new.items_text)||E'\n\nИтого: '||sum_txt||E'\n\n'||public.h(cust_txt)||
    '</pre><p><a href="'||adm||'">Отметить оплату</a> — нажмите, когда деньги поступят. Покупатель получит письмо с выбором времени доставки. Ссылка служебная, не пересылайте её.</p>',coalesce(email,'arisplus.rus@gmail.com'));
  perform public.send_mail(email,'Ваш заказ '||new.order_no||' на alipo.ru принят',
    '<p>Здравствуйте!</p><p>Мы получили ваш заказ <b>'||public.h(new.order_no)||'</b> на сумму <b>'||sum_txt||'</b>. Менеджер свяжется с вами, подтвердит наличие и пришлёт ссылку на оплату или счёт.</p>'||
    case when public.is_courier(new.customer) then '<p>После оплаты пришлём ссылку, по которой вы выберете день и время доставки.</p>' else '' end||
    pre||public.h(new.items_text)||'</pre><p>ALIPO · alipo.ru · info@alipo.ru</p>','info@alipo.ru');
  perform public.send_tg('🛒 Заказ '||new.order_no||' — '||sum_txt||E'\n\n'||left(new.items_text,2800)||E'\n\n'||left(coalesce(cust_txt,''),800)||E'\n\nОтметить оплату: '||adm);
  return new;
end $$;
