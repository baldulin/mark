"""

Stuff I want to support

- # Sections
- `inline code` *bold* **italics**, ...
- @record: ... syntax
- 1. Section List
- typical markdown lists -
- ```code
- [link](to)
- > Blockquotes
- Definition list
- tabbed hierachichal structures
"""
import re
from collections import defaultdict
import operator
from functools import reduce
from pprint import pprint
import sys


class TokenGroups:
    def __init__(self):
        self.groups = defaultdict(list)

    def __getattr__(self, key):
        return self.groups[key]
    __getitem__ = __getattr__


class State:
    def __init__(self, start_regex, generator):
        self.start_regex = start_regex
        self.generator = generator

    def __call__(self, *args, **kwargs):
        return self.generator(*args, **kwargs)

    def __str__(self):
        return f"State({self.generator})"
    __repr__ = __str__


token_groups = TokenGroups()


def init(start_regex, *groups):
    if start_regex:
        start_regex = re.compile(start_regex)

    def wrapper(f):
        state = State(start_regex, f)
        for group in groups:
            token_groups[group].append(state)
        return state
    return wrapper


class Reentry:
    def __init__(self, end_regex):
        self.end_regex = re.compile(end_regex)

    def match(self, s):
        return self.end_regex.match(s)

    def search(self, s):
        return self.end_regex.search(s)

    def __str__(self):
        return f"Reentry({self.end_regex})"


@init("`", "inline_token")
def inline_string(mro):
    """ On the first run we receive the kind and end_char
    then we register which tokens to listen for
    It might also register other tokens from a token group
    """
    end_char = r"`"
    # We not only need to register end tokens
    # but reregister any token that we also want to be able to parse in this structure
    mro, current_tokens = yield Reentry(end_char), token_groups.inline_token
    return {"backtick": current_tokens}


@init(r"\[", "inline_token")
def link():
    # This is special
    pass


class Section:
    def __init__(self, level, title):
        self.level = level
        self.title = title

    def __str__(self):
        return f"Section({self.level}, {self.title})"
    __repr__ = __str__


# Works mostly like lists and even code as well
@init("(?m)^(?P<heading>#+) ", "section_token")
def section(mro):
    # The beginning is r"^(#+)" and the end is "\n$"
    # A heading will allow all inline strings
    _, value = yield Reentry("\n"), token_groups.inline_token
    return Section(len(mro.group("heading")), value)


class AtSection:
    def __init__(self, name, value):
        self.name = name
        self.value = value


@init(r"^(?P<indent>\s*)@(?P<name>\w+):", "section_token")
def at_section(mro):
    # here we need to get the extension for this part
    name = mro.group("name")
    value = yield Reentry("\n")
    return AtSection(name, value)


# EndToken is basically the sign that
# the parsed tree needs to be send to the generator again

# Tokens must be mergeable
# so for instance list items can be joined to one list


@init(None)
def anytoken():
    stored = []
    while True:
        data = yield None, token_groups.inline_token, token_groups.section_token
        if data == ...:
            yield stored
            return
        print("\t\t>", data)
        stored.append(data)


def run(s):
    stack = [anytoken()]
    current_tokens = [[]]
    state = stack[-1]
    patterns = {}
    reentry, *tokens = next(state)

    def initialize_new_state():
        nonlocal state, reentry, tokens, patterns
        state = stack[-1]
        print(tokens)
        tokens = reduce(operator.add, tokens, initial=[])
        patterns = {token.start_regex: token for token in tokens}

    initialize_new_state()

    while len(s) > 0:
        print()
        print(s.encode("utf8"))

        reentry_start = None
        reentry_mro = None
        if reentry and (mro := reentry.search(s)):
            reentry_start = mro.start()
            reentry_mro = mro

        endpos = reentry_start or len(s)
        last_token = None
        current_mro = reentry_mro
        for pattern, token in patterns.items():
            if mro := pattern.search(s, 0, endpos):
                if mro.start() < endpos:
                    endpos = mro.start()
                    current_mro = mro
                    last_token = token

        if last_token:
            # This must go to the last state before mounting new one?
            if current_mro.start() != 0:
                print("===>", s[:current_mro.start()].encode("utf8"))
                # This part needs to be send to the last state

                current_tokens[-1].append(s[:current_mro.start()])
                print(current_tokens)
            current_tokens.append([])
            s = s[current_mro.end():]
            new_state = last_token(current_mro)
            stack.append(new_state)
            reentry, *tokens = next(new_state)
            print("TOKENS", tokens)
            initialize_new_state()
        elif reentry_mro:
            if reentry_mro.start() != 0:
                current_tokens[-1].append(s[:reentry_mro.start()])
            s = s[reentry_mro.end():]
            try:
                result = state.send((reentry_mro, current_tokens.pop()))
                current_tokens.append([])
                reentry, *tokens = result
            except StopIteration as e:
                # Now we got the result of the last call
                print("STOP ITERATION", state, e.value)
                print("XX", current_tokens)
                # If the last state is anyToken then we need to send that data directly
                last_state = stack.pop()
                state = stack[-1]
                print("===>", e.value)
                current_tokens[-1].append(e.value)
                if state.__name__ == "anytoken":
                    reentry, *tokens = state.send("NOTHING")
                    print("TOKENS", tokens)
                    initialize_new_state()
            else:
                initialize_new_state()
        else:
            print("Nothing matched")
            current_tokens[-1].append(s)
            break
        # State will register tokens to expect next
        # and a situation in which it wants data
        # Handling tabbing and linebreaks must be done here
        # Also if we add indexe for at what char position a certain character appears
        # We get an entrypoint for actions that edit this file life. And we can send those updates to everybody
    state = stack[-1]
    if state.__name__ != "anytoken":
        raise Exception("Did not pop last stack")
    return current_tokens


result = run("# Test `lol` HEading\n\nAnd more stuff including `code` but what else?\n\n## Test2\n\nlol")
print("GOT RESULT")
pprint(result)
