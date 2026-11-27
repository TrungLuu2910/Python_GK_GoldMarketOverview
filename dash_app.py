"""Dashboard tuong tac cho pipeline gia vang."""

from __future__ import annotations

from dataclasses import asdict
from datetime import date, datetime, timedelta
import math
import os
import threading
from typing import Any
import webbrowser

import dash
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
from dash import Input, Output, State, dash_table, dcc, html

from gold_pipeline import CSV_PATH, GoldPrice, load_records, update_data


PRICE_COLUMN = "close_usd_per_ounce"
TABLE_COLUMNS = [
    {"name": "Ngày", "id": "date", "type": "datetime"},
    {"name": "Mã", "id": "symbol", "type": "text"},
    {"name": "Giá đóng cửa (USD/ounce)", "id": PRICE_COLUMN, "type": "numeric"},
    {"name": "Nguồn", "id": "source", "type": "text"},
]

app = dash.Dash(
    __name__,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    title="Dashboard giá vàng",
)


def records_as_rows(records: list[GoldPrice]) -> list[dict[str, Any]]:
    """Chuyển dataclass thành đúng cấu trúc cột của pipeline."""
    return [asdict(record) for record in records]


def get_initial_data() -> tuple[list[dict[str, Any]], str]:
    """Đọc dữ liệu sẵn có và báo rõ nếu chưa có file."""
    try:
        records = load_records()
        updated_at = datetime.fromtimestamp(CSV_PATH.stat().st_mtime).astimezone()
    except (FileNotFoundError, OSError, ValueError) as error:
        return [], f"Chưa tải được dữ liệu: {error}"

    rows = records_as_rows(records)
    return rows, f"Dữ liệu gần nhất: {updated_at:%d/%m/%Y %H:%M:%S}"


def create_layout() -> html.Div:
    """Bố cục dashboard sáng, thoáng với điểm nhấn màu vàng."""
    initial_rows, initial_status = get_initial_data()
    if initial_rows:
        dates = [row["date"] for row in initial_rows]
        start_date, end_date = min(dates), max(dates)
    else:
        start_date = end_date = None

    return html.Div(
        [
            dcc.Store(id="gold-records", data=initial_rows),
            html.Header(
                [
                    html.Div("GOLD • MARKET OVERVIEW", className="eyebrow"),
                    html.H1("Theo dõi giá vàng", className="page-title"),
                    html.P(
                        "Diễn biến giá đóng cửa hợp đồng vàng tương lai GC=F",
                        className="page-subtitle",
                    ),
                ],
                className="page-header",
            ),
            dbc.Container(
                [
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Label("Khoảng ngày", className="control-label"),
                                    dcc.DatePickerRange(
                                        id="date-range",
                                        start_date=start_date,
                                        end_date=end_date,
                                        display_format="YYYY-MM-DD",
                                        minimum_nights=0,
                                        className="date-picker",
                                    ),
                                ],
                                className="filter-control date-control",
                            ),
                            html.Div(
                                [
                                    html.Label("Lọc nhanh", className="control-label"),
                                    html.Div(
                                        [
                                            dbc.Button(
                                                "7 ngày",
                                                id="quick-7",
                                                color="light",
                                                outline=True,
                                                size="sm",
                                            ),
                                            dbc.Button(
                                                "30 ngày",
                                                id="quick-30",
                                                color="light",
                                                outline=True,
                                                size="sm",
                                            ),
                                            dbc.Button(
                                                "Tất cả",
                                                id="quick-all",
                                                color="light",
                                                outline=True,
                                                size="sm",
                                            ),
                                        ],
                                        className="quick-filters",
                                    ),
                                ],
                                className="filter-control",
                            ),
                            html.Div(
                                [
                                    html.Label("Khoảng dữ liệu", className="control-label"),
                                    dcc.Dropdown(
                                        id="update-period",
                                        options=[
                                            {"label": period, "value": period}
                                            for period in ("1mo", "3mo", "6mo", "1y")
                                        ],
                                        value="1mo",
                                        clearable=False,
                                        className="period-dropdown",
                                    ),
                                ],
                                className="filter-control period-control",
                            ),
                            dbc.Button(
                                "↻  Cập nhật dữ liệu",
                                id="update-button",
                                className="update-button",
                            ),
                        ],
                        className="filter-panel",
                    ),
                    dcc.Loading(
                        html.Div(
                            [
                                html.Div(initial_status, id="update-status", className="status-text"),
                                html.Div(id="kpi-cards", className="kpi-section"),
                                dbc.Card(
                                    dbc.CardBody(
                                        [
                                            html.Div(
                                                [
                                                    html.Div(
                                                        [
                                                            html.H2("Biến động giá", className="section-title"),
                                                            html.P(
                                                                "Giá đóng cửa theo ngày (USD/ounce)",
                                                                className="section-caption",
                                                            ),
                                                        ]
                                                    ),
                                                    dbc.Checklist(
                                                        id="ma-toggle",
                                                        options=[{"label": "Hiện đường MA7", "value": "ma7"}],
                                                        value=[],
                                                        switch=True,
                                                        className="ma-toggle",
                                                    ),
                                                ],
                                                className="chart-heading",
                                            ),
                                            dcc.Graph(
                                                id="price-chart",
                                                config={"displayModeBar": True, "displaylogo": False},
                                            ),
                                        ]
                                    ),
                                    className="content-card chart-card",
                                ),
                                dbc.Card(
                                    dbc.CardBody(
                                        [
                                            html.H2("Dữ liệu chi tiết", className="section-title"),
                                            html.Label("Tìm giá theo ngày", htmlFor="search-date"),
                                            dcc.DatePickerSingle(
                                                id="search-date",
                                                display_format="YYYY-MM-DD",
                                                placeholder="YYYY-MM-DD",
                                            ),
                                            html.Div(
                                                id="search-result",
                                                className="status-text",
                                                style={"marginBottom": "12px"},
                                            ),
                                            dash_table.DataTable(
                                                id="price-table",
                                                columns=TABLE_COLUMNS,
                                                data=initial_rows,
                                                sort_action="native",
                                                sort_mode="multi",
                                                page_size=10,
                                                style_table={"overflowX": "auto"},
                                                style_cell={
                                                    "padding": "12px 14px",
                                                    "fontFamily": "inherit",
                                                    "fontSize": "14px",
                                                    "textAlign": "left",
                                                    "whiteSpace": "normal",
                                                },
                                                style_header={
                                                    "backgroundColor": "#fbf7eb",
                                                    "fontWeight": "700",
                                                    "color": "#54451e",
                                                    "border": "none",
                                                },
                                                style_data={"border": "none"},
                                                style_data_conditional=[
                                                    {
                                                        "if": {"row_index": "odd"},
                                                        "backgroundColor": "#fafbfc",
                                                    }
                                                ],
                                            ),
                                        ]
                                    ),
                                    className="content-card table-card",
                                ),
                            ],
                            id="dashboard-content",
                        ),
                        type="circle",
                        color="#c79b26",
                    ),
                    html.Footer(
                        "Nguồn dữ liệu: Yahoo Finance Chart API • Đơn vị: USD/ounce",
                        className="page-footer",
                    ),
                ],
                fluid=True,
                className="dashboard-container",
            ),
        ],
        className="app-shell",
    )


app.layout = create_layout


def parse_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Bỏ qua các dòng hỏng và sắp xếp bản ghi theo ngày."""
    valid_rows = []
    for row in rows:
        try:
            row_date = date.fromisoformat(row["date"])
            price = float(row[PRICE_COLUMN])
        except (KeyError, TypeError, ValueError):
            continue
        if not math.isfinite(price):
            continue
        valid_rows.append({**row, "_date": row_date, "_price": price})
    return sorted(valid_rows, key=lambda row: row["_date"])


def make_kpi_card(title: str, value: str, detail: str, accent: str) -> dbc.Col:
    return dbc.Col(
        dbc.Card(
            dbc.CardBody(
                [
                    html.Div(title, className="kpi-title"),
                    html.Div(value, className="kpi-value"),
                    html.Div(detail, className="kpi-detail"),
                ]
            ),
            className="kpi-card",
            style={"borderTop": f"3px solid {accent}"},
        ),
        xs=12,
        sm=6,
        lg=3,
    )


def make_kpis(rows: list[dict[str, Any]]) -> dbc.Row:
    if not rows:
        return dbc.Row(
            [
                make_kpi_card(label, "—", "Không có dữ liệu trong khoảng đã chọn", color)
                for label, color in [
                    ("Giá mới nhất", "#c79b26"),
                    ("Giá cao nhất", "#31936b"),
                    ("Giá thấp nhất", "#dc6b59"),
                    ("Giá trung bình", "#6884bd"),
                ]
            ],
            className="g-3",
        )

    prices = [row["_price"] for row in rows]
    latest = rows[-1]
    return dbc.Row(
        [
            make_kpi_card("Giá mới nhất", f"{latest['_price']:,.2f}", latest["date"], "#c79b26"),
            make_kpi_card("Giá cao nhất", f"{max(prices):,.2f}", "Trong khoảng đã chọn", "#31936b"),
            make_kpi_card("Giá thấp nhất", f"{min(prices):,.2f}", "Trong khoảng đã chọn", "#dc6b59"),
            make_kpi_card("Giá trung bình", f"{sum(prices) / len(prices):,.2f}", "Trong khoảng đã chọn", "#6884bd"),
        ],
        className="g-3",
    )


def make_figure(
    rows: list[dict[str, Any]],
    start_date: str | None,
    end_date: str | None,
    show_ma: bool,
) -> go.Figure:
    figure = go.Figure()
    prices = [row["_price"] for row in rows]
    moving_average: list[float | None] = [
        sum(prices[index - 6 : index + 1]) / 7 if index >= 6 else None
        for index in range(len(prices))
    ]

    selected = [
        (row, moving_average[index])
        for index, row in enumerate(rows)
        if (start_date is None or row["date"] >= start_date)
        and (end_date is None or row["date"] <= end_date)
    ]
    if selected:
        selected_rows, selected_ma = zip(*selected)
        figure.add_trace(
            go.Scatter(
                x=[row["date"] for row in selected_rows],
                y=[row["_price"] for row in selected_rows],
                mode="lines+markers",
                name="Giá đóng cửa",
                line={"color": "#c79b26", "width": 3},
                marker={"size": 6},
                hovertemplate="%{y:,.2f} USD/ounce<extra></extra>",
            )
        )
        if show_ma:
            figure.add_trace(
                go.Scatter(
                    x=[row["date"] for row in selected_rows],
                    y=list(selected_ma),
                    mode="lines",
                    name="Trung bình trượt MA7",
                    line={"color": "#637da9", "width": 2, "dash": "dot"},
                    hovertemplate="%{y:,.2f} USD/ounce<extra></extra>",
                )
            )
    else:
        figure.add_annotation(
            text="Không có dữ liệu trong khoảng ngày đã chọn",
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False,
            font={"color": "#78808d", "size": 15},
        )

    figure.update_layout(
        hovermode="x unified",
        template="plotly_white",
        margin={"l": 12, "r": 18, "t": 16, "b": 12},
        height=390,
        legend={"orientation": "h", "y": 1.12, "x": 0},
        xaxis={"title": None, "showgrid": False},
        yaxis={"title": "USD/ounce", "gridcolor": "#edf0f3", "rangemode": "tozero"},
        font={"family": "Inter, Segoe UI, sans-serif", "color": "#343a40"},
    )
    return figure


@app.callback(
    Output("date-range", "start_date"),
    Output("date-range", "end_date"),
    Input("quick-7", "n_clicks"),
    Input("quick-30", "n_clicks"),
    Input("quick-all", "n_clicks"),
    State("gold-records", "data"),
    prevent_initial_call=True,
)
def set_quick_date_range(
    _seven_clicks: int | None,
    _thirty_clicks: int | None,
    _all_clicks: int | None,
    rows: list[dict[str, Any]],
) -> tuple[str | None, str | None]:
    """Đặt nhanh khoảng ngày dựa trên ngày mới nhất trong dữ liệu."""
    parsed_rows = parse_rows(rows or [])
    if not parsed_rows:
        return None, None

    latest = parsed_rows[-1]["_date"]
    triggered = dash.ctx.triggered_id
    if triggered == "quick-7" and _seven_clicks is not None:
        start = latest - timedelta(days=6)
        return start.isoformat(), latest.isoformat()
    if triggered == "quick-30" and _thirty_clicks is not None:
        start = latest - timedelta(days=29)
        return start.isoformat(), latest.isoformat()
    if triggered == "quick-all" and _all_clicks is None:
        return None, None
    return parsed_rows[0]["date"], latest.isoformat()


@app.callback(
    Output("gold-records", "data"),
    Output("update-status", "children"),
    Input("update-button", "n_clicks"),
    State("update-period", "value"),
    State("gold-records", "data"),
    prevent_initial_call=True,
)
def refresh_data(
    _clicks: int,
    period: str,
    current_rows: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], str]:
    """Cập nhật qua chính hàm xử lý dữ liệu của pipeline."""
    if _clicks is None:
        return current_rows or [], "Chưa có yêu cầu cập nhật."
    try:
        rows = records_as_rows(update_data(period))
    except (RuntimeError, ValueError, OSError) as error:
        return current_rows or [], f"Cập nhật thất bại: {error}"

    updated_at = datetime.now().astimezone()
    return rows, f"Cập nhật thành công lúc {updated_at:%d/%m/%Y %H:%M:%S}"


@app.callback(
    Output("search-result", "children"),
    Input("search-date", "date"),
    State("gold-records", "data"),
)
def search_price_by_date(
    selected_date: str | None,
    rows: list[dict[str, Any]],
) -> str:
    if not selected_date:
        return ""
    match = next(
        (row for row in parse_rows(rows or []) if row["date"] == selected_date),
        None,
    )
    if match is None:
        return f"Không tìm thấy dữ liệu cho ngày {selected_date}."
    return f"{selected_date}: {match['_price']:,.2f} USD/ounce"


@app.callback(
    Output("kpi-cards", "children"),
    Output("price-chart", "figure"),
    Output("price-table", "data"),
    Input("gold-records", "data"),
    Input("date-range", "start_date"),
    Input("date-range", "end_date"),
    Input("ma-toggle", "value"),
)
def update_dashboard(
    rows: list[dict[str, Any]],
    start_date: str | None,
    end_date: str | None,
    ma_options: list[str],
) -> tuple[dbc.Row, go.Figure, list[dict[str, Any]]]:
    """Cập nhật KPI, biểu đồ và bảng theo dữ liệu/bộ lọc hiện hành."""
    parsed_rows = parse_rows(rows or [])
    selected_rows = [
        row
        for row in parsed_rows
        if (start_date is None or row["date"] >= start_date)
        and (end_date is None or row["date"] <= end_date)
    ]
    table_rows = [
        {key: row[key] for key in ("date", "symbol", PRICE_COLUMN, "source")}
        for row in selected_rows
    ]
    return (
        make_kpis(selected_rows),
        make_figure(parsed_rows, start_date, end_date, "ma7" in (ma_options or [])),
        table_rows,
    )


if __name__ == "__main__":
    if os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        threading.Timer(
            1,
            lambda: webbrowser.open("http://127.0.0.1:8050"),
        ).start()
    app.run(debug=True)
