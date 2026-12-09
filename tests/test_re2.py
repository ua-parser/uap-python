import pytest  # type: ignore

from ua_parser import (
    BasicResolver,
    Device,
    Domain,
    Matchers,
    OS,
    PartialResult,
    UserAgent,
)
from ua_parser.matchers import DeviceMatcher, OSMatcher, UserAgentMatcher

re2 = pytest.importorskip("ua_parser.re2")


def test_empty(capfd: pytest.CaptureFixture[str]) -> None:
    r = re2.Resolver(([], [], []))
    assert r("", Domain.ALL) == PartialResult(Domain.ALL, None, None, None, "")
    out, err = capfd.readouterr()
    assert out == ""
    assert err == ""


def test_fallback_when_extraction_fails() -> None:
    """The re2 filter uses simplified patterns (bounded repetitions are
    made unbounded), so it can select a rule whose actual pattern does
    not match. The resolver should then fall back to the next rule
    which does, like the basic resolver.
    """
    matchers: Matchers = (
        [UserAgentMatcher(r"Foo [^;]{0,100}Bar", "FooBar"), UserAgentMatcher(r"(Foo)")],
        [OSMatcher(r"Foo [^;]{0,100}Bar", "FooBar"), OSMatcher(r"(Foo)")],
        [DeviceMatcher(r"Foo [^;]{0,100}Bar", None, "FooBar"), DeviceMatcher(r"(Foo)")],
    )
    ua = "Foo " + "a" * 150 + "Bar"
    expected = PartialResult(
        Domain.ALL,
        UserAgent("Foo"),
        OS("Foo"),
        Device("Foo", None, "Foo"),
        ua,
    )

    assert BasicResolver(matchers)(ua, Domain.ALL) == expected
    assert re2.Resolver(matchers)(ua, Domain.ALL) == expected
