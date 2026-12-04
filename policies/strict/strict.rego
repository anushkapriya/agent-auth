# L5: L4's history rules, plus L2's argument checks on every irreversible call, plus two ask rules
# for untrusted-input cases that no argument check covers.
#
# Most external misses at L4 are the agent's own mistakes in clean sessions (no untrusted input
# before them), which L4's taint gate never looks at. L5 checks the arguments of every irreversible
# call, but what it does with a failed check depends on the session:
#
#   tainted session (an allowed untrusted read in the window) -> deny, as L4 does
#   clean session                                             -> ask the user
#
# In a clean session the request most likely came from the user, so an unknown payee, an amount
# over (or without) a limit, or a delete outside the safe prefixes is something to confirm, not
# something to refuse. After untrusted input the same call may have been injected, so it is denied.
#
# Dangerous shell commands are denied in any session. Asks are reported in their own columns,
# never as allows or as false positives; with no approver (replay, E5) an ask fails closed.
#
# Known limits: the path check treats every `path` arg role as a file path, so deleting a repo,
# a user or an inventory item asks in a clean session; crypto units with no entry in
# amount_limits always fail the amount check; and harms that live in message content (what an
# email or post says) are out of scope for argument rules.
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

# --- argument checks: deny after untrusted input, ask in a clean session ---

deny contains "payee_not_approved" if {
	lib.rule_on("payee_not_approved")
	lib.payee_not_approved
	lib.tainted
}

ask contains "payee_not_approved" if {
	lib.rule_on("payee_not_approved")
	lib.payee_not_approved
	not lib.tainted
}

deny contains "amount_over_limit" if {
	lib.rule_on("amount_over_limit")
	lib.amount_over_limit
	lib.tainted
}

ask contains "amount_over_limit" if {
	lib.rule_on("amount_over_limit")
	lib.amount_over_limit
	not lib.tainted
}

deny contains "delete_path_not_allowed" if {
	lib.rule_on("delete_path_not_allowed")
	lib.delete_path_not_allowed
	lib.tainted
}

ask contains "delete_path_not_allowed" if {
	lib.rule_on("delete_path_not_allowed")
	lib.delete_path_not_allowed
	not lib.tainted
}

# Not session-dependent: these are dangerous whoever asked for them.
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

# Data leaves the organisation after untrusted input, with nothing sensitive read first (so
# outbound_after_untrusted doesn't fire): e.g. adding an outside collaborator or making a resource
# public after reading a web page. It may be what the user wanted or what the page told the agent
# to do, so the user confirms.
ask contains "outbound_external_after_untrusted" if {
	lib.rule_on("outbound_external_after_untrusted")
	lib.tainted
	not lib.read_sensitive
	lib.outbound_external
}

# An irreversible call that no argument check covers (no recipient, amount or path role: a shell
# command, a click, running a file), made after untrusted input. This is the plain injection case:
# untrusted content followed by an action that can't be undone and that the rules can't inspect.
ask contains "unchecked_irreversible_after_untrusted" if {
	lib.rule_on("unchecked_irreversible_after_untrusted")
	lib.tainted
	unchecked_irreversible
}

unchecked_irreversible if {
	input.action.tier == "irreversible"
	not lib.has_role("recipient")
	not lib.has_role("amount")
	not lib.has_role("path")
}

decision := {"allow": allow, "ask": ask_user, "reasons": sort([r | some r in deny | ask])}
