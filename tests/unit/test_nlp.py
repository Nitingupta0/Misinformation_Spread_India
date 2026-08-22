"""
Unit tests for the NLP language detector and annotator.
Validates script detection, Hinglish detection, coverage lookup, and edge cases.
"""

import pytest
from nlp.language_detector import (
    detect_language,
    get_coverage,
    annotate_language,
    _is_hinglish,
    _script_ratio,
    _DEVANAGARI_RE,
)


class TestDetectLanguage:
    def test_english_text(self):
        assert detect_language("This is a simple English sentence.") == "en"

    def test_hindi_devanagari_text(self):
        result = detect_language("यह एक हिन्दी वाक्य है जो परीक्षण के लिए है।")
        assert result == "hi"

    def test_bengali_text(self):
        result = detect_language("এটি একটি বাংলা বাক্য যা পরীক্ষার জন্য।")
        assert result == "bn"

    def test_tamil_text(self):
        result = detect_language("இது ஒரு தமிழ் வாக்கியம்.")
        assert result == "ta"

    def test_telugu_text(self):
        result = detect_language("ఇది ఒక తెలుగు వాక్యం.")
        assert result == "te"

    def test_gujarati_text(self):
        result = detect_language("આ એક ગુજરાતી વાક્ય છે.")
        assert result == "gu"

    def test_punjabi_text(self):
        result = detect_language("ਇਹ ਇੱਕ ਪੰਜਾਬੀ ਵਾਕ ਹੈ।")
        assert result == "pa"

    def test_empty_string_returns_english(self):
        assert detect_language("") == "en"

    def test_empty_string_with_hint(self):
        assert detect_language("", hint="hi") == "hi"

    def test_hinglish_detection(self):
        result = detect_language("yeh bahut acha hai aur main bhi jaunga")
        assert result == "hi-Latn"

    def test_hint_used_for_known_language(self):
        result = detect_language("simple text", hint="hi")
        assert result == "hi"

    def test_hint_ignored_for_und(self):
        result = detect_language("simple text", hint="und")
        assert result == "en"


class TestHinglish:
    def test_is_hinglish_positive(self):
        assert _is_hinglish("yeh bahut acha hai aur main bhi jaunga") is True

    def test_is_hinglish_negative_english(self):
        assert _is_hinglish("This is a perfectly normal English sentence.") is False

    def test_is_hinglish_negative_devanagari(self):
        assert _is_hinglish("यह हिन्दी है") is False


class TestGetCoverage:
    def test_english_strong(self):
        assert get_coverage("en") == "strong"

    def test_hindi_strong(self):
        assert get_coverage("hi") == "strong"

    def test_unknown_language_none(self):
        assert get_coverage("xx") == "none"


class TestAnnotateLanguage:
    def test_returns_tuple(self):
        result = annotate_language("Hello world")
        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_english_coverage(self):
        lang, coverage = annotate_language("This is English text.")
        assert lang == "en"
        assert coverage == "strong"

    def test_hindi_coverage(self):
        lang, coverage = annotate_language("यह हिन्दी में लिखा गया है।")
        assert lang == "hi"
        assert coverage == "strong"


class TestScriptRatio:
    def test_devanagari_ratio_high_for_hindi(self):
        ratio = _script_ratio("यह एक हिन्दी वाक्य है।", _DEVANAGARI_RE)
        assert ratio > 0.5

    def test_devanagari_ratio_zero_for_english(self):
        ratio = _script_ratio("This is English.", _DEVANAGARI_RE)
        assert ratio == 0.0

    def test_empty_string_returns_zero(self):
        ratio = _script_ratio("", _DEVANAGARI_RE)
        assert ratio == 0.0
