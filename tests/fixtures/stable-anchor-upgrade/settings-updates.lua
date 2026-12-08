-- Configure the real native formula, rather than replacing its paid terms.
local suffix="research_character_mining_speed"
local function set(kind,key,value)
  local row=assert(data.raw[kind]["ips-"..key.."-"..suffix])
  assert((row.minimum_value==nil or row.minimum_value<=value) and (row.maximum_value==nil or row.maximum_value>=value))
  row.default_value=value
end
set("int-setting","cost-base",8)
set("double-setting","cost-growth",2)
set("int-setting","research-time",1)
