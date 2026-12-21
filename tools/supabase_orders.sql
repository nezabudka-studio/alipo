-- ALIPO: приём заказов с сайта alipo.ru
create extension if not exists pg_net;

create table if not exists public.orders (
  id bigint generated always as identity primary key,
  created_at timestamptz not null default now(),
  order_no text not null,
  total numeric not null,
  items_text text not null,
  customer jsonb not null,
  items jsonb not null,
  status text not null default 'новый',
  mail_request_id bigint
);
alter table public.orders enable row level security;
drop policy if exists "site can insert orders" on public.orders;
create policy "site can insert orders" on public.orders for insert to anon with check (
  length(order_no) < 40 and length(items_text) < 20000 and total >= 0 and total < 100000000
);
grant insert on public.orders to anon;

-- письмо о заказе: уходит из базы в фоне (pg_net -> FormSubmit -> info@alipo.ru -> Gmail)
create or replace function public.orders_notify() returns trigger
language plpgsql security definer set search_path = public, extensions as $$
declare body jsonb; rid bigint;
begin
  body := jsonb_build_object(
    '_subject', 'Заказ ' || new.order_no || ' с сайта alipo.ru — ' || to_char(new.total, 'FM999G999G999') || ' ₽',
    '_template', 'box', '_captcha', 'false',
    '_replyto', coalesce(new.customer->>'E-mail', ''),
    '_autoresponse', 'Здравствуйте! Мы получили ваш заказ ' || new.order_no || ' на сумму ' || to_char(new.total, 'FM999G999G999') ||
       ' ₽. Менеджер свяжется с вами, подтвердит наличие и пришлёт ссылку на оплату или счёт. ALIPO, alipo.ru',
    'Номер заказа', new.order_no,
    'Товары', new.items_text,
    'Итого', to_char(new.total, 'FM999G999G999') || ' ₽') || new.customer;
  select net.http_post(
    url := 'https://formsubmit.co/ajax/info@alipo.ru',
    body := body,
    headers := '{"Content-Type":"application/json","Accept":"application/json","Referer":"https://alipo.ru/","Origin":"https://alipo.ru"}'::jsonb,
    timeout_milliseconds := 120000) into rid;
  update public.orders set mail_request_id = rid where id = new.id;
  return new;
end $$;
drop trigger if exists orders_notify on public.orders;
create trigger orders_notify after insert on public.orders for each row execute function public.orders_notify();

-- пинг с сайта, чтобы бесплатный проект не засыпал
create or replace function public.ping() returns int language sql stable as 'select 1';
grant execute on function public.ping() to anon;
