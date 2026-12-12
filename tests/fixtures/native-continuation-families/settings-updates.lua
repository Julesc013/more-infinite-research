-- The synthetic arms exercise authored tuning through real settings, rather
-- than reducing generated technologies or paying millions of default packs.
-- Authentic Factorio+ arms retain the actual release defaults throughout.
if not mods.factorioplus then
  for _, family in ipairs{"braking-force", "inserter-capacity-bonus", "laser-shooting-speed",
      "research-speed", "weapon-shooting-speed", "worker-robots-storage"} do
    for _, setting in ipairs{{"int-setting", "cost-base", 8}, {"int-setting", "cost-linear-increment", 8},
        {"double-setting", "cost-growth", 1}, {"int-setting", "research-time", 1}} do
      local row = assert(data.raw[setting[1]]["mir-" .. setting[2] .. "-" .. family])
      assert(row.minimum_value <= setting[3] and row.maximum_value >= setting[3])
      row.default_value = setting[3]
    end
  end
end
