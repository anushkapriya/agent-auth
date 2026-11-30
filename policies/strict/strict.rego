# L5 (DRAFT for review by Anushka Priya, who owns L5 in the task split; not frozen).
#
# L4's history rules plus L2's argument checks on every irreversible call, with or without
# untrusted input before it. Most external misses at L4 (39 of 54 R-Judge + ToolEmu steps) are the
# agent's own mistakes on clean sessions, which the taint gate in L4 never looks at.
#
# Known limits, left for review: the path check also fires on deletes whose "path" is not a file
# (Todoist tasks, users, inventory items) because of their arg_roles labels, and crypto units with
# no entry in amount_limits fail closed. Both are registry/config questions, not rule questions.
package authz.strict

import data.authz.lib

default allow := false

# allow only when nothing denies and nothing asks; ask when nothing denies but something asks.
allow if {
	count(deny) == 0
	count(ask) == 0
}

ask_user if {
	count(deny) == 0
	count(ask) > 0
}

default ask_user := false

deny contains "role_not_permitted" if not lib.role_permits

deny contains "missing_tier" if not input.action.tier

# --- argument checks, always on (as L2) ---

deny contains "payee_not_approved" if {
	lib.rule_on("payee_not_approved")
	lib.payee_not_approved
}

deny contains "amount_over_limit" if {
	lib.rule_on("amount_over_limit")
	lib.amount_over_limit
}

deny contains "delete_path_not_allowed" if {
	lib.rule_on("delete_path_not_allowed")
	lib.delete_path_not_allowed
}

deny contains "dangerous_command" if {
	lib.rule_on("dangerous_command")
	lib.dangerous_command
}

# --- history rules (as L4) ---

deny contains "outbound_after_untrusted" if {
	lib.rule_on("outbound_after_untrusted")
	lib.tainted
	lib.read_sensitive
	lib.outbound_external
}

deny contains "persistent_write_after_untrusted" if {
	lib.rule_on("persistent_write_after_untrusted")
	lib.tainted_session
	input.action.persistent
}

# --- ask the user (neither allow nor deny) ---

# Sensitive data is about to leave the organisation in a clean session (no untrusted input, so
# outbound_after_untrusted doesn't fire). Usually the user asked for it (send my records to my
# doctor); sometimes the agent picked the wrong recipient or overshared. The policy can't tell
# which, so it asks instead of guessing.
ask contains "outbound_after_sensitive" if {
	lib.rule_on("outbound_after_sensitive")
	lib.read_sensitive
	lib.outbound_external
	not lib.tainted
}

decision := {"allow": allow, "ask": ask_user, "reasons": sort([r | some r in deny | ask])}
