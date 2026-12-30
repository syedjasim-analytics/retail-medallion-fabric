# -*- coding: utf-8 -*-
"""Generate the hand-authored PBIR dashboard for sm_retail_gold.

Writes:
  report/sm_retail_gold_dashboard.pbip                     (already scaffolded)
  report/sm_retail_gold_dashboard.Report/definition.pbir   (live Fabric binding)
  report/sm_retail_gold_dashboard.Report/definition/report.json
  report/sm_retail_gold_dashboard.Report/definition/pages/pages.json
  report/sm_retail_gold_dashboard.Report/definition/pages/<page>/page.json
  report/sm_retail_gold_dashboard.Report/definition/pages/<page>/visuals/<v>/visual.json
  report/sm_retail_gold_dashboard.Report/StaticResources/RegisteredResources/executive_dark_theme.json

All files are written as UTF-8 WITHOUT BOM (Power BI Desktop requirement).
Run with:  python report/tools/build_pbip.py   (then validate the .pbip with powerbi-report-author)
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

REPORT_DIR = Path(__file__).resolve().parents[1]  # .../retail-medallion-fabric/report
PROJECT = REPORT_DIR / "sm_retail_gold_dashboard.Report"
THEME_SRC = REPORT_DIR / "executive_dark_theme.json"
REF_K201_THEME = None  # scaffold already ships its base theme

P1_ID = "9dca7db08e6c47e89bc0"  # scaffolded page id, kept
P2_ID = "b7e4c2a91f3d4e5a8c6b"

VIS_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.9.0/schema.json"
PAGE_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"
PAGES_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json"
REPORT_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json"
VERSION_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json"
DEFPROPS_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json"

PALETTE = {
    "bg": "#111113",
    "panel": "#1A1A1F",
    "panel_alt": "#1E1E24",
    "header": "#22222A",
    "border": "#2A2A33",
    "text": "#F4F4F5",
    "muted": "#A1A1AA",
    "gold": "#F2B134",
    "red": "#EF4444",
    "green": "#10B981",
    "neutral": "#71717A",
}


# --------------------------------------------------------------------------- #
# expression / literal helpers
# --------------------------------------------------------------------------- #
def lit_str(s):
    return {"expr": {"Literal": {"Value": "'" + str(s).replace("'", "''") + "'"}}}


def lit_num(x):
    return {"expr": {"Literal": {"Value": f"{x}D"}}}


def lit_int(x):
    return {"expr": {"Literal": {"Value": f"{x}L"}}}


def lit_bool(b):
    return {"expr": {"Literal": {"Value": "true" if b else "false"}}}


def solid(hex_color):
    return {"solid": {"color": lit_str(hex_color)}}


def cond_fill(entity, measure, cases, default_hex):
    """cases: list of (ComparisonKind, literal_value_string, hex_color)."""
    return {
        "solid": {
            "color": {
                "expr": {
                    "Conditional": {
                        "Cases": [
                            {
                                "Condition": {
                                    "Comparison": {
                                        "ComparisonKind": kind,
                                        "Left": {
                                            "Measure": {
                                                "Expression": {"SourceRef": {"Entity": entity}},
                                                "Property": measure,
                                            }
                                        },
                                        "Right": {"Literal": {"Value": value}},
                                    }
                                },
                                "Value": {"Literal": {"Value": f"'{color}'"}},
                            }
                            for kind, value, color in cases
                        ],
                        "DefaultValue": {"Literal": {"Value": f"'{default_hex}'"}},
                    }
                }
            }
        }
    }


def col_proj(entity, prop, active=None, display=None, native=None):
    p = {
        "field": {
            "Column": {
                "Expression": {"SourceRef": {"Entity": entity}},
                "Property": prop,
            }
        },
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": native or prop,
    }
    if display is not None:
        p["displayName"] = display
    if active is not None:
        p["active"] = active
    return p


def meas_proj(entity, prop, display=None, native=None):
    p = {
        "field": {
            "Measure": {
                "Expression": {"SourceRef": {"Entity": entity}},
                "Property": prop,
            }
        },
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": native or prop,
    }
    if display is not None:
        p["displayName"] = display
    return p


def position(x, y, w, h, tab=None):
    return {"x": x, "y": y, "z": (tab or 0) * 1000, "width": w, "height": h, "tabOrder": tab or 0}


# --------------------------------------------------------------------------- #
# container formatting (visualContainerObjects)
# --------------------------------------------------------------------------- #
def vco(*, title=None, title_color=PALETTE["text"], title_size=11,
        title_font="'Segoe UI Semibold'", show_title=None, title_show=None,
        bg=True, bg_color=PALETTE["panel"], border=True,
        border_color=PALETTE["border"], border_width=1, radius=8,
        padding=(8, 8, 10, 10), alt=None, tooltip=False,
        style_preset=None, title_bg=None):
    if show_title is None:
        show_title = title is not None
    if title_show is None:
        title_show = show_title
    v = {}
    v["title"] = [{
        "properties": {
            "show": lit_bool(title_show),
            "text": lit_str(title if title is not None else ""),
            "fontSize": lit_num(title_size),
            "fontColor": solid(title_color),
            "fontFamily": lit_str(title_font),
            "bold": lit_bool(False),
            "titleWrap": lit_bool(True),
        }
    }]
    if title_bg:
        v["title"][0]["properties"]["background"] = solid(title_bg)
    v["background"] = [{
        "properties": {
            "show": lit_bool(bg),
            "color": solid(bg_color),
            "transparency": lit_num(0),
        }
    }]
    v["border"] = [{
        "properties": {
            "show": lit_bool(border),
            "color": solid(border_color),
            "radius": lit_num(radius),
            "width": lit_num(border_width),
        }
    }]
    v["visualHeader"] = [{"properties": {"show": lit_bool(False)}}]
    top, bottom, left, right = padding
    v["padding"] = [{
        "properties": {
            "top": lit_num(top),
            "bottom": lit_num(bottom),
            "left": lit_num(left),
            "right": lit_num(right),
        }
    }]
    if alt:
        v["general"] = [{"properties": {"altText": lit_str(alt)}}]
    if tooltip:
        v["visualTooltip"] = [{"properties": {"show": lit_bool(True)}}]
    if style_preset:
        v["stylePreset"] = [{"properties": {"name": lit_str(style_preset)}}]
    return v


# --------------------------------------------------------------------------- #
# ids
# --------------------------------------------------------------------------- #
def _md5(key):
    return hashlib.md5(key.encode("utf-8")).hexdigest()


def vid(key):
    return _md5("visual:" + key)[:20]


def fid(key):
    return _md5("filter:" + key)[:20]


# --------------------------------------------------------------------------- #
# visual builders
# --------------------------------------------------------------------------- #
def textbox(key, pos, *, paragraphs, alt=None, chrome="none",
            bg_color=PALETTE["panel"], border_color=PALETTE["border"],
            border_width=1, radius=8, padding=(0, 0, 0, 0)):
    if chrome == "none":
        vco_obj = {
            "title": [{"properties": {"show": lit_bool(False)}}],
            "background": [{"properties": {"show": lit_bool(False)}}],
            "border": [{"properties": {"show": lit_bool(False)}}],
            "dropShadow": [{"properties": {"show": lit_bool(False)}}],
        }
    else:  # "card"
        top, bottom, left, right = padding
        vco_obj = {
            "title": [{"properties": {"show": lit_bool(False)}}],
            "background": [{
                "properties": {
                    "show": lit_bool(True),
                    "color": solid(bg_color),
                    "transparency": lit_num(0),
                }
            }],
            "border": [{
                "properties": {
                    "show": lit_bool(True),
                    "color": solid(border_color),
                    "radius": lit_num(radius),
                    "width": lit_num(border_width),
                }
            }],
            "dropShadow": [{"properties": {"show": lit_bool(False)}}],
            "visualHeader": [{"properties": {"show": lit_bool(False)}}],
            "padding": [{
                "properties": {
                    "top": lit_num(top),
                    "bottom": lit_num(bottom),
                    "left": lit_num(left),
                    "right": lit_num(right),
                }
            }],
        }
    if alt:
        vco_obj["general"] = [{"properties": {"altText": lit_str(alt)}}]
    return {
        "$schema": VIS_SCHEMA,
        "name": vid(key),
        "position": pos,
        "visual": {
            "visualType": "textbox",
            "objects": {"general": [{"properties": {"paragraphs": paragraphs}}]},
            "visualContainerObjects": vco_obj,
            "drillFilterOtherVisuals": True,
        },
    }


def run(text, size="10pt", color=PALETTE["text"], family="Segoe UI"):
    return {
        "value": text,
        "textStyle": {"fontFamily": family, "fontSize": size, "color": color},
    }


def para(runs, align="left"):
    return {"textRuns": runs, "horizontalTextAlignment": align}


def card_visual(key, pos, *, measure, title, color=PALETTE["text"],
                units=None, precision=None, alt=None, title_color=PALETTE["muted"]):
    value_props = {
        "fontSize": lit_num(28),
        "bold": lit_bool(True),
        "fontColor": solid(color),
        "fontFamily": lit_str("Segoe UI Semibold"),
        "horizontalAlignment": lit_str("Left"),
    }
    if units is not None:
        value_props["labelDisplayUnits"] = lit_num(units)
    if precision is not None:
        value_props["labelPrecision"] = lit_int(precision)
    vco_obj = vco(
        title=title, title_color=title_color, title_size=10,
        title_font="'Segoe UI'", title_show=True,
        padding=(8, 6, 10, 10), alt=alt, tooltip=False,
    )
    vco_obj["spacing"] = [{
        "properties": {
            "customizeSpacing": lit_bool(True),
            "verticalSpacing": lit_num(2),
        },
        "selector": {"id": "default"},
    }]
    return {
        "$schema": VIS_SCHEMA,
        "name": vid(key),
        "position": pos,
        "visual": {
            "visualType": "cardVisual",
            "query": {
                "queryState": {
                    "Data": {"projections": [meas_proj("fact_sales", measure)]}
                }
            },
            "objects": {
                "value": [{"properties": value_props, "selector": {"id": "default"}}],
                "label": [{
                    "properties": {"show": lit_bool(False)},
                    "selector": {"id": "default"},
                }],
                "padding": [{
                    "properties": {"paddingUniform": lit_num(4)},
                    "selector": {"id": "default"},
                }],
                "layout": [{
                    "properties": {"paddingUniform": lit_num(0)},
                    "selector": {"id": "default"},
                }],
            },
            "visualContainerObjects": vco_obj,
            "drillFilterOtherVisuals": True,
        },
    }


def slicer_visual(key, pos, *, entity, column, label, display, alt=None):
    vco_obj = vco(
        title="", title_show=False, padding=(8, 8, 10, 10), alt=alt,
    )
    return {
        "$schema": VIS_SCHEMA,
        "name": vid(key),
        "position": pos,
        "visual": {
            "visualType": "slicer",
            "query": {
                "queryState": {
                    "Values": {
                        "projections": [
                            col_proj(entity, column, active=True, display=display)
                        ]
                    }
                }
            },
            "objects": {
                "data": [{
                    "properties": {"mode": lit_str("Dropdown")}
                }],
                "header": [{
                    "properties": {
                        "show": lit_bool(True),
                        "text": lit_str(label),
                        "fontFamily": lit_str("Segoe UI Semibold"),
                        "textSize": lit_num(9),
                        "fontColor": solid(PALETTE["muted"]),
                        "showRestatement": lit_bool(False),
                    }
                }],
                "selection": [{
                    "properties": {"selectAllCheckboxEnabled": lit_bool(False)}
                }],
                "items": [{
                    "properties": {
                        "fontFamily": lit_str("Segoe UI"),
                        "textSize": lit_num(10),
                        "fontColor": solid(PALETTE["text"]),
                    }
                }],
                "dropdown": [{
                    "properties": {
                        "borderColor": solid(PALETTE["border"]),
                        "borderRadius": lit_int(4),
                        "iconColor": solid(PALETTE["muted"]),
                    }
                }],
            },
            "visualContainerObjects": vco_obj,
            "drillFilterOtherVisuals": True,
        },
    }


def axis_chart(key, kind, pos, *, cat, measure, title, sort_dir,
               cases, default_color, alt=None):
    """kind: 'barChart' | 'columnChart'."""
    vco_obj = vco(
        title=title, title_color=PALETTE["text"], title_size=11,
        padding=(6, 6, 10, 12), alt=alt, tooltip=True,
    )
    return {
        "$schema": VIS_SCHEMA,
        "name": vid(key),
        "position": pos,
        "visual": {
            "visualType": kind,
            "query": {
                "queryState": {
                    "Category": {"projections": [cat]},
                    "Y": {"projections": [meas_proj("fact_sales", measure)]},
                },
                "sortDefinition": {
                    "sort": [{
                        "field": {
                            "Measure": {
                                "Expression": {"SourceRef": {"Entity": "fact_sales"}},
                                "Property": measure,
                            }
                        },
                        "direction": sort_dir,
                    }],
                    "isDefaultSort": True,
                },
            },
            "objects": {
                "categoryAxis": [{
                    "properties": {
                        "show": lit_bool(True),
                        "fontFamily": lit_str("Segoe UI"),
                        "fontSize": lit_num(9),
                        "labelColor": solid(PALETTE["muted"]),
                        "showAxisTitle": lit_bool(False),
                        "gridlineShow": lit_bool(False),
                    }
                }],
                "valueAxis": [{
                    "properties": {
                        "show": lit_bool(True),
                        "fontFamily": lit_str("Segoe UI"),
                        "fontSize": lit_num(8),
                        "labelColor": solid(PALETTE["muted"]),
                        "showAxisTitle": lit_bool(False),
                        "gridlineShow": lit_bool(True),
                        "gridlineColor": solid(PALETTE["border"]),
                        "gridlineThickness": lit_num(1),
                        "gridlineStyle": lit_str("solid"),
                    }
                }],
                "legend": [{"properties": {"show": lit_bool(False)}}],
                "dataPoint": [{
                    "properties": {
                        "fill": cond_fill("fact_sales", measure, cases, default_color)
                    },
                    "selector": {
                        "data": [{"dataViewWildcard": {"matchingOption": 1}}]
                    },
                }],
                "labels": [{
                    "properties": {
                        "show": lit_bool(True),
                        "fontFamily": lit_str("Segoe UI"),
                        "fontSize": lit_num(9),
                        "color": solid(PALETTE["text"]),
                    }
                }],
            },
            "visualContainerObjects": vco_obj,
            "drillFilterOtherVisuals": True,
        },
    }


def line_chart(key, pos, *, alt=None):
    series = [
        ("Total Sales", PALETTE["gold"]),
        ("Total Profit", PALETTE["green"]),
    ]
    vco_obj = vco(
        title="Sales vs Profit by Year-Month", title_color=PALETTE["text"],
        title_size=11, padding=(6, 6, 10, 12), alt=alt, tooltip=True,
    )
    return {
        "$schema": VIS_SCHEMA,
        "name": vid(key),
        "position": pos,
        "visual": {
            "visualType": "lineChart",
            "query": {
                "queryState": {
                    "Category": {
                        "projections": [
                            col_proj("dim_date", "year_month", active=True,
                                     display="Month", native="year_month")
                        ]
                    },
                    "Y": {
                        "projections": [
                            meas_proj("fact_sales", "Total Sales"),
                            meas_proj("fact_sales", "Total Profit"),
                        ]
                    },
                },
                "sortDefinition": {
                    "sort": [{
                        "field": {
                            "Column": {
                                "Expression": {"SourceRef": {"Entity": "dim_date"}},
                                "Property": "year_month",
                            }
                        },
                        "direction": "Ascending",
                    }],
                    "isDefaultSort": True,
                },
            },
            "objects": {
                "legend": [{
                    "properties": {
                        "show": lit_bool(True),
                        "position": lit_str("TopCenter"),
                        "showTitle": lit_bool(False),
                        "fontFamily": lit_str("Segoe UI"),
                        "fontSize": lit_num(8),
                        "labelColor": solid(PALETTE["muted"]),
                    }
                }],
                "labels": [{"properties": {"show": lit_bool(False)}}],
                "dataPoint": [
                    {
                        "properties": {"fill": solid(color)},
                        "selector": {"metadata": f"fact_sales.{name}"},
                    }
                    for name, color in series
                ],
                "lineStyles": [
                    {
                        "properties": {
                            "strokeShow": lit_bool(True),
                            "strokeWidth": lit_num(2.5),
                            "strokeColor": solid(color),
                            "showMarker": lit_bool(False),
                            "lineChartType": lit_str("linear"),
                        },
                        "selector": {"metadata": f"fact_sales.{name}"},
                    }
                    for name, color in series
                ],
                "categoryAxis": [{
                    "properties": {
                        "show": lit_bool(True),
                        "fontFamily": lit_str("Segoe UI"),
                        "fontSize": lit_num(8),
                        "labelColor": solid(PALETTE["muted"]),
                        "showAxisTitle": lit_bool(False),
                        "gridlineShow": lit_bool(False),
                    }
                }],
                "valueAxis": [{
                    "properties": {
                        "show": lit_bool(True),
                        "fontFamily": lit_str("Segoe UI"),
                        "fontSize": lit_num(8),
                        "labelColor": solid(PALETTE["muted"]),
                        "showAxisTitle": lit_bool(False),
                        "gridlineShow": lit_bool(True),
                        "gridlineColor": solid(PALETTE["border"]),
                        "gridlineThickness": lit_num(1),
                        "gridlineStyle": lit_str("solid"),
                        "labelDisplayUnits": lit_num(1000),
                    }
                }],
            },
            "visualContainerObjects": vco_obj,
            "drillFilterOtherVisuals": True,
        },
    }


def scatter_chart(key, pos, *, alt=None):
    vco_obj = vco(
        title="Avg Discount vs Profit", title_color=PALETTE["text"],
        title_size=11, padding=(6, 6, 10, 12), alt=alt, tooltip=True,
    )
    return {
        "$schema": VIS_SCHEMA,
        "name": vid(key),
        "position": pos,
        "visual": {
            "visualType": "scatterChart",
            "query": {
                "queryState": {
                    "Category": {
                        "projections": [
                            col_proj("dim_product", "sub_category", active=True)
                        ]
                    },
                    "Series": {
                        "projections": [
                            col_proj("dim_product", "category", active=True)
                        ]
                    },
                    "X": {
                        "projections": [
                            dict(meas_proj("fact_sales", "Avg Discount"), active=True)
                        ]
                    },
                    "Y": {"projections": [meas_proj("fact_sales", "Total Profit")]},
                    "Size": {"projections": [meas_proj("fact_sales", "Total Sales")]},
                    "Tooltips": {
                        "projections": [
                            meas_proj("fact_sales", "Loss Orders"),
                            meas_proj("fact_sales", "Total Sales"),
                        ]
                    },
                }
            },
            "objects": {
                "legend": [{
                    "properties": {
                        "show": lit_bool(True),
                        "position": lit_str("TopCenter"),
                        "showTitle": lit_bool(False),
                        "fontFamily": lit_str("Segoe UI"),
                        "fontSize": lit_num(8),
                        "labelColor": solid(PALETTE["muted"]),
                    }
                }],
                "bubbles": [{
                    "properties": {
                        "bubbleSize": lit_int(20),
                        "markerRangeType": lit_str("magnitude"),
                    }
                }],
                "markers": [{
                    "properties": {
                        "borderShow": lit_bool(True),
                        "borderWidth": lit_num(1),
                        "borderColorMatchFill": lit_bool(False),
                        "borderColor": solid(PALETTE["bg"]),
                    }
                }],
                "categoryLabels": [{
                    "properties": {
                        "show": lit_bool(False),
                        "fontFamily": lit_str("Segoe UI"),
                        "fontSize": lit_num(8),
                        "color": solid(PALETTE["text"]),
                    }
                }],
                "categoryAxis": [{
                    "properties": {
                        "show": lit_bool(True),
                        "start": lit_num(0),
                        "end": lit_num(0.35),
                        "fontFamily": lit_str("Segoe UI"),
                        "fontSize": lit_num(8),
                        "labelColor": solid(PALETTE["muted"]),
                        "showAxisTitle": lit_bool(True),
                        "titleText": lit_str("Avg Discount"),
                        "titleFontSize": lit_num(8),
                        "titleColor": solid(PALETTE["muted"]),
                        "gridlineShow": lit_bool(True),
                        "gridlineColor": solid(PALETTE["border"]),
                        "treatNullsAsZero": lit_bool(False),
                    }
                }],
                "valueAxis": [{
                    "properties": {
                        "show": lit_bool(True),
                        "start": lit_num(-25000),
                        "end": lit_num(25000),
                        "fontFamily": lit_str("Segoe UI"),
                        "fontSize": lit_num(8),
                        "labelColor": solid(PALETTE["muted"]),
                        "showAxisTitle": lit_bool(True),
                        "titleText": lit_str("Total Profit"),
                        "titleFontSize": lit_num(8),
                        "titleColor": solid(PALETTE["muted"]),
                        "gridlineShow": lit_bool(True),
                        "gridlineColor": solid(PALETTE["border"]),
                        "labelDisplayUnits": lit_num(1000),
                        "treatNullsAsZero": lit_bool(False),
                    }
                }],
                "y1AxisReferenceLine": [{
                    "properties": {
                        "show": lit_bool(True),
                        "value": lit_num(0),
                        "lineColor": solid(PALETTE["muted"]),
                        "style": lit_str("dashed"),
                        "width": lit_num(1),
                        "transparency": lit_num(0),
                    }
                }],
            },
            "visualContainerObjects": vco_obj,
            "drillFilterOtherVisuals": True,
        },
    }


def matrix_visual(key, pos, *, alt=None):
    vco_obj = vco(
        title="Category \u2192 Sub-Category Profitability",
        title_color=PALETTE["text"], title_size=11,
        padding=(6, 6, 10, 12), alt=alt, tooltip=True,
        style_preset="None",
    )
    rows = [
        col_proj("dim_product", "category", active=True, display="Category"),
        col_proj("dim_product", "sub_category", active=True,
                 display="Sub-Category"),
    ]
    values = [
        meas_proj("fact_sales", "Total Sales", display="Total Sales"),
        meas_proj("fact_sales", "Total Profit", display="Total Profit"),
        meas_proj("fact_sales", "Profit Margin %", display="Margin %"),
        meas_proj("fact_sales", "Loss Orders", display="Loss Orders"),
    ]
    cf_point = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}
    values_objs = [
        {
            "properties": {
                "fontFamily": lit_str("Segoe UI"),
                "fontSize": lit_num(9),
                "fontColor": solid(PALETTE["text"]),
                "backColor": solid(PALETTE["panel"]),
                "backColorPrimary": solid(PALETTE["panel"]),
                "backColorSecondary": solid(PALETTE["panel_alt"]),
                "fontColorPrimary": solid(PALETTE["text"]),
                "fontColorSecondary": solid(PALETTE["text"]),
            }
        },
        {
            "properties": {
                "fontColor": cond_fill(
                    "fact_sales", "Total Profit",
                    [(3, "0D", PALETTE["red"]), (2, "0D", PALETTE["text"])],
                    PALETTE["text"],
                )
            },
            "selector": dict(cf_point, metadata="fact_sales.Total Profit"),
        },
        {
            "properties": {
                "fontColor": cond_fill(
                    "fact_sales", "Loss Orders",
                    [(2, "300D", PALETTE["red"]), (3, "300D", PALETTE["text"])],
                    PALETTE["text"],
                )
            },
            "selector": dict(cf_point, metadata="fact_sales.Loss Orders"),
        },
    ]
    col_fmt = []
    for m, precision in [
        ("Total Sales", 0), ("Total Profit", 0),
        ("Profit Margin %", 2), ("Loss Orders", 0),
    ]:
        col_fmt.append({
            "properties": {
                "labelDisplayUnits": lit_num(0),
                "labelPrecision": lit_int(precision),
                "alignment": lit_str("Right"),
                "styleHeader": lit_bool(True),
                "styleValues": lit_bool(True),
                "styleSubtotals": lit_bool(True),
                "styleTotal": lit_bool(True),
            },
            "selector": {"metadata": f"fact_sales.{m}"},
        })
    return {
        "$schema": VIS_SCHEMA,
        "name": vid(key),
        "position": pos,
        "visual": {
            "visualType": "pivotTable",
            "query": {
                "queryState": {
                    "Rows": {"projections": rows},
                    "Values": {"projections": values},
                }
            },
            "expansionStates": [{
                "roles": ["Rows"],
                "levels": [
                    {
                        "queryRefs": ["dim_product.category"],
                        "identityKeys": [{
                            "Column": {
                                "Expression": {"SourceRef": {"Entity": "dim_product"}},
                                "Property": "category",
                            }
                        }],
                        "isPinned": True,
                    },
                    {
                        "queryRefs": ["dim_product.sub_category"],
                        "identityKeys": [{
                            "Column": {
                                "Expression": {"SourceRef": {"Entity": "dim_product"}},
                                "Property": "sub_category",
                            }
                        }],
                        "isCollapsed": True,
                        "isPinned": True,
                    },
                ],
                "root": {},
            }],
            "objects": {
                "grid": [{
                    "properties": {
                        "gridHorizontal": lit_bool(True),
                        "gridHorizontalColor": solid(PALETTE["border"]),
                        "gridHorizontalWeight": lit_num(1),
                        "gridVertical": lit_bool(False),
                        "gridVerticalColor": solid(PALETTE["border"]),
                        "gridVerticalWeight": lit_num(1),
                        "rowPadding": lit_num(3),
                    }
                }],
                "columnHeaders": [{
                    "properties": {
                        "fontColor": solid(PALETTE["text"]),
                        "backColor": solid(PALETTE["header"]),
                        "fontFamily": lit_str("Segoe UI Semibold"),
                        "fontSize": lit_num(9),
                        "wordWrap": lit_bool(False),
                        "autoSizeColumnWidth": lit_bool(True),
                        "columnAdjustment": lit_str("growToFit"),
                    }
                }],
                "rowHeaders": [{
                    "properties": {
                        "fontColor": solid(PALETTE["text"]),
                        "backColor": solid(PALETTE["panel"]),
                        "fontFamily": lit_str("Segoe UI"),
                        "fontSize": lit_num(9),
                        "stepped": lit_bool(True),
                        "wordWrap": lit_bool(True),
                        "showExpandCollapseButtons": lit_bool(True),
                        "expandCollapseButtonsColor": solid(PALETTE["muted"]),
                    }
                }],
                "values": values_objs,
                "subTotals": [
                    {
                        "properties": {
                            "rowSubtotals": lit_bool(True),
                            "columnSubtotals": lit_bool(True),
                            "rowSubtotalsPosition": lit_str("Bottom"),
                        }
                    },
                    {
                        "properties": {
                            "bold": lit_bool(True),
                            "fontColor": solid(PALETTE["text"]),
                            "backColor": solid(PALETTE["header"]),
                        },
                        "selector": {"id": "Row"},
                    },
                ],
                "rowTotal": [{
                    "properties": {
                        "bold": lit_bool(True),
                        "fontColor": solid(PALETTE["text"]),
                        "backColor": solid(PALETTE["header"]),
                    }
                }],
                "columnTotal": [{
                    "properties": {
                        "bold": lit_bool(True),
                        "fontColor": solid(PALETTE["text"]),
                        "backColor": solid(PALETTE["header"]),
                    }
                }],
                "columnFormatting": col_fmt,
            },
            "visualContainerObjects": vco_obj,
            "drillFilterOtherVisuals": True,
        },
    }


def table_visual(key, pos, *, alt=None):
    vco_obj = vco(
        title="Top 10 Loss-Making Products", title_color=PALETTE["text"],
        title_size=11, padding=(6, 6, 10, 10), alt=alt, tooltip=True,
        style_preset="None",
    )
    values = [
        col_proj("dim_product", "product_name", display="Product"),
        col_proj("dim_product", "category", display="Category"),
        col_proj("dim_product", "sub_category", display="Sub-Category"),
        meas_proj("fact_sales", "Total Sales", display="Sales"),
        meas_proj("fact_sales", "Total Profit", display="Profit"),
        meas_proj("fact_sales", "Avg Discount", display="Avg Disc."),
        meas_proj("fact_sales", "Loss Orders", display="Loss Orders"),
    ]
    widths = [
        ("dim_product.product_name", 268),
        ("dim_product.category", 84),
        ("dim_product.sub_category", 86),
        ("fact_sales.Total Sales", 70),
        ("fact_sales.Total Profit", 76),
        ("fact_sales.Avg Discount", 80),
        ("fact_sales.Loss Orders", 68),
    ]
    cf_point = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}
    col_fmt = []
    for m, precision in [
        ("Total Sales", 0), ("Total Profit", 0),
        ("Avg Discount", 2), ("Loss Orders", 0),
    ]:
        col_fmt.append({
            "properties": {
                "labelDisplayUnits": lit_num(0),
                "labelPrecision": lit_int(precision),
                "alignment": lit_str("Right"),
                "styleHeader": lit_bool(True),
                "styleValues": lit_bool(True),
            },
            "selector": {"metadata": f"fact_sales.{m}"},
        })
    filters = [
        {
            "name": fid("p2_table_profit_lt_zero"),
            "displayName": "Total Profit < 0",
            "field": {
                "Measure": {
                    "Expression": {"SourceRef": {"Entity": "fact_sales"}},
                    "Property": "Total Profit",
                }
            },
            "type": "Advanced",
            "filter": {
                "Version": 2,
                "From": [{"Name": "f", "Entity": "fact_sales", "Type": 0}],
                "Where": [{
                    "Condition": {
                        "Comparison": {
                            "ComparisonKind": 3,
                            "Left": {
                                "Measure": {
                                    "Expression": {"SourceRef": {"Source": "f"}},
                                    "Property": "Total Profit",
                                }
                            },
                            "Right": {"Literal": {"Value": "0D"}},
                        }
                    }
                }],
            },
            "howCreated": "User",
        },
        topn_filter("p2_table_topn_bottom10", "Bottom 10 by Total Profit",
                    "dim_product", "product_name", "p", "fact_sales",
                    "Total Profit", 10, True),
    ]
    return {
        "$schema": VIS_SCHEMA,
        "name": vid(key),
        "position": pos,
        "visual": {
            "visualType": "tableEx",
            "query": {
                "queryState": {
                    "Values": {"projections": values}
                },
                "sortDefinition": {
                    "sort": [{
                        "field": {
                            "Measure": {
                                "Expression": {"SourceRef": {"Entity": "fact_sales"}},
                                "Property": "Total Profit",
                            }
                        },
                        "direction": "Ascending",
                    }],
                    "isDefaultSort": True,
                },
            },
            "objects": {
                "grid": [{
                    "properties": {
                        "gridHorizontal": lit_bool(True),
                        "gridHorizontalColor": solid(PALETTE["border"]),
                        "gridHorizontalWeight": lit_num(1),
                        "gridVertical": lit_bool(False),
                        "gridVerticalColor": solid(PALETTE["border"]),
                        "gridVerticalWeight": lit_num(1),
                        "rowPadding": lit_num(1),
                    }
                }],
                "columnHeaders": [{
                    "properties": {
                        "fontColor": solid(PALETTE["text"]),
                        "backColor": solid(PALETTE["header"]),
                        "fontFamily": lit_str("Segoe UI Semibold"),
                        "fontSize": lit_num(9),
                        "wordWrap": lit_bool(False),
                        "autoSizeColumnWidth": lit_bool(False),
                        "columnAdjustment": lit_str("fixedWidth"),
                    }
                }],
                "values": [
                    {
                        "properties": {
                            "fontColor": solid(PALETTE["text"]),
                            "backColor": solid(PALETTE["panel"]),
                            "backColorPrimary": solid(PALETTE["panel"]),
                            "backColorSecondary": solid(PALETTE["panel_alt"]),
                            "fontColorPrimary": solid(PALETTE["text"]),
                            "fontColorSecondary": solid(PALETTE["text"]),
                            "fontFamily": lit_str("Segoe UI"),
                            "fontSize": lit_num(9),
                            "wordWrap": lit_bool(True),
                        }
                    },
                    {
                        "properties": {
                            "fontColor": cond_fill(
                                "fact_sales", "Total Profit",
                                [(3, "0D", PALETTE["red"]), (2, "0D", PALETTE["text"])],
                                PALETTE["text"],
                            )
                        },
                        "selector": dict(cf_point, metadata="fact_sales.Total Profit"),
                    },
                ],
                "columnFormatting": col_fmt,
                "columnWidth": [
                    {
                        "properties": {"value": lit_num(w)},
                        "selector": {"metadata": meta},
                    }
                    for meta, w in widths
                ],
            },
            "visualContainerObjects": vco_obj,
            "drillFilterOtherVisuals": True,
        },
        "filterConfig": {"filters": filters},
    }



def topn_filter(key, display_name, dim_entity, dim_col, alias, measure_entity,
                measure, n, ascending):
    """Desktop-shaped TopN filter (subquery pattern) for visual.filterConfig."""
    inner = {
        "Version": 2,
        "From": [
            {"Name": alias, "Entity": dim_entity, "Type": 0},
            {"Name": "m", "Entity": measure_entity, "Type": 0},
        ],
        "Select": [{
            "Column": {
                "Expression": {"SourceRef": {"Source": alias}},
                "Property": dim_col,
            },
            "Name": "field",
        }],
        "OrderBy": [{
            "Direction": 1 if ascending else 2,
            "Expression": {
                "Measure": {
                    "Expression": {"SourceRef": {"Source": "m"}},
                    "Property": measure,
                }
            },
        }],
        "Top": n,
    }
    outer_alias = alias + "o"
    return {
        "name": fid(key),
        "displayName": display_name,
        "field": {
            "Column": {
                "Expression": {"SourceRef": {"Entity": dim_entity}},
                "Property": dim_col,
            }
        },
        "type": "TopN",
        "filter": {
            "Version": 2,
            "From": [
                {
                    "Name": "subquery",
                    "Expression": {"Subquery": {"Query": inner}},
                    "Type": 2,
                },
                {"Name": outer_alias, "Entity": dim_entity, "Type": 0},
            ],
            "Where": [{
                "Condition": {
                    "In": {
                        "Expressions": [{
                            "Column": {
                                "Expression": {"SourceRef": {"Source": outer_alias}},
                                "Property": dim_col,
                            }
                        }],
                        "Table": {"SourceRef": {"Source": "subquery"}},
                    }
                }
            }],
        },
        "howCreated": "User",
    }


# --------------------------------------------------------------------------- #
# page contents
def page1_visuals():
    v = []
    # P1-01 header (title + subtitle in one textbox)
    v.append((
        "P1_01_Header.Visual",
        textbox(
            "P1_01_Header", position(24, 8, 800, 66),
            paragraphs=[
                para([run("Executive Profit-Leak Overview", "22pt", PALETTE["text"],
                          "Segoe UI Semibold")]),
                para([run("Retail discount leakage & margin control \u00b7 FY2015\u2013FY2018 \u00b7 Source: sm_retail_gold",
                          "10pt", PALETTE["muted"], "Segoe UI")]),
            ],
        ),
    ))
    # P1-01R workspace tag
    v.append((
        "P1_01R_Tag.Visual",
        textbox(
            "P1_01R_Tag", position(936, 22, 320, 34),
            paragraphs=[
                para([run("retail-medallion-fabric \u00b7 sm_retail_gold", "9pt",
                          PALETTE["muted"], "Segoe UI")], align="right"),
            ],
        ),
    ))
    # KPI cards
    cards = [
        ("P1_03_Card_Total_Sales", "Total Sales", "Total Sales",
         PALETTE["text"], 1000000, 2,
         "Total Sales card: $2.30M at default filters."),
        ("P1_04_Card_Total_Profit", "Total Profit", "Total Profit",
         PALETTE["green"], 1000, 1,
         "Total Profit card: $286.4K at default filters."),
        ("P1_05_Card_Profit_Margin", "Profit Margin %", "Profit Margin %",
         PALETTE["text"], None, None,
         "Profit Margin % card: 12.47% at default filters."),
        ("P1_06_Card_High_Risk_Loss", "High-Risk Discount Loss $",
         "High-Risk Discount Loss", PALETTE["red"], 1000, 1,
         "High-Risk Discount Loss card: -$135.4K from the 30%+ discount tier."),
    ]
    xs = [24, 336, 648, 960]
    for i, (key, measure, title, color, units, prec, alt) in enumerate(cards):
        v.append((
            key + ".Visual",
            card_visual(key, position(xs[i], 76, 296, 108), measure=measure,
                        title=title, color=color, units=units,
                        precision=prec, alt=alt),
        ))
    # Slicers
    slicers = [
        ("P1_07_Slicer_Year", "dim_date", "year", "Year", "Year",
         "Year slicer (dropdown): 2015 to 2018."),
        ("P1_08_Slicer_Region", "dim_region", "region", "Region", "Region",
         "Region slicer (dropdown): Central, East, South, West."),
        ("P1_09_Slicer_Category", "dim_product", "category", "Category", "Category",
         "Category slicer (dropdown): Furniture, Office Supplies, Technology."),
        ("P1_10_Slicer_Discount_Tier", "fact_sales", "discount_tier",
         "Discount Tier", "Discount Tier",
         "Discount Tier slicer (dropdown): 0% No Discount, 1-19% Safe, 20-29% Caution, 30%+ Profit-Leak Risk."),
    ]
    for i, (key, ent, col, label, display, alt) in enumerate(slicers):
        v.append((
            key + ".Visual",
            slicer_visual(key, position(xs[i], 190, 296, 76), entity=ent,
                          column=col, label=label, display=display, alt=alt),
        ))
    # bar chart: Total Profit by tier (worst tier at bottom -> descending by profit)
    v.append((
        "P1_11_Bar_Profit_by_Tier.Visual",
        axis_chart(
            "P1_11_Bar_Profit_by_Tier", "barChart", position(24, 272, 402, 198),
            cat=col_proj("fact_sales", "discount_tier", active=True,
                         display="Discount Tier"),
            measure="Total Profit",
            title="Total Profit by Discount Tier",
            sort_dir="Descending",
            cases=[(3, "0D", PALETTE["red"]), (2, "0D", PALETTE["gold"])],
            default_color=PALETTE["gold"],
            alt="Horizontal bar chart of Total Profit by discount tier. The 30%+ Profit-Leak Risk tier loses $135,364.00 and is the only loss-making tier.",
        ),
    ))
    # column chart: Loss Orders by tier
    v.append((
        "P1_12_Column_Loss_Orders_by_Tier.Visual",
        axis_chart(
            "P1_12_Column_Loss_Orders_by_Tier", "columnChart",
            position(442, 272, 392, 198),
            cat=col_proj("fact_sales", "discount_tier", active=True,
                         display="Discount Tier"),
            measure="Loss Orders",
            title="Loss Orders by Discount Tier",
            sort_dir="Descending",
            cases=[(2, "1000D", PALETTE["red"]), (3, "1000D", PALETTE["neutral"])],
            default_color=PALETTE["neutral"],
            alt="Column chart of loss-making line items by discount tier. The 30%+ tier has 1,347 loss lines.",
        ),
    ))
    # line chart
    v.append((
        "P1_13_Line_Sales_vs_Profit.Visual",
        line_chart(
            "P1_13_Line_Sales_vs_Profit", position(850, 272, 406, 198),
            alt="Line chart of Total Sales and Total Profit by year-month from 2015 to 2018. Both series trend upward, with Sales above Profit in every month.",
        ),
    ))
    # matrix
    v.append((
        "P1_14_Matrix_Category_SubCategory.Visual",
        matrix_visual(
            "P1_14_Matrix_Category_SubCategory", position(24, 476, 1232, 200),
            alt="Matrix of Total Sales, Total Profit, Profit Margin % and Loss Orders by product category and sub-category. Tables, Bookcases and Supplies are the only loss-making sub-categories.",
        ),
    ))
    # footer
    v.append((
        "P1_15_Footer_RLS.Visual",
        textbox(
            "P1_15_Footer_RLS", position(24, 680, 1232, 34),
            paragraphs=[
                para([run("RLS demo: Region_East_Only \u2192 East region only (Sales $669,570.50 vs $2,296,919.49 total).",
                          "8pt", PALETTE["muted"], "Segoe UI")]),
            ],
            alt="RLS demo: role Region_East_Only shows the East region only, with Total Sales of $669,570.50 versus $2,296,919.49 in total.",
        ),
    ))
    return v


def page2_visuals():
    v = []
    v.append((
        "P2_01_Header.Visual",
        textbox(
            "P2_01_Header", position(24, 8, 860, 66),
            paragraphs=[
                para([run("Root Cause & Action Plan", "22pt", PALETTE["text"],
                          "Segoe UI Semibold")]),
                para([run("Where the leak concentrates \u2014 states, products and discount bands",
                          "10pt", PALETTE["muted"], "Segoe UI")]),
            ],
        ),
    ))
    v.append((
        "P2_01R_Tag.Visual",
        textbox(
            "P2_01R_Tag", position(936, 22, 320, 34),
            paragraphs=[
                para([run("retail-medallion-fabric \u00b7 sm_retail_gold", "9pt",
                          PALETTE["muted"], "Segoe UI")], align="right"),
            ],
        ),
    ))
    # P2-03 worst states bar chart (map fallback chosen: legacy filledMap is deprecated)
    topn_state = topn_filter("p2_bar_state_bottom10",
                             "Bottom 10 states by Total Profit",
                             "dim_region", "state", "r", "fact_sales",
                             "Total Profit", 10, True)
    bar = axis_chart(
        "P2_03_Bar_Worst_States", "barChart", position(24, 76, 608, 300),
        cat=col_proj("dim_region", "state", active=True, display="State"),
        measure="Total Profit",
        title="Worst States by Profit",
        sort_dir="Ascending",
        cases=[(3, "0D", PALETTE["red"]), (2, "0D", PALETTE["green"])],
        default_color=PALETTE["green"],
        alt="Horizontal bar chart of the ten states with the lowest Total Profit. Texas, Ohio and Pennsylvania are the worst loss-making states.",
    )
    bar["filterConfig"] = {"filters": [topn_state]}
    v.append(("P2_03_Bar_Worst_States.Visual", bar))
    # scatter
    v.append((
        "P2_04_Scatter_Avg_Discount_vs_Profit.Visual",
        scatter_chart(
            "P2_04_Scatter_Avg_Discount_vs_Profit", position(648, 76, 608, 300),
            alt="Scatter chart of average discount versus Total Profit by sub-category, bubble size Total Sales. Tables, Bookcases and Supplies fall below zero profit.",
        ),
    ))
    # table
    v.append((
        "P2_05_Table_Top10_Loss_Products.Visual",
        table_visual(
            "P2_05_Table_Top10_Loss_Products", position(24, 384, 772, 312),
            alt="Table of the ten loss-making products with the lowest Total Profit. Cubify CubeX 3D Printer Double Head Print is the worst at -$8,879.97.",
        ),
    ))
    # callout textbox
    body_size = "9.5pt"
    head_size = "12pt"

    def b(text, color=PALETTE["text"], bold=False, size=body_size):
        return run(text, size, color, "Segoe UI Semibold" if bold else "Segoe UI")

    red = PALETTE["red"]
    gold = PALETTE["gold"]
    spacer = para([run(" ", "4pt")])
    paras = [
        para([b("Action: Cap discounts above 25% without manager approval", gold, True, head_size)]),
        spacer,
        para([
            b("\u2022  The 30%+ tier loses "),
            b("-$135,364.00", red, True),
            b(" on $362,488.78 sales ("),
            b("-37.34%", red, True),
            b(" margin)."),
        ]),
        para([
            b("\u2022  96.8% of 30%+ discounted line items lose money (1,347 of 1,392) and the tier erases 42.2% of full-price profit ($320,987.60 at 0% discount)."),
        ]),
        para([
            b("\u2022  Only 3 of 17 sub-categories are net loss-making: Tables "),
            b("-$17,725.48", red, True),
            b(", Bookcases "),
            b("-$3,472.56", red, True),
            b(", Supplies "),
            b("-$1,189.10", red, True),
            b("."),
        ]),
        para([
            b("\u2022  Start with Texas "),
            b("-$25,729.36", red, True),
            b(", Ohio "),
            b("-$16,959.32", red, True),
            b(", Pennsylvania "),
            b("-$15,559.96", red, True),
            b(" \u2014 highest-loss states."),
        ]),
        spacer,
        para([
            b("Guardrail:", gold, True),
            b(" 20-29% tier is still profitable (+$90,337.31 profit, 11.82% margin); 0% No Discount earns 29.51% margin."),
        ]),
    ]
    v.append((
        "P2_06_Callout_Recommendation.Visual",
        textbox(
            "P2_06_Callout_Recommendation", position(812, 384, 444, 312),
            paragraphs=paras, chrome="card", border_color=PALETTE["gold"],
            border_width=1.5, radius=8, padding=(16, 16, 18, 16),
            alt="Recommendation: cap discounts above 25% without manager approval. The 30%+ tier loses $135,364.00 on $362,488.78 in sales with a -37.34% margin.",
        ),
    ))
    return v


# --------------------------------------------------------------------------- #
# writers
# --------------------------------------------------------------------------- #
def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8", newline="\n")


def write_page(page_id: str, display_name: str, visuals, interactions=None):
    pdir = PROJECT / "definition" / "pages" / page_id
    pdir.mkdir(parents=True, exist_ok=True)
    vdir = pdir / "visuals"
    if vdir.exists():
        import os, stat, time
        for root, dirs, files in os.walk(vdir, topdown=False):
            for fn in files:
                fp = os.path.join(root, fn)
                os.chmod(fp, stat.S_IWRITE)
                os.remove(fp)
            for dn in dirs:
                dp = os.path.join(root, dn)
                os.chmod(dp, stat.S_IWRITE)
                os.rmdir(dp)
        os.chmod(vdir, stat.S_IWRITE)
        os.rmdir(vdir)
    page_obj = {
        "$schema": PAGE_SCHEMA,
        "name": page_id,
        "displayName": display_name,
        "displayOption": "FitToPage",
        "height": 720,
        "width": 1280,
        "objects": {
            "background": [{
                "properties": {
                    "color": solid(PALETTE["bg"]),
                    "transparency": lit_num(0),
                }
            }]
        },
    }
    if interactions:
        page_obj["visualInteractions"] = interactions
    write_json(pdir / "page.json", page_obj)
    names = {}
    for i, (folder, vjson) in enumerate(visuals, start=1):
        vjson["position"]["z"] = i * 1000
        vjson["position"]["tabOrder"] = i
        write_json(pdir / "visuals" / folder / "visual.json", vjson)
        names[folder.replace(".Visual", "")] = vjson["name"]
    return names


def main():
    # 1) theme: normalise source with $schema, copy to RegisteredResources
    theme = json.loads(THEME_SRC.read_text(encoding="utf-8"))
    ordered = {
        "$schema": "https://raw.githubusercontent.com/microsoft/powerbi-desktop-samples/main/Report%20Theme%20JSON%20Schema/reportThemeSchema-2.143.json"
    }
    for k, val in theme.items():
        if k == "$schema":
            continue
        ordered[k] = val
    # theme "name" must match the registered theme file (stem), otherwise load fails
    ordered["name"] = "executive_dark_theme.json"
    vs = ordered["visualStyles"]
    for obj in ("header", "items"):
        for entry in vs["slicer"]["*"].get(obj, []):
            if "fontSize" in entry:
                entry["textSize"] = entry.pop("fontSize")
    for vt in ("pivotTable", "tableEx"):
        for entry in vs[vt]["*"].get("grid", []):
            entry.pop("gridColor", None)
            entry.setdefault("gridHorizontalColor", {"solid": {"color": PALETTE["border"]}})
            entry.setdefault("gridVerticalColor", {"solid": {"color": PALETTE["border"]}})
    write_json(THEME_SRC, ordered)
    write_json(
        PROJECT / "StaticResources" / "RegisteredResources" / "executive_dark_theme.json",
        ordered,
    )

    # 2) report.json (keep scaffold base theme, register custom theme)
    report = {
        "$schema": REPORT_SCHEMA,
        "themeCollection": {
            "baseTheme": {
                "name": "Fluent2-CY26SU10",
                "reportVersionAtImport": {
                    "visual": "2.11.0", "report": "3.4.0", "page": "2.3.1"
                },
                "type": "SharedResources",
            },
            "customTheme": {
                "name": "executive_dark_theme.json",
                "reportVersionAtImport": {
                    "visual": "2.9.0", "report": "3.3.0", "page": "2.1.0"
                },
                "type": "RegisteredResources",
            },
        },
        "filterConfig": {"filters": []},
        "resourcePackages": [
            {
                "name": "SharedResources",
                "type": "SharedResources",
                "items": [{
                    "name": "Fluent2-CY26SU10",
                    "path": "BaseThemes/Fluent2-CY26SU10.json",
                    "type": "BaseTheme",
                }],
            },
            {
                "name": "RegisteredResources",
                "type": "RegisteredResources",
                "items": [{
                    "name": "executive_dark_theme.json",
                    "path": "executive_dark_theme.json",
                    "type": "CustomTheme",
                }],
            },
        ],
        "settings": {
            "useStylableVisualContainerHeader": True,
            "exportDataMode": "AllowSummarized",
            "defaultDrillFilterOtherVisuals": True,
            "allowChangeFilterTypes": True,
            "useEnhancedTooltips": True,
            "useDefaultAggregateDisplayName": True,
        },
    }
    write_json(PROJECT / "definition" / "report.json", report)

    # 3) definition.pbir -> live Fabric model (Form 2 byConnection)
    pbir = {
        "$schema": DEFPROPS_SCHEMA,
        "version": "4.0",
        "datasetReference": {
            "byConnection": {
                "connectionString": (
                    "Data Source=powerbi://api.powerbi.com/v1.0/myorg/retail-medallion-fabric;"
                    "Initial Catalog=sm_retail_gold;"
                    "Integrated Security=ClaimsToken;"
                    "semanticModelId=846fdec1-c246-4b24-9615-951a304b9a51"
                )
            }
        },
    }
    write_json(PROJECT / "definition.pbir", pbir)

    # 4) version.json
    write_json(PROJECT / "definition" / "version.json", {
        "$schema": VERSION_SCHEMA,
        "version": "2.0.0",
    })

    # 5) pages
    p1 = page1_visuals()
    p2 = page2_visuals()
    n1 = write_page(P1_ID, "Executive Profit-Leak Overview", p1)
    n2 = write_page(P2_ID, "Root Cause & Action Plan", p2)
    write_json(PROJECT / "definition" / "pages" / "pages.json", {
        "$schema": PAGES_SCHEMA,
        "pageOrder": [P1_ID, P2_ID],
        "activePageName": P1_ID,
    })

    # report summary
    all_names = list(n1.values()) + list(n2.values())
    assert len(all_names) == len(set(all_names)), "duplicate visual names"
    print(f"Wrote {len(p1)} visuals on page 1 and {len(p2)} visuals on page 2.")


if __name__ == "__main__":
    main()
