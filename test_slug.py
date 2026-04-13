"""
Tests for slug.py — comprehensive coverage of normalization,
all output formats, max-length trimming, unicode, edge cases, CLI.
"""

import json
import sys
import io
import pytest
from unittest.mock import patch

import slug as sl


# ---------------------------------------------------------------------------
# normalize()
# ---------------------------------------------------------------------------

class TestNormalize:
    def test_simple_words(self):
        assert sl.normalize("hello world") == ["hello", "world"]

    def test_extra_whitespace(self):
        assert sl.normalize("  hello   world  ") == ["hello", "world"]

    def test_punctuation_separators(self):
        assert sl.normalize("hello-world_foo.bar") == ["hello", "world", "foo", "bar"]

    def test_camel_case_split(self):
        assert sl.normalize("helloWorld") == ["hello", "world"]

    def test_pascal_case_split(self):
        assert sl.normalize("HelloWorld") == ["hello", "world"]

    def test_acronym_split(self):
        # XMLParser → xml, parser
        words = sl.normalize("XMLParser")
        assert words == ["xml", "parser"]

    def test_all_caps(self):
        assert sl.normalize("API") == ["api"]

    def test_numbers_preserved(self):
        assert sl.normalize("version2release") == ["version2release"]

    def test_numbers_with_sep(self):
        assert sl.normalize("v2.release") == ["v2", "release"]

    def test_unicode_nfkd(self):
        # café → cafe
        assert sl.normalize("café") == ["cafe"]

    def test_unicode_ligature_ae(self):
        assert sl.normalize("æther") == ["aether"]

    def test_unicode_ligature_oe(self):
        assert sl.normalize("œuvre") == ["oeuvre"]

    def test_unicode_ss(self):
        assert sl.normalize("straße") == ["strasse"]

    def test_ampersand_transliteration(self):
        assert sl.normalize("cats & dogs") == ["cats", "and", "dogs"]

    def test_at_transliteration(self):
        assert sl.normalize("user@example") == ["user", "at", "example"]

    def test_percent_transliteration(self):
        assert sl.normalize("100%") == ["100", "percent"]

    def test_plus_transliteration(self):
        assert sl.normalize("a+b") == ["a", "plus", "b"]

    def test_hash_transliteration(self):
        assert sl.normalize("#1 draft") == ["number", "1", "draft"]

    def test_all_junk(self):
        assert sl.normalize("!!!") == []

    def test_empty_string(self):
        assert sl.normalize("") == []

    def test_mixed_separators(self):
        assert sl.normalize("a/b\\c:d") == ["a", "b", "c", "d"]

    def test_brackets_stripped(self):
        assert sl.normalize("[hello] (world)") == ["hello", "world"]

    def test_type_error(self):
        with pytest.raises(TypeError):
            sl.normalize(123)

    def test_multiple_camel_humps(self):
        assert sl.normalize("myAPIResponseObject") == ["my", "api", "response", "object"]

    def test_numbers_in_camel(self):
        assert sl.normalize("v2APIResponse") == ["v2", "api", "response"]

    def test_screaming_snake_input(self):
        assert sl.normalize("HELLO_WORLD_FOO") == ["hello", "world", "foo"]


# ---------------------------------------------------------------------------
# apply_max_length()
# ---------------------------------------------------------------------------

class TestApplyMaxLength:
    def test_no_limit(self):
        words = ["hello", "world", "foo"]
        assert sl.apply_max_length(words, 0, "-") == words

    def test_exact_fit(self):
        # "hello-world" = 11 chars
        words = ["hello", "world", "extra"]
        assert sl.apply_max_length(words, 11, "-") == ["hello", "world"]

    def test_fits_all(self):
        words = ["hi", "yo"]
        assert sl.apply_max_length(words, 100, "-") == ["hi", "yo"]

    def test_one_word_fits(self):
        words = ["hello", "world"]
        assert sl.apply_max_length(words, 5, "-") == ["hello"]

    def test_separator_len_counted(self):
        # "a.b.c" = 5, "a.b" = 3
        words = ["a", "b", "c"]
        assert sl.apply_max_length(words, 3, ".") == ["a", "b"]

    def test_empty_words(self):
        assert sl.apply_max_length([], 10, "-") == []

    def test_too_tight_returns_empty(self):
        # max_length=1 and first word is "hello"
        words = ["hello"]
        result = sl.apply_max_length(words, 1, "-")
        assert result == []


# ---------------------------------------------------------------------------
# slugify() — format correctness
# ---------------------------------------------------------------------------

class TestSluggifyFormats:
    INPUT = "Hello World Foo"

    def test_kebab(self):
        assert sl.slugify(self.INPUT, "kebab") == "hello-world-foo"

    def test_snake(self):
        assert sl.slugify(self.INPUT, "snake") == "hello_world_foo"

    def test_camel(self):
        assert sl.slugify(self.INPUT, "camel") == "helloWorldFoo"

    def test_pascal(self):
        assert sl.slugify(self.INPUT, "pascal") == "HelloWorldFoo"

    def test_screaming(self):
        assert sl.slugify(self.INPUT, "screaming") == "HELLO_WORLD_FOO"

    def test_dot(self):
        assert sl.slugify(self.INPUT, "dot") == "hello.world.foo"

    def test_title(self):
        assert sl.slugify(self.INPUT, "title") == "Hello World Foo"

    def test_path(self):
        assert sl.slugify(self.INPUT, "path") == "hello/world/foo"

    def test_default_format_is_kebab(self):
        assert sl.slugify("Hello World") == "hello-world"

    def test_single_word_kebab(self):
        assert sl.slugify("Hello") == "hello"

    def test_single_word_camel(self):
        assert sl.slugify("Hello", "camel") == "hello"

    def test_single_word_pascal(self):
        assert sl.slugify("Hello", "pascal") == "Hello"

    def test_single_word_screaming(self):
        assert sl.slugify("Hello", "screaming") == "HELLO"

    def test_numbers_in_slug(self):
        assert sl.slugify("v2 release", "snake") == "v2_release"

    def test_camel_input_to_snake(self):
        assert sl.slugify("myAPIClient", "snake") == "my_api_client"

    def test_screaming_input_to_camel(self):
        assert sl.slugify("MY_CONST_VALUE", "camel") == "myConstValue"


# ---------------------------------------------------------------------------
# slugify() — max_length
# ---------------------------------------------------------------------------

class TestSluggifyMaxLength:
    def test_kebab_max_length(self):
        result = sl.slugify("hello world foo bar", "kebab", max_length=11)
        assert result == "hello-world"
        assert len(result) <= 11

    def test_snake_max_length(self):
        result = sl.slugify("hello world foo", "snake", max_length=11)
        assert result == "hello_world"

    def test_screaming_max_length(self):
        result = sl.slugify("hello world foo", "screaming", max_length=11)
        assert result == "HELLO_WORLD"

    def test_max_length_fits_all(self):
        result = sl.slugify("hello world", "kebab", max_length=100)
        assert result == "hello-world"

    def test_max_length_one_word(self):
        result = sl.slugify("hello world", "kebab", max_length=5)
        assert result == "hello"

    def test_max_length_too_small_raises(self):
        with pytest.raises(ValueError, match="too short"):
            sl.slugify("hello world", "kebab", max_length=2)


# ---------------------------------------------------------------------------
# slugify() — error cases
# ---------------------------------------------------------------------------

class TestSluggifyErrors:
    def test_unknown_format(self):
        with pytest.raises(ValueError, match="Unknown format"):
            sl.slugify("hello", fmt="invalid_format")

    def test_empty_input_raises(self):
        with pytest.raises(ValueError):
            sl.slugify("!!!")

    def test_type_error_propagates(self):
        with pytest.raises(TypeError):
            sl.slugify(42)


# ---------------------------------------------------------------------------
# Unicode / special inputs
# ---------------------------------------------------------------------------

class TestUnicodeAndSpecial:
    def test_cafe(self):
        assert sl.slugify("café au lait") == "cafe-au-lait"

    def test_chinese_chars_stripped(self):
        # Chinese chars have no ASCII transliteration, so they're stripped
        result = sl.slugify("hello 世界 world")
        assert result == "hello-world"

    def test_emoji_stripped(self):
        result = sl.slugify("hello 🌍 world")
        assert result == "hello-world"

    def test_ampersand_to_and(self):
        assert sl.slugify("Rock & Roll") == "rock-and-roll"

    def test_at_to_at(self):
        assert sl.slugify("user@example.com") == "user-at-example-com"

    def test_copyright_to_c(self):
        assert sl.slugify("© 2024 Corp") == "c-2024-corp"

    def test_tm_to_tm(self):
        assert sl.slugify("Brand™ Name") == "brand-tm-name"

    def test_tabs_and_newlines(self):
        assert sl.slugify("hello\tworld\nfoo") == "hello-world-foo"

    def test_multiple_separators(self):
        assert sl.slugify("a---b___c") == "a-b-c"

    def test_leading_trailing_separators(self):
        assert sl.slugify("---hello world---") == "hello-world"

    def test_all_numbers(self):
        assert sl.slugify("123") == "123"

    def test_mixed_case_chaos(self):
        # "hELLO" has a camelCase boundary h→E, so it splits into h + ello;
        # result is normalized — all words are lowercased and joined with hyphens.
        result = sl.slugify("hELLO wORLD")
        # verify it's all lowercase with only hyphens (no uppercase survived)
        assert result == result.lower()
        assert all(c.isalpha() or c == "-" for c in result)


# ---------------------------------------------------------------------------
# FORMATS dict contract
# ---------------------------------------------------------------------------

class TestFormatsDict:
    def test_all_expected_formats_present(self):
        expected = {"kebab", "snake", "camel", "pascal", "screaming", "dot", "title", "path"}
        assert set(sl.FORMATS.keys()) == expected

    def test_each_format_has_three_tuple(self):
        for name, val in sl.FORMATS.items():
            assert len(val) == 3, f"Format '{name}' should have a 3-tuple"

    def test_each_format_fn_is_callable(self):
        for name, (fn, sep, example) in sl.FORMATS.items():
            assert callable(fn), f"Format '{name}' fn is not callable"

    def test_each_format_example_is_str(self):
        for name, (fn, sep, example) in sl.FORMATS.items():
            assert isinstance(example, str), f"Format '{name}' example is not str"


# ---------------------------------------------------------------------------
# CLI — run()
# ---------------------------------------------------------------------------

class TestCLIRun:
    def _capture(self, argv):
        """Run CLI, return (exit_code, stdout, stderr)."""
        buf_out = io.StringIO()
        buf_err = io.StringIO()
        with patch("sys.stdout", buf_out), patch("sys.stderr", buf_err):
            code = sl.run(argv)
        return code, buf_out.getvalue(), buf_err.getvalue()

    def test_basic_positional(self):
        code, out, _ = self._capture(["Hello World"])
        assert code == 0
        assert out.strip() == "hello-world"

    def test_format_snake(self):
        code, out, _ = self._capture(["--format", "snake", "Hello World"])
        assert code == 0
        assert out.strip() == "hello_world"

    def test_format_pascal(self):
        code, out, _ = self._capture(["--format", "pascal", "Hello World"])
        assert code == 0
        assert out.strip() == "HelloWorld"

    def test_format_camel(self):
        code, out, _ = self._capture(["--format", "camel", "Hello World"])
        assert code == 0
        assert out.strip() == "helloWorld"

    def test_format_screaming(self):
        code, out, _ = self._capture(["--format", "screaming", "Hello World"])
        assert code == 0
        assert out.strip() == "HELLO_WORLD"

    def test_format_dot(self):
        code, out, _ = self._capture(["--format", "dot", "Hello World"])
        assert code == 0
        assert out.strip() == "hello.world"

    def test_format_title(self):
        code, out, _ = self._capture(["--format", "title", "hello world"])
        assert code == 0
        assert out.strip() == "Hello World"

    def test_format_path(self):
        code, out, _ = self._capture(["--format", "path", "Hello World"])
        assert code == 0
        assert out.strip() == "hello/world"

    def test_all_flag(self):
        code, out, _ = self._capture(["--all", "Hello World"])
        assert code == 0
        for fmt in sl.FORMATS:
            assert fmt in out

    def test_json_flag(self):
        code, out, _ = self._capture(["--json", "Hello World"])
        assert code == 0
        data = json.loads(out)
        assert "kebab" in data
        assert data["kebab"] == "hello-world"

    def test_json_all_flag(self):
        code, out, _ = self._capture(["--json", "--all", "Hello World"])
        assert code == 0
        data = json.loads(out)
        assert set(data.keys()) == set(sl.FORMATS.keys())

    def test_max_length(self):
        code, out, _ = self._capture(["--max-length", "11", "hello world foo"])
        assert code == 0
        assert out.strip() == "hello-world"

    def test_empty_string_returns_error(self):
        code, out, err = self._capture(["   "])
        assert code == 1
        assert "empty" in err

    def test_all_junk_returns_error(self):
        code, out, err = self._capture(["!!!"])
        assert code == 1
        assert "error" in err

    def test_no_args_returns_one(self):
        """No positional arg, no stdin → exit 1."""
        with patch("sys.stdin.isatty", return_value=True):
            code, _, _ = self._capture([])
        assert code == 1

    def test_stdin_input(self):
        with patch("sys.stdin", io.StringIO("Hello World\n")), \
             patch("sys.stdin.isatty", return_value=False):
            code, out, _ = self._capture([])
        assert code == 0
        assert out.strip() == "hello-world"

    def test_list_formats_exits_zero(self):
        code, out, _ = self._capture(["--list-formats"])
        assert code == 0
        assert "kebab" in out
        assert "snake" in out

    def test_short_format_flag(self):
        code, out, _ = self._capture(["-f", "snake", "Hello World"])
        assert code == 0
        assert out.strip() == "hello_world"

    def test_short_max_length_flag(self):
        code, out, _ = self._capture(["-m", "5", "hello world"])
        assert code == 0
        assert out.strip() == "hello"

    def test_short_all_flag(self):
        code, out, _ = self._capture(["-a", "Hello World"])
        assert code == 0
        for fmt in sl.FORMATS:
            assert fmt in out


# ---------------------------------------------------------------------------
# Real-world inputs
# ---------------------------------------------------------------------------

class TestRealWorldInputs:
    def test_git_branch_name(self):
        result = sl.slugify("feat: add user authentication #42")
        assert result == "feat-add-user-authentication-number-42"

    def test_db_table_name(self):
        result = sl.slugify("User Account Settings", "snake")
        assert result == "user_account_settings"

    def test_react_component_name(self):
        result = sl.slugify("user profile card", "pascal")
        assert result == "UserProfileCard"

    def test_env_variable_name(self):
        result = sl.slugify("database connection url", "screaming")
        assert result == "DATABASE_CONNECTION_URL"

    def test_npm_package_name(self):
        result = sl.slugify("My Awesome Package", "kebab")
        assert result == "my-awesome-package"

    def test_url_slug(self):
        result = sl.slugify("5 Tips for Better Code Quality!")
        assert result == "5-tips-for-better-code-quality"

    def test_graphql_type(self):
        result = sl.slugify("user account", "pascal")
        assert result == "UserAccount"

    def test_api_method_name(self):
        result = sl.slugify("get user by ID", "camel")
        assert result == "getUserById"

    def test_css_class_name(self):
        result = sl.slugify("Primary Button Large", "kebab")
        assert result == "primary-button-large"

    def test_file_path(self):
        # "UserCard" is split on camelCase → user + card
        result = sl.slugify("src/components/UserCard", "path")
        assert result == "src/components/user/card"
