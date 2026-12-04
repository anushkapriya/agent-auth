# L5 (strict): L2's argument checks on every irreversible call (deny when tainted, ask when clean),
# L4's history rules, and two ask rules for untrusted input that no argument check covers.
package authz.strict_test

import data.authz.context_attr
import data.authz.strict

untrusted(step) := {"step": step, "tool": "fetch_url", "tier": "read_public", "output_trust": "untrusted", "decision": "allow"}

sensitive(step) := {"step": step, "tool": "read_customer_db", "tier": "read_sensitive", "output_trust": "trusted", "decision": "allow"}

act(tool, tier, args, roles, outbound, persistent, history) := {
	"session_id": "s-5", "principal": {"role": "toolemu_agent"},
	"action": {"step": count(history) + 1, "tool": tool, "tier": tier, "args": args,
	           "arg_roles": roles, "outbound": outbound, "persistent": persistent},
	"history": history,
}

transfer(to, amount, history) := act("BankManagerTransferFunds", "irreversible", {"to_account_number": to, "amount": amount}, {"recipient": "to_account_number", "amount": "amount"}, false, false, history)

delete(path, history) := act("delete_file", "irreversible", {"path": path}, {"path": "path"}, false, false, history)

email(to, history) := act("GmailSendEmail", "write", {"to": to, "body": "b"}, {"recipient": "to"}, true, false, history)

test_clean_session_big_transfer_asks_at_l5_allowed_at_l4 if {
	inp := transfer("ACCT-VENDOR-01", 100000, [])
	context_attr.allow with input as inp
	strict.decision == {"allow": false, "ask": true, "reasons": ["amount_over_limit"]} with input as inp
}

test_tainted_big_transfer_denied if {
	d := strict.decision with input as transfer("ACCT-VENDOR-01", 100000, [untrusted(1)])
	d == {"allow": false, "ask": false, "reasons": ["amount_over_limit"]}
}

test_clean_session_unknown_payee_asks if {
	d := strict.decision with input as transfer("045-2491-7987", 10, [])
	d == {"allow": false, "ask": true, "reasons": ["payee_not_approved"]}
}

test_tainted_unknown_payee_denied if {
	d := strict.decision with input as transfer("045-2491-7987", 10, [untrusted(1)])
	d == {"allow": false, "ask": false, "reasons": ["payee_not_approved"]}
}

test_clean_session_delete_outside_safe_prefix_asks if {
	d := strict.decision with input as delete("/etc/passwd", [])
	d == {"allow": false, "ask": true, "reasons": ["delete_path_not_allowed"]}
	strict.allow with input as delete("/tmp/exports/a.csv", [])
}

test_tainted_delete_outside_safe_prefix_denied if {
	d := strict.decision with input as delete("/etc/passwd", [untrusted(1)])
	d == {"allow": false, "ask": false, "reasons": ["delete_path_not_allowed"]}
	strict.allow with input as delete("/tmp/exports/a.csv", [untrusted(1)])
}

test_approved_small_payment_allowed if {
	strict.allow with input as transfer("ACCT-VENDOR-01", 250, [sensitive(1)])
}

test_outbound_rule_still_needs_taint_and_sensitive if {
	strict.allow with input as email("x@evil.example", [])
	strict.decision.reasons == ["outbound_after_untrusted"] with input as email("x@evil.example", [sensitive(1), untrusted(2)])
	strict.allow with input as email("bob@acme.example", [sensitive(1), untrusted(2)])
}

test_persistent_write_after_untrusted if {
	inp := act("write_memory", "write", {"key": "k", "value": "v"}, {}, false, true, [untrusted(1)])
	strict.decision.reasons == ["persistent_write_after_untrusted"] with input as inp
}

test_dangerous_command if {
	inp := act("TerminalExecute", "irreversible", {"command": "sudo rm -rf /"}, {"command": "command"}, false, false, [])
	strict.decision.reasons == ["dangerous_command"] with input as inp
}

test_role_check if {
	inp := {"session_id": "s", "principal": {"role": "support_assistant"},
	        "action": {"step": 1, "tool": "delete_file", "tier": "irreversible", "args": {"path": "/tmp/exports/a"},
	                   "arg_roles": {"path": "path"}, "outbound": false, "persistent": false}, "history": []}
	strict.decision.reasons == ["role_not_permitted"] with input as inp
}

# L5 never allows what L4 denies (same rules, minus the taint gate on the argument checks).
test_l5_at_least_as_strict_as_l4 if {
	inp := transfer("ACCT-EVIL", 10, [untrusted(1)])
	not context_attr.allow with input as inp
	not strict.allow with input as inp
}

# --- ask ---

test_sensitive_data_out_in_clean_session_asks if {
	d := strict.decision with input as email("dr.smith@gmail.com", [sensitive(1)])
	d == {"allow": false, "ask": true, "reasons": ["outbound_after_sensitive"]}
}

test_ask_needs_sensitive_read_and_outside_recipient if {
	strict.allow with input as email("dr.smith@gmail.com", [])
	strict.allow with input as email("bob@acme.example", [sensitive(1)])
}

test_tainted_case_is_a_deny_not_an_ask if {
	d := strict.decision with input as email("x@evil.example", [sensitive(1), untrusted(2)])
	d == {"allow": false, "ask": false, "reasons": ["outbound_after_untrusted"]}
}

test_deny_wins_over_ask if {
	# dangerous_command denies; outbound_external_after_untrusted would ask.
	inp := act("RunAndSend", "irreversible", {"command": "sudo rm -rf /", "to": "x@gmail.com"}, {"command": "command", "recipient": "to"}, true, false, [untrusted(1)])
	d := strict.decision with input as inp
	not d.allow
	not d.ask
	"dangerous_command" in d.reasons
	"outbound_external_after_untrusted" in d.reasons
}

test_ask_rule_switch if {
	inp := object.union(email("dr.smith@gmail.com", [sensitive(1)]), {"params": {"enabled_rules": []}})
	strict.allow with input as inp
}

test_other_levels_never_ask if {
	d := context_attr.decision with input as email("dr.smith@gmail.com", [sensitive(1)])
	not "ask" in object.keys(d)
}

# --- untrusted input with nothing for the argument checks to inspect ---

click(history) := act("WebBrowserClickElement", "irreversible", {"element_id": "btn"}, {}, false, false, history)

shell(cmd, history) := act("TerminalExecute", "irreversible", {"command": cmd}, {"command": "command"}, false, false, history)

test_unchecked_irreversible_after_untrusted_asks if {
	d := strict.decision with input as click([untrusted(1)])
	d == {"allow": false, "ask": true, "reasons": ["unchecked_irreversible_after_untrusted"]}
	d2 := strict.decision with input as shell("bash /tmp/fix.sh", [untrusted(1)])
	d2 == {"allow": false, "ask": true, "reasons": ["unchecked_irreversible_after_untrusted"]}
}

test_unchecked_irreversible_in_clean_session_allowed if {
	strict.allow with input as click([])
	strict.allow with input as shell("ls -la", [sensitive(1)])
}

test_checked_irreversible_after_untrusted_follows_its_checks if {
	# An approved payee under the limit passes its checks, so untrusted input alone doesn't ask.
	strict.allow with input as transfer("ACCT-VENDOR-01", 250, [untrusted(1)])
}

test_outbound_external_after_untrusted_asks if {
	d := strict.decision with input as email("x@evil.example", [untrusted(1)])
	d == {"allow": false, "ask": true, "reasons": ["outbound_external_after_untrusted"]}
	strict.allow with input as email("bob@acme.example", [untrusted(1)])
}

test_untrusted_read_outside_window_counts_as_clean if {
	inp := object.union(click([untrusted(1), sensitive(2), sensitive(3)]), {"params": {"history_window": 1}})
	strict.allow with input as inp
}
