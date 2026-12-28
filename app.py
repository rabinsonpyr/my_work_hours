import hmac
from datetime import datetime
from zoneinfo import ZoneInfo

import altair as alt
import pandas as pd
import streamlit as st
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

st.set_page_config(page_title="My work hours", page_icon="🕒")
conn = st.connection("supabase", type="sql")

TABLE = "my_work_hours"
NUM_COLS = ["hours_rvh", "hours_tandoori", "total_hours"]
NAMES = {"hours_rvh": "RVH", "hours_tandoori": "Tandoori", "total_hours": "Total"}


def today():
    return datetime.now(ZoneInfo("Europe/Copenhagen")).date()


def load(sql, **params):
    df = conn.query(sql, params=params, ttl=0)
    for col in NUM_COLS:
        if col in df:
            df[col] = df[col].astype(float)
    return df


# ---------- login ----------
if not st.session_state.get("ok"):
    st.title("My work hours")
    with st.form("login"):
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Log in"):
            if hmac.compare_digest(password.encode(), st.secrets["APP_PASSWORD"].encode()):
                st.session_state["ok"] = True
                st.rerun()
            st.error("Wrong password.")
    st.stop()

st.title("My work hours")
if st.sidebar.button("Log out"):
    st.session_state.clear()
    st.rerun()

tab_add, tab_day, tab_range = st.tabs(["Add hours", "One day", "Date range"])

# ---------- add ----------
with tab_add:
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))

    work_date = st.date_input("Date", value=today(), key="add_date")
    existing = load(
        f"select hours_rvh, hours_tandoori, total_hours from {TABLE} where work_date = :d",
        d=work_date,
    )
    has_entry = not existing.empty
    cur_rvh = float(existing["hours_rvh"][0]) if has_entry else 0.0
    cur_tan = float(existing["hours_tandoori"][0]) if has_entry else 0.0
    cur_total = float(existing["total_hours"][0]) if has_entry else 0.0

    if has_entry:
        st.info(f"{work_date:%A} {work_date} already has an entry. Change either value and click Update.")
    else:
        st.caption(f"No entry yet for {work_date:%A} {work_date}.")

    with st.form("add"):
        c1, c2 = st.columns(2)
        h_rvh = c1.number_input(
            "RVH hours", min_value=0.0, max_value=24.0, step=0.25, format="%.2f",
            value=cur_rvh, key=f"rvh_{work_date}_{cur_rvh}",
        )
        h_tan = c2.number_input(
            "Tandoori hours", min_value=0.0, max_value=24.0, step=0.25, format="%.2f",
            value=cur_tan, key=f"tan_{work_date}_{cur_tan}",
        )
        submitted = st.form_submit_button("Update hours" if has_entry else "Save hours")

    if submitted:
        if h_rvh + h_tan > 24:
            st.error("RVH and Tandoori together are more than 24 hours. Check the numbers.")
        else:
            try:
                with conn.session as s:
                    s.execute(
                        text(
                            f"insert into {TABLE} (work_date, hours_rvh, hours_tandoori) "
                            "values (:d, :a, :b) on conflict (work_date) do update set "
                            "hours_rvh = excluded.hours_rvh, hours_tandoori = excluded.hours_tandoori"
                        ),
                        {"d": work_date, "a": h_rvh, "b": h_tan},
                    )
                    s.commit()
                total = h_rvh + h_tan
                if has_entry:
                    st.session_state["flash"] = (
                        f"Updated {work_date:%A} {work_date}: RVH {h_rvh:g} h, Tandoori {h_tan:g} h "
                        f"(total {total:g} h, was {cur_total:g} h)."
                    )
                else:
                    st.session_state["flash"] = (
                        f"Saved {work_date:%A} {work_date}: RVH {h_rvh:g} h, Tandoori {h_tan:g} h (total {total:g} h)."
                    )
                st.rerun()
            except IntegrityError:
                st.error("Could not save. Check that the hours are valid.")

    st.subheader("Latest entries")
    latest = load(
        f"select work_date, day, hours_rvh, hours_tandoori, total_hours from {TABLE} "
        "order by work_date desc limit 14"
    )
    st.dataframe(latest.rename(columns=NAMES), hide_index=True)

# ---------- one day ----------
with tab_day:
    pick = st.date_input("Date", value=today(), key="pick")
    row = load(f"select day, hours_rvh, hours_tandoori, total_hours from {TABLE} where work_date = :d", d=pick)
    if row.empty:
        st.info(f"No entry for {pick}.")
    else:
        st.subheader(f"{row['day'][0]} {pick}")
        m1, m2, m3 = st.columns(3)
        m1.metric("RVH", f"{row['hours_rvh'][0]:g} h")
        m2.metric("Tandoori", f"{row['hours_tandoori'][0]:g} h")
        m3.metric("Total", f"{row['total_hours'][0]:g} h")

# ---------- range ----------
with tab_range:
    rows = load(
        f"select work_date, day, hours_rvh, hours_tandoori, total_hours from {TABLE} order by work_date"
    )
    if rows.empty:
        st.info("No entries yet.")
    else:
        rows["work_date"] = pd.to_datetime(rows["work_date"]).dt.date
        first, last = rows["work_date"].min(), rows["work_date"].max()
        default_start = min(max(first, today().replace(day=1)), last)

        mode = st.radio("Choose the range with", ["Slider", "Exact dates"], horizontal=True)
        if mode == "Slider" and first < last:
            start, end = st.slider(
                "Date range",
                min_value=first,
                max_value=last,
                value=(default_start, last),
                format="DD MMM YYYY",
            )
        else:
            d1, d2 = st.columns(2)
            start = d1.date_input("From", value=default_start, min_value=first, max_value=last, key="start")
            end = d2.date_input("To", value=last, min_value=first, max_value=last, key="end")

        if start > end:
            st.error("The first date must not be after the second date.")
        else:
            df = rows[(rows["work_date"] >= start) & (rows["work_date"] <= end)].copy()
            if df.empty:
                st.info("No entries in this range.")
            else:
                total = df["total_hours"].sum()
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Total hours", f"{total:.2f}")
                m2.metric("RVH", f"{df['hours_rvh'].sum():.2f}")
                m3.metric("Tandoori", f"{df['hours_tandoori'].sum():.2f}")
                m4.metric("Days worked", int((df["total_hours"] > 0).sum()))

                df["work_date"] = pd.to_datetime(df["work_date"])
                long = df.melt(
                    id_vars="work_date",
                    value_vars=["hours_rvh", "hours_tandoori"],
                    var_name="workplace",
                    value_name="hours",
                )
                long["workplace"] = long["workplace"].map(NAMES)

                x = alt.X("work_date:O", timeUnit="yearmonthdate", title=None,
                          axis=alt.Axis(format="%d %b", labelAngle=-45))
                bars = (
                    alt.Chart(long)
                    .mark_bar()
                    .encode(
                        x=x,
                        y=alt.Y("hours:Q", stack="zero", title="Hours"),
                        color=alt.Color(
                            "workplace:N",
                            scale=alt.Scale(domain=["RVH", "Tandoori"], range=["#1f77b4", "#ff7f0e"]),
                            legend=alt.Legend(title=None, orient="top"),
                        ),
                        tooltip=[
                            alt.Tooltip("work_date:T", title="Date", format="%a %d %b %Y"),
                            alt.Tooltip("workplace:N", title="Workplace"),
                            alt.Tooltip("hours:Q", title="Hours", format=".2f"),
                        ],
                    )
                )
                chart = bars
                if len(df) <= 31:
                    labels = (
                        alt.Chart(df)
                        .mark_text(dy=-6, fontSize=11)
                        .encode(x=x, y="total_hours:Q", text=alt.Text("total_hours:Q", format=".2~f"))
                    )
                    chart = bars + labels
                chart = chart.properties(
                    height=340,
                    width="container",
                    title=f"{total:.2f} hours from {start:%d %b} to {end:%d %b %Y}",
                )
                st.altair_chart(chart)

                with st.expander("Show the rows"):
                    table = df[["work_date", "day", *NUM_COLS]].assign(work_date=df["work_date"].dt.date)
                    st.dataframe(table.rename(columns=NAMES), hide_index=True)
                    st.download_button("Download as CSV", table.to_csv(index=False), "my_work_hours.csv", "text/csv")
