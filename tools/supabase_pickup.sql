-- Места забора товара у поставщиков (22.12.2026). Видит только владелец: в письме и в Telegram о новом заказе.
create table if not exists public.pickup_points(
  supplier text primary key, sku_re text not null, address text, hours text, note text, updated_at timestamptz not null default now());
alter table public.pickup_points enable row level security;
revoke all on public.pickup_points from anon, authenticated;
-- адреса поставщиков хранятся только в базе (Table Editor → pickup_points): supplier, sku_re, address, hours, note

create or replace function public.pickup_text(its jsonb) returns text language sql stable security definer set search_path to 'public' as $$
  select string_agg('• '||p.supplier||': '||p.address||coalesce(', '||p.hours,'')||coalesce(' ('||p.note||')','')||E'\n   Артикулы: '||x.s, E'\n' order by p.supplier)
  from public.pickup_points p
  join lateral (select string_agg(left(i->>'sku',60)||' × '||coalesce(left(i->>'qty',10),'1'), ', ') s
    from jsonb_array_elements(case when jsonb_typeof(its)='array' then its else '[]'::jsonb end) i where upper(coalesce(i->>'sku','')) ~ p.sku_re) x on x.s is not null
  where p.address is not null $$;
revoke all on function public.pickup_text(jsonb) from public, anon, authenticated;

create or replace function public.orders_notify() returns trigger
language plpgsql security definer set search_path to 'public','extensions' as $$
declare pick text; sum_txt text := translate(to_char(new.total,'FM999G999G999'),',',' ')||' ₽'; cust_txt text; email text := nullif(new.customer->>'E-mail','—');
  adm text := 'https://alipo.ru/time.html#a='||new.admin_token; pre text := '<pre style="font:14px/1.5 sans-serif;white-space:pre-wrap">';
begin
  select string_agg(key||': '||value, E'\n') into cust_txt from jsonb_each_text(new.customer);
  begin pick := public.pickup_text(new.items); exception when others then pick := null; end;
  perform public.send_mail('arisplus.rus@gmail.com','Заказ '||new.order_no||' с сайта alipo.ru — '||sum_txt,
    '<h2>Заказ '||public.h(new.order_no)||' — '||sum_txt||'</h2>'||pre||public.h(public.items_fmt(new.items,new.items_text,true))||E'\n\nИтого: '||sum_txt||E'\n\n'||public.h(cust_txt)||coalesce(E'\n\nГде забирать товар:\n'||nullif(public.h(pick),''),'')||
    '</pre><p><a href="'||adm||'">Отметить оплату</a> — нажмите, когда деньги поступят. Покупатель получит письмо с выбором времени доставки. Ссылка служебная, не пересылайте её.</p>',coalesce(email,'arisplus.rus@gmail.com'));
  perform public.send_mail(email,'Ваш заказ '||new.order_no||' на alipo.ru принят',
    '<p>Здравствуйте!</p><p>Мы получили ваш заказ <b>'||public.h(new.order_no)||'</b> на сумму <b>'||sum_txt||'</b>. Менеджер свяжется с вами, подтвердит наличие и пришлёт ссылку на оплату или счёт.</p>'||
    case when public.is_courier(new.customer) then '<p>После оплаты пришлём ссылку, по которой вы выберете день и время доставки.</p>' else '' end||
    pre||public.h(public.items_fmt(new.items,new.items_text,false))||'</pre><p>ALIPO · alipo.ru · info@alipo.ru</p>','info@alipo.ru');
  perform public.send_tg('🛒 Заказ '||new.order_no||' — '||sum_txt||E'\n\n'||left(public.items_fmt(new.items,new.items_text,true),2800)||E'\n\n'||left(coalesce(cust_txt,''),800)||coalesce(E'\n\nГде забирать товар:\n'||left(pick,600),'')||E'\n\nОтметить оплату: '||adm);
  return new;
end $$;
