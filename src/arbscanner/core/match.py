from collections import defaultdict
from .schema import Contract

def bucket_by_event(contracts: list[Contract]) -> dict[str, list[Contract]]:
    buckets: dict[str, list[Contract]] = defaultdict(list)
    for c in contracts:
        buckets[c.event_key].append(c)
    return buckets

def is_true_complement(a: Contract, b: Contract) -> bool:
    # must be the same event
    if a.event_key != b.event_key:
        return False
    # must share identical rules (or later, a whitelisted equivalence)
    if a.rules_hash != b.rules_hash:
        return False

    # candidate YES vs field-except NO (synthetic NO)
    if a.outcome_key.startswith("winner|candidate="):
        x = a.outcome_key.replace("winner|candidate=", "")
        return b.outcome_key == f"winner|field_except={x}"

    if b.outcome_key.startswith("winner|candidate="):
        x = b.outcome_key.replace("winner|candidate=", "")
        return a.outcome_key == f"winner|field_except={x}"

    # pure YES/NO (explicit binary, same market)
    pair = {a.outcome_key, b.outcome_key}
    if pair == {"yes", "no"}:
        return True

    return False
