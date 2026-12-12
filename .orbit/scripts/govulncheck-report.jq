# Report for orbit-govulncheck.yml (OPS-91). Input: govulncheck -format json, read with `jq -s`.
#   --arg out report  Markdown list of the advisories reached (called code only, like govulncheck's text output)
#   --arg out count   number of dependency advisories reached
# Grafana's own advisories (module github.com/grafana/grafana) are listed apart and not counted: the binary
# carries an unreleased Grafana module version, so they match even when the Grafana release Orbit is built on
# already fixed them. Grafana's fixes come with Grafana updates (UPD issues).
def own: any(.affected[]?; .package.name == "github.com/grafana/grafana");

([.[] | .osv // empty | {key: .id, value: .}] | from_entries) as $osv
| [.[] | .finding // empty | select(.trace[0].function)] as $called
| ($called | map(.osv) | unique) as $ids
| ($ids | map(select($osv[.] | own | not))) as $deps
| ($ids | map(select($osv[.] | own))) as $owns
| if $out == "count" then ($deps | length)
  else
    "\($deps | length) Go dependency advisories reached.",
    "",
    (if ($deps | length) > 0 then
      "| Advisory | Summary | Found in | Fixed in |",
      "| --- | --- | --- | --- |",
      ($deps[] as $id
        | [$called[] | select(.osv == $id)] as $f
        | "| [\($id)](https://pkg.go.dev/vuln/\($id)) | \($osv[$id].summary // "" | gsub("\\|"; "/")) | \([$f[].trace[0] | "\(.module)@\(.version // "?")"] | unique | join(", ")) | \([$f[] | .fixed_version // "not fixed"] | unique | join(", ")) |")
    else empty end),
    (if ($owns | length) > 0 then
      "",
      "Not counted: \($owns | length) of Grafana's own advisories match the unreleased Grafana module in the binary. Grafana updates bring their fixes: \($owns | join(", "))"
    else empty end)
  end
