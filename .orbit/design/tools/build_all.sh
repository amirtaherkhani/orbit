#!/bin/sh
# One entry point for the generated boards. Order matters: every builder starts from pre_lifecycle/ snapshots,
# lc_tag_short and lc_tag unpack and mount the tags (C32), lc_sample mounts the dashboard sample (M02), lc_tile the icon tiles (C25), lc_button_board draws C27 before lc_header mounts it, lc_button mounts the other buttons, lc_docpage gives every document board its frame (C30), lc_post fixes names, lc_r12 applies button zones and PageTreeRow, tpl_build updates the page templates.
# ARCHITECTURE.md is edited directly (lc_arch.py is retired).
# Python is chosen by tools/py (no virtual environment to activate); it stops before any file changes
# when playwright or Pillow is missing.
set -e
cd "$(dirname "$0")/.."
sh tools/py --check
for t in lc_tag_short lc_s12 lc_flow lc_s15 lc_r10 lc_refs lc_misc lc_s17 lc_od28 lc_post lc_r12 lc_s22 lc_components lc_ids tpl_build lc_compose lc_proto lc_crumb lc_frame_rules lc_button_board lc_header lc_frame lc_pages lc_icon lc_new lc_assistant lc_admin lc_sample lc_tile lc_button lc_docpage lc_tag lc_fit; do
  # a failing step stops the build: '&&' alone hides the failure from 'set -e'
  [ -f tools/$t.py ] || continue
  sh tools/py tools/$t.py > /dev/null || { echo "FAILED $t"; exit 1; }
  echo "ok $t"
done
