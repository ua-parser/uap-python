__all__ = ["DeviceMatcher", "OSMatcher", "UserAgentMatcher"]

import re
from typing import Literal, Optional, Pattern

from .core import Device, Matcher, OS, UserAgent
from .utils import (
    fallback_replacer,
    family_replacer,
    generic_replacer,
    ua_family_replacer,
)


class UserAgentMatcher(Matcher[UserAgent]):
    """Eager user agent matcher, compiles the input ``regex`` at
    initialisation.

    """

    pattern: Pattern[str]
    family: Optional[str]
    major: Optional[str]
    minor: Optional[str]
    patch: Optional[str]
    patch_minor: Optional[str]

    def __init__(
        self,
        regex: str,
        family: Optional[str] = None,
        major: Optional[str] = None,
        minor: Optional[str] = None,
        patch: Optional[str] = None,
        patch_minor: Optional[str] = None,
    ) -> None:
        self.pattern = re.compile(regex)
        self.family = family
        self.major = major
        self.minor = minor
        self.patch = patch
        self.patch_minor = patch_minor

    def __call__(self, ua: str) -> Optional[UserAgent]:
        if m := self.pattern.search(ua):
            return UserAgent(
                family=ua_family_replacer(self.family, m),
                major=fallback_replacer(self.major, m, 2),
                minor=fallback_replacer(self.minor, m, 3),
                patch=fallback_replacer(self.patch, m, 4),
                patch_minor=fallback_replacer(self.patch_minor, m, 5),
            )
        return None

    @property
    def regex(self) -> str:
        return self.pattern.pattern

    def __repr__(self) -> str:
        fields = [
            ("family", self.family),
            ("major", self.major),
            ("minor", self.minor),
            ("patch", self.patch),
            ("patch_minor", self.patch_minor),
        ]
        args = "".join(f", {k}={v!r}" for k, v in fields if v is not None)

        return f"UserAgentMatcher({self.regex!r}{args})"


class OSMatcher(Matcher[OS]):
    """Eager OS matcher, compiles the input ``regex`` at
    initialisation.

    """

    pattern: Pattern[str]
    family: Optional[str]
    major: Optional[str]
    minor: Optional[str]
    patch: Optional[str]
    patch_minor: Optional[str]

    def __init__(
        self,
        regex: str,
        family: Optional[str] = None,
        major: Optional[str] = None,
        minor: Optional[str] = None,
        patch: Optional[str] = None,
        patch_minor: Optional[str] = None,
    ) -> None:
        self.pattern = re.compile(regex)
        self.family = family
        self.major = major
        self.minor = minor
        self.patch = patch
        self.patch_minor = patch_minor

    def __call__(self, ua: str) -> Optional[OS]:
        if m := self.pattern.search(ua):
            return OS(
                family=family_replacer(self.family, m),
                major=generic_replacer(self.major, m, 2),
                minor=generic_replacer(self.minor, m, 3),
                patch=generic_replacer(self.patch, m, 4),
                patch_minor=generic_replacer(self.patch_minor, m, 5),
            )
        return None

    @property
    def regex(self) -> str:
        return self.pattern.pattern

    def __repr__(self) -> str:
        fields = [
            ("family", self.family),
            ("major", self.major),
            ("minor", self.minor),
            ("patch", self.patch),
            ("patch_minor", self.patch_minor),
        ]
        args = "".join(f", {k}={v!r}" for k, v in fields if v is not None)

        return f"OSMatcher({self.regex!r}{args})"


class DeviceMatcher(Matcher[Device]):
    """Eager device matcher, compiles the input ``regex`` at
    initialisation.

    """

    pattern: Pattern[str]
    family: Optional[str]
    brand: Optional[str]
    model: Optional[str]

    def __init__(
        self,
        regex: str,
        regex_flag: Optional[Literal["i"]] = None,
        family: Optional[str] = None,
        brand: Optional[str] = None,
        model: Optional[str] = None,
    ) -> None:
        self.pattern = re.compile(
            regex, flags=re.IGNORECASE if regex_flag == "i" else 0
        )
        self.family = family
        self.brand = brand
        self.model = model

    def __call__(self, ua: str) -> Optional[Device]:
        if m := self.pattern.search(ua):
            return Device(
                family=family_replacer(self.family, m),
                brand=generic_replacer(self.brand, m, 999),
                model=generic_replacer(self.model, m, 1),
            )
        return None

    @property
    def regex(self) -> str:
        return self.pattern.pattern

    @property
    def regex_flag(self) -> str:
        return "i" if self.flags & re.IGNORECASE else ""

    @property
    def flags(self) -> int:
        return self.pattern.flags

    def __repr__(self) -> str:
        fields = [
            ("family", self.family),
            ("brand", self.brand),
            ("model", self.model),
        ]
        iflag = ', "i"' if self.flags & re.IGNORECASE else ""
        args = iflag + "".join(f", {k}={v!r}" for k, v in fields if v is not None)

        return f"DeviceMatcher({self.regex!r}{args})"
