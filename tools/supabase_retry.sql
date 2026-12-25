-- Повторная отправка заказа без дублей и короткий запрос (25.12.2026)
-- cid — метка попытки из браузера: повтор с той же меткой база отклоняет (409), сайт считает это успехом.
alter table public.orders add column if not exists cid uuid;
create unique index if not exists orders_cid_i on public.orders(cid);
grant insert (cid) on public.orders to anon;
-- сайт больше не шлёт текст состава (он дублировал items): собираем его в базе
create or replace function public.orders_fill() returns trigger language plpgsql security definer set search_path to 'public' as $$
begin
  if coalesce(new.items_text,'') = '' then
    new.items_text := left(public.items_fmt(new.items, left(new.items::text,15000), true),19000);
  end if;
  return new;
end $$;
revoke all on function public.orders_fill() from public, anon, authenticated;
drop trigger if exists orders_fill_t on public.orders;
create trigger orders_fill_t before insert on public.orders for each row execute function public.orders_fill();
