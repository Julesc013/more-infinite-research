-- Restricted MIRSET1 codec. It moves data only; it never applies settings.
local M = {
  schema = 1,
  kind = "mir-settings-profile",
  format = 1,
  prefix = "MIRSET1:",
  codec = "canonical-json-deflate-base64",
  import_setting_name = "mir-settings-profile-import"
}

local function helpers_available(helpers)
  return helpers and helpers.json_to_table and helpers.encode_string and helpers.decode_string
end

local function starts_with(text, prefix)
  return string.sub(text, 1, #prefix) == prefix
end

local function json_escape(value)
  local escaped = {['"'] = '\\"', ["\\"] = "\\\\", ["\b"] = "\\b", ["\f"] = "\\f", ["\n"] = "\\n", ["\r"] = "\\r", ["\t"] = "\\t"}
  return '"' .. tostring(value):gsub('[%z\1-\31\\"]', function(char)
    return escaped[char] or string.format("\\u%04x", string.byte(char))
  end) .. '"'
end

local function is_array(value)
  if type(value) ~= "table" then return false end
  local count, maximum = 0, 0
  for key in pairs(value) do
    if type(key) ~= "number" or key < 1 or key ~= math.floor(key) then return false end
    count = count + 1
    if key > maximum then maximum = key end
  end
  return count == maximum
end

local function sorted_keys(value)
  local keys = {}
  for key in pairs(value) do keys[#keys + 1] = key end
  table.sort(keys, function(a, b) return tostring(a) < tostring(b) end)
  return keys
end

local function finite(value)
  return value == value and value < math.huge and value > -math.huge
end

local function number_text(value)
  local text = tostring(value)
  if tonumber(text) == value then return text end
  text = string.format("%.17g", value)
  if tonumber(text) == value then return text end
  -- Factorio can read the nearest 17-digit spelling as a neighbour.
  -- Only explicit exports pay for this bounded search.
  for _, format in ipairs({"%.16g", "%.18g", "%.19g", "%.20g"}) do
    local other = string.format(format, value)
    if tonumber(other) == value then return other end
  end
  -- Change only low decimal digits so the 17-digit integer never has to
  -- fit in a Lua double. Accept a spelling only if it reads back exactly.
  local mantissa, exponent = string.format("%.16e", math.abs(value)):match("^(.-)e([+-]%d+)$")
  local digits = mantissa:gsub("%.", "")
  local prefix = (value < 0 and "-" or "") .. digits:sub(1, -4)
  local tail = tonumber(digits:sub(-3))
  for distance = 1, 12 do
    for delta = -distance, distance, 2 * distance do
      local adjusted = tail + delta
      if adjusted >= 0 and adjusted < 1000 then
        local candidate = prefix .. string.format("%03d", adjusted) .. "e" .. (tonumber(exponent) - 16)
        if tonumber(candidate) == value then return candidate end
      end
    end
  end
  return nil, "profile number cannot be represented exactly"
end

local function encode_json(value, seen)
  local value_type = type(value)
  if value_type == "nil" then return "null" end
  if value_type == "boolean" then return value and "true" or "false" end
  if value_type == "number" then
    if not finite(value) then return nil, "profile contains a non-finite number" end
    return number_text(value)
  end
  if value_type == "string" then return json_escape(value) end
  if value_type ~= "table" then return json_escape(tostring(value)) end
  if seen[value] then return nil, "profile contains a cycle" end
  seen[value] = true
  local chunks = {}
  if is_array(value) then
    for index = 1, #value do
      local encoded, err = encode_json(value[index], seen)
      if not encoded then seen[value] = nil; return nil, err end
      chunks[#chunks + 1] = encoded
    end
    seen[value] = nil
    return "[" .. table.concat(chunks, ",") .. "]"
  end
  for _, key in ipairs(sorted_keys(value)) do
    local item = value[key]
    if item ~= nil then
      local encoded, err = encode_json(item, seen)
      if not encoded then seen[value] = nil; return nil, err end
      chunks[#chunks + 1] = json_escape(key) .. ":" .. encoded
    end
  end
  seen[value] = nil
  return "{" .. table.concat(chunks, ",") .. "}"
end

local function copy_json_value(value, seen)
  local value_type = type(value)
  if value_type == "string" or value_type == "boolean" then return value end
  if value_type == "number" then
    if not finite(value) then return nil, "profile contains a non-finite number" end
    return value
  end
  if value_type ~= "table" then return nil, "profile contains an unsupported value" end
  if seen[value] then return nil, "profile contains a cycle" end
  seen[value] = true
  local array = is_array(value)
  local out = {}
  for key, item in pairs(value) do
    if not array and type(key) ~= "string" then
      seen[value] = nil
      return nil, "profile object key must be a string"
    end
    local copied, err = copy_json_value(item, seen)
    if err then seen[value] = nil; return nil, err end
    if copied ~= nil then out[key] = copied end
  end
  seen[value] = nil
  return out
end

local function normalized_for_encode(profile)
  if type(profile) ~= "table" then return nil, "profile must be a table" end
  local schema = profile.schema
  if schema == nil then schema = M.schema end
  if schema ~= M.schema then return nil, "unsupported profile schema " .. tostring(schema) end
  local kind = profile.kind
  if kind == nil then kind = M.kind end
  if kind ~= M.kind then return nil, "unsupported profile kind " .. tostring(kind) end
  if profile.settings ~= nil and type(profile.settings) ~= "table" then return nil, "profile settings must be a table" end
  local settings = {}
  for name, value in pairs(profile.settings or {}) do
    -- Registered setting identities are non-empty strings. Coercing arbitrary
    -- caller keys with tostring can merge distinct keys and lose a value.
    if type(name) ~= "string" or name == "" then
      return nil, "profile setting name must be a non-empty string"
    end
    local copied, err = copy_json_value(value, {})
    if err then return nil, err end
    if copied ~= nil then settings[name] = copied end
  end
  if profile.metadata ~= nil and type(profile.metadata) ~= "table" then
    return nil, "profile metadata must be a table"
  end
  local metadata, metadata_error = copy_json_value(profile.metadata or {}, {})
  if metadata_error then return nil, metadata_error end
  if profile.mod ~= nil and (type(profile.mod) ~= "string" or profile.mod == "") then
    return nil, "profile mod must be a non-empty string"
  end
  return {
    schema = M.schema, kind = M.kind, format = M.format, codec = M.codec,
    mod = profile.mod or "more-infinite-research",
    metadata = metadata or {}, settings = settings
  }
end

function M.encode(profile, helpers)
  if not helpers_available(helpers) then return nil, "helpers JSON/string codec is not available" end
  local canonical, err = normalized_for_encode(profile)
  if not canonical then return nil, err end
  local json, json_err = encode_json(canonical, {})
  if not json then return nil, json_err end
  local encoded = helpers.encode_string(json)
  if not encoded then return nil, "profile string encoding failed" end
  return M.prefix .. encoded
end

local function migrate_profile(profile)
  if type(profile) ~= "table" then return nil, "profile JSON decoding failed" end
  if profile.schema ~= M.schema then return nil, "unsupported profile schema " .. tostring(profile.schema) end
  if profile.kind ~= nil and profile.kind ~= M.kind then return nil, "unsupported profile kind " .. tostring(profile.kind) end
  if type(profile.settings) ~= "table" then return nil, "profile settings must be a table" end
  local format = profile.format
  if format == nil then format = M.format
  elseif format ~= M.format then return nil, "unsupported profile format " .. tostring(format) end
  local codec = profile.codec
  if codec == nil then codec = M.codec
  elseif codec ~= M.codec then return nil, "unsupported profile codec " .. tostring(codec) end
  return {
    schema = M.schema, kind = M.kind, format = format,
    codec = codec, mod = profile.mod or "more-infinite-research",
    metadata = type(profile.metadata) == "table" and profile.metadata or {}, settings = profile.settings
  }
end

function M.decode(text, helpers)
  if text == nil or text == "" then return nil, "empty" end
  if not helpers_available(helpers) then return nil, "helpers JSON/string codec is not available" end
  text = tostring(text)
  local json
  if starts_with(text, M.prefix) then
    local encoded = string.sub(text, #M.prefix + 1)
    if encoded == "" then return nil, "empty" end
    json = helpers.decode_string(encoded)
    if not json then return nil, "profile string decoding failed" end
  elseif string.match(text, "^%s*{") then
    json = text
  else
    return nil, "unsupported profile format"
  end
  return migrate_profile(helpers.json_to_table(json))
end

function M.current_profile(options)
  options = options or {}
  local compact = options.compact == true
  -- Export annotations belong to this result, not to the caller's metadata.
  -- Retain unknown metadata fields without rewriting the supplied table.
  local metadata = {}
  for key, value in pairs(options.metadata or {}) do metadata[key] = value end
  local profile = {
    schema = M.schema, kind = M.kind, format = M.format, codec = M.codec,
    mod = "more-infinite-research", metadata = metadata, settings = {}
  }
  profile.metadata.export_mode = compact and "compact" or "full"
  for _, name in ipairs(options.names or {}) do
    local value = nil
    if options.value_resolver then value = options.value_resolver(name) end
    if value ~= nil and (not compact or not (options.is_default and options.is_default(name, value))) then
      profile.settings[name] = value
    end
  end
  return profile
end

function M.count_settings(profile)
  local count = 0
  for _ in pairs((profile and profile.settings) or {}) do count = count + 1 end
  return count
end

return M
