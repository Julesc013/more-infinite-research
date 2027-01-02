-- Version and edition authority for persisted worker-storage owners.
local checkpoint = require("research.worker_storage_checkpoint")
local recovery = require("research.worker_storage_recovery")

local M = {
  published473 = {f200="4.7.20003", f210="4.7.21003"},
  published511 = {f200="5.0.20011", f210="5.0.21011"},
  direct_default_hops = {["5.0.20009"]=true, ["5.0.20010"]=true, ["5.0.20011"]=true}
}

local MIR = "more-infinite-research"

-- Only the selected modern engine family and synchronized official patch
-- versions can accompany an otherwise unchanged producer/mod selection.
local ENGINE_MODS = {base=true, ["space-age"]=true, quality=true, ["elevated-rails"]=true, recycler=true}
M.engine_mods = ENGINE_MODS

function M.same_family_engine_patch(target, active, changes)
  local floor = checkpoint.engine_patch(target.id, recovery.minimum_source_base[target.id])
  local minimum = checkpoint.engine_patch(target.id, target.minimum_base)
  local current = checkpoint.engine_patch(target.id, active.base)
  if not floor or not minimum or not current or current < floor or current < minimum
      or type(changes) ~= "table" then return false end
  local base = changes.base
  if base ~= nil and (type(base) ~= "table" or getmetatable(base) ~= nil) then return false end
  local previous = type(base) == "table" and checkpoint.engine_patch(target.id, base.old_version)
  if base ~= nil and (not previous or base.new_version ~= active.base or previous < floor
      or previous > current) then return false end
  for name in pairs(ENGINE_MODS) do
    if active[name] ~= nil and active[name] ~= active.base then return false end
    local change = changes[name]
    if name ~= "base" and active[name] ~= nil and base and base.old_version ~= base.new_version
        and change == nil then return false end
    if change ~= nil then
      if type(change) ~= "table" or getmetatable(change) ~= nil or type(change.old_version) ~= "string" or change.new_version ~= active[name]
          or type(change.new_version) ~= "string" then return false end
      if change.old_version ~= change.new_version and (not base or change.old_version ~= base.old_version
          or change.new_version ~= base.new_version) then return false end
    end
  end
  return true
end

function M.exact_base_hop(target, active, changes, old_version, owned)
  if target.id ~= "f210" or type(changes) ~= "table" or type(changes.base) ~= "table"
      or getmetatable(changes.base) ~= nil
      or not checkpoint.f200_f210_engine_hop(active.base, changes.base, target.minimum_base) then return false end
  if old_version ~= M.published473.f200 and not M.direct_default_hops[old_version] then
    if not owned then return false end
    local old_edition, old_order = M.decode_version(old_version)
    local new_edition, new_order = M.decode_version(target.distribution_version)
    if old_edition ~= "f200" or new_edition ~= "f210" or old_order > new_order then return false end
  end
  for name in pairs(active) do if name ~= "base" and name ~= MIR then return false end end
  for name in pairs(changes) do if name ~= "base" and name ~= MIR then return false end end
  return true
end

local producers = {
  ["initial-empty"]=true,
  ["recorded-default"]=true,
  ["unchanged-mir5-default"]=true,
  ["prepared-default"]=true,
  ["f110-prepared-default"]=true,
  ["older-mir501-empty-default"]=true,
  ["published473-idle-default"]=true,
  ["archived-default"]=true,
  ["archived-uninvested-default"]=true,
  ["published473-default"]=true,
  ["published473-prepared-space-age"]=true,
  ["published472-se-default"]=true,
  ["published511-empty-default"]=true,
  ["published503-sif-empty-default"]=true
}

function M.decode_version(version)
  local edition, order = checkpoint.decode_worker_version(version)
  if edition == "f200" or edition == "f210" then return edition, order end
end

-- Both editions used the unrecorded default producer contract through patch 11.
function M.known_default_origin(version, edition)
  local actual_edition, producer_order = M.decode_version(version)
  local _, last_order = M.decode_version(M.published511[edition])
  return last_order ~= nil and actual_edition == edition and producer_order <= last_order
end

local function recorded_versions_match(old_version, old_edition, old_order, new_edition, new_order)
  if not old_edition or not new_edition then return false end
  local allowed_edition = old_edition == new_edition or old_edition == "f200" and new_edition == "f210"
    and M.direct_default_hops[old_version] == true
  return allowed_edition and old_order <= new_order
end

-- The recorded route already identifies the producer. Do not infer a
-- predecessor selection from added mods, settings or current prototypes.
function M.recorded_origin(target, active, changes, state, base_hop)
  if not base_hop and not M.same_family_engine_patch(target, active, changes) then
    return nil, "default transfer requires a supported same-family engine patch"
  end
  local change = changes[MIR]
  local prepared = state.kind == "prepared" and state.phase == "default"
  if state.schema ~= 2 or state.kind ~= "route" and not prepared or state.current.kind ~= "default" then
    return nil, "legacy prepared/finite conversion is not a default-owner transfer"
  end
  if prepared and base_hop then
    return nil, "prepared default engine hop remains unqualified"
  end
  if prepared and (not change or change.old_version ~= M.published511[target.id]) then
    return nil, "prepared default requires its published11 producer package event"
  end
  -- This saved fact authenticates the old MIR default. The caller also
  -- checks the surviving full native contract and every force's work.
  -- Other mods may change without invalidating those independent facts.
  for name, item in pairs(changes) do
    if type(name) ~= "string" or name == "" or type(item) ~= "table" or getmetatable(item) ~= nil then
      return nil, "recorded default has an invalid mod-change entry"
    end
    local old, new = item.old_version, item.new_version
    if old ~= nil and (type(old) ~= "string" or old == "")
        or new ~= nil and (type(new) ~= "string" or new == "")
        or old == nil and new == nil or new ~= active[name] then
      return nil, "recorded default mod-change entry disagrees with active mods"
    end
  end
  if change and type(change.old_version) ~= "string" then
    return nil, "recorded default source cannot be a first-install event"
  end
  local old = change and change.old_version or active[MIR]
  local old_edition, old_order = M.decode_version(old)
  local edition, order = M.decode_version(active[MIR])
  if old_edition ~= (base_hop and "f200" or target.id)
      or not recorded_versions_match(old, old_edition, old_order, edition, order) then
    return nil, "recorded default source has an inconsistent producer event"
  end
  return {kind=prepared and "prepared-default" or "recorded-default", old_version=old, new_version=active[MIR]}
end

function M.producer_error(producer, target, legacy_kind)
  local kind, old_version, new_version = producer.kind, producer.old_version, producer.new_version
  if not producers[kind] or type(new_version) ~= "string" or #new_version > 64
      or kind == "initial-empty" and old_version ~= nil
      or kind ~= "initial-empty" and type(old_version) ~= "string" then
    return "invalid default native-owner producer"
  end

  -- Preserve the producer edition when a valid F200 record crosses to F210.
  local edition, producer_order = M.decode_version(new_version)
  local current_edition, current_order = edition, producer_order
  if new_version ~= target.distribution_version then
    current_edition, current_order = M.decode_version(target.distribution_version)
  end
  local previous_edition, previous_order = M.decode_version(old_version)
  local archive = recovery.archived_default_profiles[old_version]
  local archived_paid = kind == "archived-default"
  local archived = archived_paid or kind == "archived-uninvested-default"
  local published473 = kind == "published473-idle-default" or kind == "published473-default"
  local published472_se = kind == "published472-se-default"
  local prepared_addon = legacy_kind == "prepared-addon-paid"
  local published511 = kind == "prepared-default" or kind == "published511-empty-default"
  if not edition or edition ~= target.id and not (edition == "f200" and target.id == "f210")
      or current_edition ~= target.id or producer_order > current_order
      or kind == "older-mir501-empty-default" and (edition ~= "f200" or old_version ~= "5.0.20001")
      or archived and (not archive or edition ~= archive.edition or archived_paid and not archive.paid)
      or published473 and old_version ~= M.published473.f200 and (edition ~= "f210" or old_version ~= M.published473.f210)
      or kind == "published473-prepared-space-age" and (edition ~= "f210" or old_version ~= M.published473.f210)
      or published472_se and (legacy_kind ~= nil and not prepared_addon or old_version ~= "4.7.20002" or edition ~= "f200")
      or prepared_addon and not published472_se
      or kind == "f110-prepared-default" and not checkpoint.matches_engine_upgrade_versions(old_version, new_version)
      or kind == "published503-sif-empty-default" and (old_version ~= "5.0.20003" or edition ~= "f200" or producer_order <= 3)
      or (kind == "unchanged-mir5-default" or published511)
        and (not M.known_default_origin(old_version, edition) or previous_order > producer_order)
      or published511 and old_version ~= M.published511[edition]
      or kind == "recorded-default" and not recorded_versions_match(old_version, previous_edition, previous_order, edition, producer_order) then
    return "unknown default native-owner producer"
  end
end

return M
