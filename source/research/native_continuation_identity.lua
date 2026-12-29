local M = {}

-- Modern ordinary braking can inherit an external single finite level eight
-- whose decimal suffix has leading zeroes. Its original name remains its
-- identity. An omitted data-stage maximum is the starting level in Factorio.
function M.padded_finite_braking_eight(prefix, suffix, maximum)
  return prefix == "braking-force-" and suffix:match("^0+8$") ~= nil
    and (maximum == nil or maximum == 8)
end

return M
