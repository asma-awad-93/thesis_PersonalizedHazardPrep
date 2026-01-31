from typing import Optional
from nicegui import ui
from survey.db import score_of


# --- gather answers -> [(q_id, answer_int, answer_text), ...]
def gather(block: dict[str, ui.radio], options: list[str], high_on_left: bool = True):
    out = []
    for q_id, radio in block.items():
        label = radio.value  # NiceGUI radio.value yields the chosen label
        score = score_of(label, options, high_on_left=high_on_left)
        out.append((q_id, score, label))
    return out


def gather_single(
    q_id: str,
    radio: ui.radio,
    options: list[str],
    label_other: Optional[str] = None,
    value_other: Optional[ui.input] = None,
):
    label = radio.value  # NiceGUI radio.value yields the chosen label
    score = score_of(label, options, high_on_left=True)
    if label_other != None and label == label_other:
        label = value_other.value
    return [(q_id, score, label)]


# --- gather answers -> [(q_id, answer_int, answer_text), ...]
def gather_checkbox_group(
    q_id: str,
    block: dict[str, ui.checkbox],
    label_other: Optional[str] = None,
    value_other: Optional[ui.input] = None,
):
    out = []
    statement_counter = 0
    for statement, check in block.items():
        if check.value:
            label = statement
            if label_other != None and label == label_other:
                label = value_other.value
            out.append((q_id, statement_counter, label))
        statement_counter += 1
    return out
