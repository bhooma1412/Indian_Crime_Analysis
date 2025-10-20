import streamlit as st
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError

# ----------------------------
# Page configuration
# ----------------------------
st.set_page_config(page_title="Indian Crime Explorer", layout="wide", initial_sidebar_state="expanded")

# ----------------------------
# Load dataset
# ----------------------------
data_file = "Crimes_in_india_2001-2013(in)(in).csv"
data = pd.read_csv(data_file)

# Setup SQL engine
engine = create_engine("sqlite://", echo=False)
data.to_sql("crime_data", con=engine, index=False, if_exists='replace')

# ----------------------------
# Sidebar
# ----------------------------
st.sidebar.title("Indian Crime Data Explorer")

query_options = [
    "Top N States by Crime Type",
    "Top N Districts by Crime Type",
    "Crime Trend in a State",
    "Crime Trend in a District",
    "Compare N States",
    "Compare N Districts",
    "Overall Crime Distribution",
    "Heatmap: Crime Correlation",
    "Predict Future Crime Trends (2014–2025)",
    "Custom Query"
]
selected_query = st.sidebar.selectbox("Select Query", query_options)

# Year selection
years = sorted(data['YEAR'].unique())
selected_years = st.sidebar.multiselect("Select Year(s) (optional)", years, default=years)

# Inputs
if selected_query in ["Top N States by Crime Type", "Top N Districts by Crime Type"]:
    crime_type = st.sidebar.selectbox("Select Crime Type", ["MURDER","RAPE","THEFT","DOWRY DEATHS","KIDNAPPING & ABDUCTION","ROBBERY","BURGLARY"])
    top_n = st.sidebar.slider("Select N (Top N)", 5, 20, 10)

if selected_query in ["Crime Trend in a State", "Compare N States"]:
    states = sorted(data['STATE/UT'].unique())
    selected_states = st.sidebar.multiselect("Select State(s)", states, default=[states[0]])

if selected_query in ["Crime Trend in a District", "Compare N Districts"]:
    districts = sorted(data['DISTRICT'].unique())
    selected_districts = st.sidebar.multiselect("Select District(s)", districts, default=[districts[0]])

if selected_query == "Custom Query":
    custom_query = st.sidebar.text_area("Write your SQL query (on 'crime_data' table)")

# ----------------------------
# Main Panel
# ----------------------------
st.title("Indian Crime Data Explorer (2001–2013)")
st.markdown("Explore and visualize crime statistics across all Indian states and districts with interactive queries and charts.")

# ----------------------------
# Functions for queries
# ----------------------------
def plot_bar(df, x_col, y_col, title, palette="viridis"):
    plt.figure(figsize=(10,6))
    sns.barplot(data=df, x=x_col, y=y_col, palette=palette)
    plt.xticks(rotation=45)
    plt.title(title)
    st.pyplot(plt)

def plot_line(df, x_col, y_col, hue_col=None, title=""):
    plt.figure(figsize=(10,6))
    sns.lineplot(data=df, x=x_col, y=y_col, hue=hue_col, marker="o", palette="bright")
    plt.title(title)
    st.pyplot(plt)

def plot_pie(labels, values, title=""):
    fig, ax = plt.subplots()
    ax.pie(values, labels=labels, autopct="%1.1f%%", startangle=90, colors=sns.color_palette("pastel"))
    ax.axis("equal")
    plt.title(title)
    st.pyplot(fig)

# ----------------------------
# Build year filter SQL condition
# ----------------------------
year_condition = ""
if selected_years and len(selected_years) < len(years):
    year_list = ",".join(str(y) for y in selected_years)
    year_condition = f" AND YEAR IN ({year_list})"

# ----------------------------
# Query Execution
# ----------------------------
try:
    if selected_query == "Top N States by Crime Type":
        query = f"""
        SELECT `STATE/UT`, SUM(`{crime_type}`) AS Total
        FROM crime_data
        WHERE 1=1 {year_condition}
        GROUP BY `STATE/UT`
        ORDER BY Total DESC
        LIMIT {top_n}
        """
        result = pd.read_sql(query, engine)
        st.subheader(f"Top {top_n} States by {crime_type}")
        st.dataframe(result)
        plot_bar(result, "STATE/UT", "Total", f"Top {top_n} States by {crime_type}")

    elif selected_query == "Top N Districts by Crime Type":
        query = f"""
        SELECT `DISTRICT`, SUM(`{crime_type}`) AS Total
        FROM crime_data
        WHERE 1=1 {year_condition}
        GROUP BY `DISTRICT`
        ORDER BY Total DESC
        LIMIT {top_n}
        """
        result = pd.read_sql(query, engine)
        st.subheader(f"Top {top_n} Districts by {crime_type}")
        st.dataframe(result)
        plot_bar(result, "DISTRICT", "Total", f"Top {top_n} Districts by {crime_type}")

    elif selected_query == "Crime Trend in a State":
        if not selected_states:
            st.warning("Please select at least one state")
        else:
            states_list = "','".join(selected_states)
            query = f"""
            SELECT YEAR, `STATE/UT`, SUM(MURDER + RAPE + THEFT + `DOWRY DEATHS` + `KIDNAPPING & ABDUCTION`) AS Total_Crimes
            FROM crime_data
            WHERE `STATE/UT` IN ('{states_list}') {year_condition}
            GROUP BY YEAR, `STATE/UT`
            ORDER BY YEAR
            """
            result = pd.read_sql(query, engine)
            st.subheader(f"Crime Trend in Selected State(s)")
            st.dataframe(result)
            plot_line(result, "YEAR", "Total_Crimes", hue_col="STATE/UT", title="Crime Trend")

    elif selected_query == "Crime Trend in a District":
        if not selected_districts:
            st.warning("Please select at least one district")
        else:
            districts_list = "','".join(selected_districts)
            query = f"""
            SELECT YEAR, `DISTRICT`, SUM(MURDER + RAPE + THEFT + `DOWRY DEATHS` + `KIDNAPPING & ABDUCTION`) AS Total_Crimes
            FROM crime_data
            WHERE `DISTRICT` IN ('{districts_list}') {year_condition}
            GROUP BY YEAR, `DISTRICT`
            ORDER BY YEAR
            """
            result = pd.read_sql(query, engine)
            st.subheader(f"Crime Trend in Selected District(s)")
            st.dataframe(result)
            plot_line(result, "YEAR", "Total_Crimes", hue_col="DISTRICT", title="Crime Trend")

    elif selected_query in ["Compare N States", "Compare N Districts"]:
        if selected_query == "Compare N States":
            if not selected_states:
                st.warning("Please select at least one state")
            else:
                names_list = "','".join(selected_states)
                column_name = "STATE/UT"
        else:
            if not selected_districts:
                st.warning("Please select at least one district")
            else:
                names_list = "','".join(selected_districts)
                column_name = "DISTRICT"

        query = f"""
        SELECT YEAR, `{column_name}`, SUM(MURDER + RAPE + THEFT + `DOWRY DEATHS` + `KIDNAPPING & ABDUCTION`) AS Total_Crimes
        FROM crime_data
        WHERE `{column_name}` IN ('{names_list}') {year_condition}
        GROUP BY YEAR, `{column_name}`
        ORDER BY YEAR
        """
        result = pd.read_sql(query, engine)
        st.subheader(f"Crime Trend Comparison")
        st.dataframe(result)
        plot_line(result, "YEAR", "Total_Crimes", hue_col=column_name, title="Crime Trend Comparison")

    elif selected_query == "Overall Crime Distribution":
        filtered_data = data[data['YEAR'].isin(selected_years)] if selected_years else data
        totals = {
            "Murders": filtered_data["MURDER"].sum(),
            "Rape": filtered_data["RAPE"].sum(),
            "Theft": filtered_data["THEFT"].sum(),
            "Dowry Deaths": filtered_data["DOWRY DEATHS"].sum(),
            "Kidnapping": filtered_data["KIDNAPPING & ABDUCTION"].sum(),
            "Robbery": filtered_data["ROBBERY"].sum(),
            "Burglary": filtered_data["BURGLARY"].sum()
        }
        st.subheader(f"Overall Crime Distribution ({', '.join(map(str, selected_years))})")
        st.dataframe(pd.DataFrame(list(totals.items()), columns=["Crime","Total"]))
        plot_pie(list(totals.keys()), list(totals.values()), "Overall Crime Distribution")

    elif selected_query == "Heatmap: Crime Correlation":
        filtered_data = data[data['YEAR'].isin(selected_years)] if selected_years else data
        st.subheader(f"Correlation Heatmap of Crimes ({', '.join(map(str, selected_years))})")
        numeric_cols = ["MURDER","RAPE","THEFT","DOWRY DEATHS","KIDNAPPING & ABDUCTION","ROBBERY","BURGLARY"]
        corr = filtered_data[numeric_cols].corr()
        plt.figure(figsize=(10,6))
        sns.heatmap(corr, annot=True, cmap="mako", linewidths=0.5)
        plt.title("Crime Type Correlation")
        st.pyplot(plt)

    elif selected_query == "Predict Future Crime Trends (2014–2025)":
        from sklearn.linear_model import LinearRegression
        import numpy as np

        st.subheader("🔮 Predict Future Crime Trends (2014–2025)")

        # Select state and crime type
        states = sorted(data['STATE/UT'].unique())
        selected_state = st.sidebar.selectbox("Select State for Prediction", states)
        crime_types = ["MURDER", "RAPE", "THEFT", "DOWRY DEATHS", "KIDNAPPING & ABDUCTION", "ROBBERY", "BURGLARY"]
        selected_crimes = st.sidebar.multiselect("Select Crime Types to Predict", crime_types, default=["MURDER"])

        state_data = data[data["STATE/UT"] == selected_state]
        years = state_data["YEAR"].values.reshape(-1, 1)
        future_years = np.arange(2014, 2026).reshape(-1, 1)

        predictions = {}

        for crime in selected_crimes:
            model = LinearRegression()
            model.fit(years, state_data[crime])
            predicted = model.predict(future_years)
            predictions[crime] = predicted

            # Visualization for each crime type
            plt.figure(figsize=(10, 5))
            plt.plot(years, state_data[crime], 'o-', label="Actual (2001–2013)", color="skyblue")
            plt.plot(future_years, predicted, 'r--', label="Predicted (2014–2025)")
            plt.title(f"{crime} Prediction for {selected_state}")
            plt.xlabel("Year")
            plt.ylabel("Number of Crimes")
            plt.legend()
            st.pyplot(plt)

        # Show table
        pred_df = pd.DataFrame(predictions, index=range(2014, 2026))
        pred_df.index.name = "Year"
        st.subheader(f"Predicted Crime Values (2014–2025) for {selected_state}")
        st.dataframe(pred_df)

    elif selected_query == "Custom Query":
        # Show table and columns for reference
        st.info("You can write SQL queries on the table named **crime_data** below. Here are its available columns:")
        st.code(", ".join(data.columns), language="sql")

        if custom_query.strip() == "":
            st.warning("Please enter a query")
        else:
            try:
                result = pd.read_sql(custom_query, engine)
                if result.empty:
                    st.warning("✅ Query executed successfully but returned no data.")
                else:
                    st.subheader("📊 Custom Query Result")
                    st.dataframe(result)
            except SQLAlchemyError as e:
                st.error(f"❌ Invalid query: {str(e)}")


except Exception as e:
    st.error(f"Error executing query: {str(e)}")
