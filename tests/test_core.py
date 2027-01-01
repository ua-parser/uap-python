"""Tests UAP-Python using the UAP-core test suite"""

import dataclasses
import logging
import pathlib
from operator import attrgetter
from typing import cast

import pytest  # type: ignore

try:
    from yaml import (
        CSafeLoader as SafeLoader,
        load,
    )
except ImportError:
    logging.getLogger(__name__).warning(
        "PyYaml C extension not available to run tests, this will result "
        "in tests slowdown."
    )
    from yaml import SafeLoader, load  # type: ignore

from ua_parser import (
    BasicResolver,
    Device,
    OS,
    Parser,
    Result,
    UserAgent,
    load_builtins,
    load_lazy_builtins,
    loaders,
)
from ua_parser.matchers import DeviceMatcher, OSMatcher, UserAgentMatcher
from ua_parser.utils import IS_GRAAL

CORE_DIR = (pathlib.Path(__name__).parent.parent / "uap-core").resolve()


data = cast(loaders.FileLoader, loaders.load_yaml)(CORE_DIR / "regexes.yaml")
data_lazy = cast(loaders.FileLoader, loaders.load_yaml)(
    CORE_DIR / "regexes.yaml", loader=loaders.load_lazy
)
PARSER_CONSTRUCTORS = [
    pytest.param(lambda rules: Parser(BasicResolver(rules)), id="basic"),
]
PARSERS = [
    pytest.param(Parser(BasicResolver(load_builtins())), id="basic"),
    pytest.param(Parser(BasicResolver(load_lazy_builtins())), id="lazy"),
    pytest.param(Parser(BasicResolver(data)), id="basic-yaml"),
    pytest.param(Parser(BasicResolver(data_lazy)), id="lazy-yaml"),
]
try:
    from ua_parser import re2
except ImportError:
    PARSER_CONSTRUCTORS.append(
        pytest.param(
            None, id="re2", marks=pytest.mark.skip(reason="re2 parser not available")
        )
    )
    PARSERS.append(
        pytest.param(
            None, id="re2", marks=pytest.mark.skip(reason="re2 parser not available")
        )
    )
else:
    PARSER_CONSTRUCTORS.append(
        pytest.param(lambda rules: Parser(re2.Resolver(rules)), id="re2")
    )
    PARSERS.append(pytest.param(Parser(re2.Resolver(data)), id="re2"))

try:
    from ua_parser import regex
except ImportError:
    PARSER_CONSTRUCTORS.append(
        pytest.param(
            None,
            id="regex",
            marks=pytest.mark.skip(reason="regex parser not available"),
        )
    )
    PARSERS.append(
        pytest.param(
            None,
            id="regex",
            marks=pytest.mark.skip(reason="regex parser not available"),
        )
    )
else:
    PARSER_CONSTRUCTORS.append(
        pytest.param(lambda rules: Parser(regex.Resolver(rules)), id="regex")
    )
    PARSERS.append(pytest.param(Parser(regex.Resolver(data)), id="regex"))

UA_FIELDS = {f.name for f in dataclasses.fields(UserAgent)}


@pytest.mark.parametrize("parser", PARSERS)
@pytest.mark.parametrize(
    "test_file",
    [
        CORE_DIR / "tests" / "test_ua.yaml",
        CORE_DIR / "test_resources" / "firefox_user_agent_strings.yaml",
        CORE_DIR / "test_resources" / "pgts_browser_list.yaml",
        CORE_DIR / "test_resources" / "opera_mini_user_agent_strings.yaml",
        CORE_DIR / "test_resources" / "podcasting_user_agent_strings.yaml",
    ],
    ids=attrgetter("stem"),
)
def test_ua(parser, test_file):
    with test_file.open("rb") as f:
        contents = load(f, Loader=SafeLoader)

    for test_case in contents["test_cases"]:
        res = {k: v for k, v in test_case.items() if k in UA_FIELDS}
        # there seems to be broken test cases which have a patch_minor
        # of null where it's not, as well as the reverse, so we can't
        # test patch_minor (ua-parser/uap-core#562)
        res.pop("patch_minor", None)
        r = parser.parse_user_agent(test_case["user_agent_string"]) or UserAgent()
        assert dataclasses.asdict(r).items() >= res.items()


OS_FIELDS = {f.name for f in dataclasses.fields(OS)}


@pytest.mark.parametrize("parser", PARSERS)
@pytest.mark.parametrize(
    "test_file",
    [
        CORE_DIR / "tests" / "test_os.yaml",
        CORE_DIR / "test_resources" / "additional_os_tests.yaml",
    ],
    ids=attrgetter("stem"),
)
def test_os(parser, test_file):
    with test_file.open("rb") as f:
        contents = load(f, Loader=SafeLoader)

    for test_case in contents["test_cases"]:
        res = {k: v for k, v in test_case.items() if k in OS_FIELDS}
        r = parser.parse_os(test_case["user_agent_string"]) or OS()
        assert dataclasses.asdict(r) == res


DEVICE_FIELDS = {f.name for f in dataclasses.fields(Device)}


@pytest.mark.parametrize("parser", PARSERS)
@pytest.mark.parametrize(
    "test_file",
    [
        CORE_DIR / "tests" / "test_device.yaml",
    ],
    ids=attrgetter("stem"),
)
def test_devices(parser, test_file):
    with test_file.open("rb") as f:
        contents = load(f, Loader=SafeLoader)

    for test_case in contents["test_cases"]:
        res = {k: v for k, v in test_case.items() if k in DEVICE_FIELDS}
        r = parser.parse_device(test_case["user_agent_string"]) or Device()
        assert dataclasses.asdict(r) == res


@pytest.mark.parametrize("ctor", PARSER_CONSTRUCTORS)
def test_cases(ctor):
    parser = ctor(
        (
            [
                UserAgentMatcher(
                    r"(iCab|Lunascape|Opera|Android|Jasmine|Polaris|Microsoft SkyDriveSync|The Bat!) (\d+)(?:\.(\d+)|)(?:\.(\d+)|)"
                )
            ],
            [OSMatcher(r"(Android)[ \-/]([0-9]+)(?:\.([0-9]+)|)(?:[.\-]([a-z0-9]+)|)")],
            [
                DeviceMatcher(
                    r"; {0,2}([^;]{1,200}) Build/(?:Huawei|HUAWEI)",
                    None,
                    "$1",
                    "Huawei",
                    "$1",
                )
            ],
        )
    )
    assert parser.parse("Dalvik/2.1.0 (Linux; U; Android 9;  Build/HUAWEI)") == Result(
        user_agent=UserAgent("Android", "9"),
        os=OS("Android", "9"),
        device=Device("", "Huawei"),
        string="Dalvik/2.1.0 (Linux; U; Android 9;  Build/HUAWEI)",
    )

    parser = ctor(
        (
            [],
            [OSMatcher("os([^;]*);"), OSMatcher("(os)")],
            [DeviceMatcher("dev([^;]*);"), DeviceMatcher("(dev)")],
        )
    )
    assert parser.parse("os ;dev ;") == Result(
        user_agent=None,
        os=OS(" "),
        device=Device(" ", None, " "),
        string="os ;dev ;",
    )


@pytest.mark.parametrize("ctor", PARSER_CONSTRUCTORS)
def test_differential(request, ctor):
    parser = ctor(
        (
            [UserAgentMatcher("^.{0,100}(bot)"), UserAgentMatcher("bot", "bat")],
            [],
            [],
        )
    )

    u = parser.parse_user_agent("a" * 110 + "bot")
    if request.node.callspec.id == "regex" or (
        request.node.callspec.id == "basic" and IS_GRAAL
    ):
        assert u.family == "bot", (
            "After FA simplification the prefix limit is ignored and the first rule matches"
        )
    else:
        assert u.family == "bat", (
            "Following the regex exactly the first rule can't match"
        )


def test_results():
    p = Parser(BasicResolver(([UserAgentMatcher("(x)")], [], [])))

    assert p.parse_user_agent("x") == UserAgent("x")
    assert p.parse_user_agent("y") is None

    assert p.parse("x") == Result(
        user_agent=UserAgent("x"),
        os=None,
        device=None,
        string="x",
    )
    assert p.parse("y") == Result(
        user_agent=None,
        os=None,
        device=None,
        string="y",
    )
