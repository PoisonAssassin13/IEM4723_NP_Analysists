import pymysql
import streamlit as st
import pandas as pd
import plotly.express as px
import subprocess

#Import query functions and get_mysql function from tools.py
from tools import get_mysql, park_desc_query, segments_desc, segment_split, trip_characteristics, spending_profile, visitor_use_stats, statistic_desc
from tools import trip_characteristic_desc, total_spent
from tools import already_seeded

if not already_seeded():
    subprocess.run(["python3", "seed.py"])


#Set title, config, and layout for the Streamlit dashboard
st.title("National Parks Database Explorer Dashboard")
st.set_page_config(page_title="National Parks Database Explorer", layout="wide")

#---------------------
#SIDE BAR CONSTRUCTION
#---------------------

#Sidebar title
st.sidebar.title("Query Options")
st.sidebar.caption("Select a query to run.")

#Defining the query options section
st.sidebar.subheader("Select a Query")
query_option_lists = ["Parks Table", "Segment Shares Table", "Spending Profiles Table", "Trip Characteristics Table", 
                      "Visitor Use Stat Table", "Total Spent"]

query_option = st.sidebar.radio("Query Options", options=query_option_lists, key="query_option")
st.sidebar.divider()

#Defining the filter options section
st.sidebar.subheader("Filter Options")
st.sidebar.caption("Select filters to apply before the query.")

#if the ParkNames list is not already in session state, query the parks table and create a list of park codes and names to use as filter options
if 'ParkNames' not in st.session_state:
    parks = park_desc_query()
    parknames = []
    for park in parks:
        parknames.append(f"{park['park_code']}:{park['park_name']}")
    
    st.session_state.ParkNames = parknames

if 'state_ids' not in st.session_state:
    parks = park_desc_query()
    state_ids = set()
    for park in parks:
        state_ids.add(park['state_id'])
    st.session_state.state_ids = state_ids

if 'park_codes' not in st.session_state:
    parks = park_desc_query()
    park_codes = []
    for park in parks:
        park_codes.append(park['park_code'])
    st.session_state.park_codes = park_codes


#Defining the park code filter option, allowing users to select one or more parks to filter the query results, applied BEFORE the query is run. If no parks are selected, all parks will be included in the query results.
park_code_filter = st.sidebar.multiselect("Select Park(s)", options=st.session_state.ParkNames, key="park_code_filter")
park_code_filter = [p[0:4] for p in park_code_filter] 

#Don't run queries unless the user clicks the "Run Selected Query" button
querybutton_clicked = st.sidebar.button("Run Selected Query", key = "querybutton")
st.sidebar.divider()

#Run the correct query function 
if querybutton_clicked:
    if query_option == "Parks Table":
        with st.spinner("Running query..."):
            query_result = park_desc_query()
            st.success("Parks Table query completed successfully!")

    elif query_option == "Segment Shares Table":
        with st.spinner("Running query..."):
            query_result = segment_split(park_code_filter)
            st.success("Segment Shares Table query completed successfully!")

    elif query_option == "Spending Profiles Table":
        with st.spinner("Running query..."):
            query_result = spending_profile(park_code_filter)
            st.success("Spending Profiles Table query completed successfully!")

    elif query_option == "Trip Characteristics Table":
        with st.spinner("Running query..."):
            query_result = trip_characteristics(park_code_filter)
            st.success("Trip Characteristics Table query completed successfully!")

    elif query_option == "Visitor Use Stat Table":
        with st.spinner("Running query..."):
            query_result = visitor_use_stats(park_code_filter)
            st.success("Visitor Use Stats Table query completed successfully!")

    elif query_option == "Total Spent":
        with st.spinner("Running query..."):
            query_result = total_spent(park_code_filter)
            st.success("Total Spent Table query completed successfully!")

    #Save the query result to the session_state
    st.session_state.query_result = query_result 

#If the button is not clicked try to grab the query_result from the session state
else:
    if "query_result" in st.session_state:
        query_result = st.session_state.query_result

st.sidebar.caption("Select filters to apply after the filter.")

#TO FIX, add the lists of valid queries for each filter option below
#List of queries that can be filtered by month
month_filer_queries = ["Visitor Use Stat Table", "Segment Shares Table", "Total Spent"]
#If the selected query option can be filtered by month, display the month filter option (Month filters applied after the query not before)
if query_option in month_filer_queries:
    month_filter = st.sidebar.multiselect("Select Month(s)", options=[1,2,3,4,5,6,7,8,9,10,11,12],
                                          default=[1,2,3,4,5,6,7,8,9,10,11,12], key="month_filter")

#List of queries that can be filtered by segment
segment_filter_queries = ["Segment Shares Table", "Trip Characteristics Table", "Spending Profiles Table", "Total Spent"]
#If the selected query option can be filtered by segment, display the segment filter option (Segment filters applied after the query not before)
if query_option in segment_filter_queries:
    segment_filter = st.sidebar.multiselect("Select Segment(s)", options=list(segments_desc().keys()), key="segment_filter")

#List of queries that can be filtered by use statistics
use_statistics_queries = ["Visitor Use Stat Table"]
if query_option in use_statistics_queries:
    use_statistics_filter = st.sidebar.multiselect("Select Use Statistic(s)", options=list(statistic_desc().keys()))

#List of queries that can be filtered by trip characteristics
trip_characteristics_queries = ["Trip Characteristics Table"]
if query_option in trip_characteristics_queries:
    trip_characteristics_filter = st.sidebar.multiselect("Select Trip Characteristic(s)", options=list(trip_characteristic_desc().keys()))

#List of queries that can be filtered by spending_category
#TO FIX, add the filter for this
spending_category_queries = ["Spending Profiles Table", "Total Spent"]
if query_option in spending_category_queries:
    if 'spending_category' not in st.session_state:
        temp = spending_profile(st.session_state.park_codes)
        spending_categories = set()
        for row in temp:
            spending_categories.add(row['spending_category'])
        st.session_state.spending_category = spending_categories

    spending_category = st.session_state.spending_category
    spending_category_filter = st.sidebar.multiselect("Select Spending Categories", options=spending_category)

#List of queries that can be filtered by state
state_queries = ["Parks Table"]
if query_option in state_queries:
    states = st.session_state.state_ids
    state_filter = st.sidebar.multiselect("Select State(s)", options=states)

#Define this next session as picking what graph to show
st.sidebar.divider()
st.sidebar.subheader("Graph Selection")
st.sidebar.caption("Select what graphical representation you want from the selected query option.")

#List what graphic displays can be represented for each given query option
graph_display_options = {"Parks Table":["Number of Parks by State"], 
                         "Segment Shares Table":["Segment Split Ratio"], 
                         "Spending Profiles Table":["Spending PPPDN Bar Chart"], 
                         "Trip Characteristics Table":["Characteristic Bar Chart: One Park", "Characteristic Bar Chart: One Segment"], 
                         "Visitor Use Stat Table":["Stat Line Chart by Month: One Park", "Stat Line Chart by Month: One Stat", "Stat Average Bar Chart"],
                         "Total Spent":["Total Spent: One Spending Group"]}

graph_display_select = st.sidebar.radio("Graphs", options = graph_display_options[query_option], key="graph_display_select")

if graph_display_select == "Number of Parks by State":
    state_count_filter_min = st.slider("Minimum Number of Parks", 1, 100, 1, 1, key="state_count_filter_min")
    state_count_filter_max = st.slider("Maximum Number of Parks", 1, 100, 100, 1, key="state_count_filter_max")

st.sidebar.button("Refresh", key="refresh")


#---------------------------
#MAIN DASHBOARD CONSTRUCTION
#---------------------------

#If there is no query result there is nothing to show, so show nothing.
if "query_result" not in st.session_state:
    st.warning("Please select and run a query.")
    st.stop()

#State what query results are currently being shown
st.caption(f"Showing {query_option} query results.")

#Defining the tabs that will contain the required information
tab_graph, tab_dataframe = st.tabs(["Graph", "Table"])

#----------------------
#Defining the tab_dataframe
#----------------------

#Setting an expander showing the unfiltered data
with tab_dataframe.expander("Unfiltered Data"):
    st.dataframe(query_result, width="stretch", hide_index=True)

#Creating the filtered_query_result
filtered_query_result = pd.DataFrame(query_result)
#Filtering rows by months in the filter
if query_option in month_filer_queries:
    filtered_query_result = filtered_query_result.query('month in @month_filter')

#Filtering rows by segments in the filter
if query_option in segment_filter_queries:
    filtered_query_result = filtered_query_result.query('segment in @segment_filter')

#Filtering columns by the use_statistics in the filter
if query_option in use_statistics_queries:
    use_statistics_filter.append('park_code')
    use_statistics_filter.append('month')
    filtered_query_result = filtered_query_result.loc[:, filtered_query_result.columns.isin(use_statistics_filter)]
    use_statistics_filter.remove('park_code')
    use_statistics_filter.remove('month')

#Filtering columns by the trip_characteristics in the filter
if query_option in trip_characteristics_queries:
    trip_characteristics_filter.append('park_code')
    trip_characteristics_filter.append('segment')
    filtered_query_result = filtered_query_result.loc[:, filtered_query_result.columns.isin(trip_characteristics_filter)]
    trip_characteristics_filter.remove('park_code')
    trip_characteristics_filter.remove('segment')

if query_option in state_queries:
    filtered_query_result = filtered_query_result.query('state_id in @state_filter')

if query_option in spending_category_queries:
    filtered_query_result = filtered_query_result.query('spending_category in @spending_category_filter')

#Setting an expander showing the filtered data
with tab_dataframe.expander("Filtered Data"):
    st.dataframe(filtered_query_result, width="stretch", hide_index=True)

#----------------------
#Defining the tab_graph
#----------------------

with tab_graph:
    if graph_display_select == "Number of Parks by State":
        try:
            state_count = dict()
            for state in states:
                state_count[state] = (filtered_query_result['state_id'] == state).sum()

            state_count = pd.DataFrame(list(state_count.items()), columns=["state", "count"])
            state_count = state_count.dropna()
            state_count = state_count[(state_count['count'] >= state_count_filter_min) & (state_count['count'] <= state_count_filter_max)]

            figure = px.bar(state_count,x="state", y="count", title="Number of Parks by State")
            st.plotly_chart(figure, width='stretch')
        except:
            st.warning("failed to load graph, try selecting some filters to prevent an empty search")    


    elif graph_display_select == "Segment Split Ratio":
        try:
            parks_present = list(filtered_query_result['park_code'].unique())
            for park in parks_present:
                temp_filtered_query_result = filtered_query_result.copy()
                temp_filtered_query_result = temp_filtered_query_result[(temp_filtered_query_result['park_code'] == park)]
                figure = px.bar(temp_filtered_query_result, x="month", y="segment_split", title=f"Segment Split by Month for Park: {park}", color="segment")
                st.plotly_chart(figure, width='stretch')
                st.divider()
            
        except:
            st.warning("Failed to load graph")

    elif graph_display_select == "Spending PPPDN Bar Chart":
        try:
            figure = px.bar(filtered_query_result,x="spending_category", y="spending_pppdn", barmode="group", color="park_code", title="Spending PPPDN Chart")
            st.plotly_chart(figure, width='stretch')
        except:
            st.warning("Failed to load graph")

    elif graph_display_select == "Characteristic Bar Chart: One Park":
        try:
            trip_one_park = st.selectbox("Select one park:", options=list(filtered_query_result['park_code'].unique()))
        
            filtered_query_result = filtered_query_result[(filtered_query_result['park_code'] == trip_one_park)]
            figure = px.bar(filtered_query_result, x="segment", y=trip_characteristics_filter, barmode='group', title=f"Trip Characteristics of {trip_one_park}")
            st.plotly_chart(figure, width='stretch')

            with st.expander("Loaded data"):
                st.dataframe(filtered_query_result)

        except:
            st.warning("Failed to load graph")

    elif graph_display_select == "Characteristic Bar Chart: One Segment":
        try:
            trip_one_segment = st.selectbox("Select one segment:", options=list(filtered_query_result['segment'].unique()))
            filtered_query_result = filtered_query_result[(filtered_query_result['segment'] == trip_one_segment)]

            figure = px.bar(filtered_query_result, x="park_code", y=trip_characteristics_filter, barmode='group', title=f"Trip Charcteristics Across Parks of Segment {trip_one_segment}")
            st.plotly_chart(figure, width='stretch')
        except:
            st.warning("Failed to load graph")

    elif graph_display_select == "Stat Line Chart by Month: One Park":
        try:
            stat_one_park = st.selectbox("Select one park:", options=list(filtered_query_result['park_code'].unique()))
            filtered_query_result = filtered_query_result[(filtered_query_result['park_code'] == stat_one_park)]

            figure = px.line(filtered_query_result, x="month", y=use_statistics_filter, title=f"Visitor Use Statistics for Park: {stat_one_park}")
            st.plotly_chart(figure, width='stretch')
        except:
            st.warning("Failed to load graph")

    elif graph_display_select == "Stat Line Chart by Month: One Stat":
        try:
            stat_one_stat = st.selectbox("Select one park:", options=use_statistics_filter)
            temp_filter = [stat_one_stat, 'park_code', 'month']

            filtered_query_result = filtered_query_result.loc[:, filtered_query_result.columns.isin(temp_filter)]

            figure = px.line(filtered_query_result, x="month", y=stat_one_stat, color="park_code", title=f"{stat_one_stat} Of Parks by Month")
            st.plotly_chart(figure, width='stretch')

        except:
            st.warning("Failed to load graph")

    elif graph_display_select == "Stat Average Bar Chart":
        try:            
            stat_averages = []
            for park in park_code_filter:
                temp_filtered_query_result = filtered_query_result.copy()
                temp_filtered_query_result = temp_filtered_query_result[(temp_filtered_query_result['park_code'] == park)]

                for stat in use_statistics_filter:
                    stat_averages.append([park, stat, temp_filtered_query_result[stat].mean()])
                
            stat_averages = pd.DataFrame(stat_averages, columns = ['park_code', "stat", "value"])
            
            figure = px.bar(stat_averages, x="stat", y="value", barmode='group', color="park_code", title=f"Average of Visitor Use Statistics by Park")
            st.plotly_chart(figure, width='stretch')

            with st.expander("Reorganized Data input into the Figure"):
                st.dataframe(stat_averages, width="stretch", hide_index=True)
        except:
            st.warning("Failed to load graph")

    elif graph_display_select == "Total Spent: One Spending Group":
        try:
            ts_one_sg = st.selectbox("Select one Spending Category:", options=list(filtered_query_result['spending_category'].unique()))
            filtered_query_result = filtered_query_result[(filtered_query_result['spending_category'] == ts_one_sg)]
            
            figure = px.bar(filtered_query_result, x="park_code", y="total_spent", color="segment", title=f"Total Spent Per Park/Segment for Spending Group, {ts_one_sg}")
            st.plotly_chart(figure, width='stretch')

            with st.expander("Loaded Data:"):
                st.dataframe(filtered_query_result)

        except:
            st.warning("Failed to load graph")

    #Error warning if there is somehow not a valid selected graph
    else:
        st.header("No valid graph selected, please try again.")

    #Just in case you want to add more, copy paste
    #elif graph_display_select == "":
    #    try:
    #        st
    #    except:
    #        st.warning("Failed to load graph")
