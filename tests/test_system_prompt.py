from startscore.agent import SYSTEM_PROMPT, build_system_prompt
from startscore.data_loader import load_data


def test_the_full_prompt_keeps_the_rules_and_the_startup_list():
    prompt = build_system_prompt(load_data())
    assert prompt.startswith(SYSTEM_PROMPT)
    assert "S001: NovaPay (fintech)" in prompt
