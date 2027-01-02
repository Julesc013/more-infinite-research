-- Stateless renderer for the selected Settings detail pane.
--
-- The Library owns the selected group, native GUI lifetime and every player
-- view/cache decision. This helper receives the existing owned pane plus the
-- immutable catalogue row and creates only its detail children.
local M = {}

function M.render(options)
  local parent, selected = options.parent, options.selected
  local prefix, add, valid = options.prefix, options.add, options.valid
  local display, section, pixels = options.display, options.section, options.pixels
  local detail_width = options.detail_width

  local function setting_label(spec, label_parent, width)
    local label = add(label_parent or parent, spec)
    if valid(label) and label.style then
      label.style.single_line = false
      label.style.maximal_width = math.max(1, width or detail_width - 16)
    end
    return label
  end

  if selected == nil then
    setting_label({type = "label", name = prefix .. "settings_empty", caption = {"mir-browser.settings-empty"}})
    return
  end

  local title = setting_label({type = "label", name = prefix .. "settings_title", caption = selected.title})
  title.style.font = "default-large-bold"
  setting_label({type = "label", name = prefix .. "settings_scope", caption = {"mir-browser.scope-startup"}})
  if selected.externally_supplied then
    setting_label({type = "label", name = prefix .. "settings_external", caption = {"mir-browser.settings-external-owner"}})
  elseif options.force_name then
    local row = options.observation
    local function fact(key, caption)
      return setting_label({type="label", name=prefix .. "settings_" .. key, caption=caption})
    end
    fact("force", {"mir-browser.price-scope", options.force_name}).style.font = "default-semibold"
    if row then
      fact("level", {"", row.id, "  ·  ", {"mir-browser.level", row.level}})
      fact("price", {"mir-browser.research-cost", tostring(row.cost.count), tostring(options.seconds(row.cost))})
      local packs = {"", {"mir-browser.science"}}
      for _, ingredient in ipairs(row.cost.ingredients) do
        if ingredient.name then
          packs[#packs + 1] = "  [item=" .. ingredient.name .. "] × " .. tostring(ingredient.amount or "?")
        end
      end
      if not row.ingredients_complete then packs[#packs + 1] = " ?" end
      if #packs > 2 then fact("packs", packs) end
      fact("queued", {"mir-browser.context-queue-count", row.queued or "?"})
      if row.fraction == nil then
        fact("work", {"mir-browser.detail-unavailable", row.id})
      else
        fact("work", {row.active and "mir-browser.price-active" or "mir-browser.price-parked",
          string.format("%.6g", row.fraction * row.cost.count)})
        if row.fraction > 0 then
          fact("warning", {"mir-browser.price-warning"}).style.font_color = {1, .8, .35}
        end
      end
      if row.native_cost and selected.enabled then fact("native", {"mir-browser.price-native"}) end
      add(parent, {type="button", name=prefix .. "settings_open_native",
        caption={"mir-browser.open-research"}, tags={mir_technology=row.id}}).style.maximal_width =
        math.max(1, detail_width - 16)
    end
    if options.availability_reason then
      fact("unavailable", options.availability_reason)
    elseif not row then
      fact("unavailable", {"mir-browser.detail-unavailable", selected.title})
    end
    if selected.research_stages then
      add(parent, {type="button", name=prefix .. "settings_refresh",
        caption={"mir-browser.debug-refresh"}}).style.maximal_width = math.max(1, detail_width - 16)
    end
  end
  section(parent, "settings_effective", "mir-browser.effective-values", detail_width)
  local fields = add(parent, {type = "table", name = prefix .. "settings_fields", column_count = 2})
  fields.style.width = math.max(1, detail_width - 16)
  fields.style.horizontal_spacing, fields.style.vertical_spacing = 12, 10
  local field_width = math.max(1, pixels((detail_width - 40) * .55))
  local value_width = math.max(1, detail_width - 40 - field_width)
  local source = "default"
  for index, field in ipairs(selected.fields) do
    local name = prefix .. "setting_" .. index
    local label = setting_label({type = "label", name = name .. "_name", caption = field.caption,
      tooltip = field.description}, fields, field_width)
    label.style.font = "default-semibold"
    local value = display(field.name, field.effective, field.allowed_values)
    if field.inherited then value = {"", value, " · ", {"mir-browser.price-inherited"}} end
    if field.default ~= nil and field.effective ~= field.default then
      value = {"mir-browser.setting-with-default", value, display(field.name, field.default, field.allowed_values)}
    end
    setting_label({type = "label", name = name .. "_value", caption = value,
      tooltip = {"mir-browser.setting-provenance", display(field.name, field.direct, field.allowed_values),
        display(field.name, field.default, field.allowed_values), {"mir-browser.source-" .. field.source}}}, fields, value_width)
    if field.source == "mirset1" then
      source = "mirset1"
      setting_label({type = "label", name = name .. "_profile_marker", caption = {"mir-browser.profile-override"}}, fields, field_width)
      setting_label({type = "label", name = name .. "_source", caption = {"mir-browser.source-mirset1"}}, fields, value_width)
    elseif source ~= "mirset1" and field.source == "direct" then
      source = "direct"
    end
  end
  section(parent, "settings_source", "mir-browser.configuration-source", detail_width)
  setting_label({type = "label", name = prefix .. "settings_source_summary", caption = {"mir-browser.source-" .. source}})
end

return M
