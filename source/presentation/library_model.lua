-- Pure, detached Research Library records. The host owns view persistence,
-- native object acquisition, translations, GUI work, and every event.
local M = {view_schema = 3}

local MAX_SEARCH = 160
local MAX_HIDDEN = 128
local MAX_NATIVE_ROWS = 30000
local MAX_PREREQUISITES = 64
local MAX_EFFECTS = 16
local MAX_INGREDIENTS = 16
local MAX_TEXT = 1024
local MAX_SEARCH_TEXT = 32768
local MAX_RECIPE_TARGETS = 512
local MAX_NATIVE_EFFECT_SCAN = 1024
local INFINITE_MAX_LEVEL = 4294967295
local SEARCH_LABEL_SEPARATOR = "\31"
local SHARP_S = "\195\159"
local UPPER_SHARP_S = "\225\186\158"
local PRODUCTIVITY_HEADROOM_EPSILON = 0.000000001

local function finite_number(value)
  return type(value) == "number" and value == value and value > -math.huge and value < math.huge
end

local function finite_integer(value)
  return type(value) == "number" and value == value and value > -math.huge
    and value < math.huge and value == math.floor(value)
end

local function bounded_string(value, limit)
  return type(value) == "string" and #value <= limit and value or nil
end

local function native_read(value, key)
  if value == nil then return nil end
  local ok, result = pcall(function() return value[key] end)
  if ok then return result end
  return nil
end

local function ascii_casefold(value)
  return (string.gsub(value, "[A-Z]", function(letter)
    return string.char(string.byte(letter) + 32)
  end))
end

-- The runtime may inject Factorio's multilingual lowercasing helper. This
-- detached model never reads engine globals itself; the explicit sharp-S
-- spelling keeps the existing German full-fold search expectation narrow.
function M.search_text(value, context)
  if type(value) ~= "string" then return nil end
  -- Factorio can transliterate sharp S to a single s. Preserve the
  -- Library's German spelling before handing the text to the engine.
  if value:find(SHARP_S, 1, true) then value = value:gsub(SHARP_S, "ss") end
  if value:find(UPPER_SHARP_S, 1, true) then value = value:gsub(UPPER_SHARP_S, "ss") end
  local normalizer = type(context) == "table" and context.search_normalizer or nil
  if type(normalizer) == "function" then
    local ok, normalized = pcall(normalizer, value)
    if ok and type(normalized) == "string" then value = normalized
    else value = ascii_casefold(value) end
  else
    value = ascii_casefold(value)
  end
  if not value:find(SHARP_S, 1, true) then return value end
  return (value:gsub(SHARP_S, "ss"))
end

local function normalize_search_separators(value)
  local normalized = string.gsub(value, "[%s_-]+", " ")
  return normalized:gsub("^ ", ""):gsub(" $", "")
end

function M.matches_search(value, search, context, required_term, recipe_id)
  -- Factorio's lowercasing helper leaves these recipe identifiers unchanged.
  local already_lower = recipe_id and type(context) == "table" and context.search_native_lowercase == true
    and not value:find("[^a-z0-9_%-]")
  local folded = already_lower and value or M.search_text(value, context)
  if required_term then
    if #folded < #search or not string.find(folded, required_term, 1, true) then return false end
    if required_term == search then return true end
  end
  if string.find(folded, search, 1, true) then return true end
  return string.find(normalize_search_separators(folded), search, 1, true) ~= nil
end

local function copy_hidden(value)
  local result, visited = {}, 0
  if type(value) ~= "table" then return result end
  -- Bound inputs by entries inspected, rather than only accepted strings.
  -- A hostile map full of invalid keys must not force an unbounded scan.
  for index = 1, #value do
    if visited >= MAX_HIDDEN then return result end
    visited = visited + 1
    local id = bounded_string(value[index], MAX_SEARCH)
    if id then result[id] = true end
  end
  for id, hidden in pairs(value) do
    if visited >= MAX_HIDDEN then break end
    visited = visited + 1
    if hidden == true and type(id) == "string" and #id <= MAX_SEARCH then
      result[id] = true
    end
  end
  return result
end

local function accepted(value, alternatives, fallback)
  for index = 1, #alternatives do
    if value == alternatives[index] then return value end
  end
  return fallback
end

-- Preserve the shipped schema-3 defaults and portable search/sort enums while
-- copying every retained value away from host-owned player state.
function M.normalize(view, context)
  view = type(view) == "table" and view or {}
  local mode = tonumber(view.mode)
  if not finite_integer(mode) or mode < 1 or mode > 3 then mode = 1 end
  local status = tonumber(view.status)
  if not finite_integer(status) or status < 1 or status > 4 then status = 1 end
  local page = tonumber(view.page)
  -- Pages are retained for the published browser bridge even though this
  -- first Library list is continuous.  Keep the historical catalogue ceiling
  -- so an unbounded remote value cannot become durable player state.
  if not finite_integer(page) or page < 1 or page > MAX_NATIVE_ROWS then page = 1 end
  local search = bounded_string(view.search, MAX_SEARCH) or ""
  local settings_search = bounded_string(view.settings_search, MAX_SEARCH) or ""
  local selected = bounded_string(view.selected, MAX_SEARCH)
  local visibility = tonumber(view.visibility)
  if not finite_integer(visibility) or visibility < 1 or visibility > 3 then visibility = 1 end
  local effect_page = tonumber(view.effect_page)
  local result = {
    schema = M.view_schema,
    mode = mode,
    status = status,
    page = page,
    search = normalize_search_separators(M.search_text(search, context)),
    tab = accepted(view.tab, {"research", "settings", "queue", "help"}, "research"),
    settings_scope = accepted(view.settings_scope, {"research", "options"}, "research"),
    effect_page = finite_integer(effect_page) and math.max(1, math.floor(effect_page)) or 1,
    -- Family descriptors are authored catalogue metadata.  This pure query
    -- layer preserves any bounded identifier; the runtime host decides which
    -- descriptors are currently published by its bounded declaration list.
    family = bounded_string(view.family, MAX_SEARCH) or "mir",
    sort = accepted(view.sort, {"progression", "native", "name-asc", "name-desc"}, "progression"),
    stable_sort = accepted(view.stable_sort, {"progression", "native"}, "progression"),
    settings_search = normalize_search_separators(M.search_text(settings_search, context)),
    visibility = visibility,
    hidden = copy_hidden(view.hidden)
  }
  if selected then result.selected = selected end
  return result
end

local function copy_declaration(value)
  if type(value) ~= "table" then return nil end
  local id = bounded_string(value.id, MAX_SEARCH)
  if not id then return nil end
  local settings = {}
  if type(value.settings) == "table" then
    for index = 1, #value.settings do
      local setting = bounded_string(value.settings[index], MAX_SEARCH)
      if not setting then return nil end
      settings[#settings + 1] = setting
    end
  end
  return {
    id = id,
    family = bounded_string(value.family, MAX_SEARCH) or "mir",
    progression = finite_integer(value.progression) and math.max(0, value.progression) or 0,
    native_order = bounded_string(value.native_order, MAX_TEXT) or "",
    setting = bounded_string(value.setting, MAX_SEARCH),
    settings = settings,
    cap_setting = bounded_string(value.cap_setting, MAX_SEARCH),
    recipe = bounded_string(value.recipe, MAX_SEARCH),
    locale_key = bounded_string(value.locale_key, MAX_TEXT)
  }
end

-- The host can retain this detached index for one immutable configuration.
function M.prepare_declarations(catalogue)
  local rows, by_id = {}, {}
  if type(catalogue) == "table" then
    for index = 1, #catalogue do
      local entry = copy_declaration(catalogue[index])
      if entry and not by_id[entry.id] then
        rows[#rows + 1], by_id[entry.id] = entry, entry
      end
    end
  end
  return {rows = rows, by_id = by_id}
end

-- The runtime host supplies this compact exact set from its authored
-- catalogue. It intentionally names only MIR's hidden migration-credit
-- holders: foreign hidden technologies remain available to all/external
-- views, and this pure model never imports emission or recovery modules.
local function private_credit(context, id)
  local ids = type(context) == "table" and context.private_credit_ids or nil
  if type(ids) ~= "table" then return false end
  local ok, value = pcall(function() return ids[id] end)
  return ok and value == true
end

local function technology_for(force, id)
  return force.technologies[id]
end

-- Discovery Tree uses per-force enabled state. The host may additionally
-- supply its last observed discovery state for research MIR itself capped.
-- Personal hidden/show-all filters never override this upstream restriction.
function M.technology_visible(technology, id, context)
  if type(context) ~= "table" or context.discovery_tree ~= true then return true end
  if native_read(technology, "enabled") == true then return true end
  local visible = context.discovery_visibility
  return type(visible) == "table" and visible[id] == true
end

local function technology_name(technology)
  -- LuaForce.research_queue is an array of TechnologyID, which permits a
  -- technology object or its string prototype name.
  local direct = bounded_string(technology, MAX_SEARCH)
  if direct then return direct end
  return bounded_string(native_read(technology, "name"), MAX_SEARCH)
end

-- Both Library views project the native queue into temporary display data.
-- A failed read invalidates everything the visitor collected in this pass.
local function queue_name(entry)
  local id = entry
  if type(entry) ~= "string" then
    if entry.valid == false then return nil end
    id = entry.name
  end
  if type(id) == "string" and id ~= "" and #id <= MAX_SEARCH then return id end
end

local function visit_queue(force, visit, limit)
  if not force or force.valid == false then return false end
  local queue = force.research_queue
  if queue == nil then return false end
  local count = 0
  for index, entry in ipairs(queue) do
    if index ~= count + 1 or (limit and index > limit) then return false end
    local id = queue_name(entry)
    if id == nil then return false end
    visit(index, id)
    count = index
  end
  return count == #queue
end

function M.observe_queue(force, visit, limit)
  local ok, complete = pcall(visit_queue, force, visit, limit)
  return ok and complete
end

local function current_research_name(force)
  local current = force.current_research
  if current == nil then return false end
  return queue_name(current)
end

local function queue_facts(force, limit)
  local counts, first = {}, {}
  local read, current = pcall(current_research_name, force)
  if not read or current == nil then return nil, nil, nil end
  local complete = M.observe_queue(force, function(index, id)
    counts[id] = (counts[id] or 0) + 1
    if first[id] == nil then first[id] = index end
  end, limit)
  if not complete then return nil, nil, current end
  return counts, first, current
end

-- Runtime ownership state is deliberately injected by the host. LuaForce has
-- no MIR cap member, and this module must not reach into lifecycle storage.
local function cap_fact(context, force, id)
  local provider = type(context) == "table" and context.cap_provider or nil
  if type(provider) ~= "function" then return nil, "unavailable" end
  local ok, caps = pcall(provider, force)
  if not ok or type(caps) ~= "table" then return nil, "unavailable" end
  local cap = caps[id]
  if finite_integer(cap) and cap > 0 then return cap, "finite" end
  return nil, "unlimited"
end

local function read_prerequisites(technology)
  local prerequisites = technology.prerequisites
  local names, ready = {}, true
  if prerequisites == nil then return names, ready end
  for key, prerequisite in pairs(prerequisites) do
    if #names >= MAX_PREREQUISITES then return nil end
    local name = bounded_string(key, MAX_SEARCH) or bounded_string(prerequisite.name, MAX_SEARCH)
    local researched = prerequisite.researched
    if not name or name == "" or type(researched) ~= "boolean" then return nil end
    names[#names + 1] = name
    ready = ready and researched
  end
  table.sort(names)
  return names, ready
end

local function prerequisite_facts(technology)
  if technology == nil then return {}, false, true end
  local ok, names, ready = pcall(read_prerequisites, technology)
  if not ok or names == nil then return {}, nil, false end
  return names, ready, true
end

local function display_name(translations, id)
  local translated = type(translations) == "table" and bounded_string(translations[id], MAX_SEARCH_TEXT) or nil
  if translated then
    local separator = string.find(translated, SEARCH_LABEL_SEPARATOR, 1, true)
    if separator then
      local name = bounded_string(string.sub(translated, 1, separator - 1), MAX_TEXT)
      local search = bounded_string(string.sub(translated, separator + 1), MAX_SEARCH_TEXT)
      return name or id, search or translated
    end
    return bounded_string(translated, MAX_TEXT) or id, translated
  end
  return id, id
end

local function copy_settings(settings)
  local result = {}
  for index = 1, #settings do result[index] = settings[index] end
  return result
end

local function row_identity(declaration, id, translations, row)
  row = row or {}
  row.id = id
  row.name, row.search_text = display_name(translations, id)
  row.family = declaration and declaration.family or "external"
  row.locale_key = declaration and declaration.locale_key or nil
  row.recipe = declaration and declaration.recipe or nil
  return row
end

local function populate_row_state(row, force, declaration, technology, queue_count, queue_index, current, context)
  local id = row.id
  local cap, cap_state = cap_fact(context, force, id)
  local prototype = native_read(technology, "prototype")
  local maximum = native_read(prototype, "max_level")
  if not finite_integer(maximum) then maximum = nil end
  local finite
  if cap then finite = true
  elseif maximum then finite = maximum < INFINITE_MAX_LEVEL end
  local prerequisites, ready, prerequisites_complete = prerequisite_facts(technology)
  local queued_count = queue_count and (queue_count[id] or 0)
  local is_current
  if current ~= nil then is_current = current == id end
  local researched = native_read(technology, "researched") == true
  local enabled = native_read(technology, "enabled") == true
  local native_hidden = native_read(prototype, "hidden") == true
  -- Only the host's explicit engine capability admits this modern field.
  -- Historical prototypes must never be probed for research_trigger.
  local triggered = type(context) == "table" and context.research_triggers_supported == true
    and native_read(prototype, "research_trigger") ~= nil
  if not enabled or researched or native_hidden or triggered then ready = false end
  local visible = native_read(technology, "visible_when_disabled") == true
  local native_order = bounded_string(native_read(technology, "order"), MAX_TEXT)
    or (declaration and declaration.native_order) or ""
  row.progression = declaration and declaration.progression or 0
  row.order, row.native_order = native_order, native_order
  row.setting = declaration and declaration.setting or nil
  row.settings = declaration and copy_settings(declaration.settings) or {}
  row.cap_setting = declaration and declaration.cap_setting or nil
  row.finite, row.max_level = finite, maximum
  row.cap, row.cap_state = cap, cap_state
  row.current_level = native_read(technology, "level")
  row.researched, row.enabled, row.visible = researched, enabled, visible
  row.queued_count = queued_count
  row.queue_index = queue_index and queue_index[id]
  row.current, row.ready = is_current, ready
  row.prerequisites, row.prerequisites_complete = prerequisites, prerequisites_complete
  row.hidden = false
  if technology == nil then row.status = "missing"
  elseif is_current or (queued_count and queued_count > 0) then row.status = "queued"
  elseif queued_count == nil then row.status = "queue_unavailable"
  elseif researched then row.status = "complete"
  elseif not enabled then row.status = "disabled"
  elseif ready == nil then row.status = "prerequisites_unavailable"
  elseif ready then row.status = "ready"
  else row.status = "locked" end
end

local function copy_recipe_targets(effects)
  local result, seen, complete = {}, {}, true
  if effects == nil then return result, complete end
  local ok = pcall(function()
    for index, effect in ipairs(effects) do
      if index > MAX_NATIVE_EFFECT_SCAN then complete = false; break end
      local kind = native_read(effect, "type")
      if kind == "unlock-recipe" or kind == "change-recipe-productivity" then
        local id = bounded_string(native_read(effect, "recipe"), MAX_TEXT)
        if id and not seen[id] then
          if #result >= MAX_RECIPE_TARGETS then complete = false; break end
          seen[id] = true
          result[#result + 1] = id
        end
      end
    end
  end)
  return ok and result or {}, ok and complete or false
end

local function wants_native_catalogue(family)
  return family == "all" or family == "external"
end

-- Read only the selected authored research's named productive recipes. Lists
-- never call this helper, and no native object or derived cache is retained.
local function recipe_benefits(force, effects, row, context)
  if type(context) ~= "table" or context.recipe_productivity_supported ~= true then
    return nil, "unsupported"
  end
  local ids, changes, complete, only_productivity = {}, {}, true, true
  local ok = pcall(function()
    for index, effect in ipairs(effects or {}) do
      if index > MAX_NATIVE_EFFECT_SCAN then complete = false; return end
      if native_read(effect, "type") == "change-recipe-productivity" then
        local id = bounded_string(native_read(effect, "recipe"), MAX_TEXT)
        local change = native_read(effect, "change")
        if not id or id == "" or not finite_number(change) then complete = false; return end
        if changes[id] == nil then
          ids[#ids + 1], changes[id] = id, 0
        end
        changes[id] = changes[id] + change
        if not finite_number(changes[id]) then complete = false; return end
      else
        only_productivity = false
      end
    end
  end)
  if not ok or not complete then return nil, "unavailable" end
  if #ids == 0 then return nil, "not-applicable" end

  local eligible = row.enabled and not row.researched
  if eligible then
    if not finite_integer(row.current_level) or row.current_level < 1
        or not finite_integer(row.max_level) or row.max_level < 1 then return nil, "unavailable" end
    eligible = row.current_level <= row.max_level and (row.cap == nil or row.current_level <= row.cap)
  end
  local recipes, result, any_benefit = native_read(force, "recipes"), {}, false
  for _, id in ipairs(ids) do
    local recipe = native_read(recipes, id)
    local current = native_read(recipe, "productivity_bonus")
    local maximum = native_read(native_read(recipe, "prototype"), "maximum_productivity")
    if native_read(recipe, "valid") ~= true or not finite_number(current) or current < 0
        or not finite_number(maximum) or maximum < 0 then return nil, "unavailable" end
    -- Preserve the published headroom boundary; it is not an estimate of
    -- machine throughput, module bonuses or future native queue behavior.
    local useful = eligible and changes[id] > 0 and current < maximum - PRODUCTIVITY_HEADROOM_EPSILON
    result[#result + 1] = {
      recipe_id = id, effect_change = changes[id], current_productivity_bonus = current,
      maximum_productivity = maximum, next_level_has_effective_benefit = useful
    }
    any_benefit = any_benefit or useful
  end
  return result, "available", eligible, any_benefit, only_productivity
end

local function family_matches(family, scope)
  if scope == "all" then return true end
  if scope == "mir" then return family ~= "external" end
  return family == scope
end

local function status_matches(row, status)
  if status == 1 then return true end
  if status == 4 then return row.status == "queued" end
  if row.ready == nil then return nil end
  if status == 2 then return row.ready == true end
  return row.status ~= "missing" and row.ready ~= true and row.researched ~= true
end

local function mode_matches(row, mode)
  if mode == 1 then return true end
  if mode == 2 then return row.finite == true end
  return row.finite == false
end

local function literal_recipe_ids(recipes, budget)
  local bytes = 64
  for _, recipe in ipairs(recipes) do
    bytes = bytes + #recipe + 1
    if bytes > budget or recipe:find("[^a-z0-9_.%-]") then return nil end
  end
  return table.concat(recipes, "\0"), bytes
end

-- Raw affected recipe IDs remain searchable before/without translation.
-- Inspect this eligible research's native array lazily after a text miss.
-- Cache complete raw identities for the host's current prototype lifetime.
local function recipe_id_matches(id, technology, view, context)
  local cache = type(context) == "table" and context.recipe_search_cache or nil
  local cached = cache and cache.recipes[id]
  if cached then
    -- A missing term in the joined literal IDs is absent from each ID too.
    -- An apparent match still uses the complete normalization and search.
    if cached.literal_ids and view.required_search_term and context.ascii_recipe_prefilter
        and cached.search_normalizer == context.search_normalizer
        and not cached.literal_ids:find(view.required_search_term, 1, true) then return false end
    for _, recipe in ipairs(cached) do
      if M.matches_search(recipe, view.search, context, view.required_search_term, true) then return true end
    end
    return false
  end

  local effects = native_read(native_read(technology, "prototype"), "effects")
  if effects == nil then return false end
  -- Charge the identity and conservative table overhead as well as recipe bytes.
  local bytes = #id + 96
  local recipes = cache and bytes <= cache.remaining_bytes and {} or nil
  local ok, matched = pcall(function()
    for index = 1, #effects do
      local effect = effects[index]
      local kind = native_read(effect, "type")
      if kind == "unlock-recipe" or kind == "change-recipe-productivity" then
        local recipe = bounded_string(native_read(effect, "recipe"), MAX_TEXT)
        if recipe and M.matches_search(recipe, view.search, context, view.required_search_term, true) then return true end
        if recipes then
          bytes = bytes + (recipe and #recipe or 0) + 24
          if recipe and bytes <= cache.remaining_bytes then recipes[#recipes + 1] = recipe
          else recipes = nil end
        end
      elseif type(kind) ~= "string" then
        recipes = nil
      end
    end
    return false
  end)
  -- A complete miss supplies every recipe ID. A match keeps the native early exit.
  if ok and not matched and recipes then
    if context.ascii_recipe_prefilter and #recipes > 0 then
      local literal_ids, index_bytes = literal_recipe_ids(recipes, cache.remaining_bytes - bytes)
      if literal_ids then
        recipes.literal_ids = literal_ids
        recipes.search_normalizer = context.search_normalizer
        bytes = bytes + index_bytes
      end
    end
    cache.recipes[id] = recipes
    cache.remaining_bytes = cache.remaining_bytes - bytes
  end
  return ok and matched == true
end

local function query_matches(row, technology, view, context)
  local search_text = row.id .. " " .. row.family .. " " .. row.name .. " " .. (row.search_text or "")
    .. " " .. (row.recipe or "") .. " " .. (row.locale_key or "")
  return M.matches_search(search_text, view.search, context, view.required_search_term)
    or recipe_id_matches(row.id, technology, view, context)
end

local function row_matches(row, view, technology, context)
  if not mode_matches(row, view.mode) then return false end
  local status = status_matches(row, view.status)
  if status == false or view.search == "" or query_matches(row, technology, view, context) then return status end
  return false
end

local function ordered(left, right, sort)
  if sort == "name-asc" or sort == "name-desc" then
    local left_name, right_name = ascii_casefold(left.name), ascii_casefold(right.name)
    if left_name ~= right_name then
      if sort == "name-asc" then return left_name < right_name end
      return left_name > right_name
    end
  elseif sort == "native" then
    if left.native_order ~= right.native_order then return left.native_order < right.native_order end
    if left.progression ~= right.progression then return left.progression < right.progression end
  else
    if left.progression ~= right.progression then return left.progression < right.progression end
    if left.native_order ~= right.native_order then return left.native_order < right.native_order end
  end
  return left.id < right.id
end

-- Default `mir` and explicit authored descriptors build from declarations
-- only. Explicit external or all views may enumerate the native catalogue
-- exactly once.
function M.rows(force, catalogue, view, translations, context, prepared)
  local normalized = M.normalize(view, context)
  -- Separator normalization cannot introduce a missing word or lengthen the text.
  normalized.required_search_term = normalized.search:match("[^ ]+$")
  local index = prepared or M.prepare_declarations(catalogue)
  local declared, by_id = index.rows, index.by_id
  local queue_count, queue_index, current = queue_facts(force)
  if queue_count == nil and normalized.status == 4 then return {}, "queue" end
  local technologies = native_read(force, "technologies")
  if technologies == nil then return {}, "research" end
  local candidates = {}
  local ok = pcall(function()
    if wants_native_catalogue(normalized.family) then
      local count = 0
      for name, technology in pairs(technologies) do
        count = count + 1
        if count > MAX_NATIVE_ROWS then error("MIR Library native catalogue limit") end
        local id = bounded_string(name, MAX_SEARCH) or technology_name(technology)
        if id then candidates[id] = technology end
      end
    else
      for _, declaration in ipairs(declared) do
        local id = declaration.id
        candidates[id] = technologies[id]
      end
    end
  end)
  if not ok then return {}, "research" end

  -- Explicit mode and status filters still run before the fallback recipe search.
  local search_first = normalized.search ~= "" and normalized.mode == 1 and normalized.status == 1
  local selected = {}
  -- Only identities rejected before state collection can be reused.
  local identity
  for id, technology in pairs(candidates) do
    local declaration = by_id[id]
    local family = declaration and declaration.family or "external"
    local hidden = normalized.hidden[id] == true
    if family_matches(family, normalized.family)
        and (normalized.visibility ~= 1 or not hidden) and (normalized.visibility ~= 2 or hidden)
        and not private_credit(context, id) and M.technology_visible(technology, id, context) then
      identity = row_identity(declaration, id, translations, identity)
      if not search_first or query_matches(identity, technology, normalized, context) then
        local row = identity
        identity = nil
        populate_row_state(row, force, declaration, technology, queue_count, queue_index, current, context)
        row.hidden = hidden
        local matched = search_first or row_matches(row, normalized, technology, context)
        if matched == nil then return {}, "research-requirements" end
        if matched then selected[#selected + 1] = row end
      end
    end
  end
  table.sort(selected, function(left, right) return ordered(left, right, normalized.sort) end)
  if queue_count == nil then return selected, "queue" end
  return selected
end

local function copy_effect_description(value, budget, depth)
  if budget.nodes == 0 or depth > 8 then return nil end
  budget.nodes = budget.nodes - 1
  if type(value) == "string" then
    if #value > budget.bytes then return nil end
    budget.bytes = budget.bytes - #value
    return value
  end
  if finite_number(value) then return value end
  if type(value) ~= "table" or #value > 21 then return nil end
  local out = {}
  for index = 1, #value do
    out[index] = copy_effect_description(value[index], budget, depth + 1)
    if out[index] == nil then return nil end
  end
  return out
end

local function copy_effects(effects)
  local result, complete = {}, true
  if effects == nil then return result, complete end
  local ok = pcall(function()
    for index, effect in ipairs(effects) do
      if index > MAX_EFFECTS then complete = false; break end
      -- TechnologyModifier fields are variant-specific. The declared gear
      -- effect is productivity, so only read that variant's native fields.
      local kind = bounded_string(native_read(effect, "type"), MAX_SEARCH)
      local copied = {type = kind}
      if kind == "change-recipe-productivity" then
        copied.recipe = bounded_string(native_read(effect, "recipe"), MAX_SEARCH)
        copied.change = native_read(effect, "change")
      elseif kind == "unlock-recipe" then
        copied.recipe = bounded_string(native_read(effect, "recipe"), MAX_SEARCH)
      elseif kind == "nothing" then
        copied.effect_description = copy_effect_description(native_read(effect, "effect_description"),
          {nodes = 128, bytes = 65536}, 0)
        if copied.effect_description == nil then complete = false end
      else
        -- Most native modifier variants expose their signed numeric payload
        -- through `modifier`; retain only that scalar and the few bounded
        -- category identifiers needed to make a selected detail useful.  The
        -- reads are individually protected because TechnologyModifier
        -- variants intentionally do not share every property.
        copied.modifier = native_read(effect, "modifier")
        copied.ammo_category = bounded_string(native_read(effect, "ammo_category"), MAX_SEARCH)
        copied.turret_id = bounded_string(native_read(effect, "turret_id"), MAX_SEARCH)
      end
      result[#result + 1] = copied
    end
  end)
  return ok and result or {}, ok and complete or false
end

local function copy_cost(technology)
  local result = {
    count = native_read(technology, "research_unit_count"),
    count_formula = native_read(technology, "research_unit_count_formula"),
    energy = native_read(technology, "research_unit_energy"),
    ingredients = {}
  }
  local ingredients = native_read(technology, "research_unit_ingredients")
  if ingredients == nil then return result, true end
  local complete = true
  local ok = pcall(function()
    for index, ingredient in ipairs(ingredients) do
      if index > MAX_INGREDIENTS then complete = false; break end
      result.ingredients[#result.ingredients + 1] = {
        name = bounded_string(native_read(ingredient, "name"), MAX_SEARCH),
        amount = native_read(ingredient, "amount")
      }
    end
  end)
  return result, ok and complete or false
end

-- Prefer current, parked, then queued work. With no observed investment,
-- prefer an enabled unfinished stage in authored progression order.
local function setting_stage_priority(technology, active, fraction, queue_index)
  if active then return 1 end
  if fraction and fraction > 0 then return 2 end
  if queue_index then return 3 end
  if native_read(technology, "researched") == true then return 6 end
  if native_read(technology, "enabled") == false then return 5 end
  return 4
end

-- Read only the selected setting's authored stages and observe the queue once.
-- Native unit counts already include the current map's research cost rules.
function M.setting_research(force, stages, context, read_progress)
  if not force or not stages or #stages == 0 then return nil end
  local queued, first, current = queue_facts(force, 1000)
  local current_id = current or technology_name(native_read(force, "current_research"))
  local best, ambiguous
  for _, stage in ipairs(stages) do
    local id = stage.id
    local ok, technology = pcall(technology_for, force, id)
    if ok and technology and not private_credit(context, id) and native_read(technology, "valid") ~= false
        and native_read(technology, "name") == id and M.technology_visible(technology, id, context)
        and native_read(native_read(technology, "prototype"), "hidden") ~= true then
      local observed, fraction, active = pcall(read_progress, force, technology)
      if not observed or not finite_number(fraction) or fraction < 0 or fraction >= 1 then
        fraction, active = nil, nil
      end
      local queue_index = first and first[id]
      local rank = setting_stage_priority(technology, current_id == id or active, fraction, queue_index)
      local order = rank == 3 and queue_index or stage.progression or 0
      if not best or rank < best.rank or (rank == best.rank and order < best.order) then
        best = {id=id, technology=technology, rank=rank, order=order,
          native_cost=stage.ownership_kind == "nativeowner", fraction=fraction, active=active}
        ambiguous = false
      elseif rank == best.rank and order == best.order then
        ambiguous = true
      end
    end
  end
  if not best or ambiguous then return nil end
  local level = native_read(best.technology, "level")
  if not finite_integer(level) or level < 1 then return nil end
  local cost, complete = copy_cost(best.technology)
  if not finite_number(cost.count) or cost.count <= 0 then return nil end
  return {id=best.id, level=level, cost=cost, ingredients_complete=complete,
    native_cost=best.native_cost, active=best.active, fraction=best.fraction,
    queued=queued and (queued[best.id] or 0)}
end

-- Detail reads one selected native technology directly. It never builds the
-- full native catalogue or asks Factorio to translate, navigate, or mutate.
function M.detail(force, catalogue, view, translations, context)
  local id = type(view) == "table" and bounded_string(view.selected, MAX_SEARCH) or nil
  if id == nil then return nil, "no_selection" end
  if private_credit(context, id) then return nil, "technology_not_found" end
  local queue_count, queue_index, current = queue_facts(force)
  local observed, technology = pcall(technology_for, force, id)
  if not observed then return nil, "research_unavailable" end
  if technology == nil or not M.technology_visible(technology, id, context) then return nil, "technology_not_found" end
  local declaration
  for index = 1, type(catalogue) == "table" and #catalogue or 0 do
    local entry = catalogue[index]
    if type(entry) == "table" and entry.id == id then
      declaration = copy_declaration(entry)
      if declaration then break end
    end
  end
  local row = row_identity(declaration, id, translations)
  populate_row_state(row, force, declaration, technology, queue_count, queue_index, current, context)
  local native_effects = native_read(native_read(technology, "prototype"), "effects")
  local effects, effects_complete = copy_effects(native_effects)
  local cost, ingredients_complete = copy_cost(technology)
  row.effects, row.effects_complete = effects, effects_complete
  row.cost, row.ingredients_complete = cost, ingredients_complete
  row.recipe_targets, row.recipe_targets_complete = copy_recipe_targets(native_effects)
  if declaration then
    row.recipe_benefits, row.recipe_benefits_state, row.next_level_eligible,
      row.next_level_has_effective_benefit, row.recipe_benefits_only_effects =
      recipe_benefits(force, native_effects, row, context)
  end
  return row
end

return M
