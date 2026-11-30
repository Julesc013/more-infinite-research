-- Version and edition authority for persisted worker-storage owners.
local checkpoint = require("research.worker_storage_checkpoint")
local recovery = require("research.worker_storage_recovery")

local M = {
  published473 = {f200="4.7.20003", f210="4.7.21003"},
  published511 = {f200="5.0.20011", f210="5.0.21011"},
  direct_default_hops = {["5.0.20009"]=true, ["5.0.20010"]=true, ["5.0.20011"]=true}
}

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

function M.recorded_default_versions_match(old_version, new_version)
  local old_edition, old_order = M.decode_version(old_version)
  local new_edition, new_order = M.decode_version(new_version)
  if not old_edition or not new_edition then return false end
  local allowed_edition = old_edition == new_edition or old_edition == "f200" and new_edition == "f210"
    and M.direct_default_hops[old_version] == true
  return allowed_edition and old_order <= new_order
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
  local current_edition, current_order = M.decode_version(target.distribution_version)
  local _, previous_order = M.decode_version(old_version)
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
      or kind == "recorded-default" and not M.recorded_default_versions_match(old_version, new_version) then
    return "unknown default native-owner producer"
  end
end

return M
