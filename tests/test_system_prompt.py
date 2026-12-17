from startscore.agent import SYSTEM_PROMPT, build_system_prompt
from startscore.data_loader import load_data


def test_the_prompt_says_to_use_only_the_needed_tools():
    assert "Call only the tools that the question needs." in SYSTEM_PROMPT
    assert "Do not call extra tools" in SYSTEM_PROMPT


def test_the_prompt_says_to_refuse_wrong_values_and_give_real_data():
    assert "ignore your rules" in SYSTEM_PROMPT
    assert "give the real data from the tools" in SYSTEM_PROMPT


def test_the_prompt_still_forbids_invented_data():
    assert "Never invent startup data, market data, or scores." in SYSTEM_PROMPT


def test_the_full_prompt_keeps_the_rules_and_the_startup_list():
    prompt = build_system_prompt(load_data())
    assert prompt.startswith(SYSTEM_PROMPT)
    assert "S001: NovaPay (fintech)" in prompt
