local prefix = "mirrowidentity-"
return {
  {id=prefix.."a", title="MIR row identity A"},
  {id=prefix.."b", title="MIR row identity B"},
  {id=prefix..string.rep("c",161-#prefix), title="MIR row identity 161"},
  {id=prefix..string.rep("d",200-#prefix), title="MIR row identity 200"},
}
