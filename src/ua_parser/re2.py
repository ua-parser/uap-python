__all__ = ["Resolver"]

import re
from typing import List, Optional, TypeVar

import re2  # type: ignore

from .core import (
    Device,
    Domain,
    Matcher,
    Matchers,
    OS,
    PartialResult,
    UserAgent,
)
from .utils import fa_simplifier

T = TypeVar("T")


class DummyFilter:
    def Match(self, _: str) -> None:
        pass


class Resolver:
    ua: re2.Filter
    user_agent_matchers: List[Matcher[UserAgent]]
    os: re2.Filter
    os_matchers: List[Matcher[OS]]
    devices: re2.Filter
    device_matchers: List[Matcher[Device]]

    def __init__(
        self,
        matchers: Matchers,
    ) -> None:
        self.user_agent_matchers, self.os_matchers, self.device_matchers = matchers

        if self.user_agent_matchers:
            self.ua = re2.Filter()
            for u in self.user_agent_matchers:
                self.ua.Add(fa_simplifier(u.regex))
            self.ua.Compile()
        else:
            self.ua = DummyFilter()

        if self.os_matchers:
            self.os = re2.Filter()
            for o in self.os_matchers:
                self.os.Add(fa_simplifier(o.regex))
            self.os.Compile()
        else:
            self.os = DummyFilter()

        if self.device_matchers:
            self.devices = re2.Filter()
            for d in self.device_matchers:
                # Prepend the i global flag if IGNORECASE is set. Assumes
                # no pattern uses global flags, but since they're not
                # supported in JS that seems safe.
                if d.flags & re.IGNORECASE:
                    self.devices.Add("(?i)" + fa_simplifier(d.regex))
                else:
                    self.devices.Add(fa_simplifier(d.regex))
            self.devices.Compile()
        else:
            self.devices = DummyFilter()

    def __call__(self, ua: str, domains: Domain, /) -> PartialResult:
        user_agent = os = device = None
        if Domain.USER_AGENT in domains:
            if matches := self.ua.Match(ua):
                user_agent = _first(self.user_agent_matchers, matches, ua)
        if Domain.OS in domains:
            if matches := self.os.Match(ua):
                os = _first(self.os_matchers, matches, ua)
        if Domain.DEVICE in domains:
            if matches := self.devices.Match(ua):
                device = _first(self.device_matchers, matches, ua)
        return PartialResult(
            domains=domains, string=ua, user_agent=user_agent, os=os, device=device
        )


def _first(matchers: List[Matcher[T]], matches: List[int], ua: str) -> Optional[T]:
    """Returns the result of the first (lowest index) matcher which
    succeeds on ``ua``, out of the candidates selected by the filter.

    Set/Filter does not return the match in index order (position
    order?) so to fit UAP semantics we need to try the matching regexes
    in index order.

    The filter uses simplified patterns (see
    :func:`~ua_parser.utils.fa_simplifier`) which can match where the
    original pattern does not (e.g. because of bounded repetitions), so
    a candidate failing to extract is not a resolution failure: the
    next candidate needs to be tried, as the basic resolver would.
    """
    for idx in sorted(matches):
        if (r := matchers[idx](ua)) is not None:
            return r
    return None
