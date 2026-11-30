"""Inline styles shared by readable cells and local interactive outputs."""

from html import escape


INK = "#163048"
TEAL = "#076b64"
MUTED = "#405e73"
LINE = "#cfe1e8"
FONT = "system-ui, Arial, sans-serif"


def tutor_panel(content, *, tint="#f7fbfc"):
    return (
        '<div dir="rtl" lang="he" data-academy-panel="lesson" '
        f'style="text-align:start;font-family:{FONT};font-size:16px;line-height:1.75;color:{INK};'
        f'background:{tint};border:1px solid {LINE};border-radius:16px;'
        'padding:18px 22px;margin:6px 0;overflow-wrap:anywhere">'
        f'{content}</div>'
    )


def tutor_label(text):
    return (f'<span style="display:inline-block;background:#dff4ee;color:{TEAL};border-radius:20px;'
            f'padding:3px 11px;font-weight:700;font-size:.84em">{escape(text)}</span>')


def tutor_title(text, level=3):
    return (f'<h{level} style="font-family:{FONT};color:{INK};line-height:1.3;font-weight:750;'
            f'margin:7px 0 10px">{escape(text)}</h{level}>')


def tutor_table(headings, rows, *, raw=False):
    clean = str if raw else lambda value: escape(str(value))
    header = "".join(
        f'<th scope="col" style="background:#def1ef;color:#16493f;text-align:start;padding:9px 12px">{clean(heading)}</th>'
        for heading in headings
    )

    def body_row(index, values):
        background = "#fff" if index % 2 == 0 else "#eef7fa"
        return "<tr>" + "".join(
            f'<td dir="auto" style="background:{background};border-bottom:1px solid #dbe9ee;'
            f'padding:9px 12px;vertical-align:top">{clean(value)}</td>' for value in values
        ) + "</tr>"

    return ('<div style="overflow:auto;margin:10px 0;border:1px solid #cfe1e8;border-radius:12px">'
            '<table style="border-collapse:collapse;width:100%;margin:0;text-align:start">'
            f'<thead><tr>{header}</tr></thead><tbody>'
            + "".join(body_row(index, values) for index, values in enumerate(rows)) + "</tbody></table></div>")


def tutor_code_style():
    return (
        'text-align:left;overflow:auto;background:#f0f6ff;color:#172b45;'
        'border:1px solid #cddff5;border-left:4px solid #4874bb;border-radius:12px;'
        'padding:14px;margin:8px 0;line-height:1.7;font-size:13px'
    )
