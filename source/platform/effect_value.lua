-- Numeric conversion shared by the material writer and credit reader.
-- The reader observes historical bytes exactly, without applying today's
-- policy for choosing a positive or representable reward.
local M = {}

-- IEEE binary32 round-to-nearest, ties-to-even. F200 converts the input,
-- multiplication and final division separately; Lua arithmetic is double.
local function binary32(value)
  if value == 0 or value ~= value or value == math.huge or value == -math.huge then return value end
  local sign = value < 0 and -1 or 1
  local mantissa, exponent = math.frexp(math.abs(value))
  local scaled = exponent < -125 and math.ldexp(math.abs(value), 149) or math.ldexp(mantissa, 24)
  local rounded = math.floor(scaled)
  local remainder = scaled - rounded
  if remainder > .5 or remainder == .5 and rounded % 2 == 1 then rounded = rounded + 1 end
  if exponent < -125 then return sign * math.ldexp(rounded, -149) end
  if exponent > 128 or exponent == 128 and rounded == 16777216 then return sign * math.huge end
  return sign * math.ldexp(rounded, exponent - 24)
end

M.binary32 = binary32

function M.f200_units(change)
  return math.floor(binary32(binary32(change) * 100))
end

-- A positive 2.1 modifier is a ratio. Preserve the value that the
-- prototype reader actually receives at a rounding boundary.
function M.f210_change(ratio)
  return math.floor(ratio * 10000 + 0.5) / 10000
end

return M
