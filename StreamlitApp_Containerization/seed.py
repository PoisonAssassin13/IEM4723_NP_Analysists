import pymysql
import csv
import pandas as pd

from tools import get_mysql, already_seeded

def run(input, params = None):
    conn = get_mysql()
    cursor = conn.cursor()

    for statement in input.strip().split(";"):
        if statement.strip():
            cursor.execute(statement)
    conn.commit()

    cursor.close()
    conn.close()

    print("Statement has been executed")

def insert_csv(table, path):
    conn = get_mysql()
    cursor = conn.cursor()

    with open(path, newline='') as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    statement = f"""INSERT INTO {table} ({', '.join(rows[0].keys())})
    VALUES ({', '.join(['%s'] * len(rows[0]))});"""

    for row in rows:
        cursor.execute(statement, tuple(row.values()))

    conn.commit()

    cursor.close()
    conn.close()

    print(f"Loaded {len(rows)} into {table}.")

def insert_tables(table, input):
    columns = input.columns.tolist()

    conn = get_mysql()
    cursor = conn.cursor()

    statement = f"""INSERT INTO {table} ({', '.join(columns)})
    VALUES ({', '.join(['%s'] * len(columns))});"""

    for index, row in input.iterrows():
        cursor.execute(statement, tuple(row.values.tolist()))

    conn.commit()

    cursor.close()
    conn.close()


#Table strings
ct_parks = """
CREATE TABLE parks (
    park_code CHAR(4) PRIMARY KEY,
    park_name VARCHAR(100),
    state_id CHAR(2)
);
"""

ct_visitor_use_stats = """
CREATE TABLE visitor_use_stats (
    park_code CHAR(4),
    month INT,
    BC INT,
    CCG INT,
    CL INT,
    MISC INT,
    NROS INT,
    TH INT,
    TNRV INT,
    TNRVH INT,
    TOS INT,
    TRV INT,
    TRVH INT,
    TRVS INT,
    TT INT,
    TTRV INT,
    TV INT,
    FOREIGN KEY (park_code) REFERENCES parks (park_code)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,
    PRIMARY KEY (park_code, month)
);
"""

ct_segment_shares_monthly = """
CREATE TABLE segment_shares_monthly (
    park_code CHAR(4),
    month INT,
    segment VARCHAR(20),
    segment_split DECIMAL(5,4),
    FOREIGN KEY (park_code) REFERENCES parks (park_code)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,
    PRIMARY KEY (park_code, month, segment)
);
"""

ct_spending_profiles = """
CREATE TABLE spending_profiles (
    park_code CHAR(4),
    segment VARCHAR(20),
    spending_category VARCHAR(100),
    spending_group VARCHAR(100),
    reporting_group VARCHAR(100),
    spending_pppdn DECIMAL(10,2),
    FOREIGN KEY (park_code) REFERENCES parks (park_code)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,
    PRIMARY KEY (park_code, segment, spending_category)
);
"""

ct_trip_characteristics = """
CREATE TABLE trip_characteristics (
    park_code CHAR(4),
    segment VARCHAR(20),
    entry_rate DECIMAL(5,2),
    length_of_stay_attributable DECIMAL(5,2),
    length_of_stay_local_area DECIMAL(5,2),
    party_size DECIMAL(12,11),
    percent_nonlocal DECIMAL(12,11),
    trip_purpose_equal DECIMAL(12,11),
    trip_purpose_incidental DECIMAL(12,11),
    trip_purpose_primary DECIMAL(12,11),
    FOREIGN KEY (park_code) REFERENCES parks (park_code)
        ON UPDATE RESTRICT
        ON DELETE RESTRICT,
    PRIMARY KEY (park_code, segment)
);
"""

#Seed the database if it hasn't been seeded yet
#UPDATE THE CSV FILE PATHS BELOW TO MATCH THEIR REAL LOCATIONS
if not already_seeded():
    run(ct_parks)
    run(ct_visitor_use_stats)
    run(ct_segment_shares_monthly)
    run(ct_spending_profiles)
    run(ct_trip_characteristics)

    #Grab the relevant filtered CSVs or XLSC
    MS_Data = pd.read_csv("Data/Main_State_Data_NP_2024.csv")
    SSM_Data = pd.read_csv("Data/segment_shares_monthly_NP.csv")
    SP_Data = pd.read_csv("Data/spending_profiles_NP.csv")
    TC_Data = pd.read_csv("Data/trip_characteristics_NP.csv")
    NP_Entries_Data = pd.read_excel("Data/NP_entries.xlsx")

    #
    #CREATE FORMATED parks DF
    #
    park_codes_list = list(MS_Data['UnitCode'].unique())

    parks = []
    for park in park_codes_list:
        parks.append([park, NP_Entries_Data.at[NP_Entries_Data.index[(NP_Entries_Data['Park Code'] == park)][0], 'Name'], MS_Data.at[MS_Data.index[(MS_Data['UnitCode'] == park) & (MS_Data['Month'] == 1) & (MS_Data['Statistic'] == 'TV')][0], 'StateID']])
    parks = pd.DataFrame(parks, columns=['park_code', 'park_name', 'state_id'])

    #
    #CREATE FORMATED visitor_use_stats DF
    #
    stats_list = ['BC', 'CCG', 'CL', 'MISC', 'NROS', 'TH', 'TNRV', 'TNRVH', 'TOS', 'TRV', 'TRVH', 'TRVS', 'TT', 'TTRV', 'TV']

    visitor_use_stats = []
    for park in park_codes_list:
        for month in range(1, 13):
            vus_temp = [park, month]
            for stat in stats_list:
                try:
                    vus_temp.append(MS_Data.at[MS_Data.index[(MS_Data['UnitCode'] == park) & (MS_Data['Month'] == month) & (MS_Data['Statistic'] == stat)][0], 'Value'])
                except:
                    vus_temp.append(0)
            visitor_use_stats.append(vus_temp)

    visitor_use_stats = pd.DataFrame(visitor_use_stats, columns=['park_code', 'month'] + stats_list)

    #
    #CREATE FORMATED segment_shares_monthly DF
    #
    segment_shares_monthly = SSM_Data.drop(columns=['year'])
    segment_shares_monthly = segment_shares_monthly.rename(columns={'segment_split_2024': 'segment_split'})

    #
    #CREATE FORMATED spending_profiles DF
    #
    profile_filter = []

    for park in park_codes_list:
        sp_temp = SP_Data.loc[SP_Data['park_code'] == park]
        profiles = list(sp_temp['profile_name'].unique())
        profile_filter.append(profiles[0])

    spending_profiles = SP_Data.loc[SP_Data['profile_name'].isin(profile_filter)]
    spending_profiles = spending_profiles.drop(columns=['profile_name', 'year', 'months'])

    #
    #CREATE FORMATED trip_characteristics DF
    #
    segments_list = list(TC_Data['segment'].unique())
    variables_list = list(TC_Data['variable'].unique())

    trip_characteristics = []
    for park in park_codes_list:
        for segment in segments_list:
            tc_temp = [park, segment]
            for variable in variables_list:
                if variable == 'length_of_stay':
                    try:
                        tc_temp.append(TC_Data.at[TC_Data.index[(TC_Data['park_code'] == park) & (TC_Data['segment'] == segment) & (TC_Data['variable'] == variable) & (TC_Data['category'] == 'attributable')][0], 'value'])
                    except:
                        tc_temp.append(0)
                    
                    try:
                        tc_temp.append(TC_Data.at[TC_Data.index[(TC_Data['park_code'] == park) & (TC_Data['segment'] == segment) & (TC_Data['variable'] == variable) & (TC_Data['category'] == 'local_area')][0], 'value'])
                    except:
                        tc_temp.append(0)

                elif variable == 'trip_purpose':
                    try: 
                        tc_temp.append(TC_Data.at[TC_Data.index[(TC_Data['park_code'] == park) & (TC_Data['segment'] == segment) & (TC_Data['variable'] == variable) & (TC_Data['category'] == 'equal')][0], 'value'])
                    except:
                        tc_temp.append(0)
                    
                    try: 
                        tc_temp.append(TC_Data.at[TC_Data.index[(TC_Data['park_code'] == park) & (TC_Data['segment'] == segment) & (TC_Data['variable'] == variable) & (TC_Data['category'] == 'incidental')][0], 'value'])
                    except:
                        tc_temp.append(0)
                    
                    try: 
                        tc_temp.append(TC_Data.at[TC_Data.index[(TC_Data['park_code'] == park) & (TC_Data['segment'] == segment) & (TC_Data['variable'] == variable) & (TC_Data['category'] == 'primary')][0], 'value'])
                    except:
                        tc_temp.append(0)
                else:
                    try:
                        tc_temp.append(TC_Data.at[TC_Data.index[(TC_Data['park_code'] == park) & (TC_Data['segment'] == segment) & (TC_Data['variable'] == variable)][0], 'value'])
                    except:
                        tc_temp.append(0)
            trip_characteristics.append(tc_temp)
    trip_characteristics = pd.DataFrame(trip_characteristics, columns=['park_code', 'segment', 'entry_rate', 'length_of_stay_attributable', 'length_of_stay_local_area', 'party_size', 'percent_nonlocal', 
                                                                       'trip_purpose_equal', 'trip_purpose_incidental', 'trip_purpose_primary'])
    trip_characteristics = trip_characteristics.fillna(0)

    insert_tables("parks", parks)
    insert_tables("visitor_use_stats", visitor_use_stats)
    insert_tables("segment_shares_monthly", segment_shares_monthly)
    insert_tables("spending_profiles", spending_profiles)
    insert_tables("trip_characteristics", trip_characteristics)