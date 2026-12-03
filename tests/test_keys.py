from assistant.keys import mask

FAKE = "sk-" + "ant-" + "x" * 40


def test_mask_hides_a_key_inside_text():
    out = mask("the key is " + FAKE + " ok")
    assert FAKE not in out
    assert "x" * 40 not in out
    assert out.startswith("the key is ")
    assert out.endswith(" ok")


def test_mask_hides_every_key():
    out = mask(FAKE + " and " + FAKE)
    assert "x" * 40 not in out


def test_mask_hides_a_key_glued_to_a_name():
    for prefix in ("ANTHROPIC_KEY_", "KEY=", "x_"):
        assert "x" * 40 not in mask(prefix + FAKE)


def test_mask_leaves_ordinary_text_alone():
    text = "run the tests in the playground"
    assert mask(text) == text


def test_mask_ignores_words_that_only_contain_sk():
    text = "risk-assessment-of-the-long-hyphenated-word"
    assert mask(text) == text
