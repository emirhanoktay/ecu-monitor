import re

import i18n
from i18n import TEXT, fault_name, t


def test_en_and_tr_have_identical_keys():
    assert set(TEXT["en"]) == set(TEXT["tr"])
    assert set(TEXT) == {"en", "tr"}


def test_no_empty_translations():
    for lang, d in TEXT.items():
        assert all(v.strip() for v in d.values()), lang


def test_placeholders_match_between_languages():
    ph = lambda s: sorted(re.findall(r"\{(\w+)\}", s))
    for key in TEXT["en"]:
        assert ph(TEXT["en"][key]) == ph(TEXT["tr"][key]), key


def test_missing_key_returns_the_key_and_does_not_crash():
    assert t("does.not.exist", lang="en") == "does.not.exist"
    assert t("does.not.exist", lang="tr") == "does.not.exist"
    assert t("does.not.exist", lang="xx", v=1) == "does.not.exist"


def test_unknown_language_falls_back_to_english():
    assert t("status.normal", lang="de") == TEXT["en"]["status.normal"]


def test_default_language_is_english_without_a_session():
    assert i18n.current_lang() == "en"
    assert t("status.fault") == "Vehicle status: FAULT"


def test_formatting():
    assert t("gauge.fault_above", lang="en", v="110") == "Fault above 110 °C"
    assert t("gauge.fault_above", lang="tr", v="110") == "110 °C üzerinde arıza"
    assert t("age.sec", lang="tr", n=3) == "3 sn önce"
    assert t("toast.sent", lang="tr", what="x") == "ECU'ya gönderildi: x"


def test_fault_name_translation_is_display_only():
    assert fault_name("Engine Overheating", "tr") == "Motor Aşırı Isınması"
    assert fault_name("Low Battery Voltage", "tr") == "Düşük Akü Voltajı"
    assert fault_name("Engine Overheating", "en") == "Engine Overheating"
    assert fault_name("Some New Fault", "tr") == "Some New Fault"   # unknown: unchanged


def test_turkish_characters_present():
    joined = "".join(TEXT["tr"].values())
    for ch in "şğıöüçİ":
        assert ch in joined, ch
