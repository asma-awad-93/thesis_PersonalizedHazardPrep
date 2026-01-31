# survey/ui_helpers.py
from contextlib import contextmanager
from typing import Optional, Dict, List, Tuple
from fastapi import HTTPException
from nicegui import ui
from nicegui.elements.checkbox import Checkbox
from nicegui.elements.input import Input
from nicegui.elements.radio import Radio

from survey.db import get_db, get_expected_level, get_expected_page
import survey.config as config

# ---------- Shared style tokens ----------
LABEL_CLS = "text-[15px] md:text-base font-medium"
# CARD_CLS = 'w-full min-w-0 bg-white rounded-lg border border-gray-100 shadow-sm p-3 md:p-4'
CARD_CLS = (
    "w-full min-w-0 bg-white rounded-xl border border-gray-200 shadow-sm p-5 md:p-10"
)


def err_label(text="This question is required."):
    return ui.label(text).classes("text-red-600 text-sm mt-1").style("display:none;")


def scroll_to(qid: str):
    ui.run_javascript(
        f"""
        const el = document.querySelector('[data-qid="{qid}"]');
        if (el) el.scrollIntoView({{behavior: "smooth", block: "center"}});
    """
    )


def validate_user(app):
    required_params = config.REQUIRED_PARAMS.replace(" ", "").split(",")
    for param in required_params:
        if param not in app.storage.browser:
            raise HTTPException(403, f"Missing {param}")


def progress_reroute(pid, current_page, current_level=0):
    db = get_db(config.DATABASE_PATH)
    expected_level = 0
    expected_page = get_expected_page(db, pid)

    # Avoid re-routing if we are on the correct page already
    if expected_page == 2:
        if config.ONE_LEVEL:
            expected_level = 4
        else:
            expected_level = get_expected_level(db, pid)

    print(
        f"rerouting for pid {pid}, cp {current_page} vs expected {expected_page}, cl {current_level} vs expected {expected_level}"
    )
    if expected_page == current_page and expected_level == current_level:
        return expected_page, expected_level

    # Re-route correctly
    if expected_page == 0:
        ui.navigate.to("/consent")
    if expected_page == 1:
        ui.navigate.to("/prestudy")
    if expected_page == 2 and config.ONE_LEVEL:
        ui.navigate.to("/level4")
    if expected_page == 2 and expected_level == 1:
        ui.navigate.to("/level1")
    if expected_page == 2 and expected_level == 2:
        ui.navigate.to("/level2")
    if expected_page == 2 and expected_level == 3:
        ui.navigate.to("/level3")
    if expected_page == 2 and expected_level == 4:
        ui.navigate.to("/level4")
    if expected_page == 3:
        ui.navigate.to("/results")
    if expected_page == 4:
        ui.navigate.to("/poststudy")
    if expected_page == 5:
        ui.navigate.to("/debrief")
    if expected_page == 6:
        ui.navigate.to("/thanks")
    return expected_page, expected_level


def add_other_input(inp: Input, qid: str, *, message: str = "Please specify"):
    """Attach standard error UX to an 'Other' input.
    - adds data-qid for scroll target
    - creates an error label below the input
    - hides error on typing
    - binds error visibility to input visibility
    Returns: the error label element.
    """
    inp.props(f'data-qid="{qid}"')
    lbl = err_label(message)
    lbl.bind_visibility_from(inp, "visible")  # hide error if input is hidden
    inp.on_value_change(lambda e: lbl.style("display:none;"))
    return lbl


# ---------- Card & subsection ----------
@contextmanager
def group_card(
    title: str, subtitle: Optional[str] = None, icon: Optional[str] = "sym_o_topic"
):
    """Full-width, light card with title and optional subtitle."""
    with ui.card().classes(CARD_CLS):
        with ui.column().classes("gap-1"):
            with ui.row().classes("items-center gap-2"):
                if icon:
                    ui.icon(icon).classes("text-xl md:text-2xl")
                ui.label(title).classes(
                    "text-xl md:text-2xl font-semibold tracking-tight"
                )
            if subtitle:
                ui.label(subtitle).classes("text-sm text-gray-500")
        with ui.column().classes("gap-4 w-full"):
            yield


def subsection(title: str):
    """A simple subsection header inside a card."""
    ui.separator().classes("my-4")
    ui.label(title).classes("text-lg md:text-xl font-semibold")


# ---------- Radios ----------
def radio_group(
    label: str,
    options: List[str],
    *,
    value: Optional[str] = None,
    inline: bool = False,
    grid_cols: Tuple[int, int, int] = (1, 2, 3),
    grid_class_prefix: str = "radio-grid",  # used to hook theme CSS for alignment
    qid: Optional[str] = None,
    required_text: str = "Please select an option.",
):
    field = ui.column().classes("gap-2")
    with field:
        ui.label(label).classes(LABEL_CLS)
        if qid:
            err = err_label(required_text)
        r = ui.radio(options, value=value)
        if inline:
            r.props("inline").classes("flex flex-wrap gap-3")
        else:
            base, md, lg = grid_cols
            r.classes(
                f"{grid_class_prefix} grid grid-cols-{base} md:grid-cols-{md} lg:grid-cols-{lg} gap-x-6 gap-y-2"
            )
    if qid:
        field.props(f'data-qid="{qid}"')
        # auto-hide when user changes value
        r.on_value_change(lambda e: err.style("display:none;"))
        return r, err
    return r


# ---------- Checkboxes ----------
def checkbox_group(
    label: str,
    options: List[str],
    show_other_text_for: Optional[str] = None,
    qid: Optional[str] = None,
    required_text: str = "Please select at least one option.",
):
    """Checkbox list with optional 'Other' text field that appears when selected."""
    field = ui.column().classes("gap-1")
    with field:
        ui.label(label).classes(f"mt-1 {LABEL_CLS}")
        if qid:
            err = err_label(required_text)
        checks: Dict[str, Checkbox] = {}
        other_input: Optional[Input] = None
        with ui.column().classes("gap-1"):
            for opt in options:
                checks[opt] = ui.checkbox(opt).classes("q-mb-none q-mt-none")
            if show_other_text_for and show_other_text_for in checks:
                other_input = (
                    ui.input("Please specify")
                    .classes("min-w-[16rem]")
                    .bind_visibility_from(checks[show_other_text_for], "value")
                )
    if qid:
        field.props(f'data-qid="{qid}"')
        # auto-hide on any checkbox change or other_input typing
        for cb in checks.values():
            cb.on_value_change(lambda e: err.style("display:none;"))
        if other_input:
            other_input.on_value_change(lambda e: err.style("display:none;"))
        return checks, other_input, err
    return checks, other_input


# ---------- Likert (single implementation) ----------
def likert_block(
    title: str,
    ids: List[str],
    statements: List[str],
    scale: List[str],
    required_text="Please choose a response.",
):
    with ui.column().classes("gap-0"):
        ui.label(title).classes("mt-1 text-[15px] md:text-base font-semibold")
        radios: Dict[str, Radio] = {}
        errs: Dict[str, any] = {}
        for i, s in enumerate(statements):
            qid = ids[i]
            row = ui.column().classes("gap-1 mt-3").props(f'data-qid="{qid}"')
            with row:
                ui.label(s).classes("leading-snug")
                err = err_label(required_text)
                r = ui.radio(scale).props("inline").classes("flex flex-wrap gap-3")
            r.on_value_change(lambda e, _err=err: _err.style("display:none;"))
            radios[qid] = r
            errs[qid] = err
    return radios, errs


# ---------- Checkbox Matrix (long headers + external tooltips) ----------
def matrix_checkbox_group(
    *,
    label: Optional[str] = None,  # overall label above the matrix
    row_label: str,
    options: List[str],
    columns: List[Tuple[str, str]],  # [(question_id, short column title), ...]
    other_label: Optional[str] = None,
    tooltips: Optional[List[Optional[str]]] = None,  # aligned to options by index
    required_text: str = "Please select at least one option.",
):
    """
    Responsive checkbox matrix with:
      - optional overall label,
      - shared option rows (with optional tooltips),
      - per-question columns (short titles),
      - automatic fallback to stacked checkbox groups on small screens (md:hidden).

    Returns:
        checks_by_question: {question_id: {option_label: Checkbox}}  # PRIMARY (matrix) set
        other_inputs_by_question: {question_id: Optional[Input]}     # PRIMARY (matrix) inputs
    Notes:
        - The small-screen fallback checkboxes/inputs are created too and
          bi-directionally bound to the matrix controls, so reading the PRIMARY
          set covers both layouts.
    """
    checks_by_question = {qid: {} for qid, _ in columns}
    other_inputs_by_question = {qid: None for qid, _ in columns}
    err_labels_by_qid: Dict[str, any] = {}

    with ui.column().classes("gap-2 w-full"):
        if label:
            ui.label(label).classes(LABEL_CLS)

        # simple, shared error row (visible on all sizes)
        with ui.row().classes("gap-6 mt-1 flex-wrap"):
            err = err_label(required_text)
            for qid, _ in columns:
                err_labels_by_qid[qid] = err

        # matrix grid (desktop enabled at md+, hidden on small by default)
        grid = (
            ui.element("div")
            .classes("md:!grid gap-x-6 gap-y-2 items-center w-full")
            .style("display:none;")
            .style(
                f"grid-template-columns: minmax(16rem,1fr) repeat({len(columns)}, minmax(14rem,1fr));"
            )
        )

        with grid:
            ui.label(row_label).classes("uppercase tracking-wide text-gray-500")
            for qid, col_title in columns:
                ui.label(col_title).classes(
                    "md:text-base font-medium text-center leading-snug whitespace-normal break-words"
                ).props(f'data-qid="{qid}"')

            for i, opt in enumerate(options):
                tip = (tooltips or [None] * len(options))[i] if tooltips else None
                with ui.row().classes("items-start gap-1"):
                    ui.label(opt).classes("text-[15px] leading-snug")
                    if tip:
                        with ui.icon("sym_o_info").classes("text-gray-500 mt-[2px]"):
                            ui.tooltip(tip)
                for qid, _ in columns:
                    cb = ui.checkbox("").props("dense").classes("mx-auto")
                    checks_by_question[qid][opt] = cb

        # “Other” inputs (desktop row)
        if other_label and other_label in options:
            with (
                ui.row().classes("gap-6 mt-1 flex-wrap md:!flex").style("display:none;")
            ):
                for qid, col_title in columns:
                    other_cb = checks_by_question[qid][other_label]
                    inp = (
                        ui.input(f"Please specify ({col_title})")
                        .classes("min-w-[16rem]")
                        .bind_visibility_from(other_cb, "value")
                    )
                    other_inputs_by_question[qid] = inp

        # mobile fallback (stacked)
        with ui.column().classes("md:!hidden gap-4"):
            for qid, col_title in columns:
                col = ui.column().classes("gap-1").props(f'data-qid="{qid}"')
                with col:
                    ui.label(col_title).classes(LABEL_CLS)
                    for opt in options:
                        cb = ui.checkbox(opt).classes("q-mb-none q-mt-none")
                        # bind both ways
                        cb.bind_value_from(
                            checks_by_question[qid][opt], "value"
                        ).bind_value_to(checks_by_question[qid][opt], "value")
                    if other_label and other_label in options:
                        other_cb_fallback = ui.checkbox(other_label).classes(
                            "q-mb-none q-mt-none"
                        )
                        other_cb_fallback.bind_value_from(
                            checks_by_question[qid][other_label], "value"
                        ).bind_value_to(checks_by_question[qid][other_label], "value")
                        if other_inputs_by_question[qid]:
                            ui.input("Please specify").classes(
                                "min-w-[16rem]"
                            ).bind_visibility_from(
                                other_cb_fallback, "value"
                            ).bind_value_from(
                                other_inputs_by_question[qid], "value"
                            ).bind_value_to(
                                other_inputs_by_question[qid], "value"
                            )

        # auto-hide those errors on any checkbox change
        for qid, opts in checks_by_question.items():
            for cb in opts.values():
                cb.on_value_change(
                    lambda e, lbl=err_labels_by_qid[qid]: lbl.style("display:none;")
                )
        for qid, inp in other_inputs_by_question.items():
            if inp:
                inp.on_value_change(
                    lambda e, lbl=err_labels_by_qid[qid]: lbl.style("display:none;")
                )

    return checks_by_question, other_inputs_by_question, err_labels_by_qid


def matrix_radio_group(
    *,
    label: Optional[str] = None,  # overall label above the matrix
    row_label: str,  # title for the first column (e.g., "Statement")
    ids: List[str],  # per-row question ids
    statements: List[str],  # per-row statement text (same length as ids)
    scale: List[str],  # column headers & radio options (Likert)
    required_text: str = "Please choose a response.",
):
    """
    Responsive radio matrix:
      - 'Matrix' grid (desktop / wide containers): statements as rows, scale as columns.
      - 'Stacked' fallback (narrow containers): one inline radio group per statement.

    CSS expectations (add in theme.py):
      - A container-query wrapper '.likert-cq' flips matrix<->stacked based on container width.
      - Optional: hide option labels in matrix on md+ for compact look.

    Returns:
        radios_by_qid: {qid: Radio}
        err_labels_by_qid: {qid: ui.element}  # each qid maps to the shared error label
    """
    assert len(ids) == len(statements), "ids and statements must be same length"

    radios_by_qid: Dict[str, Radio] = {}
    err_labels_by_qid: Dict[str, any] = {}

    with ui.column().classes("gap-2 w-full"):
        if label:
            ui.label(label).classes("mt-1 text-[15px] md:text-base font-semibold")

        # Shared error label (mapped per qid so your existing validation & scroll_to work)
        with ui.row().classes("gap-6 mt-1 flex-wrap"):
            shared_err = err_label(required_text)
            for qid in ids:
                err_labels_by_qid[qid] = shared_err

        # --- Container-query wrapper: CSS will swap matrix <-> stacked based on container width
        wrap = ui.element("div").classes("likert-cq w-full")

        with wrap:
            # ===== Matrix grid (wide) =====
            n_cols = len(scale)
            grid = (
                ui.element("div")
                .classes("likert-matrix grid gap-x-6 gap-y-2 items-center w-full")
                .style(
                    # 1 column for statement + N columns for options
                    f"grid-template-columns: minmax(16rem,1fr) repeat({n_cols}, minmax(6rem,1fr));"
                )
            )

            with grid:
                # Header row
                ui.label(row_label).classes("uppercase tracking-wide text-gray-500")
                for col_title in scale:
                    ui.label(col_title).classes(
                        "md:text-base font-medium text-center leading-snug whitespace-normal break-words"
                    )

                # Rows
                for qid, text in zip(ids, statements):
                    # Statement cell (col 1)
                    ui.label(text).classes("text-[15px] leading-snug").props(
                        f'data-qid="{qid}"'
                    )

                    # Radios spanning columns 2..N+1 within the matrix grid
                    r = ui.radio(scale).props("inline")
                    # Make the radio group itself a grid so each option sits under its header cell
                    r.classes("grid place-items-center")
                    r.style(
                        # place the group in matrix columns 2..(N+1)
                        f"grid-column: 2 / span {n_cols};"
                        # and distribute its inner options evenly as a grid
                        f"grid-template-columns: repeat({n_cols}, minmax(6rem,1fr));"
                        "gap: 0.25rem;"
                    )
                    # Hide the shared error as soon as a value is chosen
                    r.on_value_change(
                        lambda e, _qid=qid: err_labels_by_qid[_qid].style(
                            "display:none;"
                        )
                    )

                    radios_by_qid[qid] = r

            # ===== Stacked fallback (narrow) =====
            with ui.column().classes("likert-stack gap-4"):
                for qid, text in zip(ids, statements):
                    col = ui.column().classes("gap-1").props(f'data-qid="{qid}"')
                    with col:
                        ui.label(text).classes(LABEL_CLS)
                        r_fallback = (
                            ui.radio(scale)
                            .props("inline")
                            .classes("flex flex-wrap gap-3")
                        )
                        # keep both views in sync
                        r_fallback.bind_value_from(
                            radios_by_qid[qid], "value"
                        ).bind_value_to(radios_by_qid[qid], "value")
                        r_fallback.on_value_change(
                            lambda e, _qid=qid: err_labels_by_qid[_qid].style(
                                "display:none;"
                            )
                        )

    return radios_by_qid, err_labels_by_qid
