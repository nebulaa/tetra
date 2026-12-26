import json
import time

import pytest

import iam_policy
from iam_policy import PolicyError

BUCKET = "arn:aws:s3:::example-reports"
ROLE = "arn:aws:iam::111122223333:role/reporting"


def doc(*statements):
    return json.dumps({"Version": "2012-10-17", "Statement": list(statements)})


def allow(**parts):
    return {"Effect": "Allow", "Action": "s3:GetObject", "Resource": f"{BUCKET}/*", **parts}


def ask(statements, kind="identity", **raw):
    raw = {"action": "s3:GetObject", "resource": f"{BUCKET}/a/b.csv", **raw}
    return iam_policy.allows(iam_policy.parse(doc(*statements), kind), iam_policy.request(raw, kind))


def test_nothing_is_allowed_until_a_statement_says_so_and_a_deny_always_wins():
    assert ask([allow()])
    assert not ask([allow(Action="s3:PutObject")])
    assert not ask([allow(), {**allow(Action="s3:*"), "Effect": "Deny"}])


@pytest.mark.parametrize(
    ("action", "allowed"),
    [("*", True), ("s3:*", True), ("S3:getobject", True), ("s3:Get*", True), ("s3:GetObjec?", True), ("s3:GetObject?", False), (["s3:Put*", "s3:GetObject"], True)],
)
def test_actions(action, allowed):
    assert ask([allow(Action=action)]) is allowed


def test_not_action_and_not_resource_match_everything_else():
    everything_but_iam = {"Effect": "Allow", "NotAction": "iam:*", "Resource": "*"}
    assert ask([everything_but_iam]) and not ask([everything_but_iam], action="iam:CreateUser", resource="*")
    elsewhere = {"Effect": "Allow", "Action": "s3:*", "NotResource": f"{BUCKET}/*"}
    assert not ask([elsewhere]) and ask([elsewhere], resource="arn:aws:s3:::other/x")


@pytest.mark.parametrize(
    ("pattern", "resource", "matches"),
    [
        (BUCKET, f"{BUCKET}/a", False),  # a bucket is not its objects
        (f"{BUCKET}/*", BUCKET, False),
        (f"{BUCKET}/A/*", f"{BUCKET}/a/b", False),  # case matters
        ("arn:aws:s3:::example-*/b", f"{BUCKET}/a/b", True),  # * matches slashes
        ("arn:aws:dynamodb:*:111122223333:table/orders", "arn:aws:dynamodb:eu-west-1:111122223333:table/orders", True),
        ("arn:aws:lambda:eu-*-1:1*:function:f", "arn:aws:lambda:eu-west-1:111122223333:function:f", True),
        ("arn:aws:lambda:e*t-1:111122223333:function:f", "arn:aws:lambda:eu:x-west-1:111122223333:function:f", False),  # not across :
        ("arn:aws:logs:eu-west-1:111122223333:*", "arn:aws:logs:eu-west-1:111122223333:log-group:a:*", True),
    ],
)
def test_resources(pattern, resource, matches):
    assert ask([allow(Resource=pattern)], resource=resource) is matches


@pytest.mark.parametrize(
    ("condition", "context", "holds"),
    [
        ({"Bool": {"aws:SecureTransport": "true"}}, {"aws:SecureTransport": True}, True),
        ({"Bool": {"aws:SecureTransport": True}}, {"aws:SecureTransport": False}, False),
        ({"Bool": {"aws:MultiFactorAuthPresent": "true"}}, {}, False),
        ({"BoolIfExists": {"aws:MultiFactorAuthPresent": "true"}}, {}, True),
        ({"StringEquals": {"AWS:principalorgid": "o-example"}}, {"aws:PrincipalOrgID": "o-example"}, True),
        ({"StringEquals": {"k:a": ["x", "y"]}}, {"k:a": "y"}, True),
        ({"StringEquals": {"k:a": "x*"}}, {"k:a": "xy"}, False),
        ({"StringLike": {"k:a": "x*"}}, {"k:a": "x:y/z"}, True),
        ({"StringNotEquals": {"k:a": ["x", "y"]}}, {"k:a": "y"}, False),
        ({"StringNotEquals": {"k:a": "x"}}, {}, True),  # a missing key passes a negated test
        ({"StringEquals": {"k:a": "x", "k:b": "y"}}, {"k:a": "x"}, False),  # every key must hold
        ({"ArnLike": {"aws:SourceArn": "arn:aws:sns:*:111122223333:*"}}, {"aws:SourceArn": "arn:aws:sns:eu-west-1:111122223333:t"}, True),
        ({"ArnLike": {"aws:SourceArn": "arn:aws:sns:*:t"}}, {"aws:SourceArn": "x"}, None),
        ({"IpAddress": {"aws:SourceIp": "203.0.113.0/24"}}, {"aws:SourceIp": "203.0.113.9"}, True),
        ({"NotIpAddress": {"aws:SourceIp": "203.0.113.0/24"}}, {"aws:SourceIp": "203.0.113.9"}, False),
        ({"NumericLessThan": {"aws:MultiFactorAuthAge": 3600}}, {"aws:MultiFactorAuthAge": 60}, True),
        ({"Null": {"aws:TokenIssueTime": "true"}}, {}, True),
        ({"Null": {"aws:TokenIssueTime": "false"}}, {}, False),
    ],
)
def test_conditions(condition, context, holds):
    if holds is None:
        with pytest.raises(PolicyError, match="not a full ARN"):
            ask([allow(Condition=condition)], context=context)
    else:
        assert ask([allow(Condition=condition)], context=context) is holds


@pytest.mark.parametrize(
    ("principal", "caller", "matches"),
    [
        ("*", ROLE, True),
        ({"AWS": "*"}, "arn:aws:iam::444455556666:user/x", True),
        ({"AWS": ROLE}, ROLE, True),
        ({"AWS": ROLE}, f"{ROLE}-2", False),
        ({"AWS": "111122223333"}, ROLE, True),
        ({"AWS": "arn:aws:iam::111122223333:root"}, ROLE, True),
        ({"AWS": "arn:aws:iam::444455556666:root"}, ROLE, False),
        ({"AWS": "111122223333"}, "sns.amazonaws.com", False),
        ({"Service": ["sns.amazonaws.com", "events.amazonaws.com"]}, "sns.amazonaws.com", True),
    ],
)
def test_principals(principal, caller, matches):
    assert ask([allow(Principal=principal)], "resource", principal=caller) is matches


def test_a_role_can_be_named_by_condition_too():
    named = allow(Principal="*", Condition={"ArnEquals": {"aws:PrincipalArn": ROLE}})
    assert ask([named], "resource", principal=ROLE)
    assert not ask([named], "resource", principal="arn:aws:iam::444455556666:role/reporting")


def test_a_github_trust_policy():
    provider = "arn:aws:iam::111122223333:oidc-provider/token.actions.githubusercontent.com"
    sub = "token.actions.githubusercontent.com:sub"
    trust = {
        "Effect": "Allow",
        "Principal": {"Federated": provider},
        "Action": "sts:AssumeRoleWithWebIdentity",
        "Condition": {"StringLike": {sub: "repo:example-org/payments:*"}},
    }
    call = {"principal": provider, "action": "sts:AssumeRoleWithWebIdentity"}
    assert ask([trust], "trust", **call, context={sub: "repo:example-org/payments:ref:refs/heads/main"})
    assert not ask([trust], "trust", **call, context={sub: "repo:example-org/other:ref:refs/heads/main"})


@pytest.mark.parametrize(
    ("text", "kind", "message"),
    [
        ('{\n "Version": }', "identity", "Line 2"),
        ("[]", "identity", "JSON object"),
        ("[" * 9000, "identity", "JSON|nested"),
        ('{"Version": "2008-10-17", "Statement": []}', "identity", "Version"),
        ('{"Version": "2012-10-17", "Statement": []}', "identity", "at least one"),
        ('{"Version": "2012-10-17", "Version": "2012-10-17"}', "identity", "twice"),
        (doc(allow(Effect="allow")), "identity", "Effect"),
        (doc(allow(Actions="x")), "identity", "called Actions"),
        (doc(allow(NotAction="s3:*")), "identity", "either Action or NotAction"),
        (doc(allow(Action="GetObject")), "identity", "not an action"),
        (doc(allow(Resource="example-reports")), "identity", "not a full ARN"),
        (doc(allow(Resource=f"{BUCKET}/${{aws:username}}/*")), "identity", "policy variable"),
        (doc(allow(Principal="*")), "identity", "so it has none"),
        (doc(allow()), "resource", "needs a Principal"),
        (doc(allow(Principal={"AWS": "arn:aws:iam::111122223333:role/*"})), "resource", "wildcard"),
        (doc(allow(NotPrincipal="*")), "resource", "NotPrincipal"),
        (doc(allow(Principal="*", Action="sts:AssumeRole")), "trust", "so it has none"),
        (doc({"Effect": "Allow", "Principal": "*", "Action": "s3:*"}), "trust", "only holds sts"),
        (doc(allow(Condition={"DateLessThan": {"aws:CurrentTime": "x"}})), "identity", "cannot judge"),
        (doc(allow(Condition={"ForAnyValue:StringLike": {"aws:PrincipalOrgPaths": "x"}})), "identity", "cannot judge"),
        (doc(allow(Condition={"IpAddress": {"aws:SourceIp": "nowhere"}})), "identity", "does not work with"),
        (doc(allow(Condition={"Bool": {"aws:SecureTransport": "yes"}})), "identity", "true or false"),
    ],
)
def test_what_it_cannot_judge_is_refused_with_a_reason(text, kind, message):
    with pytest.raises(PolicyError, match=message):
        iam_policy.parse(text, kind)


def test_a_pattern_full_of_wildcards_is_still_quick():
    started = time.perf_counter()
    assert not iam_policy._glob("*a" * 200 + "b", "a" * 400)
    assert time.perf_counter() - started < 2
