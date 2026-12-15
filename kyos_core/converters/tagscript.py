from discord.ext.commands import Converter
from helpers.context import Context
# from kyos_core.tagscript import ScriptObject
from kyos_core.tagscript import *

import inspect
import itertools
import re
import typing

from os import urandom

import dateparser

from discord import ButtonStyle, Guild, Member, TextChannel, VoiceChannel
from discord.ui import Button, View
from discord.utils import utcnow

from helpers import regex
from kyos_core.tagscript.classes import ENV, Converter, Node, ParsedTag, Tag
from helpers.utilities import get_color, ordinal

class Parser:
    def __init__(self, env: typing.Optional[dict] = None, *, limit: int = None):
        self.limit = limit
        self.env = env or {}
        self.tags = []
        self._delimiter = r"\:"
        self._argument_delimiter = "&&"
        self._attribute_delimiter = r"\."
        self._escape_character = urandom(32).hex()
        self._start_character = r"\{"
        self._end_character = r"\}"
        self._case_insensitive = True

    @property
    def is_case_insensitive(self):
        return self._case_insensitive

    def update_env(self, new):
        self.env.update(new)

    def get_env(self, var):
        return self.env.get(var)

    @staticmethod
    def _validate_match(pattern, query):
        return re.fullmatch(pattern, query) is not None

    def get_tag(self, name, *, parent=None):
        parent = parent or self
        if self._case_insensitive:
            name = name.lower()

        for tag in parent.tags:
            if tag.name == name or name in tag.aliases:
                return tag
        return None

    def tag(
        self,
        name: str = None,
        *,
        alias: str = None,
        aliases: typing.List[str] = None,
        **attrs,
    ):
        if not aliases:
            aliases = [alias] if alias else []

        if self._case_insensitive:
            aliases = [alias.lower() for alias in aliases]
            if name:
                name = name.lower()

        def decorator(func):
            name_ = name or func.__name__
            tag_ = Tag(
                self,
                func.callback if isinstance(func, Tag) else func,
                name_,
                aliases,
                **attrs,
            )
            self.tags.append(tag_)
            return tag_

        return decorator

    def get_nodes(self, content):
        nodes = []
        buffer = []
        previous = ""

        for i, char in enumerate(content):
            if (
                self._validate_match(self._start_character, char)
                and previous != self._escape_character
            ):
                buffer.append([i])

            if (
                self._validate_match(self._end_character, char)
                and previous != self._escape_character
            ):
                if len(buffer) <= 0:
                    continue
                buffer[-1].append(i)
                nodes.append(Node(*buffer[-1]))
                buffer.pop(-1)
            previous = char

        return nodes

    def _base_argument_conversion(self, argument, converter):
        argument = argument.strip()

        if converter in (str, int, float):
            try:
                return converter(argument)
            except ValueError:
                return None

        if converter is bool:
            if argument.lower() in (
                "enable",
                "true",
                "yes",
                "on",
            ):
                return True

            return False

        if isinstance(converter, Converter):
            try:
                conv = converter.converter
                if len(inspect.signature(conv).parameters.values()) > 1:
                    return conv(self, argument)
                return conv(argument)
            except Exception:
                return None

    def do_argument_conversion(self, argument, converter) -> any:
        try:
            origin = converter.__origin__
        except AttributeError:
            pass
        else:
            if origin is typing.Union:
                type(None)
                for conv in converter.__args__:
                    if res := self._base_argument_conversion(argument, conv):
                        return res
                return None

        return self._base_argument_conversion(argument, converter)

    def parse_single_tag(self, tag) -> typing.Optional[ParsedTag]:
        regex = f"(?<!{re.escape(self._escape_character)})"
        splitted = re.split(regex + self._delimiter, tag, 1)
        if len(splitted) < 2:
            tag_, args = splitted[0], ""
        else:
            tag_, args = splitted[:2]
        tag_body = re.split(regex + self._attribute_delimiter, tag_)

        buffer = self
        for i, iteration in enumerate(tag_body, start=1):
            if got_tag := self.get_tag(iteration, parent=buffer):
                buffer = got_tag
                continue
            return None

        callback_params = list(inspect.signature(buffer.callback).parameters.values())
        if len(callback_params) < 1:
            raise ValueError(
                "Parser callbacks must have at least one parameter (The environment, usually to be named 'env')"
            )
        arguments = re.split(regex + self._argument_delimiter, args)
        parsed_arguments = []

        if args.strip() != "":
            for i, argument in enumerate(arguments):
                try:
                    param = callback_params[i + 1]
                except IndexError:
                    break
                converter = str
                annotation = param.annotation
                if annotation != getattr(inspect, "_empty"):
                    converter = annotation

                kind = param.kind
                if str(kind) == "VAR_POSITIONAL":
                    buf = []
                    for then_arg in arguments[i:]:
                        buf.append(self.do_argument_conversion(then_arg, converter))
                    parsed_arguments += buf
                    continue

                parsed_arguments.append(
                    self.do_argument_conversion(argument, converter)
                )

            args_left = len(callback_params) - len(parsed_arguments) - 1
            if args_left > 0:
                for i in range(len(parsed_arguments), len(callback_params)):
                    try:
                        param = callback_params[i + 1]
                    except IndexError:
                        break
                    default = param.default
                    if default != getattr(inspect, "_empty"):
                        parsed_arguments.append(default)
                        continue
                    parsed_arguments.append(None)

        return ParsedTag(self, tag, tag=buffer, args=parsed_arguments)

    def parse_nodes(self, nodes, content, env, limit):
        final = content
        nodes_parsed = 0

        for i, node in enumerate(nodes):
            string = final[node.coord[0] : node.coord[1] + 1]
            string = string.lstrip(self._start_character)
            string = string.rstrip(self._end_character)
            parsed_tag = self.parse_single_tag(string)
            try:
                value = parsed_tag.tag.callback(env, *parsed_tag.args)
                value = "" if value is None else str(value)
            except (AttributeError, TypeError):
                continue

            start, end = node.coord
            slice_length = (end + 1) - start
            replacement = len(value)
            diff = replacement - slice_length

            final = final[:start] + value + final[end + 1 :]
            nodes_parsed += 1

            if limit and nodes_parsed >= limit:
                break

            for future_node in itertools.islice(nodes, i + 1, None):
                if future_node.coord[0] > start:
                    new_start = future_node.coord[0] + diff
                else:
                    new_start = future_node.coord[0]

                if future_node.coord[1] > start:
                    new_end = future_node.coord[1] + diff
                else:
                    new_end = future_node.coord[1]
                future_node.coord = (new_start, new_end)

        return final

    def parse(self, string, env=None, *, limit=None):
        session_env = self.env
        session_env.update(env or {})
        nodes = self.get_nodes(string)
        return self.parse_nodes(nodes, string, ENV(env), limit)


def parse(
    script: str,
    **vars,
) -> ScriptObject:
    model = ScriptObject(
        script,
        view=View(),
    )

    compiled = compile(script, **vars)
    parser.parse(
        compiled,
        env={
            "model": model,
        },
    )

    if not model:
        model.content = compiled

    return model


class TagScript(Converter):
    async def convert(self, ctx: Context, argument: str) -> ScriptObject:
        script: ScriptObject = parse(
            script=argument,
            user=ctx.author,
            channel=ctx.channel,
        )

        return script
