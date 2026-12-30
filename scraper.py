# #Fetching fraud recruiter data from the web
# #install requests library

# import requests
# url = "https://www.hcikl.gov.in/pdf/download_pdf_2.pdf"
# response = requests.get(url)

# print(response.status_code)
# #response code 200 meaning the https is working okay

# print(response.content[:100])
# #Displays the first 100 bytes of the webpage

# #installing pdfplumber to view the pdf on the webpage
# #py -m pip install pdfplumber

# import pdfplumber
# import io
# import pandas as pd



# with pdfplumber.open(io.BytesIO(response.content)) as pdf:
#     page = pdf.pages[0]
#     table = page.extract_tables()[0]

#     df = pd.DataFrame(table[1:], columns = table[0])
#     #print(df.to_string())
#     grievances = []
  
#     #image = page.to_image(resolution=150)
#     #image.debug_tablefinder()
#     #image.save("table_debug.png")
#     #table = pdf.pages[0].extract_tables()[0]
#     #borders are not the issue - it is the way text is stored in the table itself
#     #below - checking postion of the text to pin point the position of grievance numbers
#     #words = page.extract_words()
#     #for char in page.chars:
#      #if 695 <= char["x0"] <= 705 and char["text"].isdigit():
#         #print(char["text"], char["x0"], char["top"])
#     for char in page.chars:
#       if 695 <= char["x0"] <= 705 and char["text"].isdigit(): 
#         grievances.append(int(char["text"]))
#     #print(grievances)

#     df[df.columns[3]] = grievances

#     print(df.to_string())
#     df.to_csv("fake_recruiters.csv", index = False)

# print(df.iloc[0,2])

# for char in page.chars:
#    if char["x0"] >= 375 and 95 <= char["top"] <= 110:
#       print(char["text"], char["x0"], char["top"])
    
   

# #opened the webpage with the name pdf and used io.BytesIO to read the bites data into a file format for pdfplumber
# #loaded the data as tables with extract tables and further converted the same into df using slicer for values and headers
# #to_String used to avoid truncation of data
# #now writing the data into csv to explore the issues
# #some address column values bleeding into number of grievances hence fixing extract tables settings

# import pymupdf


# url = "https://www.hcikl.gov.in/pdf/download_pdf_2.pdf"

# response = requests.get(url)
# response.raise_for_status()

# with pymupdf.open(stream=response.content, filetype="pdf") as pdf:
#     page = pdf[0]

#     tables = page.find_tables()

#     df = tables[0].to_pandas()

#     print(df.to_string())

#     df.to_csv("recruiters_v2.csv", index=False)


# print(df.iloc[0, 2])
# print(df.iloc[7, 2])

#this was getting unnecessarily lengthy hence a different approach


#new

import requests
import pdfplumber
import io
import pandas as pd

url = "https://www.hcikl.gov.in/pdf/download_pdf_2.pdf"

response = requests.get(url)
response.raise_for_status()

all_tables = []  # Store DataFrames from all pages

with pdfplumber.open(io.BytesIO(response.content)) as pdf:

    for page in pdf.pages:  # Loop through every page

        tables = page.extract_tables()  # Extract all tables on the page

        for table in tables:

            # First row becomes column headers
            # Remaining rows become data
            df = pd.DataFrame(table[1:], columns=table[0])

            all_tables.append(df)  # Store the DataFrame

        print(f"Processed page {page.page_number}")

# Combine all extracted DataFrames
final_df = pd.concat(all_tables, ignore_index=True)

# Export the entire dataset to CSV
final_df.to_csv("recruiters_pdfplumber.csv", index=False)

# Display total rows and columns
print(final_df.shape)



df = pd.read_csv("recruiters_pdfplumber.csv")

print(df)

print(df.head().to_string())

print(df.columns.tolist())


#print(df[df["No. Of\nGrievance"] == "string"])

#print((df["No. Of\nGrievance"] == "string").sum())


print((~df["No. Of\nGrievance"].astype(str).str.isnumeric()).sum())

df = df[df["No. Of\nGrievance"].astype(str).str.isnumeric()]

print((~df["No. Of\nGrievance"].astype(str).str.isnumeric()).sum())

df.to_csv("droppedstr.csv", index = False)

#data cleaning done in sql - further data imputation and formatting to be done in python

#reading excel

import pandas as pd
import re
new_df = pd.read_csv("postgrescleaned.csv")
print(new_df.head())

teststring = new_df["entity_address"].iloc[0]
print(re.search(r"\b[1-9][0-9]{5}\b", teststring))


import pandas as pd
import re
new_df["Entity_Pincode"] = new_df["entity_address"].str.extract(r"(\b[1-9][0-9]{5}\b)")
print(new_df["Entity_Pincode"].count())

#missing values 1278

print(new_df["Entity_Pincode"].isna().sum())

#parsing cities from address

cities = ["New Delhi", "Delhi", "Mumbai", "Chennai", "Kolkata", "Hyderabad", "Lucknow", "Patna", "Newdelhi"]

city_pattern = r"\b(" + "|".join(cities) + r")\b"
print(city_pattern)

new_df["entity_city"] = new_df["entity_address"].str.extract(city_pattern, flags = re.IGNORECASE)

#1250 records missing

print(new_df["entity_city"].count())
print(new_df["entity_city"].isna().sum())

#debugging why didnt get the city
#abbreviated city and the city is not a part of our city list
print(new_df[new_df["entity_city"].isna()]["entity_address"].iloc[0])

#debugging why didnt get the postcode
#because there is no pincode in the address column 
print(new_df[new_df["Entity_Pincode"].isna()]["entity_address"].iloc[0])


#generating random IPs

import random

ips = []

for i in range(len(new_df)):
    ipgen = f"10.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(0, 254)}"
    ips.append(ipgen)

print(ips)

new_df["IP_Address"] = ips

print(new_df["IP_Address"])

print(new_df["Entity_Pincode"].isna().sum())

print(new_df[~new_df["Entity_Pincode"].isna()].to_string())

from tabulate import tabulate

print(tabulate(new_df[~new_df["Entity_Pincode"].isna()], headers = "keys", tablefmt = "grid"))

print(new_df.head().to_string())
print(new_df.columns)

new_df.to_csv("cityadded.csv", index = False)

inc_id = []

for i in range(len(new_df)):
    inc_id.append(f"FR-{i+1:04d}")
new_df["incident_id"] = inc_id

print(new_df["incident_id"])

ent_id = []

for i in range(len(new_df)):
    ent_id.append(f"ENT-{i+1:04d}")

new_df["entity_id"] = ent_id

print(new_df["entity_id"])

dates = pd.date_range("2017-10-01", "2018-03-31")

new_df["incident_date"] = random.choices(dates, k = len(new_df))

fraud_types = [
    "Credential Phishing",
    "Recruiter Impersonation",
    "Payment Solicitation",
    "Fake Job Posting"]

new_df["fraud_type"] = random.choices( fraud_types, k = len(new_df))

review_statuses = ["Under Review", "Closed", "Reported"]

new_df["review_status"] = random.choices(review_statuses, k = len(new_df))

print(new_df["fraud_type"].value_counts())

print(new_df["review_status"].value_counts())

print(new_df["entity_city"].value_counts())

new_df["entity_city"] = new_df["entity_city"].str.strip().str.title()

new_df["entity_city"] = new_df["entity_city"].replace({ "Delhi" : "New Delhi",
                                                       "Newdelhi" : "New Delhi"})

city_areas = {
    "New Delhi": ["Saket", "Laxmi Nagar", "Dwarka", "Karol Bagh", "Nehru Place"],
    "Mumbai": ["Andheri", "Bandra", "Powai", "Dadar", "Kurla"],
    "Chennai": ["Adyar", "Velachery", "T Nagar", "Guindy"],
    "Hyderabad": ["Gachibowli", "Madhapur", "Kukatpally", "Ameerpet"],
    "Kolkata": ["Salt Lake", "Park Street", "New Town", "Dum Dum"],
    "Lucknow": ["Gomti Nagar", "Hazratganj", "Aliganj", "Indira Nagar"]
}

new_df["login_area"] = new_df["entity_city"].apply(lambda city: random.choice(city_areas[city]) if city in city_areas else None)

print(new_df["login_area"].value_counts())

print(new_df["login_city"].head())

print(len(new_df.dropna()))

new_df = new_df.drop(columns = ["longitude", "latitude"])
new_df = new_df.drop(columns = ["login_city"])
new_df["country"] = "India"

print(new_df.isna().sum())

new_df = new_df.drop(columns = ["ip_address"])  

cleanedfinal_df = new_df.dropna()

cleanedfinal_df.to_csv("cleanedfinaldata.csv", index = False)

import random

rows = random.sample(cleanedfinal_df.index.tolist(), 30)

cleanedfinal_df.loc[rows[0:12], "IP_Address"] = "10.20.30.40"
cleanedfinal_df.loc[rows[12:20], "IP_Address"] = "10.50.60.70"
cleanedfinal_df.loc[rows[20:26], "IP_Address"] = "10.80.90.100"
cleanedfinal_df.loc[rows[26:30], "IP_Address"] = "10.110.120.130"

print(cleanedfinal_df["IP_Address"].value_counts().head(10))

cleanedfinal_df.to_csv("cleanedfinaldata.csv", index = False)
