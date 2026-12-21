-- Public settings-profile facade. Bootstrap owns remote registration.
local settings_catalog = require("research.settings")
local profile_codec = require("research.settings_profile")

local function startup_settings()
  return settings and settings.startup or {}
end

local function current_profile(compact, exported_by)
  local mods = script and script.active_mods or {}
  local effective = settings_catalog.effective_values(startup_settings(), helpers)
  return profile_codec.current_profile({
    names = settings_catalog.registered_names(),
    value_resolver = function(name) return effective[name] end,
    is_default = settings_catalog.is_default_value,
    compact = compact,
    metadata = {
      mir_version = mods["more-infinite-research"],
      factorio_version = helpers and helpers.game_version or nil,
      exported_by = exported_by,
      import_setting = settings_catalog.import_setting_name
    }
  })
end

local function export_string(options)
  local compact = type(options) == "table" and options.compact == true
  return profile_codec.encode(current_profile(compact), helpers)
end

local function validate_string(text)
  local profile, err = profile_codec.decode(text, helpers)
  if not profile then return {valid = false, error = err} end
  local status = settings_catalog.profile_status(profile, startup_settings())
  return {
    valid = true,
    recognized = status.recognized,
    invalid = status.invalid,
    unknown = status.unknown,
    import_setting = settings_catalog.import_setting_name
  }
end

return {current_profile = current_profile, export_string = export_string, validate_string = validate_string}
