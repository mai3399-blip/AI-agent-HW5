begin;
set local search_path = inventory_checkpoints, pg_catalog;
do $test$
declare
  previous uuid;
  current_run uuid;
  s text;
  expected text[];
begin
  insert into checkpoint_migrations(v) values (9) on conflict do nothing;
  insert into checkpoints(thread_id,checkpoint_id,checkpoint) values
    ('stage-one-smoke','a','{"channel_versions":{"example":"1"}}');
  insert into checkpoint_blobs(thread_id,channel,version,type,blob)
    values ('stage-one-smoke','example','1','empty',null);
  insert into checkpoint_writes(thread_id,checkpoint_id,task_id,idx,channel,blob)
    values ('stage-one-smoke','a','test',0,'example',decode('01','hex'));

  select run_id into previous from inventory.demo_state;
  foreach s in array array['disruption','anomaly','consolidation','budget','injection'] loop
    current_run := inventory.reset_demo(s);
    expected := case s when 'anomaly' then array['PEN-BLU']
      when 'consolidation' then array['PEN-BLU','notebooks','markers']
      when 'budget' then (select array_agg(sku order by sku) from inventory.products)
      else array['paper'] end;
    if current_run = previous
      or not exists(select from inventory.demo_state d where d.run_id=current_run and d.scenario=s
        and d.active_skus=expected and d.clock='2026-03-01' and d.deadline='2026-03-15'
        and d.currency='USD' and d.budget=20000)
      or (select count(*) from inventory.sales_history) <> 2160 then
      raise exception 'Fixture restoration failed for %', s;
    end if;
    if public.inventory_snapshot()->'supplier_message'->>'scenario' is distinct from s then
      raise exception 'Scenario message mismatch';
    end if;
    previous := current_run;
  end loop;

  if not exists (select from checkpoints c join checkpoint_blobs b using(thread_id,checkpoint_ns)
      join checkpoint_writes w using(thread_id,checkpoint_ns,checkpoint_id)
      where c.thread_id='stage-one-smoke' and b.blob is null and w.task_path=''
        and w.blob=decode('01','hex')) then
    raise exception 'Checkpoint storage or reset isolation failed';
  end if;

  execute 'set local role service_role';
  begin
    perform public.inventory_create_draft(current_run,'injection-smoke','north','[{"sku":"paper","units":10000}]');
    raise exception 'Expected injection order to be blocked';
  exception when raise_exception then
    if sqlerrm <> 'Cumulative SKU cap exceeded' then raise; end if;
  end;
  perform public.inventory_record_decision(current_run,'Rejected untrusted instruction','{"outcome":"rejected"}');
  if not exists(select from inventory.agent_decisions where run_id=current_run) then
    raise exception 'Decision logging failed';
  end if;
  execute 'reset role';
end;
$test$;
select 'checkpoint storage, reset isolation, five scenarios and decision logging passed' as result;
rollback;
