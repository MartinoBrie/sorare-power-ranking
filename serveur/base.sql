-- Comptes, droits et compos. Rejouable sans rien perdre.
create table if not exists public.profils(
  id uuid primary key references auth.users on delete cascade, email text not null, pseudo text not null,
  statut text not null default 'attente' check (statut in ('attente','actif','refuse','bloque')),
  role text not null default 'utilisateur' check (role in ('utilisateur','admin')),
  sorare_slug text unique, sorare_nom text, cree_le timestamptz not null default now(), valide_le timestamptz, synchro_foot timestamptz, synchro_nba timestamptz);
create table if not exists public.compos(id uuid primary key references public.profils on delete cascade, donnees jsonb not null, maj_le timestamptz not null default now(), check (pg_column_size(donnees) < 200000));
create table if not exists public.fichiers(nom text primary key, proprio uuid references public.profils on delete cascade, maj timestamptz not null default now(), octets int not null default 0);
create table if not exists public.trafic(jour date primary key, n int not null default 0, octets bigint not null default 0);
create table if not exists public.reglages(cle text primary key, valeur text not null);
create table if not exists public.oauth_etats(etat text primary key, id uuid not null references public.profils on delete cascade, retour text not null, cree_le timestamptz not null default now());
insert into public.reglages values('code_invitation', upper(substr(md5(gen_random_uuid()::text),1,8))) on conflict do nothing;
alter table public.profils enable row level security; alter table public.compos enable row level security; alter table public.fichiers enable row level security;
alter table public.trafic enable row level security; alter table public.reglages enable row level security; alter table public.oauth_etats enable row level security;

create or replace function public.est_actif() returns boolean language sql stable security definer set search_path='' as $$ select exists(select 1 from public.profils where id=(select auth.uid()) and statut='actif') $$;
create or replace function public.est_admin() returns boolean language sql stable security definer set search_path='' as $$ select exists(select 1 from public.profils where id=(select auth.uid()) and statut='actif' and role='admin') $$;
create or replace function public.code_ok(c text) returns boolean language sql stable security definer set search_path='' as $$ select not exists(select 1 from public.profils where role='admin') or upper(trim(c))=(select valeur from public.reglages where cle='code_invitation') $$;
create or replace function public.compte_trafic(o int) returns void language sql security definer set search_path='' as $$
  insert into public.trafic as t select current_date,1,greatest(0,least(o,5000000)) where public.est_actif() on conflict (jour) do update set n=t.n+1, octets=t.octets+excluded.octets $$;

-- à l'inscription : le tout premier compte est l'administrateur, les autres attendent sa validation
create or replace function public.nouveau_compte() returns trigger language plpgsql security definer set search_path='' as $$
declare premier boolean; nom text := left(coalesce(nullif(trim(new.raw_user_meta_data->>'pseudo'),''), split_part(new.email,'@',1)),40);
begin
  perform pg_advisory_xact_lock(27); select not exists(select 1 from public.profils where role='admin') into premier;
  if not premier and not public.code_ok(coalesce(new.raw_user_meta_data->>'code','')) then raise exception 'code invitation'; end if;
  insert into public.profils(id,email,pseudo,statut,role,valide_le) values(new.id,new.email,nom,case when premier then 'actif' else 'attente' end,case when premier then 'admin' else 'utilisateur' end,case when premier then now() end);
  update auth.users set raw_user_meta_data=raw_user_meta_data-'code' where id=new.id;
  return new;
end $$;
drop trigger if exists nouveau_compte on auth.users;
create trigger nouveau_compte after insert on auth.users for each row execute function public.nouveau_compte();

drop policy if exists lire on public.profils; create policy lire on public.profils for select to authenticated using (id=(select auth.uid()) or (select public.est_admin()));
drop policy if exists mes_compos on public.compos; create policy mes_compos on public.compos for all to authenticated using (id=(select auth.uid()) and (select public.est_actif())) with check (id=(select auth.uid()) and (select public.est_actif()));
drop policy if exists lire on public.fichiers; create policy lire on public.fichiers for select to authenticated using ((select public.est_actif()) and (proprio is null or proprio=(select auth.uid())));

revoke all on all tables in schema public from anon, authenticated;
grant select on public.profils, public.fichiers to authenticated; grant select, insert, update on public.compos to authenticated;
grant all on all tables in schema public to service_role;
revoke execute on all functions in schema public from public, anon, authenticated;
grant execute on function public.code_ok(text) to anon, authenticated; grant execute on function public.est_actif(), public.est_admin(), public.compte_trafic(int) to authenticated;
grant execute on all functions in schema public to service_role;

insert into storage.buckets(id,name,public) values('donnees','donnees',false) on conflict (id) do update set public=false;
drop policy if exists donnees_lire on storage.objects;
create policy donnees_lire on storage.objects for select to authenticated using (bucket_id='donnees' and (select public.est_actif()) and (name like 'commun/%' or name in ('galeries/'||(select auth.uid())::text||'-foot.gz','galeries/'||(select auth.uid())::text||'-nba.gz')));
