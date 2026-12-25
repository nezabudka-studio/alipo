-- Состав заказа в письмах и Telegram: владельцу с остатками и пометками, покупателю без чисел (25.12.2026)
create or replace function public.rub_txt(n numeric) returns text language sql immutable set search_path to 'public' as $$
  select case when n = trunc(n) then translate(to_char(n,'FM999G999G999G990'),',',' ') else translate(to_char(n,'FM999G999G999G990D00'),',.',' ,') end||' ₽' $$;

create or replace function public.items_fmt(its jsonb, fallback text, adm boolean) returns text
language plpgsql stable set search_path to 'public' as $$
declare r text; bad int; pre_o int; unk int;
begin
  if its is null or jsonb_typeof(its) <> 'array' or jsonb_array_length(its) = 0 then raise exception 'no items'; end if;
  with a as (
    select n, left(i->>'sku',60) sku, left(i->>'name',300) nm, (i->>'qty')::numeric q, left(coalesce(i->>'unit','шт'),10) u, (i->>'price')::numeric p, (i->>'stock')::numeric s
    from jsonb_array_elements(its) with ordinality t(i,n)),
  b as (select *, case when s is null then 'u' when s <= 0 then 'z' when q > s then 'm' else 'k' end st from a)
  select string_agg(n||'. '||sku||' — '||nm||E'\n   '||trim_scale(q)||' '||u||' × '||rub_txt(p)||' = '||rub_txt(p*q)||
      case when adm then case st
        when 'u' then E'\n   ❓ остаток неизвестен, уточнить у поставщика'
        when 'z' then E'\n   🕒 под заказ, уточнить срок у поставщика'
        when 'm' then E'\n   ⚠ не хватает '||trim_scale(q-s)||' '||u||' (на складе: '||trim_scale(s)||')'
        else ' (на складе: '||trim_scale(s)||')' end
      else case st
        when 'z' then E'\n   Под заказ, срок уточнит менеджер.'
        when 'm' then E'\n   На складе меньше, чем вы выбрали. Срок уточнит менеджер.'
        else '' end end, E'\n' order by n),
    count(*) filter (where st='m'), count(*) filter (where st='z'), count(*) filter (where st='u')
  into r, bad, pre_o, unk from b;
  if r is null then raise exception 'empty'; end if;
  if adm and bad + pre_o + unk > 0 then
    r := 'Проверить до оплаты: '||concat_ws(', ', case when bad>0 then 'не хватает на складе — '||bad end, case when pre_o>0 then 'под заказ — '||pre_o end, case when unk>0 then 'остаток неизвестен — '||unk end)||E'\n\n'||r;
  end if;
  return r;
exception when others then  -- заказ важнее оформления: при любой ошибке отдаём текст с сайта
  return case when adm then fallback else regexp_replace(fallback,' \(на складе: \d+\)','','g') end;
end $$;
revoke all on function public.items_fmt(jsonb,text,boolean) from public, anon, authenticated;
revoke all on function public.rub_txt(numeric) from public, anon, authenticated;
