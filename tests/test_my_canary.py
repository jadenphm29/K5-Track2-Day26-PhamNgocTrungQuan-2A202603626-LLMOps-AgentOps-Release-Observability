"""Self-authored unit tests for Bonus B1: StickyRouter."""

from lab.canary import StickyRouter


def test_sticky_assignment_persists_when_percent_increases():
    router = StickyRouter(salt="test-salt")
    # Find a session_id whose bucket is between 5 and 24 (not in 5%, but in 25%)
    sid = next(f"sess-{i}" for i in range(1000) if 5 <= router.bucket(f"sess-{i}") < 25)

    router.set_percent(5)
    assert router.assign(sid) == "stable"

    router.set_percent(25)
    # Existing session must NOT switch from stable to canary when percent increases
    assert router.assign(sid) == "stable"

    # A brand new session in the same bucket range DOES get canary at 25%
    sid2 = next(f"sess-{i}" for i in range(1000) if f"sess-{i}" != sid and 5 <= router.bucket(f"sess-{i}") < 25)
    assert router.assign(sid2) == "canary"


def test_abort_drains_existing_canary_and_routes_new_to_stable():
    router = StickyRouter(salt="test-salt")
    router.set_percent(50)

    canary_sids = []
    for i in range(20):
        sid = f"ticket-{i}"
        if router.assign(sid) == "canary":
            canary_sids.append(sid)
    assert canary_sids, "Expected at least one canary session at 50%"

    drained = router.abort()
    assert drained == sorted(canary_sids)
    assert router.aborted is True
    assert router.canary_percent == 0

    # Existing canary sessions stay on canary until ended (drained)
    for sid in drained:
        assert router.assign(sid) == "canary"

    # New sessions must go to stable even if bucket < 50
    new_sid = next(f"new-{i}" for i in range(1000) if router.bucket(f"new-{i}") < 10)
    assert router.assign(new_sid) == "stable"
